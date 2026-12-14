"""Receive RTP/H.264 using GStreamer appsink; expose BGR frames to OpenCV.

Use a Python environment with PyGObject, NumPy and OpenCV. OpenCV itself does
not need to be compiled with GStreamer support.
"""

import argparse
from pathlib import Path

import cv2
import gi
import numpy as np

gi.require_version("Gst", "1.0")
gi.require_version("GstVideo", "1.0")
from gi.repository import Gst, GstVideo


def receive_frames(port=5601, timeout=10):
    """Yield owned BGR arrays and RTP pipeline PTS in nanoseconds."""
    if not 1 <= port <= 65535 or timeout <= 0:
        raise ValueError("port must be 1..65535 and timeout must be positive")
    Gst.init(None)
    pipeline = Gst.parse_launch(
        f'udpsrc port={port} reuse=false caps="application/x-rtp,media=video,'
        'clock-rate=90000,encoding-name=H264,payload=96" ! '
        'rtpjitterbuffer latency=50 drop-on-latency=true ! '
        'rtph264depay ! h264parse ! avdec_h264 ! videoconvert ! '
        'video/x-raw,format=BGR ! '
        'appsink name=frames max-buffers=1 drop=true sync=false'
    )
    sink = pipeline.get_by_name("frames")
    try:
        if pipeline.set_state(Gst.State.PLAYING) == Gst.StateChangeReturn.FAILURE:
            raise RuntimeError("GStreamer receiver could not start")
        while True:
            sample = sink.emit("try-pull-sample", int(timeout * Gst.SECOND))
            if sample is None:
                message = pipeline.get_bus().pop_filtered(Gst.MessageType.ERROR)
                if message:
                    error, debug = message.parse_error()
                    raise RuntimeError(f"{error}: {debug}")
                raise TimeoutError(f"No video frame on UDP {port} for {timeout}s")
            info = GstVideo.VideoInfo.new_from_caps(sample.get_caps())
            buffer = sample.get_buffer()
            ok, mapped = buffer.map(Gst.MapFlags.READ)
            if not ok:
                raise RuntimeError("Could not map decoded video buffer")
            try:
                frame = np.ndarray(
                    (info.height, info.width, 3), dtype=np.uint8,
                    buffer=mapped.data, offset=info.offset[0],
                    strides=(info.stride[0], 3, 1),
                ).copy()
                pts = None if buffer.pts == Gst.CLOCK_TIME_NONE else int(buffer.pts)
            finally:
                buffer.unmap(mapped)
            yield frame, pts
    finally:
        pipeline.set_state(Gst.State.NULL)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=5601)
    parser.add_argument("--frames", type=int, default=100, help="number of frames to receive")
    parser.add_argument("--timeout", type=float, default=10)
    parser.add_argument("--output-dir", type=Path, help="save PNGs; omit for processing only")
    parser.add_argument("--show", action="store_true", help="display OpenCV window; Esc quits")
    args = parser.parse_args()
    if args.frames < 1:
        parser.error("--frames must be positive")
    if args.output_dir:
        args.output_dir.mkdir(parents=True, exist_ok=True)
    frames = receive_frames(args.port, args.timeout)
    try:
        for index in range(args.frames):
            frame, pts = next(frames)
            # Run detection/tracking here. `frame` is an independent BGR array.
            if args.output_dir:
                path = args.output_dir / f"upward_{index:06d}.png"
                if not cv2.imwrite(str(path), frame):
                    raise OSError(f"Could not save {path}")
            if index == 0 or (index + 1) % 30 == 0:
                print(f"frame={index + 1} shape={frame.shape} pts_ns={pts}", flush=True)
            if args.show:
                cv2.imshow("Upward camera", frame)
                if cv2.waitKey(1) == 27:
                    break
    finally:
        frames.close()
        if args.show:
            cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
