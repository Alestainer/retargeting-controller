from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Assignment:
    source_id: str
    target_id: str
    inverted: bool
    color: tuple[int, int, int]


@dataclass(frozen=True, slots=True)
class MappingPlan:
    seed: int
    assignments: tuple[Assignment, ...]

