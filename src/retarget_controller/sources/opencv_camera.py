from __future__ import annotations

import sys
import time
from dataclasses import dataclass

import cv2
import numpy as np
from numpy.typing import NDArray

from retarget_controller.core.sample import Sample


@dataclass(frozen=True, slots=True)
class ImageFrame:
    image_bgr: NDArray[np.uint8]


class OpenCVCameraSource:
    def __init__(
        self,
        camera_index: int = 0,
        width: int = 960,
        height: int = 720,
        mirror: bool = True,
    ) -> None:
        self.camera_index = camera_index
        self.width = width
        self.height = height
        self.mirror = mirror
        self._capture: cv2.VideoCapture | None = None
        self._sequence = 0

    def start(self) -> None:
        backend = cv2.CAP_AVFOUNDATION if sys.platform == "darwin" else cv2.CAP_ANY
        capture = cv2.VideoCapture(self.camera_index, backend)
        if not capture.isOpened():
            capture.release()
            raise RuntimeError(
                f"could not open camera {self.camera_index}; check macOS camera permission"
            )
        capture.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        capture.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        self._capture = capture

    def read(self) -> Sample[ImageFrame] | None:
        if self._capture is None:
            raise RuntimeError("camera source has not been started")
        ok, image = self._capture.read()
        if not ok or image is None:
            return None
        if self.mirror:
            image = cv2.flip(image, 1)
        sample = Sample(
            timestamp_ns=time.monotonic_ns(),
            sequence=self._sequence,
            value=ImageFrame(image_bgr=image),
        )
        self._sequence += 1
        return sample

    def close(self) -> None:
        if self._capture is not None:
            self._capture.release()
            self._capture = None

