from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

import numpy as np
from numpy.typing import NDArray


class ControlMode(StrEnum):
    POSITION = "position"
    VELOCITY = "velocity"
    DELTA = "delta"
    TORQUE = "torque"
    DISCRETE = "discrete"


@dataclass(frozen=True, slots=True)
class TargetVisualBinding:
    element_names: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ControlPort:
    id: str
    label: str
    mode: ControlMode
    minimum: float
    maximum: float
    unit: str
    max_rate: float | None = None
    visual_binding: TargetVisualBinding | None = None


@dataclass(frozen=True, slots=True)
class CommandFrame:
    port_ids: tuple[str, ...]
    values: NDArray[np.float64]
    valid: NDArray[np.bool_]

    def __post_init__(self) -> None:
        size = len(self.port_ids)
        if self.values.shape != (size,) or self.valid.shape != (size,):
            raise ValueError("command arrays must match the port count")


@dataclass(frozen=True, slots=True)
class TargetState:
    port_ids: tuple[str, ...]
    positions: NDArray[np.float64]
    velocities: NDArray[np.float64]
    desired: NDArray[np.float64]
