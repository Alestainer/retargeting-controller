import numpy as np

from retarget_controller.core.controls import ControlMode, ControlPort
from retarget_controller.core.sample import Sample
from retarget_controller.core.signals import SignalFrame, SignalSchema, SignalSpec
from retarget_controller.mapping.executor import MappingExecutor
from retarget_controller.mapping.plan import Assignment, MappingPlan
from retarget_controller.mapping.random_policy import RandomOneToOneMappingPolicy


def _schema(count: int = 12) -> SignalSchema:
    return SignalSchema.from_specs(
        tuple(
            SignalSpec(f"s{index}", f"signal {index}", "unit", (0.0, 1.0))
            for index in range(count)
        )
    )


def _ports() -> tuple[ControlPort, ...]:
    return tuple(
        ControlPort(
            id=f"p{index}",
            label=f"port {index}",
            mode=ControlMode.POSITION,
            minimum=-float(index + 1),
            maximum=float(index + 1),
            unit="rad",
        )
        for index in range(7)
    )


def test_random_mapping_is_seeded_and_one_to_one() -> None:
    policy = RandomOneToOneMappingPolicy()
    first = policy.create_plan(_schema(), _ports(), seed=123)
    second = policy.create_plan(_schema(), _ports(), seed=123)
    other = policy.create_plan(_schema(), _ports(), seed=124)

    assert first == second
    assert first != other
    assert len({item.source_id for item in first.assignments}) == 7
    assert len({item.target_id for item in first.assignments}) == 7


def test_mapping_reaches_target_ranges_and_holds_invalid_source() -> None:
    schema = _schema(1)
    port = ControlPort("p", "port", ControlMode.POSITION, -2.0, 4.0, "rad")
    plan = MappingPlan(0, (Assignment("s0", "p", False, (255, 0, 0)),))
    executor = MappingExecutor((port,), plan)

    frame = SignalFrame(schema, np.asarray([1.0]), np.ones(1), np.ones(1, dtype=np.bool_))
    command = executor.apply(Sample(0, 0, frame))
    assert command.values[0] == 4.0

    invalid = SignalFrame(
        schema, np.asarray([np.nan]), np.zeros(1), np.zeros(1, dtype=np.bool_)
    )
    held = executor.apply(Sample(1, 1, invalid))
    assert held.values[0] == 4.0

