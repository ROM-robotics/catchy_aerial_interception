"""Render body-mounted camera snapshots off the physics thread to a V4L2 loopback device."""

from __future__ import annotations

import copy
import queue
import shutil
import subprocess
import threading
import time

import mujoco
import numpy as np


class UpwardVideo:
    def __init__(self, model, *, camera="upward", device="/dev/video9",
                 width=640, height=480, fps=30):
        if any(type(v) is not int or v <= 0 for v in (width, height, fps)):
            raise ValueError("video dimensions and fps must be positive integers")
        if width % 4 or height % 2:
            raise ValueError("video width must be divisible by 4 and height by 2")
        if width > model.vis.global_.offwidth or height > model.vis.global_.offheight:
            raise ValueError("video dimensions exceed the model offscreen framebuffer")
        if (type(device) is not str or not device.startswith("/dev/video")
                or not device[len("/dev/video"):].isdigit()):
            raise ValueError("video device must be /dev/video followed by digits")
        if mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_CAMERA, camera) < 0:
            raise ValueError(f"model has no camera named {camera!r}")
        executable = shutil.which("gst-launch-1.0")
        if executable is None:
            raise RuntimeError("gst-launch-1.0 is required for --video")
        # Viewer rotor animation mutates model geometry. Keep rendering isolated
        # from those writes as well as from the live physics MjData.
        self.model, self.camera = copy.copy(model), camera
        self.width, self.height, self.fps = width, height, fps
        self.device = device
        self.state_spec = mujoco.mjtState.mjSTATE_INTEGRATION
        self.pending = queue.Queue(maxsize=1)
        self.stopping = threading.Event()
        self.ready = threading.Event()
        self.error = None
        self.process = None
        self.next_frame = 0.0
        self.frames_sent = 0
        self.command = [
            executable, "-q", "fdsrc", "fd=0", "!", "rawvideoparse",
            "format=rgb", f"width={width}", f"height={height}", f"framerate={fps}/1",
            "!", "videoconvert", "!",
            f"video/x-raw,format=YUY2,width={width},height={height},framerate={fps}/1",
            "!", "v4l2sink", f"device={device}", "sync=false", "async=false",
        ]
        self.worker = threading.Thread(target=self._run, name="upward-video", daemon=True)
        self.worker.start()
        if not self.ready.wait(15):
            self.close()
            raise RuntimeError("camera renderer startup timed out")
        if self.error is not None:
            self.close()
            raise RuntimeError(f"camera startup failed: {self.error}") from self.error

    def submit(self, data):
        """Copy a bounded snapshot without waiting for rendering or encoding."""
        if self.error is not None:
            raise RuntimeError(f"camera stream failed: {self.error}") from self.error
        now = time.monotonic()
        if now < self.next_frame:
            return
        self.next_frame = now + 1 / self.fps
        state = np.empty(mujoco.mj_stateSize(self.model, self.state_spec))
        mujoco.mj_getState(self.model, data, state, self.state_spec)
        try:
            self.pending.get_nowait()
        except queue.Empty:
            pass
        self.pending.put_nowait(state)

    def _run(self):
        renderer = None
        try:
            data = mujoco.MjData(self.model)
            renderer = mujoco.Renderer(self.model, height=self.height, width=self.width)
            self.process = subprocess.Popen(self.command, stdin=subprocess.PIPE, bufsize=0)
            self.ready.set()
            while not self.stopping.is_set():
                try:
                    state = self.pending.get(timeout=0.1)
                except queue.Empty:
                    if self.process.poll() is not None:
                        raise RuntimeError(f"GStreamer exited; check {self.device} and the v4l2sink plugin")
                    continue
                mujoco.mj_setState(self.model, data, state, self.state_spec)
                mujoco.mj_forward(self.model, data)
                renderer.update_scene(data, camera=self.camera)
                frame = memoryview(renderer.render().tobytes())
                while frame and not self.stopping.is_set():
                    written = self.process.stdin.write(frame)
                    if not written:
                        raise RuntimeError("GStreamer stopped accepting frames")
                    frame = frame[written:]
                self.frames_sent += 1
        except Exception as exc:
            if not self.stopping.is_set():
                self.error = exc
        finally:
            self.ready.set()
            self._stop_encoder()
            if renderer is not None:
                renderer.close()

    def _stop_encoder(self):
        process = self.process
        if process is not None:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
            if process.stdin is not None:
                process.stdin.close()

    def close(self):
        self.stopping.set()
        # Termination releases a blocked pipe write before joining the renderer.
        self._stop_encoder()
        self.worker.join(timeout=10)
