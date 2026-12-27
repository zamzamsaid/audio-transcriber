"""Interface text. Every string lives in locales/<language>.json."""

from __future__ import annotations

import json
from functools import lru_cache

from .config import CLOUD, LOCALES_DIR

LANGUAGES = ("ar", "en")


@lru_cache(maxsize=None)
def catalog(lang: str) -> dict:
    return json.loads((LOCALES_DIR / f"{lang}.json").read_text(encoding="utf-8"))


def translate(lang: str, key: str, **values) -> str:
    texts = catalog(lang)
    # Sentences such as "saved on your computer" have a second version for the cloud.
    text = texts.get(f"{key}_cloud", texts[key]) if CLOUD else texts[key]
    return text.format(**values) if values else text


def language_name(lang: str, code: str) -> str:
    """Readable name of a recording language; unknown codes are shown as they are."""
    return catalog(lang).get(f"lang_{code}", code)
