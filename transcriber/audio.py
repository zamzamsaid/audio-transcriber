"""Audio reading through the FFmpeg program bundled with imageio-ffmpeg."""

from __future__ import annotations

import atexit
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import imageio_ffmpeg
import numpy as np

SAMPLE_RATE = 16000
_PEAK_RATE = 4000
_tmp_dir: Path | None = None


class AudioError(RuntimeError):
    """The file has no readable audio."""


def temp_dir() -> Path:
    """One private folder per run of the app, deleted when the app closes."""
    global _tmp_dir
    if _tmp_dir is None or not _tmp_dir.is_dir():
        _tmp_dir = Path(tempfile.mkdtemp(prefix="audio-transcriber-"))
        atexit.register(shutil.rmtree, _tmp_dir, ignore_errors=True)
    return _tmp_dir


def remove_leftovers() -> None:
    """Delete audio left behind when the program was closed by force."""
    for folder in Path(tempfile.gettempdir()).glob("audio-transcriber-*"):
        try:
            if folder.is_dir() and time.time() - folder.stat().st_mtime > 3600:
                shutil.rmtree(folder, ignore_errors=True)
        except OSError:
            pass


def save_temp(data, suffix: str) -> str:
    """Copy an uploaded file object to a temporary file."""
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix, dir=temp_dir()) as out:
        data.seek(0)
        shutil.copyfileobj(data, out)
        return out.name


def remove_temp(path: str | None) -> None:
    if path:
        try:
            Path(path).unlink(missing_ok=True)
        except OSError:
            pass  # still open on Windows; the folder is removed on exit


def _command(src: str, start: float | None, end: float | None, *output: str) -> list[str]:
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-hide_banner", "-loglevel", "error"]
    if start:
        cmd += ["-ss", f"{start:.3f}"]
    if end is not None:
        cmd += ["-t", f"{max(0.0, end - (start or 0)):.3f}"]
    return cmd + ["-i", src, "-vn", *output]


def load_audio(src: str, start: float | None = None, end: float | None = None,
               level: bool = False) -> np.ndarray:
    """Decode to 16 kHz mono float32. level=True raises quiet recordings."""
    out = ["-af", "loudnorm=I=-16:TP=-1.5:LRA=11"] if level else []
    out += ["-f", "s16le", "-ac", "1", "-ar", str(SAMPLE_RATE), "-"]
    run = subprocess.run(_command(src, start, end, *out), capture_output=True)
    if run.returncode != 0 or not run.stdout:
        raise AudioError(run.stderr.decode("utf-8", "ignore").strip()[-500:])
    return np.frombuffer(run.stdout, np.int16).astype(np.float32) / 32768.0


def extract_clip(src: str, start: float, end: float) -> bytes:
    """A short piece of the recording as WAV, for playback."""
    out = ["-f", "wav", "-ac", "1", "-ar", str(SAMPLE_RATE), "pipe:1"]
    return subprocess.run(_command(src, start, end, *out), capture_output=True).stdout


def scan(src: str, bars: int = 120) -> tuple[float, list[float]]:
    """Duration in seconds and bar heights (0 to 1), read in small chunks."""
    cmd = _command(src, None, None, "-f", "s16le", "-ac", "1", "-ar", str(_PEAK_RATE), "-")
    block = _PEAK_RATE // 4
    peaks: list[float] = []
    samples = 0
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as proc:
        while chunk := proc.stdout.read(block * 2):
            data = np.frombuffer(chunk[: len(chunk) // 2 * 2], np.int16).astype(np.float32)
            samples += data.size
            peaks.append(float(np.abs(data).max(initial=0)))
    if not samples:
        raise AudioError("no audio stream")
    values = np.asarray(peaks)
    groups = np.array_split(values, min(bars, values.size))
    heights = np.array([g.mean() for g in groups])
    top = heights.max()
    if top > 0:
        heights = heights / top
    return samples / _PEAK_RATE, heights.round(3).tolist()
