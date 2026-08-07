from __future__ import annotations

from collections.abc import Mapping
from typing import Protocol, TypeVar

import numpy as np
from numpy.typing import NDArray

from retarget_controller.core.controls import CommandFrame, ControlPort, TargetState
from retarget_controller.core.sample import Sample
from retarget_controller.core.signals import SignalFrame, SignalSchema

RawT = TypeVar("RawT")
ObservationT = TypeVar("ObservationT")
RGB = tuple[int, int, int]


class FrameSource(Protocol[RawT]):
    def start(self) -> None: ...

    def read(self) -> Sample[RawT] | None: ...

    def close(self) -> None: ...


class Recognizer(Protocol[RawT, ObservationT]):
    def recognize(self, sample: Sample[RawT]) -> Sample[ObservationT] | None: ...

    def close(self) -> None: ...


class FeatureExtractor(Protocol[ObservationT]):
    def schema(self) -> SignalSchema: ...

    def extract(self, sample: Sample[ObservationT]) -> Sample[SignalFrame]: ...


class Processor[ProcessedT](Protocol):
    def reset(self) -> None: ...

    def process(self, sample: Sample[ProcessedT]) -> Sample[ProcessedT]: ...


class TargetBackend(Protocol):
    def ports(self) -> tuple[ControlPort, ...]: ...

    def apply(self, command: CommandFrame) -> None: ...

    def step(self, dt: float) -> None: ...

    def state(self) -> TargetState: ...

    def render(self) -> NDArray[np.uint8] | None: ...

    def set_highlights(self, highlights: Mapping[str, RGB]) -> None: ...

    def reset(self) -> None: ...

    def close(self) -> None: ...
