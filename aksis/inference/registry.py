from __future__ import annotations

from aksis.providers.base import ProviderAdapter


class ProviderRegistry:
    def __init__(self) -> None:
        self._providers: dict[str, ProviderAdapter] = {}

    def register(self, name: str, provider: ProviderAdapter) -> None:
        self._providers[name] = provider

    def get(self, name: str) -> ProviderAdapter:
        if name not in self._providers:
            raise KeyError(f"Provider '{name}' is not registered.")
        return self._providers[name]
