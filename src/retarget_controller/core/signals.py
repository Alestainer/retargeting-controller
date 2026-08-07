from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

import numpy as np
from numpy.typing import NDArray


@dataclass(frozen=True, slots=True)
class SourceVisualBinding:
    """Landmark geometry that should be highlighted for a source signal."""

    point_indices: tuple[int, ...] = ()
    edges: tuple[tuple[int, int], ...] = ()
    centroid: bool = False
    bounding_box: bool = False


@dataclass(frozen=True, slots=True)
class SignalSpec:
    id: str
    label: str
    unit: str
    expected_range: tuple[float, float] | None
    cyclic_period: float | None = None
    visual_binding: SourceVisualBinding | None = None
    selectable: bool = True


@dataclass(frozen=True, slots=True)
class SignalSchema:
    specs: tuple[SignalSpec, ...]
    index_by_id: Mapping[str, int]

    @classmethod
    def from_specs(cls, specs: tuple[SignalSpec, ...]) -> SignalSchema:
        indices = {spec.id: index for index, spec in enumerate(specs)}
        if len(indices) != len(specs):
            raise ValueError("signal IDs must be unique")
        return cls(specs=specs, index_by_id=MappingProxyType(indices))

    def index(self, signal_id: str) -> int:
        return self.index_by_id[signal_id]


@dataclass(frozen=True, slots=True)
class SignalFrame:
    schema: SignalSchema
    values: NDArray[np.float64]
    confidence: NDArray[np.float64]
    valid: NDArray[np.bool_]

    def __post_init__(self) -> None:
        size = len(self.schema.specs)
        if not (self.values.shape == self.confidence.shape == self.valid.shape == (size,)):
            raise ValueError("signal arrays must match the schema length")
