from __future__ import annotations

import random

from retarget_controller.core.controls import ControlPort
from retarget_controller.core.signals import SignalSchema
from retarget_controller.mapping.palette import PALETTE_RGB
from retarget_controller.mapping.plan import Assignment, MappingPlan


class RandomOneToOneMappingPolicy:
    def __init__(self, count: int = 7, randomize_direction: bool = True) -> None:
        self.count = count
        self.randomize_direction = randomize_direction

    def create_plan(
        self,
        source_schema: SignalSchema,
        target_ports: tuple[ControlPort, ...],
        seed: int,
    ) -> MappingPlan:
        selectable = [spec for spec in source_schema.specs if spec.selectable]
        if len(selectable) < self.count:
            raise ValueError(f"need {self.count} source signals, found {len(selectable)}")
        if len(target_ports) < self.count:
            raise ValueError(f"need {self.count} target ports, found {len(target_ports)}")
        if self.count > len(PALETTE_RGB):
            raise ValueError("palette does not contain enough distinct colors")

        rng = random.Random(seed)
        sources = rng.sample(selectable, self.count)
        targets = rng.sample(list(target_ports), self.count)
        assignments = tuple(
            Assignment(
                source_id=source.id,
                target_id=target.id,
                inverted=self.randomize_direction and bool(rng.getrandbits(1)),
                color=PALETTE_RGB[index],
            )
            for index, (source, target) in enumerate(zip(sources, targets, strict=True))
        )
        return MappingPlan(seed=seed, assignments=assignments)

