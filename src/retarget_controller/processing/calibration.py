from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from retarget_controller.core.sample import Sample
from retarget_controller.core.signals import SignalFrame


class CalibratedRangeNormalizer:
    """Collect robust per-signal ranges, freeze them, then normalize to [0, 1]."""

    def __init__(self, duration_seconds: float = 3.0, minimum_samples: int = 12) -> None:
        if duration_seconds <= 0:
            raise ValueError("calibration duration must be positive")
        self.duration_seconds = duration_seconds
        self.minimum_samples = minimum_samples
        self.reset()

    def reset(self) -> None:
        self._started_ns: int | None = None
        self._samples: list[list[float]] | None = None
        self._lower: np.ndarray | None = None
        self._upper: np.ndarray | None = None
        self._ready = False

    @property
    def ready(self) -> bool:
        return self._ready

    def progress(self, now_ns: int) -> float:
        if self._ready:
            return 1.0
        if self._started_ns is None:
            return 0.0
        elapsed = (now_ns - self._started_ns) / 1e9
        return float(np.clip(elapsed / self.duration_seconds, 0.0, 1.0))

    def process(self, sample: Sample[SignalFrame]) -> Sample[SignalFrame]:
        frame = sample.value
        if not self._ready:
            self._observe(sample)
            if not self._ready:
                return sample

        assert self._lower is not None and self._upper is not None
        spans = self._upper - self._lower
        values = np.clip((frame.values - self._lower) / spans, 0.0, 1.0)
        values[~frame.valid] = np.nan
        return Sample(
            timestamp_ns=sample.timestamp_ns,
            sequence=sample.sequence,
            value=SignalFrame(
                schema=frame.schema,
                values=values,
                confidence=frame.confidence.copy(),
                valid=frame.valid.copy(),
            ),
        )

    def _observe(self, sample: Sample[SignalFrame]) -> None:
        frame = sample.value
        if self._started_ns is None:
            self._started_ns = sample.timestamp_ns
            self._samples = [[] for _ in frame.schema.specs]
        assert self._samples is not None

        for index, value in enumerate(frame.values):
            if frame.valid[index] and np.isfinite(value):
                self._samples[index].append(float(value))

        elapsed = (sample.timestamp_ns - self._started_ns) / 1e9
        if elapsed >= self.duration_seconds:
            self._finish(frame)

    def _finish(self, frame: SignalFrame) -> None:
        assert self._samples is not None
        lower = np.empty(len(frame.schema.specs), dtype=np.float64)
        upper = np.empty(len(frame.schema.specs), dtype=np.float64)

        items = zip(frame.schema.specs, self._samples, strict=True)
        for index, (spec, samples) in enumerate(items):
            fallback = spec.expected_range or (0.0, 1.0)
            lo, hi = self._robust_range(samples, fallback)
            lower[index] = lo
            upper[index] = hi

        self._lower = lower
        self._upper = upper
        self._ready = True

    def _robust_range(
        self,
        samples: Sequence[float],
        fallback: tuple[float, float],
    ) -> tuple[float, float]:
        fallback_lo, fallback_hi = fallback
        fallback_span = max(fallback_hi - fallback_lo, 1e-6)
        if len(samples) < self.minimum_samples:
            return fallback_lo, fallback_hi

        lo, hi = np.percentile(np.asarray(samples, dtype=np.float64), [5.0, 95.0])
        if not np.isfinite(lo + hi) or hi - lo < 0.05 * fallback_span:
            return fallback_lo, fallback_hi

        padding = 0.05 * (hi - lo)
        return float(lo - padding), float(hi + padding)
