"""Turns technical errors into a message key the interface can translate."""

from __future__ import annotations

from .audio import AudioError
from .engine import NoSpeechError


def message_key(error: BaseException) -> str:
    text = f"{type(error).__name__} {error}".lower()
    if isinstance(error, NoSpeechError):
        return "err_no_speech"
    if isinstance(error, AudioError):
        return "err_audio"
    if "application control policy" in text or getattr(error, "winerror", None) == 4551:
        return "err_smart_app_control"
    if "metadata_errors" in text:
        return "err_av"
    if "out of memory" in text:
        return "err_memory"
    if "localentrynotfound" in text or "offlinemode" in text or "outgoing traffic" in text:
        return "err_model_missing"
    return "err_generic"
