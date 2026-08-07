from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

Factory = Callable[[Mapping[str, Any]], Any]


class ComponentRegistry:
    def __init__(self) -> None:
        self._factories: dict[tuple[str, str], Factory] = {}

    def register(self, category: str, name: str, factory: Factory) -> None:
        key = (category, name)
        if key in self._factories:
            raise ValueError(f"component already registered: {category}/{name}")
        self._factories[key] = factory

    def create(self, category: str, config: Mapping[str, Any]) -> Any:
        name = str(config.get("type", ""))
        key = (category, name)
        try:
            factory = self._factories[key]
        except KeyError as error:
            available = sorted(
                item_name
                for item_category, item_name in self._factories
                if item_category == category
            )
            raise ValueError(
                f"unknown {category} component {name!r}; available: {available}"
            ) from error
        return factory(config)
