from __future__ import annotations

from math import exp

import numpy as np

from retarget_controller.core.sample import Sample
from retarget_controller.core.signals import SignalFrame


class SignalEma:
    """Timestamp-aware EMA with wrapped deltas for cyclic signals."""

    def __init__(self, time_constant_ms: float = 80.0) -> None:
        if time_constant_ms <= 0:
            raise ValueError("time constant must be positive")
        self._tau_seconds = time_constant_ms / 1000.0
        self.reset()

    def reset(self) -> None:
        self._state: np.ndarray | None = None
        self._initialized: np.ndarray | None = None
        self._last_timestamp_ns: int | None = None

    def process(self, sample: Sample[SignalFrame]) -> Sample[SignalFrame]:
        frame = sample.value
        if self._state is None:
            self._state = np.zeros_like(frame.values)
            self._initialized = np.zeros_like(frame.valid)

        assert self._initialized is not None
        if self._last_timestamp_ns is None:
            alpha = 1.0
        else:
            dt = max(0.0, (sample.timestamp_ns - self._last_timestamp_ns) / 1e9)
            alpha = 1.0 - exp(-dt / self._tau_seconds)
        self._last_timestamp_ns = sample.timestamp_ns

        output = self._state.copy()
        for index, spec in enumerate(frame.schema.specs):
            if not frame.valid[index] or not np.isfinite(frame.values[index]):
                continue
            current = float(frame.values[index])
            if not self._initialized[index]:
                output[index] = current
                self._initialized[index] = True
                continue
            previous = float(self._state[index])
            delta = current - previous
            if spec.cyclic_period is not None:
                period = spec.cyclic_period
                delta = (delta + period / 2.0) % period - period / 2.0
            output[index] = previous + alpha * delta

        self._state = output
        output_valid = frame.valid & self._initialized
        return Sample(
            timestamp_ns=sample.timestamp_ns,
            sequence=sample.sequence,
            value=SignalFrame(
                schema=frame.schema,
                values=output.copy(),
                confidence=frame.confidence.copy(),
                valid=output_valid.copy(),
            ),
        )

