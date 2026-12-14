import sys
import unittest
from pathlib import Path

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
            np.testing.assert_allclose(data.cam_xpos[camera],
                                       data.xpos[body] + body_rotation @ [0, 0, 0.285])

    def test_missing_camera_rejected_before_starting_encoder(self):
        model = mujoco.MjModel.from_xml_string('<mujoco/>')
        with self.assertRaisesRegex(ValueError, "no camera"):
            UpwardVideo(model)

    def test_invalid_video_settings_rejected(self):
        model = mujoco.MjModel.from_xml_path(str(SIM_DIR / "models/box_frame_catchy_drone.xml"))
        for kwargs in ({"fps": 0}, {"width": 641}, {"ports": (0,)},
                       {"host": "localhost,other:5601"}, {"width": 4096}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                UpwardVideo(model, **kwargs)


if __name__ == "__main__":
    unittest.main()
