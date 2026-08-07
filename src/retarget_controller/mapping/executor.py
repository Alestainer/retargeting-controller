from __future__ import annotations

import numpy as np

from retarget_controller.core.controls import CommandFrame, ControlPort
from retarget_controller.core.sample import Sample
from retarget_controller.core.signals import SignalFrame
from retarget_controller.mapping.plan import MappingPlan


class MappingExecutor:
    """Execute a fixed mapping plan and hold targets for invalid inputs."""

    def __init__(self, ports: tuple[ControlPort, ...], plan: MappingPlan) -> None:
        self._ports = ports
        self._port_indices = {port.id: index for index, port in enumerate(ports)}
        self._plan = plan
        self._desired = np.asarray(
            [(port.minimum + port.maximum) / 2.0 for port in ports], dtype=np.float64
        )

    @property
    def plan(self) -> MappingPlan:
        return self._plan

    def set_plan(self, plan: MappingPlan) -> None:
        self._plan = plan

    def apply(self, sample: Sample[SignalFrame]) -> CommandFrame:
        frame = sample.value
        command_valid = np.ones(len(self._ports), dtype=np.bool_)
        for assignment in self._plan.assignments:
            source_index = frame.schema.index(assignment.source_id)
            target_index = self._port_indices[assignment.target_id]
            if not frame.valid[source_index] or not np.isfinite(frame.values[source_index]):
                continue
            normalized = float(np.clip(frame.values[source_index], 0.0, 1.0))
            if assignment.inverted:
                normalized = 1.0 - normalized
            port = self._ports[target_index]
            self._desired[target_index] = port.minimum + normalized * (
                port.maximum - port.minimum
            )

        return CommandFrame(
            port_ids=tuple(port.id for port in self._ports),
            values=self._desired.copy(),
            valid=command_valid,
        )

