"""Past transcripts, stored as JSON files in data/history. Audio is never stored."""

from __future__ import annotations

import json
import re
from pathlib import Path

from .config import HISTORY_DIR, SETTINGS

_FIELDS = {"id", "filename", "date", "start", "end", "language", "model", "speakers", "segments"}


def _path(entry_id: str) -> Path:
    if not re.fullmatch(r"[0-9A-Za-z-]+", entry_id):
        raise ValueError("invalid history id")
    return HISTORY_DIR / f"{entry_id}.json"


def save(entry: dict) -> None:
    HISTORY_DIR.mkdir(parents=True, exist_ok=True)
    _path(entry["id"]).write_text(json.dumps(entry, ensure_ascii=False, indent=2), encoding="utf-8")
    for old in sorted(HISTORY_DIR.glob("*.json"), reverse=True)[SETTINGS["history_max"]:]:
        old.unlink(missing_ok=True)


def exists(entry_id: str) -> bool:
    return _path(entry_id).exists()


def load_all() -> list[dict]:
    """Newest first. Damaged files are skipped."""
    entries = []
    for file in sorted(HISTORY_DIR.glob("*.json"), reverse=True):
        try:
            entry = json.loads(file.read_text(encoding="utf-8"))
            if _FIELDS <= entry.keys() and entry["id"] == file.stem:
                entries.append(entry)
        except (OSError, ValueError, AttributeError):
            continue
    return entries


def delete(entry_id: str) -> None:
    _path(entry_id).unlink(missing_ok=True)
