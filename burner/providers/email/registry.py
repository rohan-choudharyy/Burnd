"""Provider registry and fallback resolution."""

from __future__ import annotations

from collections import OrderedDict

from burner.errors import ProviderError
from burner.providers.email.base import EmailProvider


class EmailProviderRegistry:
    def __init__(self) -> None:
        self._providers: "OrderedDict[str, EmailProvider]" = OrderedDict()

    def register(self, provider: EmailProvider) -> None:
        self._providers[provider.name] = provider

    def get(self, name: str) -> EmailProvider:
        provider = self._providers.get(name)
        if provider is None:
            raise ProviderError(f"provider '{name}' is not registered")
        return provider

    def resolve_order(self, preferred: str, fallback_order: list[str]) -> list[EmailProvider]:
        order: list[str] = [preferred, *fallback_order]
        unique: list[str] = []
        for item in order:
            if item in self._providers and item not in unique:
                unique.append(item)
        if not unique:
            raise ProviderError("no email providers registered")
        return [self._providers[name] for name in unique]

    def status(self) -> dict[str, object]:
        return {name: provider.status().model_dump(mode="json") for name, provider in self._providers.items()}

