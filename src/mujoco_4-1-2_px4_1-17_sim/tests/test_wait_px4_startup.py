import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.wait_px4_startup import StartupReadiness


class StartupReadinessTests(unittest.TestCase):
    def message(self, kind, system=1, component=1, **fields):
        return SimpleNamespace(get_type=lambda: kind, get_srcSystem=lambda: system,
                               get_srcComponent=lambda: component, **fields)

    def test_requires_simulation_boot_and_parameter_quiet_period(self):
        state = StartupReadiness(0)
        state.observe(self.message("HEARTBEAT", autopilot=12), 1)
        state.observe(self.message("ATTITUDE", time_boot_ms=7000), 1)
        self.assertFalse(state.ready(3))
        state.observe(self.message("ATTITUDE", time_boot_ms=8000), 3)
        state.observe(self.message("PARAM_VALUE"), 3)
        self.assertFalse(state.ready(4.9))
        self.assertTrue(state.ready(5))

    def test_late_parameter_update_restarts_quiet_period(self):
        state = StartupReadiness(0)
        state.observe(self.message("HEARTBEAT", autopilot=12), 8)
        state.observe(self.message("ATTITUDE", time_boot_ms=10000), 8)
        self.assertTrue(state.ready(8))
        state.observe(self.message("PARAM_VALUE"), 8.5)
        self.assertFalse(state.ready(10))
        self.assertTrue(state.ready(10.5))

    def test_unrelated_vehicle_cannot_satisfy_startup(self):
        state = StartupReadiness(0)
        state.observe(self.message("HEARTBEAT", system=2, autopilot=12), 3)
        state.observe(self.message("ATTITUDE", system=2, time_boot_ms=15000), 3)
        self.assertFalse(state.ready(3))

    def test_stopped_px4_does_not_release_qgc(self):
        state = StartupReadiness(0)
        state.observe(self.message("HEARTBEAT", autopilot=12), 1)
        state.observe(self.message("ATTITUDE", time_boot_ms=15000), 1)
        self.assertFalse(state.ready(6))


if __name__ == "__main__":
    unittest.main()
