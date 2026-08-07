from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray


@dataclass(frozen=True, slots=True)
class LandmarkTopology:
    id: str
    node_names: tuple[str, ...]
    edges: tuple[tuple[int, int], ...]
    angle_triplets: tuple[tuple[int, int, int], ...]
    normalized_distance_pairs: tuple[tuple[int, int], ...]
    normalization_edge: tuple[int, int] | None


@dataclass(frozen=True, slots=True)
class LandmarkGraphObservation:
    topology: LandmarkTopology
    points: NDArray[np.float64]
    confidence: NDArray[np.float64]
    coordinate_space: str
    entity_id: str

    def __post_init__(self) -> None:
        count = len(self.topology.node_names)
        if self.points.ndim != 2 or self.points.shape[0] != count:
            raise ValueError("landmark points do not match topology")
        if self.points.shape[1] not in (2, 3):
            raise ValueError("landmark points must be 2D or 3D")
        if self.confidence.shape != (count,):
            raise ValueError("landmark confidence does not match topology")

