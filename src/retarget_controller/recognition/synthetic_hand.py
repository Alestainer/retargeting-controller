from __future__ import annotations

from math import pi, sin

import numpy as np

from retarget_controller.core.sample import Sample
from retarget_controller.features.hand_topology import HAND_TOPOLOGY
from retarget_controller.recognition.landmarks import LandmarkGraphObservation
from retarget_controller.sources.opencv_camera import ImageFrame


class SyntheticHandRecognizer:
    """Deterministic animated landmarks for tests and headless smoke runs."""

    def recognize(
        self, sample: Sample[ImageFrame]
    ) -> Sample[LandmarkGraphObservation]:
        phase = 2.0 * pi * sample.sequence / 90.0
        points = _base_hand().copy()
        points[:, 0] += 0.06 * sin(phase)
        points[:, 1] += 0.035 * sin(phase * 0.7)
        curl = 0.09 * (0.5 + 0.5 * sin(phase * 1.3))
        for tip in (8, 12, 16, 20):
            points[tip, 1] += curl
        points[4, 0] += 0.06 * sin(phase * 0.9)
        return Sample(
            timestamp_ns=sample.timestamp_ns,
            sequence=sample.sequence,
            value=LandmarkGraphObservation(
                topology=HAND_TOPOLOGY,
                points=np.column_stack([points, np.zeros(21)]),
                confidence=np.ones(21, dtype=np.float64),
                coordinate_space="normalized_image",
                entity_id="hand:synthetic",
            ),
        )

    def close(self) -> None:
        return None


def _base_hand() -> np.ndarray:
    return np.asarray(
        [
            (0.50, 0.84),
            (0.42, 0.75),
            (0.36, 0.67),
            (0.30, 0.60),
            (0.24, 0.54),
            (0.42, 0.62),
            (0.40, 0.49),
            (0.39, 0.37),
            (0.38, 0.26),
            (0.49, 0.60),
            (0.49, 0.44),
            (0.49, 0.30),
            (0.49, 0.18),
            (0.56, 0.62),
            (0.58, 0.47),
            (0.59, 0.34),
            (0.60, 0.23),
            (0.63, 0.66),
            (0.67, 0.54),
            (0.69, 0.44),
            (0.71, 0.35),
        ],
        dtype=np.float64,
    )

