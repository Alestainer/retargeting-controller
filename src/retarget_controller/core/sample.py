from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Sample[T]:
    timestamp_ns: int
    sequence: int
    value: T
