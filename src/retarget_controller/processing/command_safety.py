from __future__ import annotations

import numpy as np

from retarget_controller.core.controls import CommandFrame, ControlPort


class CommandRateLimiter:
    def __init__(self, ports: tuple[ControlPort, ...]) -> None:
        self._ports = ports
        self._previous: np.ndarray | None = None

    def reset(self, previous: np.ndarray | None = None) -> None:
        self._previous = None if previous is None else previous.astype(np.float64, copy=True)

    def process(self, command: CommandFrame, dt: float) -> CommandFrame:
        values = command.values.copy()
        for index, port in enumerate(self._ports):
            values[index] = np.clip(values[index], port.minimum, port.maximum)
        if self._previous is None:
            self._previous = values.copy()
            return CommandFrame(command.port_ids, values, command.valid.copy())

        safe_dt = float(np.clip(dt, 0.0, 0.1))
        for index, port in enumerate(self._ports):
            if port.max_rate is None:
                continue
            maximum_change = port.max_rate * safe_dt
            values[index] = np.clip(
                values[index],
                self._previous[index] - maximum_change,
                self._previous[index] + maximum_change,
            )
        self._previous = values.copy()
        return CommandFrame(command.port_ids, values, command.valid.copy())
