import sys
import unittest
from pathlib import Path
from unittest import mock

import mujoco
import numpy as np

SIM_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIM_DIR))

from rom_px4_mujoco_adapter.upward_video import UpwardVideo


class UpwardCameraTests(unittest.TestCase):
    def test_camera_points_body_up_and_rotates_with_vehicle(self):
        model = mujoco.MjModel.from_xml_path(str(SIM_DIR / "models/box_frame_catchy_drone.xml"))
        data = mujoco.MjData(model)
        body = model.body("capture_drone").id
        camera = model.camera("upward").id
        for quaternion in ([1, 0, 0, 0], [0.70710678, 0.70710678, 0, 0],
                           [0.70710678, 0, 0.70710678, 0]):
            data.qpos[3:7] = quaternion
            mujoco.mj_forward(model, data)
            body_rotation = data.xmat[body].reshape(3, 3)
            camera_rotation = data.cam_xmat[camera].reshape(3, 3)
            np.testing.assert_allclose(-camera_rotation[:, 2], body_rotation[:, 2], atol=1e-7)
            # Simulation-only centered camera: restore [0.85, 0, 0.435] for hardware.
            np.testing.assert_allclose(data.cam_xpos[camera],
                                       data.xpos[body] + body_rotation @ [0, 0, 0.435])

    def test_missing_camera_rejected_before_starting_encoder(self):
        model = mujoco.MjModel.from_xml_string('<mujoco/>')
        with self.assertRaisesRegex(ValueError, "no camera"):
            UpwardVideo(model)

    def test_invalid_video_settings_rejected(self):
        model = mujoco.MjModel.from_xml_path(str(SIM_DIR / "models/box_frame_catchy_drone.xml"))
        for kwargs in ({"fps": 0}, {"width": 641}, {"device": 0},
                       {"device": "video9"}, {"device": "/dev/video9;rm"},
                       {"width": 4096}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                UpwardVideo(model, **kwargs)

    def test_v4l2sink_command(self):
        model = mujoco.MjModel.from_xml_path(str(SIM_DIR / "models/box_frame_catchy_drone.xml"))
        with mock.patch("rom_px4_mujoco_adapter.upward_video.shutil.which",
                        return_value="gst-launch-1.0"), \
             mock.patch("rom_px4_mujoco_adapter.upward_video.threading.Thread"), \
             mock.patch("rom_px4_mujoco_adapter.upward_video.threading.Event.wait",
                        return_value=True):
            video = UpwardVideo(model)
        self.assertIn("v4l2sink", video.command)
        self.assertIn("device=/dev/video9", video.command)
        self.assertIn("video/x-raw,format=YUY2,width=640,height=480,framerate=30/1",
                      video.command)
        self.assertNotIn("x264enc", video.command)
        self.assertNotIn("multiudpsink", video.command)


if __name__ == "__main__":
    unittest.main()
