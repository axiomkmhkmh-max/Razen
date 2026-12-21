"""Explicit phrase router for localized, keyboard-free gameplay."""

from dataclasses import dataclass
import re
import unicodedata
from collections.abc import Callable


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

    def resolve(self, text: str) -> PhraseRoute | None:
        phrase = normalize_phrase(text)
        return next((route for route in self._routes.values() if phrase in route.phrases), None)
