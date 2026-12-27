import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
# Never touch the real history or models while testing.
os.environ["TRANSCRIBER_DATA_DIR"] = tempfile.mkdtemp(prefix="transcriber-test-")
os.environ["HF_HOME"] = tempfile.mkdtemp(prefix="transcriber-test-hf-")
os.environ["HF_TOKEN"] = ""

import numpy as np  # noqa: E402
import pytest  # noqa: E402


@pytest.fixture
def wav(tmp_path):
    """30 seconds: 10 of silence, then 20 of a tone."""
    import wave

    t = np.arange(16000 * 30) / 16000
    data = np.where(t < 10, 0, np.sin(2 * np.pi * 220 * t) * 0.5)
    path = tmp_path / "sample.wav"
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1), f.setsampwidth(2), f.setframerate(16000)
        f.writeframes((data * 32767).astype(np.int16).tobytes())
    return str(path)


@pytest.fixture
def phrases():
    return json.loads((ROOT / "config" / "hallucinations.json").read_text(encoding="utf-8"))
