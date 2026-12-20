import math
import sys
import unittest
from pathlib import Path

import mujoco
import numpy as np

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

from rom_px4_mujoco_adapter.runner_drone import (
    RunnerDrone,
    RunnerGroup,
    RunnerWaypoint,
    build_multi_runner_model,
    multi_runner_body_names,
)


class RunnerDroneTests(unittest.TestCase):
    def setUp(self):
        self.model = mujoco.MjModel.from_xml_path(
            str(SCRIPTS / "models/catchy_with_x500_runner.xml")
        )
        self.data = mujoco.MjData(self.model)
        mujoco.mj_forward(self.model, self.data)

    def test_center_mode_places_runner_above_center_at_20ft_altitude(self):
        catcher = np.array([0.0, 0.0, 1.2])
        waypoints = RunnerDrone.center_climb_waypoints(catcher, np.eye(3))
        target = np.array([waypoints[0].x, waypoints[0].y, waypoints[0].z])
        np.testing.assert_allclose(target[:2], catcher[:2], atol=1e-9)
        self.assertAlmostEqual(target[2], 20.0 * 0.3048, places=6)

    def test_center_100_mode_places_runner_100m_away_at_20ft_altitude(self):
        catcher = np.array([0.0, 0.0, 1.2])
        waypoints = RunnerDrone.center_climb_waypoints(
            catcher, np.eye(3), distance_m=100.0
        )
        target = np.array([waypoints[0].x, waypoints[0].y, waypoints[0].z])
        horizontal_distance = math.hypot(target[0] - catcher[0], target[1] - catcher[1])
        self.assertAlmostEqual(horizontal_distance, 100.0, places=6)
        self.assertAlmostEqual(target[2], 20.0 * 0.3048, places=6)
        self.assertEqual(waypoints[0].hold_s, float("inf"))
        runner = RunnerDrone(self.model, self.data, waypoints=waypoints, capture_enabled=False)
        np.testing.assert_allclose(runner.position, target, atol=1e-9)

    def test_center_mode_hover_holds_altitude(self):
        waypoints = RunnerDrone.center_climb_waypoints(
            np.array([0.0, 0.0, 1.2]), np.eye(3)
        )
        runner = RunnerDrone(self.model, self.data, waypoints=waypoints, capture_enabled=False)
        start = runner.position.copy()
        for _ in range(5000):
            runner.step(float(self.model.opt.timestep))
            mujoco.mj_step(self.model, self.data)
        np.testing.assert_allclose(runner.position, start, atol=1e-6)

    def test_upward_camera_waypoints_stagger_altitudes_inside_camera_view(self):
        camera_id = mujoco.mj_name2id(
            self.model, mujoco.mjtObj.mjOBJ_CAMERA, "upward"
        )
        camera_pos = self.data.cam_xpos[camera_id].copy()
        waypoint_sets = RunnerDrone.upward_camera_waypoints(
            camera_pos,
            count=6,
            altitude_m=6.096,
            altitude_step_m=1.0,
            radius_m=4.0,
        )
        self.assertEqual(len(waypoint_sets), 6)
        positions = np.array(
            [[waypoints[0].x, waypoints[0].y, waypoints[0].z]
             for waypoints in waypoint_sets]
        )
        np.testing.assert_allclose(np.diff(positions[:, 2]), 1.0, atol=1e-9)
        self.assertEqual(len({tuple(np.round(p, 9)) for p in positions}), 6)

        catcher_id = mujoco.mj_name2id(
            self.model, mujoco.mjtObj.mjOBJ_BODY, "capture_drone"
        )
        root_joint = mujoco.mj_name2id(
            self.model, mujoco.mjtObj.mjOBJ_JOINT, "root_free"
        )
        qpos_adr = int(self.model.jnt_qposadr[root_joint])
        tan_half_fov_y = math.tan(
            math.radians(float(self.model.cam_fovy[camera_id]) / 2.0)
        )
        aspect = 720.0 / 576.0
        for catcher_z in (1.2, 2.0, 3.0, 4.0):
            self.data.qpos[qpos_adr:qpos_adr + 3] = [0.0, 0.0, catcher_z]
            self.data.qpos[qpos_adr + 3:qpos_adr + 7] = [1.0, 0.0, 0.0, 0.0]
            self.data.qvel[:] = 0.0
            mujoco.mj_forward(self.model, self.data)
            cam_pos = self.data.cam_xpos[camera_id].copy()
            cam_rot = self.data.cam_xmat[camera_id].reshape(3, 3).copy()
            for target in positions:
                rel = cam_rot.T @ (target - cam_pos)
                depth = -rel[2]
                self.assertGreater(depth, 0.0)
                self.assertLessEqual(
                    abs(rel[0]), depth * tan_half_fov_y * aspect
                )
                self.assertLessEqual(abs(rel[1]), depth * tan_half_fov_y)
        for waypoints in waypoint_sets:
            self.assertEqual(waypoints[0].hold_s, float("inf"))

    def test_multi_runner_model_and_group_hold_spread_positions(self):
        model = build_multi_runner_model(
            str(SCRIPTS / "models/catchy_with_x500_runner.xml"), count=6
        )
        data = mujoco.MjData(model)
        mujoco.mj_forward(model, data)
        camera_id = mujoco.mj_name2id(
            model, mujoco.mjtObj.mjOBJ_CAMERA, "upward"
        )
        names = multi_runner_body_names(6)
        waypoint_sets = RunnerDrone.upward_camera_waypoints(
            data.cam_xpos[camera_id].copy(), count=6, radius_m=4.0
        )
        runners = [
            RunnerDrone(
                model,
                data,
                body_name=body_name,
                waypoints=waypoints,
                capture_enabled=False,
                capture_slot=slot,
                capture_slot_count=6,
            )
            for slot, (body_name, waypoints) in enumerate(zip(names, waypoint_sets))
        ]
        starts = [runner.position.copy() for runner in runners]
        group = RunnerGroup(runners)
        self.assertEqual(group.body_names, names)
        for _ in range(500):
            group.step(float(model.opt.timestep))
            mujoco.mj_step(model, data)
        for start, runner in zip(starts, runners):
            np.testing.assert_allclose(runner.position, start, atol=1e-6)

    def test_upward_camera_square_waypoints_patrol_inside_camera_view(self):
        camera_id = mujoco.mj_name2id(
            self.model, mujoco.mjtObj.mjOBJ_CAMERA, "upward"
        )
        camera_pos = self.data.cam_xpos[camera_id].copy()
        waypoint_sets = RunnerDrone.upward_camera_square_waypoints(
            camera_pos,
            count=6,
            altitude_m=6.096,
            altitude_step_m=1.0,
            radius_m=4.0,
            square_size_m=1.0,
        )
        self.assertEqual(len(waypoint_sets), 6)
        for index, waypoints in enumerate(waypoint_sets):
            self.assertEqual(len(waypoints), 4)
            altitude = 6.096 + index * 1.0
            for waypoint in waypoints:
                self.assertAlmostEqual(waypoint.z, altitude, places=9)
                self.assertEqual(waypoint.hold_s, 0.0)
            for first, second in zip(waypoints, waypoints[1:] + waypoints[:1]):
                self.assertAlmostEqual(
                    math.hypot(first.x - second.x, first.y - second.y),
                    1.0,
                    places=6,
                )

        catcher_id = mujoco.mj_name2id(
            self.model, mujoco.mjtObj.mjOBJ_BODY, "capture_drone"
        )
        root_joint = mujoco.mj_name2id(
            self.model, mujoco.mjtObj.mjOBJ_JOINT, "root_free"
        )
        qpos_adr = int(self.model.jnt_qposadr[root_joint])
        tan_half_fov_y = math.tan(
            math.radians(float(self.model.cam_fovy[camera_id]) / 2.0)
        )
        aspect = 720.0 / 576.0
        for catcher_z in (1.2, 2.0, 3.0, 4.0):
            self.data.qpos[qpos_adr:qpos_adr + 3] = [0.0, 0.0, catcher_z]
            self.data.qpos[qpos_adr + 3:qpos_adr + 7] = [1.0, 0.0, 0.0, 0.0]
            self.data.qvel[:] = 0.0
            mujoco.mj_forward(self.model, self.data)
            cam_pos = self.data.cam_xpos[camera_id].copy()
            cam_rot = self.data.cam_xmat[camera_id].reshape(3, 3).copy()
            for waypoints in waypoint_sets:
                for waypoint in waypoints:
                    target = np.array([waypoint.x, waypoint.y, waypoint.z])
                    rel = cam_rot.T @ (target - cam_pos)
                    depth = -rel[2]
                    self.assertGreater(depth, 0.0)
                    self.assertLessEqual(
                        abs(rel[0]), depth * tan_half_fov_y * aspect
                    )
                    self.assertLessEqual(abs(rel[1]), depth * tan_half_fov_y)

    def test_upward_camera_square_waypoints_allow_loops_outside_fov(self):
        camera_id = mujoco.mj_name2id(
            self.model, mujoco.mjtObj.mjOBJ_CAMERA, "upward"
        )
        camera_pos = self.data.cam_xpos[camera_id].copy()
        waypoint_sets = RunnerDrone.upward_camera_square_waypoints(
            camera_pos,
            count=6,
            altitude_m=6.096,
            altitude_step_m=1.0,
            radius_m=4.0,
            square_size_m=10.0,
        )
        self.assertEqual(len(waypoint_sets), 6)
        for waypoints in waypoint_sets:
            self.assertEqual(len(waypoints), 4)
            for first, second in zip(waypoints, waypoints[1:] + waypoints[:1]):
                self.assertAlmostEqual(
                    math.hypot(first.x - second.x, first.y - second.y),
                    10.0,
                    places=6,
                )

    def test_multi_runner_square_group_moves_while_holding_altitude(self):
        model = build_multi_runner_model(
            str(SCRIPTS / "models/catchy_with_x500_runner.xml"), count=6
        )
        data = mujoco.MjData(model)
        mujoco.mj_forward(model, data)
        camera_id = mujoco.mj_name2id(
            model, mujoco.mjtObj.mjOBJ_CAMERA, "upward"
        )
        names = multi_runner_body_names(6)
        waypoint_sets = RunnerDrone.upward_camera_square_waypoints(
            data.cam_xpos[camera_id].copy(),
            count=6,
            radius_m=4.0,
            square_size_m=1.0,
        )
        runners = [
            RunnerDrone(
                model,
                data,
                body_name=body_name,
                waypoints=waypoints,
                capture_enabled=False,
                capture_slot=slot,
                capture_slot_count=6,
            )
            for slot, (body_name, waypoints) in enumerate(zip(names, waypoint_sets))
        ]
        starts = [runner.position.copy() for runner in runners]
        group = RunnerGroup(runners)
        for _ in range(500):
            group.step(float(model.opt.timestep))
            mujoco.mj_step(model, data)
        for start, runner in zip(starts, runners):
            self.assertGreater(
                float(np.linalg.norm(runner.position[:2] - start[:2])), 0.1
            )
            self.assertAlmostEqual(
                float(runner.position[2]), float(start[2]), places=4
            )

    def test_multi_runners_capture_into_distinct_slots(self):
        model = build_multi_runner_model(
            str(SCRIPTS / "models/catchy_with_x500_runner.xml"), count=6
        )
        data = mujoco.MjData(model)
        mujoco.mj_forward(model, data)
        catcher_id = mujoco.mj_name2id(
            model, mujoco.mjtObj.mjOBJ_BODY, "capture_drone"
        )
        catcher_pos = data.xpos[catcher_id].copy()
        catcher_rot = data.xmat[catcher_id].reshape(3, 3).copy()
        start = catcher_pos + catcher_rot @ np.array([0.0, 0.0, -0.55])
        waypoints = [
            RunnerWaypoint(float(start[0]), float(start[1]), float(start[2])),
            RunnerWaypoint(float(start[0]), float(start[1]), float(start[2])),
        ]
        offsets = []
        for slot, body_name in enumerate(multi_runner_body_names(6)):
            runner = RunnerDrone(
                model,
                data,
                body_name=body_name,
                waypoints=waypoints,
                capture_slot=slot,
                capture_slot_count=6,
            )
            runner.step(float(model.opt.timestep))
            self.assertTrue(runner.captured)
            expected = catcher_pos + catcher_rot @ runner.capture_offset_local
            np.testing.assert_allclose(runner.position, expected, atol=1e-6)
            offsets.append(runner.capture_offset_local.copy())
        self.assertEqual(len({tuple(np.round(offset, 9)) for offset in offsets}), 6)

    def test_captured_runner_stays_still_in_net_when_catcher_moves(self):
        model = build_multi_runner_model(
            str(SCRIPTS / "models/catchy_with_x500_runner.xml"), count=6
        )
        data = mujoco.MjData(model)
        mujoco.mj_forward(model, data)
        catcher_id = mujoco.mj_name2id(
            model, mujoco.mjtObj.mjOBJ_BODY, "capture_drone"
        )
        catcher_pos = data.xpos[catcher_id].copy()
        catcher_rot = data.xmat[catcher_id].reshape(3, 3).copy()
        start = catcher_pos + catcher_rot @ np.array([0.0, 0.0, -0.55])
        waypoints = [
            RunnerWaypoint(float(start[0]), float(start[1]), float(start[2])),
            RunnerWaypoint(float(start[0]) + 3.0, float(start[1]), float(start[2])),
        ]
        runner = RunnerDrone(
            model,
            data,
            waypoints=waypoints,
            capture_slot=2,
            capture_slot_count=6,
        )
        dt = float(model.opt.timestep)
        runner.step(dt)
        self.assertTrue(runner.captured)
        self.assertIsNotNone(runner.capture_local_rot)
        self.assertTrue(
            all(int(model.geom_contype[gid]) == 0 for gid in runner.runner_geom_ids)
        )
        local_rot = runner.capture_local_rot.copy()

        root_joint = mujoco.mj_name2id(
            model, mujoco.mjtObj.mjOBJ_JOINT, "root_free"
        )
        qpos_adr = int(model.jnt_qposadr[root_joint])
        qvel_adr = int(model.jnt_dofadr[root_joint])
        for step in range(30):
            yaw = 0.02 * step
            half = 0.5 * yaw
            data.qpos[qpos_adr:qpos_adr + 3] = [
                0.01 * step, -0.005 * step, 1.2 + 0.01 * step
            ]
            data.qpos[qpos_adr + 3:qpos_adr + 7] = [
                math.cos(half), 0.0, 0.0, math.sin(half)
            ]
            data.qvel[qvel_adr:qvel_adr + 6] = 0.0
            mujoco.mj_forward(model, data)
            runner.step(dt)
            mujoco.mj_forward(model, data)
            current_catcher_pos = data.xpos[catcher_id].copy()
            current_catcher_rot = data.xmat[catcher_id].reshape(3, 3).copy()
            rel_pos = current_catcher_rot.T @ (runner.position - current_catcher_pos)
            np.testing.assert_allclose(rel_pos, runner.capture_offset_local, atol=1e-6)
            rel_rot = (
                current_catcher_rot.T @ data.xmat[runner.body_id].reshape(3, 3)
            )
            np.testing.assert_allclose(rel_rot, local_rot, atol=1e-6)
            np.testing.assert_allclose(
                data.qvel[runner.qvel_adr:runner.qvel_adr + 6],
                0.0,
                atol=1e-12,
            )
            mujoco.mj_step(model, data)
            np.testing.assert_allclose(
                data.qvel[runner.qvel_adr:runner.qvel_adr + 6],
                0.0,
                atol=1e-8,
            )


if __name__ == "__main__":
    unittest.main()
