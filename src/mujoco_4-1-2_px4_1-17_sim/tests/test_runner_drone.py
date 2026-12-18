import math
import sys
import unittest
from pathlib import Path

import mujoco
import numpy as np

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

from rom_px4_mujoco_adapter.runner_drone import RunnerDrone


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


if __name__ == "__main__":
    unittest.main()
