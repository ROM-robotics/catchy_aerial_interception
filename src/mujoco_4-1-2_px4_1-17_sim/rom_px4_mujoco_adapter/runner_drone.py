"""Scripted runner target for MuJoCo (no PX4).

Runner is a dynamic free-joint body (contact-capable). Scripted control sets
desired velocity toward waypoints: --runner-square follows a rectangular loop,
--runner-center hovers above the catcher centre at 20 ft (6.096 m) altitude,
--runner-center-100 hovers 100 m away from the catcher centre at 20 ft
altitude, and --runner-multi spreads multiple runners at staggered altitudes
inside the catcher's upward camera view with a separate capture slot per
runner, and --runner-multi-square keeps each of them on a square patrol loop
inside that same upward camera view. On capture it attaches under the catcher.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import mujoco
import numpy as np


DEFAULT_MULTI_RUNNER_COUNT = 6
DEFAULT_MULTI_RUNNER_RADIUS_M = 4.0
DEFAULT_MULTI_ALTITUDE_STEP_M = 1.0
DEFAULT_MULTI_SQUARE_SIZE_M = 1.0
DEFAULT_UPWARD_CAMERA_REFERENCE_RISE_M = 1.0
MULTI_RUNNER_CAPTURE_SLOT_RADIUS_M = 0.45
CAPTURE_OFFSET_LOCAL_Z_M = -0.65


@dataclass
class RunnerWaypoint:
    x: float
    y: float
    z: float
    hold_s: float = 0.0


def _rotation_z(yaw_rad: float) -> np.ndarray:
    c = math.cos(yaw_rad)
    s = math.sin(yaw_rad)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]], dtype=float)


def _mat_to_quat_wxyz(rot: np.ndarray) -> np.ndarray:
    m = np.asarray(rot, dtype=float).reshape(3, 3)
    trace = float(m[0, 0] + m[1, 1] + m[2, 2])
    if trace > 0.0:
        scale = math.sqrt(trace + 1.0) * 2.0
        w = 0.25 * scale
        x = (m[2, 1] - m[1, 2]) / scale
        y = (m[0, 2] - m[2, 0]) / scale
        z = (m[1, 0] - m[0, 1]) / scale
    elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]:
        scale = math.sqrt(1.0 + m[0, 0] - m[1, 1] - m[2, 2]) * 2.0
        w = (m[2, 1] - m[1, 2]) / scale
        x = 0.25 * scale
        y = (m[0, 1] + m[1, 0]) / scale
        z = (m[0, 2] + m[2, 0]) / scale
    elif m[1, 1] > m[2, 2]:
        scale = math.sqrt(1.0 + m[1, 1] - m[0, 0] - m[2, 2]) * 2.0
        w = (m[0, 2] - m[2, 0]) / scale
        x = (m[0, 1] + m[1, 0]) / scale
        y = 0.25 * scale
        z = (m[1, 2] + m[2, 1]) / scale
    else:
        scale = math.sqrt(1.0 + m[2, 2] - m[0, 0] - m[1, 1]) * 2.0
        w = (m[1, 0] - m[0, 1]) / scale
        x = (m[0, 2] + m[2, 0]) / scale
        y = (m[1, 2] + m[2, 1]) / scale
        z = 0.25 * scale
    quat = np.array([w, x, y, z], dtype=float)
    return quat / np.linalg.norm(quat)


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
        capture_slot: int = 0,
        capture_slot_count: int = 1,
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
        if capture_slot_count < 1:
            raise ValueError("capture_slot_count must be >= 1")
        if not 0 <= capture_slot < capture_slot_count:
            raise ValueError("capture_slot must be in [0, capture_slot_count)")

        self.body_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, body_name)
        if self.body_id < 0:
            raise ValueError(f"model has no body named {body_name!r}")
        self.runner_geom_ids = [
            gid for gid in range(model.ngeom)
            if int(model.geom_bodyid[gid]) == self.body_id
        ]
        self.saved_collision = {
            gid: (
                int(model.geom_contype[gid]),
                int(model.geom_conaffinity[gid]),
            )
            for gid in self.runner_geom_ids
        }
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
        self.capture_local_rot: np.ndarray | None = None
        if capture_slot_count == 1:
            self.capture_offset_local = np.array(
                [0.0, 0.0, CAPTURE_OFFSET_LOCAL_Z_M], dtype=float
            )
        else:
            angle = 2.0 * math.pi * float(capture_slot) / float(capture_slot_count)
            self.capture_offset_local = np.array(
                [
                    MULTI_RUNNER_CAPTURE_SLOT_RADIUS_M * math.cos(angle),
                    MULTI_RUNNER_CAPTURE_SLOT_RADIUS_M * math.sin(angle),
                    CAPTURE_OFFSET_LOCAL_Z_M,
                ],
                dtype=float,
            )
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

    @staticmethod
    def upward_camera_waypoints(
        camera_pos: np.ndarray,
        *,
        count: int = DEFAULT_MULTI_RUNNER_COUNT,
        altitude_m: float = 6.096,
        altitude_step_m: float = DEFAULT_MULTI_ALTITUDE_STEP_M,
        radius_m: float = DEFAULT_MULTI_RUNNER_RADIUS_M,
        reference_takeoff_rise_m: float = DEFAULT_UPWARD_CAMERA_REFERENCE_RISE_M,
    ) -> list[list[RunnerWaypoint]]:
        """Spread runners at staggered altitudes inside the upward camera cone.

        The horizontal offsets scale with each runner's height above an assumed
        post-takeoff camera altitude so the runners fan out across the upward
        camera frame while remaining visible at different image scales.
        """
        if count < 1:
            raise ValueError("count must be >= 1")
        if radius_m < 0:
            raise ValueError("radius_m must be >= 0")
        if altitude_step_m < 0:
            raise ValueError("altitude_step_m must be >= 0")
        camera = np.asarray(camera_pos, dtype=float)
        reference_camera_z = float(camera[2]) + float(reference_takeoff_rise_m)
        altitudes = [
            float(altitude_m) + index * float(altitude_step_m)
            for index in range(count)
        ]
        depths = [altitude - reference_camera_z for altitude in altitudes]
        if any(depth <= 0 for depth in depths):
            raise ValueError(
                "runner altitudes must be above the reference takeoff camera altitude"
            )
        max_depth = max(depths)
        waypoint_sets = []
        for index, (altitude, depth) in enumerate(zip(altitudes, depths)):
            angle = 2.0 * math.pi * index / count
            horizontal_radius = float(radius_m) * depth / max_depth
            x = float(camera[0] + horizontal_radius * math.cos(angle))
            y = float(camera[1] + horizontal_radius * math.sin(angle))
            waypoint = RunnerWaypoint(x, y, altitude, hold_s=float("inf"))
            waypoint_sets.append(
                [waypoint, RunnerWaypoint(x, y, altitude, hold_s=float("inf"))]
            )
        return waypoint_sets

    @staticmethod
    def upward_camera_square_waypoints(
        camera_pos: np.ndarray,
        *,
        count: int = DEFAULT_MULTI_RUNNER_COUNT,
        altitude_m: float = 6.096,
        altitude_step_m: float = DEFAULT_MULTI_ALTITUDE_STEP_M,
        radius_m: float = DEFAULT_MULTI_RUNNER_RADIUS_M,
        square_size_m: float = DEFAULT_MULTI_SQUARE_SIZE_M,
        reference_takeoff_rise_m: float = DEFAULT_UPWARD_CAMERA_REFERENCE_RISE_M,
    ) -> list[list[RunnerWaypoint]]:
        """Give each runner a square patrol loop around its station.

        When the square fits the per-altitude horizontal budget used by
        ``upward_camera_waypoints``, the station is pulled inward so every
        corner remains inside the upward camera view. Larger squares are allowed
        and may extend outside the camera FOV. Loops start at rotated corners
        and alternate direction so the runners do not move in lockstep.
        """
        if count < 1:
            raise ValueError("count must be >= 1")
        if radius_m < 0:
            raise ValueError("radius_m must be >= 0")
        if altitude_step_m < 0:
            raise ValueError("altitude_step_m must be >= 0")
        if square_size_m <= 0:
            raise ValueError("square_size_m must be > 0")
        camera = np.asarray(camera_pos, dtype=float)
        reference_camera_z = float(camera[2]) + float(reference_takeoff_rise_m)
        altitudes = [
            float(altitude_m) + index * float(altitude_step_m)
            for index in range(count)
        ]
        depths = [altitude - reference_camera_z for altitude in altitudes]
        if any(depth <= 0 for depth in depths):
            raise ValueError(
                "runner altitudes must be above the reference takeoff camera altitude"
            )
        max_depth = max(depths)
        half_side = 0.5 * float(square_size_m)
        corner_radius = half_side * math.sqrt(2.0)
        waypoint_sets = []
        for index, (altitude, depth) in enumerate(zip(altitudes, depths)):
            max_radius = float(radius_m) * depth / max_depth
            station_angle = 2.0 * math.pi * index / count
            # Pull the station inward when that keeps every corner inside the
            # FOV budget. Oversized loops stay at their ring station and are
            # allowed to extend outside the camera FOV.
            station_radius = max_radius - corner_radius
            if station_radius < 0.0:
                station_radius = max_radius
            center_x = float(camera[0] + station_radius * math.cos(station_angle))
            center_y = float(camera[1] + station_radius * math.sin(station_angle))
            corners = [
                (center_x + half_side, center_y + half_side),
                (center_x - half_side, center_y + half_side),
                (center_x - half_side, center_y - half_side),
                (center_x + half_side, center_y - half_side),
            ]
            start_corner = index % len(corners)
            corners = corners[start_corner:] + corners[:start_corner]
            if index % 2 == 1:
                corners = [corners[0]] + list(reversed(corners[1:]))
            waypoint_sets.append(
                [
                    RunnerWaypoint(float(x), float(y), float(altitude))
                    for x, y in corners
                ]
            )
        return waypoint_sets

    @property
    def position(self) -> np.ndarray:
        if self.is_mocap:
            return self.data.mocap_pos[self.mocap_id].copy()
        return self.data.qpos[self.qpos_adr:self.qpos_adr + 3].copy()

    def _set_pose(self, pos: np.ndarray, yaw_rad: float) -> None:
        half = 0.5 * yaw_rad
        quat = np.array([math.cos(half), 0.0, 0.0, math.sin(half)], dtype=float)
        self._set_pose_quat(pos, quat)

    def _set_pose_quat(self, pos: np.ndarray, quat: np.ndarray) -> None:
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
        self.capture_local_rot = None
        self._restore_runner_collisions()
        self.hold_until = float(self.data.time) + float(start.hold_s)
        self._set_pose(np.array([start.x, start.y, start.z], dtype=float), self.yaw_rad)
        self._set_velocity(np.zeros(3), 0.0)
        self._set_capture_ropes_visible(False)
        mujoco.mj_forward(self.model, self.data)

    def _disable_runner_collisions(self) -> None:
        for gid in self.runner_geom_ids:
            self.model.geom_contype[gid] = 0
            self.model.geom_conaffinity[gid] = 0

    def _restore_runner_collisions(self) -> None:
        for gid, (contype, conaffinity) in self.saved_collision.items():
            self.model.geom_contype[gid] = contype
            self.model.geom_conaffinity[gid] = conaffinity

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

    def capture_relative_position(self):
        """Return the runner position in the catcher body frame, or None."""
        catcher_pos, catcher_rot = self._catcher_pose()
        if catcher_pos is None:
            return None
        return catcher_rot.T @ (self.position - catcher_pos)

    def _is_inside_capture_zone(self) -> bool:
        rel = self.capture_relative_position()
        if rel is None:
            return False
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
        if self.capture_local_rot is not None:
            target_rot = catcher_rot @ self.capture_local_rot
            self._set_pose_quat(target, _mat_to_quat_wxyz(target_rot))
        else:
            self._set_pose(target, self.yaw_rad)
        self._set_velocity(np.zeros(3), 0.0)

    def _lock_in_net(self) -> None:
        if self.captured:
            return
        self.captured = True
        catcher_pos, catcher_rot = self._catcher_pose()
        if catcher_rot is not None:
            self.capture_local_rot = catcher_rot.T @ _rotation_z(self.yaw_rad)
        self._disable_runner_collisions()
        self._set_capture_ropes_visible(True)
        self._attach_to_catcher()
        print(
            f"[runner] {self.body_name} captured by {self.catcher_body_name}",
            flush=True,
        )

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
            # Stay locked still in the net: no relative motion, contacts, or spin.
            self._attach_to_catcher()
            return

        if self.capture_enabled and self._is_inside_capture_zone():
            self._lock_in_net()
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
            self._lock_in_net()


def multi_runner_body_names(count: int = DEFAULT_MULTI_RUNNER_COUNT) -> list[str]:
    """Return model body names for the base runner plus cloned runners."""
    if count < 1:
        raise ValueError("count must be >= 1")
    return ["runner_drone"] + [
        f"runner_drone_{index}" for index in range(2, count + 1)
    ]


class RunnerGroup:
    """Step multiple scripted runner targets in lockstep."""

    def __init__(self, runners: list[RunnerDrone]) -> None:
        if not runners:
            raise ValueError("RunnerGroup requires at least one runner")
        self.runners = list(runners)

    @property
    def body_names(self) -> list[str]:
        return [runner.body_name for runner in self.runners]

    def step(self, dt: float) -> None:
        for runner in self.runners:
            runner.step(dt)


def build_multi_runner_model(
    model_path: str,
    count: int = DEFAULT_MULTI_RUNNER_COUNT,
) -> mujoco.MjModel:
    """Compile a model containing ``count`` cloned runner bodies."""
    if count < 1:
        raise ValueError("count must be >= 1")
    spec = mujoco.MjSpec.from_file(str(model_path))
    names = multi_runner_body_names(count)
    base = spec.body(names[0])
    if base is None:
        raise ValueError(f"model has no body named {names[0]!r}")

    for index, body_name in enumerate(names[1:], start=2):
        if spec.body(body_name) is not None:
            continue
        body = spec.worldbody.add_body(
            name=body_name,
            pos=[
                float(base.pos[0]) + 2.0 * (index - 1),
                float(base.pos[1]),
                float(base.pos[2]),
            ],
        )
        body.add_freejoint(name=f"runner_free_{index}")
        body.explicitinertial = base.explicitinertial
        body.mass = base.mass
        body.inertia = base.inertia
        body.ipos = base.ipos
        body.iquat = base.iquat
        for geom in base.geoms:
            clone = body.add_geom()
            if geom.name:
                clone.name = f"{geom.name}_{index}"
            clone.type = geom.type
            clone.size = np.asarray(geom.size, dtype=float).tolist()
            clone.pos = np.asarray(geom.pos, dtype=float).tolist()
            clone.quat = np.asarray(geom.quat, dtype=float).tolist()
            if geom.type == mujoco.mjtGeom.mjGEOM_CAPSULE and np.all(
                np.isfinite(geom.fromto[:3])
            ):
                clone.fromto = np.asarray(geom.fromto, dtype=float).tolist()
            clone.rgba = np.asarray(geom.rgba, dtype=float).tolist()
            clone.contype = int(geom.contype)
            clone.conaffinity = int(geom.conaffinity)
            clone.friction = np.asarray(geom.friction, dtype=float).tolist()
            if geom.material:
                clone.material = geom.material
            if np.isfinite(geom.mass):
                clone.mass = float(geom.mass)

    return spec.compile()
