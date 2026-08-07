from __future__ import annotations

from collections.abc import Mapping
from importlib.resources import as_file, files

import mujoco
import numpy as np
from numpy.typing import NDArray

from retarget_controller.core.controls import (
    CommandFrame,
    ControlMode,
    ControlPort,
    TargetState,
    TargetVisualBinding,
)

RGB = tuple[int, int, int]


class MujocoTargetBackend:
    def __init__(
        self,
        model_resource: str = "seven_joint_arm.xml",
        render_width: int = 640,
        render_height: int = 640,
        render_enabled: bool = True,
    ) -> None:
        resource = files("retarget_controller.targets.models").joinpath(model_resource)
        with as_file(resource) as model_path:
            self.model = mujoco.MjModel.from_xml_path(str(model_path))
        self.data = mujoco.MjData(self.model)
        self._joint_names = tuple(f"joint_{index}" for index in range(1, 8))
        self._actuator_names = tuple(f"actuator_{index}" for index in range(1, 8))
        self._geom_names = tuple(f"link_{index}_geom" for index in range(1, 8))
        self._joint_ids = np.asarray(
            [self._name_id(mujoco.mjtObj.mjOBJ_JOINT, name) for name in self._joint_names],
            dtype=np.int32,
        )
        self._actuator_ids = np.asarray(
            [self._name_id(mujoco.mjtObj.mjOBJ_ACTUATOR, name) for name in self._actuator_names],
            dtype=np.int32,
        )
        self._geom_ids = {
            name: self._name_id(mujoco.mjtObj.mjOBJ_GEOM, name) for name in self._geom_names
        }
        self._original_rgba = {
            name: self.model.geom_rgba[geom_id].copy()
            for name, geom_id in self._geom_ids.items()
        }
        self._ports = self._build_ports()
        self._desired = np.asarray(
            [(port.minimum + port.maximum) / 2.0 for port in self._ports], dtype=np.float64
        )
        self._accumulator = 0.0
        self._renderer = None
        if render_enabled:
            self._renderer = mujoco.Renderer(
                self.model, height=render_height, width=render_width
            )
        self.reset()

    def ports(self) -> tuple[ControlPort, ...]:
        return self._ports

    def apply(self, command: CommandFrame) -> None:
        if command.port_ids != tuple(port.id for port in self._ports):
            raise ValueError("command ports do not match target ports")
        for index, port in enumerate(self._ports):
            if command.valid[index] and np.isfinite(command.values[index]):
                self._desired[index] = np.clip(
                    command.values[index], port.minimum, port.maximum
                )
        self.data.ctrl[self._actuator_ids] = self._desired

    def step(self, dt: float) -> None:
        self._accumulator += float(np.clip(dt, 0.0, 0.05))
        timestep = float(self.model.opt.timestep)
        while self._accumulator >= timestep:
            mujoco.mj_step(self.model, self.data)
            self._accumulator -= timestep

    def state(self) -> TargetState:
        qpos_indices = self.model.jnt_qposadr[self._joint_ids]
        qvel_indices = self.model.jnt_dofadr[self._joint_ids]
        return TargetState(
            port_ids=tuple(port.id for port in self._ports),
            positions=self.data.qpos[qpos_indices].copy(),
            velocities=self.data.qvel[qvel_indices].copy(),
            desired=self._desired.copy(),
        )

    def render(self) -> NDArray[np.uint8] | None:
        if self._renderer is None:
            return None
        self._renderer.update_scene(self.data, camera="main")
        return self._renderer.render().copy()

    def set_highlights(self, highlights: Mapping[str, RGB]) -> None:
        for name, rgba in self._original_rgba.items():
            self.model.geom_rgba[self._geom_ids[name]] = rgba
        ports_by_id = {port.id: port for port in self._ports}
        for port_id, color in highlights.items():
            port = ports_by_id.get(port_id)
            if port is None or port.visual_binding is None:
                continue
            rgb = np.asarray(color, dtype=np.float32) / 255.0
            for element_name in port.visual_binding.element_names:
                geom_id = self._geom_ids.get(element_name)
                if geom_id is not None:
                    self.model.geom_rgba[geom_id, :3] = rgb
                    self.model.geom_rgba[geom_id, 3] = 1.0

    def reset(self) -> None:
        mujoco.mj_resetData(self.model, self.data)
        qpos_indices = self.model.jnt_qposadr[self._joint_ids]
        self.data.qpos[qpos_indices] = self._desired
        self.data.ctrl[self._actuator_ids] = self._desired
        self._accumulator = 0.0
        mujoco.mj_forward(self.model, self.data)

    def close(self) -> None:
        if self._renderer is not None:
            self._renderer.close()
            self._renderer = None

    def _build_ports(self) -> tuple[ControlPort, ...]:
        ports: list[ControlPort] = []
        for index, joint_id in enumerate(self._joint_ids, start=1):
            minimum, maximum = self.model.jnt_range[joint_id]
            ports.append(
                ControlPort(
                    id=f"arm.joint_{index}.position",
                    label=f"robot joint {index}",
                    mode=ControlMode.POSITION,
                    minimum=float(minimum),
                    maximum=float(maximum),
                    unit="rad",
                    max_rate=2.0,
                    visual_binding=TargetVisualBinding((f"link_{index}_geom",)),
                )
            )
        return tuple(ports)

    def _name_id(self, object_type: mujoco.mjtObj, name: str) -> int:
        object_id = mujoco.mj_name2id(self.model, object_type, name)
        if object_id < 0:
            raise ValueError(f"MuJoCo object not found: {name}")
        return object_id

