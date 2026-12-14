import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import mujoco
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rom_px4_mujoco_adapter.follow_viewer import ChaseCamera, FollowViewer


class FollowCameraTests(unittest.TestCase):
    def test_translation_and_yaw_keep_camera_behind_and_above_drone(self):
        camera = ChaseCamera([0, 0, -9.81])
        for position, yaw in (([0, 0, 1], 0), ([30, -20, 10], np.pi / 2),
                              ([-15, 45, 4], -3.1), ([20, 15, 5], 3.1)):
            c, s = np.cos(yaw), np.sin(yaw)
            rotation = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
            position = np.array(position, dtype=float)
            eye, direction, up = camera.pose(position, rotation)
            forward = rotation[:, 0]
            self.assertAlmostEqual(np.dot(eye - position, forward), -6)
            self.assertAlmostEqual(eye[2] - position[2], 3)
            np.testing.assert_allclose(direction, (position - eye) / np.linalg.norm(position - eye))
            self.assertAlmostEqual(np.dot(direction, up), 0)
            self.assertGreater(up[2], 0)

    def test_roll_and_pitch_do_not_roll_the_horizon(self):
        camera = ChaseCamera([0, 0, -9.81])
        rotation = np.empty(9)
        quaternion = np.empty(4)
        mujoco.mju_euler2Quat(quaternion, np.array([0.7, 0.5, 1.1]), "xyz")
        mujoco.mju_quat2Mat(rotation, quaternion)
        position = np.array([4., 5., 6.])
        eye, direction, up = camera.pose(position, rotation)
        self.assertAlmostEqual(eye[2] - position[2], 3)
        right = np.cross(direction, up)
        self.assertAlmostEqual(right[2], 0)
        self.assertAlmostEqual(np.linalg.norm(up), 1)

    def test_ned_world_places_camera_above_using_negative_z(self):
        camera = ChaseCamera([0, 0, 9.81])
        position = np.array([4., 5., -10.])
        eye, direction, up = camera.pose(position, np.eye(3))
        np.testing.assert_allclose(eye, [-2, 5, -13])
        self.assertLess(up[2], 0)

    def test_vertical_vehicle_retains_last_heading(self):
        camera = ChaseCamera([0, 0, -9.81])
        camera.pose(np.zeros(3), [[0, -1, 0], [1, 0, 0], [0, 0, 1]])
        eye, direction, up = camera.pose(np.zeros(3), [[0, 1, 0], [0, 0, 1], [1, 0, 0]])
        np.testing.assert_allclose(eye, [0, -6, 3])
        self.assertTrue(np.isfinite(direction).all() and np.isfinite(up).all())

    def test_follow_zoom_has_limits_and_preserves_view_angle(self):
        camera = ChaseCamera([0, 0, -9.81])
        camera.zoom(100)
        self.assertEqual(camera.distance, 2)
        self.assertEqual(camera.height, 1)
        camera.zoom(-100)
        self.assertEqual(camera.distance, 60)
        self.assertEqual(camera.height, 30)

    def test_free_camera_renders_same_view_when_follow_is_disabled(self):
        model = mujoco.MjModel.from_xml_string('<mujoco><worldbody><geom size=".1"/></worldbody></mujoco>')
        data = mujoco.MjData(model)
        scene = mujoco.MjvScene(model, maxgeom=10)
        camera = mujoco.MjvCamera()
        chase = ChaseCamera(model.opt.gravity)
        position = np.array([20., -10., 8.])
        eye, direction, up = chase.update_camera(camera, position, [[0, -1, 0], [1, 0, 0], [0, 0, 1]])
        mujoco.mjv_updateScene(model, data, mujoco.MjvOption(), None, camera,
                               mujoco.mjtCatBit.mjCAT_ALL, scene)
        # MuJoCo's actual free-camera projection must agree with our follow
        # pose; the stereo eye offsets cancel when averaged.
        np.testing.assert_allclose((scene.camera[0].pos + scene.camera[1].pos) / 2, eye, atol=1e-5)
        np.testing.assert_allclose(scene.camera[0].forward, direction, atol=1e-6)
        np.testing.assert_allclose(scene.camera[0].up, up, atol=1e-6)

    def test_button_toggles_only_when_press_and_release_are_inside(self):
        model = mujoco.MjModel.from_xml_string('<mujoco><worldbody><body><geom size=".1"/></body></worldbody></mujoco>')
        viewer = FollowViewer(SimpleNamespace(model=model, data=mujoco.MjData(model),
                                             adapter=SimpleNamespace(body_id=1)))
        glfw = viewer.glfw
        with patch.object(glfw, "get_cursor_pos", return_value=(30, 30)):
            viewer._mouse_button(None, glfw.MOUSE_BUTTON_LEFT, glfw.PRESS, 0)
            self.assertFalse(viewer.follow)
            viewer._mouse_button(None, glfw.MOUSE_BUTTON_LEFT, glfw.RELEASE, 0)
            self.assertTrue(viewer.follow)
            viewer._mouse_button(None, glfw.MOUSE_BUTTON_LEFT, glfw.PRESS, 0)
        with patch.object(glfw, "get_cursor_pos", return_value=(400, 100)):
            viewer._mouse_button(None, glfw.MOUSE_BUTTON_LEFT, glfw.RELEASE, 0)
        self.assertTrue(viewer.follow)
        viewer._key(None, glfw.KEY_F, 0, glfw.PRESS, 0)
        self.assertFalse(viewer.follow)

    def test_scroll_up_zooms_in_for_both_free_and_follow_views(self):
        model = mujoco.MjModel.from_xml_string('<mujoco><worldbody><body><geom size=".1"/></body></worldbody></mujoco>')
        viewer = FollowViewer(SimpleNamespace(model=model, data=mujoco.MjData(model),
                                             adapter=SimpleNamespace(body_id=1)))
        before = viewer.camera.distance
        viewer._scroll(None, 0, 1)
        self.assertLess(viewer.camera.distance, before)
        viewer.follow = True
        before = viewer.chase.distance
        viewer._scroll(None, 0, 1)
        self.assertLess(viewer.chase.distance, before)


if __name__ == "__main__":
    unittest.main()
