"""Paths, settings and environment. Import this before any Hugging Face library."""

from __future__ import annotations

import json
import os
from pathlib import Path

from dotenv import load_dotenv, set_key

ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT / "config"
CONTENT_DIR = ROOT / "content"
LOCALES_DIR = ROOT / "locales"
DATA_DIR = Path(os.getenv("TRANSCRIBER_DATA_DIR") or ROOT / "data")
HISTORY_DIR = DATA_DIR / "history"
NOTICE_HIDDEN = DATA_DIR / "speaker-notice-hidden"
USER_PHRASES = DATA_DIR / "hallucinations.json"
ENV_FILE = ROOT / ".env"

load_dotenv(ENV_FILE, encoding="utf-8-sig")  # utf-8-sig drops a BOM added by Notepad

_models_dir = (os.getenv("MODELS_DIR") or "").strip()
if _models_dir:
    os.environ["HF_HOME"] = str(Path(_models_dir).expanduser())
elif (ROOT / "models").is_dir():
    os.environ.setdefault("HF_HOME", str(ROOT / "models"))

# The app itself never goes online. Models are downloaded only by download_models.py,
# which runs as a separate process after the user asks for it.
if os.getenv("TRANSCRIBER_ALLOW_DOWNLOAD") != "1":
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"

# Switch off usage statistics. pyannote.audio 4 sends the file duration and the
# number of speakers unless this is 0.
os.environ["PYANNOTE_METRICS_ENABLED"] = "0"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"


def load_settings() -> dict:
    return json.loads((CONFIG_DIR / "settings.json").read_text(encoding="utf-8"))


SETTINGS = load_settings()

# GitHub sets this in a codespace: a rented computer in the cloud, without a graphics card.
CLOUD = os.getenv("CODESPACES") == "true"
if CLOUD:
    SETTINGS["default_model"] = "small"

MODELS: dict = SETTINGS["models"]


def hf_token() -> str:
    raw = os.getenv("HF_TOKEN") or os.getenv("HUGGING_FACE_HUB_TOKEN") or ""
    return raw.strip().lstrip("\ufeff")


def save_hf_token(token: str) -> None:
    """Store the key in .env on this computer only."""
    ENV_FILE.touch(exist_ok=True)
    set_key(str(ENV_FILE), "HF_TOKEN", token.strip(), quote_mode="never")
    os.environ["HF_TOKEN"] = token.strip()
