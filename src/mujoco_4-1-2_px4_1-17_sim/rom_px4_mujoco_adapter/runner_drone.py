"""Scripted runner target for MuJoCo (no PX4).

Runner is a dynamic free-joint body (contact-capable). Scripted control sets
desired velocity toward waypoints: --runner-square follows a rectangular loop,
--runner-center hovers above the catcher centre at 20 ft (6.096 m) altitude,
and --runner-center-100 hovers 100 m away from the catcher centre at 20 ft
altitude. On capture it attaches under the catcher.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import mujoco
import numpy as np


@dataclass
class RunnerWaypoint:
    x: float
    y: float
    z: float
    hold_s: float = 0.0


class RunnerDrone:
    """Move a named runner body along a simple scripted path."""

    def __init__(
        self,
        model: mujoco.MjModel,
        data: mujoco.MjData,
        *,
        body_name: str = "runner_drone",
        catcher_body_name: str = "capture_drone",
        waypoints: list[RunnerWaypoint] | None = None,
        speed_mps: float = 1.5,
        yaw_rate_rps: float = 0.8,
        capture_enabled: bool = True,
    ) -> None:
        self.model = model
        self.data = data
        self.body_name = body_name
        self.catcher_body_name = catcher_body_name
        self.speed_mps = float(speed_mps)
        self.yaw_rate_rps = float(yaw_rate_rps)
        self.capture_enabled = bool(capture_enabled)
        if self.speed_mps <= 0:
            raise ValueError("speed_mps must be > 0")
        if self.yaw_rate_rps < 0:
            raise ValueError("yaw_rate_rps must be >= 0")

        self.body_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, body_name)
        if self.body_id < 0:
            raise ValueError(f"model has no body named {body_name!r}")
        self.mocap_id = int(model.body_mocapid[self.body_id])
        self.joint_id = -1
        # For dynamic runner, expect a free joint named runner_free (or first joint on body).
        jid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "runner_free")
        if jid >= 0 and model.jnt_bodyid[jid] == self.body_id:
            self.joint_id = jid
        elif model.body_jntnum[self.body_id] > 0:
            self.joint_id = int(model.body_jntadr[self.body_id])

        self.qpos_adr = int(model.jnt_qposadr[self.joint_id]) if self.joint_id >= 0 else -1
        self.qvel_adr = int(model.jnt_dofadr[self.joint_id]) if self.joint_id >= 0 else -1
        self.is_mocap = self.mocap_id >= 0
        self.is_free = self.joint_id >= 0 and model.jnt_type[self.joint_id] == mujoco.mjtJoint.mjJNT_FREE
        if not self.is_mocap and not self.is_free:
            raise ValueError(f"body {body_name!r} must be mocap or have a free joint")

        self.catcher_body_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, catcher_body_name)
        self.capture_rope_geom_ids = []
        for name in ("net_rope_c", "net_rope_d"):
            gid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, name)
            if gid >= 0:
                self.capture_rope_geom_ids.append(gid)

        self.waypoints = waypoints or self.default_waypoints()
        if len(self.waypoints) < 2:
            raise ValueError("runner needs at least 2 waypoints")

        self.index = 0
        self.hold_until = 0.0
        self.yaw_rad = 0.0
        self.captured = False
        self.capture_offset_local = np.array([0.0, 0.0, -0.65], dtype=float)
        self.reset()

    @staticmethod
    def default_waypoints() -> list[RunnerWaypoint]:
        # Simple rectangle above the map for early catch-development tests.
        z = 2.0
        return [
            RunnerWaypoint(2.0, 0.0, z, hold_s=1.0),
            RunnerWaypoint(6.0, 0.0, z),
            RunnerWaypoint(6.0, 4.0, z),
            RunnerWaypoint(2.0, 4.0, z),
        ]

    @staticmethod
    def center_climb_waypoints(
        catcher_pos: np.ndarray,
        catcher_rot: np.ndarray,
        distance_m: float = 0.0,
        altitude_m: float = 6.096,
    ) -> list[RunnerWaypoint]:
        """Hover at altitude_m and horizontal distance_m from the catcher centre.

        Default is directly above the catcher centre at 20 ft (6.096 m);
        pass distance_m=100.0 for --runner-center-100. The runner is placed
        directly at the point and held there (hold_s=inf). A duplicated
        waypoint preserves the two-waypoint contract required by RunnerDrone.
        """
        start = np.asarray(catcher_pos, dtype=float)
        rot = np.asarray(catcher_rot, dtype=float).reshape(3, 3)
        forward = rot @ np.array([1.0, 0.0, 0.0])
        forward[2] = 0.0
        norm = float(np.linalg.norm(forward))
        if norm < 1e-9:
            forward = np.array([1.0, 0.0, 0.0])
        else:
            forward /= norm
        target = np.array(
            [
                start[0] + forward[0] * float(distance_m),
                start[1] + forward[1] * float(distance_m),
                float(altitude_m),
            ]
        )
        waypoint = RunnerWaypoint(
            float(target[0]),
            float(target[1]),
            float(target[2]),
            hold_s=float("inf"),
        )
        return [waypoint, RunnerWaypoint(waypoint.x, waypoint.y, waypoint.z, hold_s=float("inf"))]

    @property
    def position(self) -> np.ndarray:
        if self.is_mocap:
            return self.data.mocap_pos[self.mocap_id].copy()
        return self.data.qpos[self.qpos_adr:self.qpos_adr + 3].copy()

    def _set_pose(self, pos: np.ndarray, yaw_rad: float) -> None:
        half = 0.5 * yaw_rad
        quat = np.array([math.cos(half), 0.0, 0.0, math.sin(half)], dtype=float)
        if self.is_mocap:
            self.data.mocap_pos[self.mocap_id] = pos
            self.data.mocap_quat[self.mocap_id] = quat
        else:
            self.data.qpos[self.qpos_adr:self.qpos_adr + 3] = pos
            self.data.qpos[self.qpos_adr + 3:self.qpos_adr + 7] = quat

    def _set_velocity(self, lin: np.ndarray, yaw_rate: float = 0.0) -> None:
        if not self.is_free:
            return
        self.data.qvel[self.qvel_adr:self.qvel_adr + 3] = lin
        self.data.qvel[self.qvel_adr + 3:self.qvel_adr + 6] = np.array([0.0, 0.0, yaw_rate], dtype=float)

    def reset(self) -> None:
        self.index = 0
        start = self.waypoints[0]
        self.yaw_rad = 0.0
        self.captured = False
        self.hold_until = float(self.data.time) + float(start.hold_s)
        self._set_pose(np.array([start.x, start.y, start.z], dtype=float), self.yaw_rad)
        self._set_velocity(np.zeros(3), 0.0)
        self._set_capture_ropes_visible(False)
        mujoco.mj_forward(self.model, self.data)

    def _set_yaw(self, yaw_rad: float) -> None:
        # Preserve current position.
        self._set_pose(self.position, yaw_rad)

    def _set_capture_ropes_visible(self, visible: bool) -> None:
        alpha = 0.90 if visible else 0.0
        for gid in self.capture_rope_geom_ids:
            self.model.geom_rgba[gid, 3] = alpha

    def _catcher_pose(self):
        if self.catcher_body_id < 0:
            return None, None
        pos = self.data.xpos[self.catcher_body_id].copy()
        rot = self.data.xmat[self.catcher_body_id].reshape(3, 3).copy()
        return pos, rot

    def _is_inside_capture_zone(self) -> bool:
        catcher_pos, catcher_rot = self._catcher_pose()
        if catcher_pos is None:
            return False
        rel = catcher_rot.T @ (self.position - catcher_pos)
        # Simple pocket under the catcher frame (tunable). Runner center only.
        # Frame: 1.5m x 1.5m x 0.7m (z in [-0.35, +0.35]).
        return (
            abs(rel[0]) <= 0.70
            and abs(rel[1]) <= 0.70
            and -1.00 <= rel[2] <= -0.30
        )

    def _attach_to_catcher(self) -> None:
        catcher_pos, catcher_rot = self._catcher_pose()
        if catcher_pos is None:
            return
        target = catcher_pos + catcher_rot @ self.capture_offset_local
        self._set_pose(target, self.yaw_rad)
        self._set_velocity(np.zeros(3), 0.0)

    def step(self, dt: float) -> None:
        if dt <= 0:
            return

        if self.is_free:
            # The scripted controller commands velocity directly, so cancel
            # gravity to keep hover/waypoint holds at the requested altitude.
            self.data.xfrc_applied[self.body_id, :3] = (
                -self.model.opt.gravity * float(self.model.body_mass[self.body_id])
            )
            self.data.xfrc_applied[self.body_id, 3:] = 0.0

        if self.captured:
            # Stay attached under catcher after capture.
            self._attach_to_catcher()
            return

        if self.capture_enabled and self._is_inside_capture_zone():
            self.captured = True
            self._set_capture_ropes_visible(True)
            self._attach_to_catcher()
            print(f"[runner] captured by {self.catcher_body_name}", flush=True)
            return

        now = float(self.data.time)
        if now < self.hold_until:
            self._set_velocity(np.zeros(3), 0.0)
            return

        target_index = (self.index + 1) % len(self.waypoints)
        target = self.waypoints[target_index]
        target_pos = np.array([target.x, target.y, target.z], dtype=float)
        current = self.position
        delta = target_pos - current
        distance = float(np.linalg.norm(delta))

        if distance < 1e-6:
            self.index = target_index
            self.hold_until = now + float(target.hold_s)
            self._set_velocity(np.zeros(3), 0.0)
            return

        direction = delta / distance
        step = self.speed_mps * dt
        desired_vel = direction * self.speed_mps
        yaw_rate_cmd = 0.0

        # Face direction of travel in XY when moving.
        if abs(delta[0]) > 1e-6 or abs(delta[1]) > 1e-6:
            desired_yaw = math.atan2(delta[1], delta[0])
            yaw_error = (desired_yaw - self.yaw_rad + math.pi) % (2 * math.pi) - math.pi
            max_step = self.yaw_rate_rps * dt
            if abs(yaw_error) <= max_step or max_step == 0:
                self.yaw_rad = desired_yaw
            else:
                self.yaw_rad += math.copysign(max_step, yaw_error)
            yaw_rate_cmd = np.clip(yaw_error / max(dt, 1e-6), -self.yaw_rate_rps, self.yaw_rate_rps)

        if step >= distance:
            # Snap to waypoint to avoid orbiting.
            self._set_pose(target_pos, self.yaw_rad)
            self._set_velocity(np.zeros(3), 0.0)
            self.index = target_index
            self.hold_until = now + float(target.hold_s)
        else:
            if self.is_mocap:
                self._set_pose(current + direction * step, self.yaw_rad)
            else:
                # Dynamic body: command velocity, let MuJoCo integrate/contact resolve.
                # Keep yaw updated by writing quat only (position integrated by physics).
                half = 0.5 * self.yaw_rad
                self.data.qpos[self.qpos_adr + 3:self.qpos_adr + 7] = np.array(
                    [math.cos(half), 0.0, 0.0, math.sin(half)], dtype=float
                )
                self._set_velocity(desired_vel, yaw_rate_cmd)

        # Capture check after movement too.
        if self.capture_enabled and self._is_inside_capture_zone():
            self.captured = True
            self._set_capture_ropes_visible(True)
            self._attach_to_catcher()
            print(f"[runner] captured by {self.catcher_body_name}", flush=True)
