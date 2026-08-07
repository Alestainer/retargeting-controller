from __future__ import annotations

import time

import numpy as np

from retarget_controller.core.sample import Sample
from retarget_controller.sources.opencv_camera import ImageFrame


class SyntheticImageSource:
    def __init__(self, width: int = 960, height: int = 720) -> None:
        self.width = width
        self.height = height
        self._sequence = 0
        self._start_ns = 0

    def start(self) -> None:
        self._start_ns = time.monotonic_ns()

    def read(self) -> Sample[ImageFrame]:
        image = np.full((self.height, self.width, 3), (31, 34, 40), dtype=np.uint8)
        sample = Sample(
            timestamp_ns=self._start_ns + self._sequence * 33_333_333,
            sequence=self._sequence,
            value=ImageFrame(image_bgr=image),
        )
        self._sequence += 1
        return sample

    def close(self) -> None:
        return None

