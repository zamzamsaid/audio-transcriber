"""The transcription job. No interface code here, so it can be tested alone."""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from typing import Callable

import numpy as np

from .audio import SAMPLE_RATE, load_audio
from .config import MODELS, SETTINGS
from .filters import HallucinationFilter

VAD = {"min_silence_duration_ms": 500, "speech_pad_ms": 200, "min_speech_duration_ms": 250}


class NoSpeechError(RuntimeError):
    pass


@dataclass
class Options:
    model: str
    language: str = "auto"          # spoken language: "auto" or a Whisper code such as "ar"
    output: str = "same"            # language of the text: "same", "en" or "ar"
    start: float = 0.0
    end: float | None = None        # None = to the end of the file
    diarize: bool = False
    min_speakers: int = 1
    max_speakers: int = 5
    level_audio: bool = False
    hint: str = ""
    use_filter: bool = True
    phrases: dict = field(default_factory=dict)

    def __post_init__(self):
        if self.diarize and self.min_speakers > self.max_speakers:
            raise ValueError("min_speakers is higher than max_speakers")


def merge_turns(turns: list[tuple[float, float, str]]) -> list[tuple[float, float, str]]:
    """Drop very short turns and join turns of one speaker that nearly touch."""
    merged: list[list] = []
    for start, end, speaker in turns:
        if end - start < SETTINGS["min_turn_seconds"]:
            continue
        if merged and merged[-1][2] == speaker and start - merged[-1][1] <= SETTINGS["merge_gap_seconds"]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end, speaker])
    return [tuple(t) for t in merged]


def find_turns(pipeline, audio: np.ndarray, options: Options) -> list[tuple[float, float, str]]:
    import torch

    raw = pipeline(
        {"waveform": torch.from_numpy(audio).unsqueeze(0), "sample_rate": SAMPLE_RATE},
        min_speakers=int(options.min_speakers),
        max_speakers=int(options.max_speakers),
    )
    annotation = getattr(raw, "speaker_diarization", raw)  # pyannote 4 wraps the result
    return merge_turns([(t.start, t.end, s) for t, _, s in annotation.itertracks(yield_label=True)])


def run(
    source: str,
    filename: str,
    options: Options,
    get_whisper: Callable,
    get_diarization: Callable,
    on_progress: Callable[[str, float], None] = lambda stage, share: None,
) -> dict:
    """Transcribe and return a history entry.

    Stages reported to on_progress: "read", "speakers", "load", "text".
    Times in the result are measured from the start of the original file.
    """
    began = time.time()
    on_progress("read", 0.0)
    audio = load_audio(source, options.start, options.end, options.level_audio)
    seconds = audio.size / SAMPLE_RATE

    if options.diarize:
        on_progress("speakers", 0.0)
        turns = find_turns(get_diarization(), audio, options)
        if not turns:
            raise NoSpeechError
    else:
        turns = [(0.0, seconds, "")]

    on_progress("load", 0.0)
    model, device = get_whisper(options.model)

    # Decide once for the whole recording: short turns are too little to go by.
    heard, certainty = model.detect_language(audio, vad_filter=True, language_detection_segments=4)[:2]
    detected = options.language == "auto"
    spoken = heard if detected else options.language
    # Whisper does not fail when it is told the wrong language. It writes a poor
    # translation instead, so tell the user.
    mismatch = heard if not detected and heard != spoken and certainty >= 0.8 else None

    language = spoken if options.output == "same" else options.output
    translated = language != spoken
    # Whisper is trained to translate into English only. Arabic is reached by asking
    # for an Arabic transcript of foreign speech, which works but is less reliable.
    task = "translate" if translated and language == "en" else "transcribe"

    params = dict(
        language=spoken if task == "translate" else language,
        task=task,
        initial_prompt=options.hint.strip() or None,
        beam_size=MODELS[options.model]["beam_size"],
        temperature=0.0,
        condition_on_previous_text=False,
        no_speech_threshold=0.6,
        compression_ratio_threshold=2.4,
        log_prob_threshold=-1.0,
        vad_filter=True,
        vad_parameters=VAD,
    )
    if not options.diarize and not translated:  # word times need text in the spoken language
        params.update(word_timestamps=True, hallucination_silence_threshold=2.0)

    phrases = HallucinationFilter(options.phrases, language)
    segments: list[dict] = []
    removed: list[dict] = []
    scores: list[float] = []

    on_progress("text", 0.0)
    for t_start, t_end, speaker in turns:
        piece = audio[int(t_start * SAMPLE_RATE): int(t_end * SAMPLE_RATE)]
        found, _ = model.transcribe(piece, **params)
        for s in found:
            on_progress("text", min(1.0, (t_start + s.end) / seconds))
            text = s.text.strip()
            if not text:
                continue
            start = options.start + t_start + s.start
            end = options.start + t_start + s.end
            if options.use_filter and phrases.matches(text):
                removed.append({"start": start, "end": end, "text": text})
                continue
            scores.append(s.avg_logprob)
            unclear = s.avg_logprob < SETTINGS["min_avg_logprob"]
            if unclear:
                text = ""  # mark it instead of showing invented text
            last = segments[-1] if segments else None
            if last and (last["text"], last["unclear"], last["speaker"]) == (text, unclear, speaker):
                last["end"] = end
                continue
            segments.append({"start": start, "end": end, "text": text,
                             "unclear": unclear, "speaker": speaker})
        on_progress("text", min(1.0, t_end / seconds))

    if not segments and not removed:
        raise NoSpeechError

    speakers = list(dict.fromkeys(s["speaker"] for s in segments)) if options.diarize else []
    return {
        "id": time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:4],
        "filename": filename,
        "date": time.strftime("%Y-%m-%d %H:%M"),
        "start": options.start,
        "end": options.start + seconds,
        "language": language,
        "spoken_language": spoken,
        "language_detected": detected,
        "language_mismatch": mismatch,
        "model": options.model,
        "device": device,
        "elapsed": round(time.time() - began, 1),
        "confidence": round(float(np.exp(np.mean(scores))) * 100) if scores else None,
        "speakers": speakers,   # in order of first appearance
        "names": {},
        "segments": segments,
        "removed": removed,
    }
