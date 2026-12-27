"""Removes phrases that Whisper invents on silence or unclear audio."""

from __future__ import annotations

import json
import re

from .config import CONFIG_DIR, USER_PHRASES

_LETTERS = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي"})


def normalize(text: str) -> str:
    """Drop Arabic diacritics and punctuation, and unify letter forms."""
    text = re.sub("[\u064b-\u0652\u0640]", "", text).translate(_LETTERS)
    text = re.sub(r"[^\w\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip().lower()


def load_phrases() -> dict[str, list[str]]:
    """The user's own list if there is one, otherwise the list shipped with the app."""
    for path in (USER_PHRASES, CONFIG_DIR / "hallucinations.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return {k: [str(p) for p in v] for k, v in data.items()}
        except (OSError, ValueError, AttributeError, TypeError):
            continue
    return {}


def save_phrases(phrases: dict[str, list[str]]) -> None:
    USER_PHRASES.parent.mkdir(parents=True, exist_ok=True)
    USER_PHRASES.write_text(json.dumps(phrases, ensure_ascii=False, indent=2), encoding="utf-8")


class HallucinationFilter:
    def __init__(self, phrases: dict[str, list[str]], language: str):
        listed = phrases.get("common", []) + phrases.get(language, [])
        self._phrases = [n for n in map(normalize, listed) if n]

    def matches(self, text: str) -> bool:
        n = normalize(text)
        for p in self._phrases:
            if n == p:
                return True
            # A multi-word phrase may carry a little extra text. A single word
            # counts only when it is the whole segment.
            if " " in p and p in n and len(n) <= len(p) + 12:
                return True
        return False
