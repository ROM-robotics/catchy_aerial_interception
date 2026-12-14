"""MuJoCo flight viewer with a clickable rear/above follow camera."""

from __future__ import annotations

import math
import threading
import time

import mujoco
import numpy as np


class ChaseCamera:
    """Follow vehicle heading while keeping the horizon level."""

    def __init__(self, gravity, distance=6.0, height=3.0):
        self.up = -np.asarray(gravity, dtype=float)
        self.up /= np.linalg.norm(self.up)
        self.distance = distance
        self.height = height
        self.forward = np.array([1.0, 0.0, 0.0])

    def pose(self, position, rotation):
        forward = np.asarray(rotation, dtype=float).reshape(3, 3)[:, 0].copy()
        forward -= self.up * np.dot(forward, self.up)
        length = np.linalg.norm(forward)
        if length > 1e-6:
            self.forward = forward / length
        eye = position - self.distance * self.forward + self.height * self.up
        direction = position - eye
        direction /= np.linalg.norm(direction)
        right = np.cross(direction, self.up)
        right /= np.linalg.norm(right)
        return eye, direction, np.cross(right, direction)

    def update_camera(self, camera, position, rotation):
        eye, direction, up = self.pose(position, rotation)
        camera.lookat[:] = position
        camera.distance = float(np.linalg.norm(eye - position))
        camera.azimuth = math.degrees(math.atan2(direction[1], direction[0]))
        camera.elevation = math.degrees(math.asin(float(np.clip(direction[2], -1.0, 1.0))))
        return eye, direction, up

    def zoom(self, amount):
        distance = float(np.clip(self.distance * math.exp(-0.12 * amount), 2.0, 60.0))
        self.height *= distance / self.distance
        self.distance = distance


class FollowViewer:
    """Render on the UI thread; advance SITL independently of window drawing."""

    BUTTON = (16, 16, 280, 44)  # Window coordinates, measured from top left.

    def __init__(self, transport):
        # Headless bridge runs do not need GLFW or a display.
        import glfw

        self.glfw = glfw
        self.transport = transport
        self.model, self.data = transport.model, transport.data
        self.body_id = transport.adapter.body_id
        self.follow = False
        self.chase = ChaseCamera(self.model.opt.gravity)
        self.camera = mujoco.MjvCamera()
        mujoco.mjv_defaultFreeCamera(self.model, self.camera)
        self.options = mujoco.MjvOption()
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.error = None
        self.window = None
        self.context = None
        self.scene = None
        self.worker = None
        self.drag_button = None
        self.button_pressed = False
        self.cursor = (0.0, 0.0)

    def toggle_follow(self):
        self.follow = not self.follow

    def button_contains(self, x, y):
        left, top, width, height = self.BUTTON
        return left <= x < left + width and top <= y < top + height

    def _key(self, window, key, scancode, action, mods):
        glfw = self.glfw
        if action != glfw.PRESS:
            return
        if key == glfw.KEY_F:
            self.toggle_follow()
        elif key == glfw.KEY_R:
            self.follow = False
            mujoco.mjv_defaultFreeCamera(self.model, self.camera)
        elif key == glfw.KEY_ESCAPE:
            glfw.set_window_should_close(window, True)

    def _mouse_button(self, window, button, action, mods):
        glfw = self.glfw
        x, y = glfw.get_cursor_pos(window)
        self.cursor = (x, y)
        if button == glfw.MOUSE_BUTTON_LEFT and action == glfw.PRESS and self.button_contains(x, y):
            self.button_pressed = True
            return
        if button == glfw.MOUSE_BUTTON_LEFT and action == glfw.RELEASE and self.button_pressed:
            if self.button_contains(x, y):
                self.toggle_follow()
            self.button_pressed = False
            return
        if action == glfw.PRESS:
            self.drag_button = button
        elif button == self.drag_button:
            self.drag_button = None

    def _cursor_pos(self, window, x, y):
        dx, dy = x - self.cursor[0], y - self.cursor[1]
        self.cursor = (x, y)
        if self.follow or self.button_pressed or self.drag_button is None:
            return
        glfw = self.glfw
        height = max(1, glfw.get_window_size(window)[1])
        shift = (glfw.get_key(window, glfw.KEY_LEFT_SHIFT) == glfw.PRESS
                 or glfw.get_key(window, glfw.KEY_RIGHT_SHIFT) == glfw.PRESS)
        if self.drag_button == glfw.MOUSE_BUTTON_LEFT:
            action = mujoco.mjtMouse.mjMOUSE_ROTATE_H if shift else mujoco.mjtMouse.mjMOUSE_ROTATE_V
        elif self.drag_button == glfw.MOUSE_BUTTON_RIGHT:
            action = mujoco.mjtMouse.mjMOUSE_MOVE_H if shift else mujoco.mjtMouse.mjMOUSE_MOVE_V
        else:
            action = mujoco.mjtMouse.mjMOUSE_ZOOM
        mujoco.mjv_moveCamera(self.model, action, dx / height, dy / height, self.camera)

    def _scroll(self, window, xoffset, yoffset):
        if self.follow:
            self.chase.zoom(yoffset)
        else:
            mujoco.mjv_moveCamera(self.model, mujoco.mjtMouse.mjMOUSE_ZOOM,
                                 0.0, 0.05 * yoffset, self.camera)

    def _simulate(self, real_time_sync):
        try:
            while not self.stop.is_set():
                started = time.monotonic()
                with self.lock:
                    applied = self.transport.step_once(real_time_sync=False)
                    self.transport.adapter.update_visuals(
                        applied, self.transport.last_actuator_armed and not self.transport.actuator_timed_out,
                    )
                    mujoco.mj_forward(self.model, self.data)
                # Sleep outside the scene lock. Rendering and window events
                # must never hold up HIL sensors or actuator reception.
                if real_time_sync:
                    self.stop.wait(max(0.0, self.model.opt.timestep - (time.monotonic() - started)))
        except Exception as exc:
            self.error = exc
            self.stop.set()

    def _render(self):
        glfw = self.glfw
        width, height = glfw.get_framebuffer_size(self.window)
        if width == 0 or height == 0 or glfw.get_window_attrib(self.window, glfw.ICONIFIED):
            return
        with self.lock:
            if self.follow:
                target = self.data.xpos[self.body_id]
                # Keep the free camera at the same view so switching follow off
                # leaves the camera here instead of jumping back to spawn.
                eye, direction, up = self.chase.update_camera(
                    self.camera, target, self.data.xmat[self.body_id],
                )
            mujoco.mjv_updateScene(self.model, self.data, self.options, None, self.camera,
                                   mujoco.mjtCatBit.mjCAT_ALL, self.scene)
            if self.follow:
                # Explicit world-space axes also support NED models (up = -Z).
                for camera in self.scene.camera:
                    camera.pos[:] = eye
                    camera.forward[:] = direction
                    camera.up[:] = up
        viewport = mujoco.MjrRect(0, 0, width, height)
        mujoco.mjr_render(viewport, self.scene, self.context)
        window_width, window_height = glfw.get_window_size(self.window)
        sx, sy = width / max(1, window_width), height / max(1, window_height)
        left, top, button_width, button_height = self.BUTTON
        button = mujoco.MjrRect(round(left * sx), round(height - (top + button_height) * sy),
                               round(button_width * sx), round(button_height * sy))
        hovered = self.button_contains(*glfw.get_cursor_pos(self.window))
        color = (0.07, 0.42, 0.24) if self.follow else (0.18, 0.22, 0.28)
        if hovered:
            color = tuple(min(1.0, v + 0.10) for v in color)
        mujoco.mjr_label(button, mujoco.mjtFont.mjFONT_NORMAL,
                        f"Follow Camera: {'ON' if self.follow else 'OFF'}  [F]",
                        *color, 1.0, 1.0, 1.0, 1.0, self.context)
        help_text = ("F: Follow camera   R: Reset view   Esc: Close\n"
                     "Follow: wheel to zoom   Free: left drag to rotate, right drag to pan, wheel to zoom")
        mujoco.mjr_overlay(mujoco.mjtFont.mjFONT_NORMAL, mujoco.mjtGridPos.mjGRID_BOTTOMLEFT,
                           viewport, help_text, "", self.context)
        glfw.swap_buffers(self.window)

    def run(self, real_time_sync=True):
        glfw = self.glfw
        if not glfw.init():
            raise RuntimeError("Could not initialize GLFW for the MuJoCo viewer")
        try:
            self.window = glfw.create_window(1280, 800, "MuJoCo : PX4 drone", None, None)
            if not self.window:
                raise RuntimeError("Could not create the MuJoCo viewer window")
            glfw.make_context_current(self.window)
            glfw.swap_interval(0)
            self.context = mujoco.MjrContext(self.model, mujoco.mjtFontScale.mjFONTSCALE_150)
            self.scene = mujoco.MjvScene(self.model, maxgeom=10000)
            glfw.set_key_callback(self.window, self._key)
            glfw.set_mouse_button_callback(self.window, self._mouse_button)
            glfw.set_cursor_pos_callback(self.window, self._cursor_pos)
            glfw.set_scroll_callback(self.window, self._scroll)
            self.worker = threading.Thread(target=self._simulate, args=(real_time_sync,),
                                           name="px4-mujoco-physics")
            self.worker.start()
            while not self.stop.is_set() and not glfw.window_should_close(self.window):
                started = time.monotonic()
                glfw.poll_events()
                self._render()
                self.stop.wait(max(0.0, 1 / 60 - (time.monotonic() - started)))
            if self.error is not None:
                raise self.error
        finally:
            self.stop.set()
            if self.worker is not None:
                self.worker.join()
            video = getattr(self.transport, "video", None)
            if video is not None:
                video.close()
            if self.context is not None:
                self.context.free()
            self.scene = None
            if self.window:
                glfw.destroy_window(self.window)
            glfw.terminate()
