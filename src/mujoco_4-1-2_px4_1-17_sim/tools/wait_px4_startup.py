"""Wait for PX4 startup parameter broadcasts to settle before opening QGC."""

from __future__ import annotations

import argparse
import math
import time

from pymavlink import mavutil


class StartupReadiness:
    def __init__(self, started: float, minimum_boot_seconds: float = 8.0,
                 parameter_quiet_seconds: float = 2.0):
        self.minimum_boot_seconds = minimum_boot_seconds
        self.parameter_quiet_seconds = parameter_quiet_seconds
        self.boot_seconds = 0.0
        self.last_parameter = started
        self.last_heartbeat = None

    def observe(self, message, now: float) -> None:
        if message.get_srcSystem() != 1 or message.get_srcComponent() != 1:
            return
        kind = message.get_type()
        if kind == "HEARTBEAT" and message.autopilot == mavutil.mavlink.MAV_AUTOPILOT_PX4:
            self.last_heartbeat = now
        elif kind == "PARAM_VALUE":
            self.last_parameter = now
        if hasattr(message, "time_boot_ms"):
            self.boot_seconds = max(self.boot_seconds, message.time_boot_ms / 1000.0)

    def ready(self, now: float) -> bool:
        return (self.last_heartbeat is not None
                and now - self.last_heartbeat < 5.0
                and self.boot_seconds >= self.minimum_boot_seconds
                and now - self.last_parameter >= self.parameter_quiet_seconds)


def wait_for_startup(args) -> None:
    started = time.monotonic()
    health = StartupReadiness(started, args.minimum_boot_seconds, args.parameter_quiet_seconds)
    # Use the payload link, leaving the checker's UDP 14540 and QGC's 14550 free.
    connection = mavutil.mavlink_connection(args.connection, source_system=246, source_component=192)
    next_request = started
    print("Waiting for PX4 startup parameter updates to settle before opening QGC", flush=True)
    try:
        while time.monotonic() - started < args.timeout:
            message = connection.recv_match(blocking=True, timeout=0.2)
            now = time.monotonic()
            if message is not None:
                health.observe(message, now)
            if health.ready(now):
                print(f"PX4 startup settled at t={health.boot_seconds:.2f}s; opening QGC", flush=True)
                return
            if health.last_heartbeat is not None and now >= next_request:
                # Establish the UDP peer without requesting any parameters or
                # sending a GCS heartbeat. QGC must own its initial param load.
                connection.mav.command_long_send(1, 1, mavutil.mavlink.MAV_CMD_REQUEST_MESSAGE,
                                                 0, mavutil.mavlink.MAVLINK_MSG_ID_AUTOPILOT_VERSION,
                                                 0, 0, 0, 0, 0, 0)
                next_request = now + 1.0
        raise RuntimeError(f"PX4 startup did not settle within {args.timeout:g}s "
                           f"(last simulation time {health.boot_seconds:.2f}s)")
    finally:
        connection.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--connection", default="udpin:127.0.0.1:14030")
    parser.add_argument("--minimum-boot-seconds", type=float, default=8.0)
    parser.add_argument("--parameter-quiet-seconds", type=float, default=2.0)
    parser.add_argument("--timeout", type=float, default=60.0)
    args = parser.parse_args()
    if not all(math.isfinite(v) and v > 0 for v in
               (args.minimum_boot_seconds, args.parameter_quiet_seconds, args.timeout)):
        parser.error("startup times must be finite and positive")
    try:
        wait_for_startup(args)
    except (OSError, RuntimeError) as exc:
        print(f"QGC startup failed: {exc}", flush=True)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
