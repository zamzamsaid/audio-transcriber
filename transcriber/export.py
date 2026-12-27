"""Time formatting and the TXT export."""

from __future__ import annotations

from .i18n import language_name, translate


def fmt_time(seconds: float) -> str:
    total = max(0, int(seconds))
    h, m, s = total // 3600, total % 3600 // 60, total % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def speaker_name(entry: dict, speaker: str, ui: str) -> str:
    """The name the user typed, or "Speaker 1", "Speaker 2", ..."""
    typed = entry.get("names", {}).get(speaker, "").strip()
    if typed:
        return typed
    speakers = entry.get("speakers", [])
    number = speakers.index(speaker) + 1 if speaker in speakers else 1
    return translate(ui, "speaker_n", n=number)


def segment_text(segment: dict, ui: str) -> str:
    return translate(ui, "unclear") if segment.get("unclear") else segment["text"]


def build_txt(entry: dict, ui: str) -> str:
    lines = [
        entry["filename"],
        f"{translate(ui, 'txt_date')}: {entry['date']}",
        f"{translate(ui, 'txt_range')}: {fmt_time(entry['start'])} - {fmt_time(entry['end'])}",
        f"{translate(ui, 'txt_language')}: {language_name(ui, entry['language'])}",
        *([f"{translate(ui, 'recording_language')}: {language_name(ui, entry['spoken_language'])}"]
          if entry.get("spoken_language", entry["language"]) != entry["language"] else []),
        f"{translate(ui, 'model')}: {entry['model']}",
        "",
    ]
    for seg in entry["segments"]:
        head = f"[{fmt_time(seg['start'])} - {fmt_time(seg['end'])}]"
        if entry["speakers"]:
            head += f" {speaker_name(entry, seg['speaker'], ui)}"
        lines += [head, segment_text(seg, ui), ""]
    return "\n".join(lines)
