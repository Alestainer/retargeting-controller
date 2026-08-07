import numpy as np

from retarget_controller.core.sample import Sample
from retarget_controller.core.signals import SignalFrame, SignalSchema, SignalSpec
from retarget_controller.processing.calibration import CalibratedRangeNormalizer
from retarget_controller.processing.ema import SignalEma


def _frame(value: float, timestamp_ns: int, cyclic: bool = False) -> Sample[SignalFrame]:
    schema = SignalSchema.from_specs(
        (
            SignalSpec(
                id="x",
                label="x",
                unit="rad" if cyclic else "unit",
                expected_range=(-np.pi, np.pi) if cyclic else (0.0, 10.0),
                cyclic_period=2 * np.pi if cyclic else None,
            ),
        )
    )
    return Sample(
        timestamp_ns,
        0,
        SignalFrame(
            schema,
            np.asarray([value], dtype=np.float64),
            np.ones(1),
            np.ones(1, dtype=np.bool_),
        ),
    )


def test_ema_takes_short_path_across_angle_wrap() -> None:
    smoother = SignalEma(time_constant_ms=100.0)
    first = smoother.process(_frame(np.pi - 0.05, 0, cyclic=True))
    second = smoother.process(_frame(-np.pi + 0.05, 100_000_000, cyclic=True))
    assert second.value.values[0] > np.pi - 0.05
    assert first.value.valid[0]


def test_calibrator_freezes_and_normalizes() -> None:
    normalizer = CalibratedRangeNormalizer(duration_seconds=1.0, minimum_samples=3)
    output = None
    for index, value in enumerate(np.linspace(2.0, 8.0, 12)):
        output = normalizer.process(_frame(float(value), index * 100_000_000))
    assert output is not None
    assert normalizer.ready

    low = normalizer.process(_frame(2.0, 1_200_000_000)).value.values[0]
    high = normalizer.process(_frame(8.0, 1_300_000_000)).value.values[0]
    assert 0.0 <= low < 0.2
    assert 0.8 < high <= 1.0

