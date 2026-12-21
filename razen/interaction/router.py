"""Explicit phrase router for localized, keyboard-free gameplay."""

import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass


def normalize_phrase(value: str) -> str:
    """Normalize user text without fuzzy matching potentially dangerous actions."""
    value = unicodedata.normalize("NFKC", value).casefold().strip()
    value = value.replace("ي", "ی").replace("ك", "ک")
    value = re.sub(r"[\u064b-\u065f\u0670]", "", value)
    value = re.sub(r"[!?؟،؛:,.]+", " ", value)
    return " ".join(value.split())


@dataclass(frozen=True, slots=True)
class PhraseRoute:
    key: str
    phrases: frozenset[str]
    handler: Callable


class TextRouter:
    def __init__(self) -> None:
        self._routes: dict[str, PhraseRoute] = {}
        self._prefix_routes: dict[str, PhraseRoute] = {}

    def register(self, key: str, phrases: set[str] | frozenset[str], handler: Callable) -> None:
        if key in self._routes:
            raise ValueError(f"Duplicate route key: {key}")
        normalized = frozenset(normalize_phrase(p) for p in phrases)
        if not normalized or "" in normalized:
            raise ValueError("Routes must contain non-empty phrases")
        collisions = normalized.intersection(
            phrase for route in self._routes.values() for phrase in route.phrases
        )
        if collisions:
            raise ValueError(f"Phrase collision: {sorted(collisions)}")
        self._routes[key] = PhraseRoute(key, normalized, handler)

    def register_prefix(
        self, key: str, prefixes: set[str] | frozenset[str], handler: Callable
    ) -> None:
        if key in self._routes or key in self._prefix_routes:
            raise ValueError(f"Duplicate route key: {key}")
        normalized = frozenset(normalize_phrase(prefix) for prefix in prefixes)
        if not normalized or "" in normalized:
            raise ValueError("Prefix routes must contain non-empty prefixes")
        existing = [prefix for route in self._prefix_routes.values() for prefix in route.phrases]
        if any(left.startswith(right) or right.startswith(left)
               for left in normalized for right in existing):
            raise ValueError("Overlapping prefix routes are not allowed")
        self._prefix_routes[key] = PhraseRoute(key, normalized, handler)

    def resolve_prefix(self, text: str) -> tuple[PhraseRoute, str] | None:
        phrase = normalize_phrase(text)
        matches = [
            (route, prefix) for route in self._prefix_routes.values()
            for prefix in route.phrases if phrase.startswith(prefix + " ")
        ]
        if not matches:
            return None
        route, prefix = max(matches, key=lambda match: len(match[1]))
        return route, phrase[len(prefix):].strip()

    def resolve(self, text: str) -> PhraseRoute | None:
        phrase = normalize_phrase(text)
        return next((route for route in self._routes.values() if phrase in route.phrases), None)
