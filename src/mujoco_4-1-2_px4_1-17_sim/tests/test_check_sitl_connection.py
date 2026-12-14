import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.check_sitl_connection import TelemetryHealth, check_connection, gcs_heartbeat_valid, gcs_manual_control_valid


class ConnectionHealthTests(unittest.TestCase):
    def message(self, kind, system=1, **fields):
        return SimpleNamespace(
            get_type=lambda: kind,
            get_srcSystem=lambda: system,
            get_srcComponent=lambda: 1,
            **fields,
        )

    def test_heartbeat_alone_does_not_pass_telemetry_and_parameter_checks(self):
        health = TelemetryHealth()
        health.observe(self.message("HEARTBEAT", autopilot=12), 10.0)
        self.assertNotIn("PX4 heartbeat", health.missing(10.1))
        self.assertIn("PX4 attitude telemetry", health.missing(10.1))
        self.assertIn("MAV_SYS_ID parameter response", health.missing(10.1))

    def test_complete_connection_becomes_unhealthy_when_traffic_stops(self):
        health = TelemetryHealth()
        health.observe(self.message("HEARTBEAT", autopilot=12), 10.0)
        health.observe(self.message("ATTITUDE"), 10.0)
        health.observe(self.message("PARAM_VALUE", param_id=b"MAV_SYS_ID\x00", param_value=1.0), 10.0)
        self.assertEqual(health.missing(10.1), [])
        self.assertEqual(health.missing(15.1), ["PX4 heartbeat", "PX4 attitude telemetry"])

    def test_other_system_cannot_satisfy_heartbeat_check(self):
        health = TelemetryHealth()
        health.observe(self.message("HEARTBEAT", system=255, autopilot=12), 10.0)
        self.assertIn("PX4 heartbeat", health.missing(10.1))

    def test_gcs_requires_received_heartbeat_on_gcs_port(self):
        block = """
instance #0:
    GCS heartbeat valid
    Received Messages:
      sysid:255, compid:190, Total: 100
        msgid:    0, Rate: 1.0 Hz, last 0.50s ago
    transport protocol: UDP (18570, remote port: 14550)
"""
        self.assertTrue(gcs_heartbeat_valid(block))
        self.assertFalse(gcs_heartbeat_valid(block.replace("18570", "14580")))
        self.assertFalse(gcs_heartbeat_valid(block.replace("GCS heartbeat valid", "")))
        self.assertFalse(gcs_heartbeat_valid(block.replace("0.50s", "5.50s")))
        self.assertFalse(gcs_heartbeat_valid(block.replace("msgid:    0", "msgid:   20")))

    def test_offboard_gcs_cannot_mask_missing_qgc(self):
        status = """
instance #0:
    transport protocol: UDP (18570, remote port: 14550)
instance #1:
    GCS heartbeat valid
    msgid: 0, Rate: 1.0 Hz, last 0.10s ago
    transport protocol: UDP (14580, remote port: 14540)
"""
        self.assertFalse(gcs_heartbeat_valid(status))

    def test_qgc_heartbeat_does_not_imply_manual_input_is_ready(self):
        status = """
instance #0:
    GCS heartbeat valid
    msgid: 0, Rate: 1.0 Hz, last 0.01s ago
    transport protocol: UDP (18570, remote port: 14550)
"""
        self.assertTrue(gcs_heartbeat_valid(status))
        self.assertFalse(gcs_manual_control_valid(status))

    def test_manual_input_must_be_fresh_and_on_qgc_link(self):
        status = """
instance #0:
    msgid: 69, Rate: 25.0 Hz, last 0.04s ago
    transport protocol: UDP (18570, remote port: 14550)
"""
        self.assertTrue(gcs_manual_control_valid(status))
        self.assertFalse(gcs_manual_control_valid(status.replace("0.04s", "0.50s")))
        self.assertFalse(gcs_manual_control_valid(status.replace("18570", "14580")))

    def test_parameter_probe_waits_for_qgc_initialization(self):
        clock = SimpleNamespace(now=0.0, requested_at=[], reply_pending=False, messages=0)

        def request_parameter(*args):
            # Sending earlier recreates the QGC metadata/parameter-loader race.
            self.assertGreaterEqual(clock.now, 2.0)
            clock.requested_at.append(clock.now)
            clock.reply_pending = True

        def receive(**kwargs):
            clock.now += 0.2
            clock.messages += 1
            if clock.reply_pending:
                clock.reply_pending = False
                return self.message("PARAM_VALUE", param_id="MAV_SYS_ID")
            if clock.messages % 2:
                return self.message("HEARTBEAT", autopilot=12)
            return self.message("ATTITUDE")

        def status(*args, **kwargs):
            manual = "msgid: 69, Rate: 25.0 Hz, last 0.01s ago" if clock.now >= 2.0 else ""
            return SimpleNamespace(returncode=0, stderr="", stdout=f"""
instance #0:
    GCS heartbeat valid
    msgid: 0, Rate: 1.0 Hz, last 0.01s ago
    {manual}
    transport protocol: UDP (18570, remote port: 14550)
""")

        connection = SimpleNamespace(
            recv_match=receive,
            close=lambda: None,
            mav=SimpleNamespace(param_request_read_send=request_parameter),
        )
        with tempfile.TemporaryDirectory() as directory:
            args = SimpleNamespace(log_directory=Path(directory), seconds=4.0,
                                   startup_timeout=3.0, require_manual_input=True,
                                   session="test", connection="fake", px4_mavlink=Path("fake"))
            module = "tools.check_sitl_connection"
            with patch(f"{module}.time.monotonic", side_effect=lambda: clock.now), \
                 patch(f"{module}.mavutil.mavlink_connection", return_value=connection), \
                 patch(f"{module}.capture_panes", return_value="PX4 actuator stream connected"), \
                 patch(f"{module}.subprocess.run", side_effect=status), patch("builtins.print"):
                check_connection(args)
        self.assertEqual(len(clock.requested_at), 1)


if __name__ == "__main__":
    unittest.main()
