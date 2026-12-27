"""Finds models on this computer, and loads them."""

from __future__ import annotations

import importlib.util
import os
import traceback
from pathlib import Path

import numpy as np

from .config import MODELS

DIARIZATION_REPO = "pyannote/speaker-diarization-3.1"
# pyannote.audio 4 also reads the "plda" files of community-1 when it loads 3.1.
DIARIZATION_FILES = {
    DIARIZATION_REPO: ["config.yaml"],
    "pyannote/segmentation-3.0": ["pytorch_model.bin"],
    "pyannote/wespeaker-voxceleb-resnet34-LM": ["pytorch_model.bin"],
    "pyannote/speaker-diarization-community-1": ["plda/plda.npz", "plda/xvec_transform.npz"],
}
GATED_REPOS = [r for r in DIARIZATION_FILES if "wespeaker" not in r]
_WHISPER_FILES = ["config.json", "model.bin", "tokenizer.json"]


def whisper_repo(name: str) -> str:
    return f"Systran/faster-whisper-{name}"


def _cached(repo: str, files: list[str]) -> bool:
    from huggingface_hub import try_to_load_from_cache

    return all(isinstance(try_to_load_from_cache(repo, f), str) for f in files)


def whisper_ready(name: str) -> bool:
    return name in MODELS and _cached(whisper_repo(name), _WHISPER_FILES)


def diarization_ready() -> bool:
    return all(_cached(repo, files) for repo, files in DIARIZATION_FILES.items())


def cache_bytes(repo: str) -> int:
    """Size of what has been downloaded so far, for the progress bar."""
    from huggingface_hub import constants

    folder = Path(constants.HF_HUB_CACHE) / f"models--{repo.replace('/', '--')}" / "blobs"
    total = 0
    if folder.is_dir():
        for f in folder.iterdir():
            try:
                total += f.stat().st_size
            except OSError:
                pass
    return total


def _expose_cuda_dlls() -> None:
    """On Windows, let ctranslate2 find cuDNN/cuBLAS installed by pip."""
    if os.name != "nt":
        return
    for package in ("nvidia.cudnn", "nvidia.cublas"):
        try:
            spec = importlib.util.find_spec(package)
        except (ImportError, ValueError):
            continue
        for location in (spec.submodule_search_locations or []) if spec else []:
            folder = Path(location) / "bin"
            if folder.is_dir():
                os.add_dll_directory(str(folder))


def gpu_detected() -> bool:
    """Quick look only. The real test is the trial run in load_whisper()."""
    try:
        import ctranslate2

        return ctranslate2.get_cuda_device_count() > 0
    except Exception:
        return False


def load_whisper(name: str):
    """Return (model, "cuda" or "cpu")."""
    from faster_whisper import WhisperModel

    _expose_cuda_dlls()
    try:
        import torch  # also puts torch's own CUDA files on the search path

        use_gpu = torch.cuda.is_available()
    except Exception:
        traceback.print_exc()
        use_gpu = False

    if use_gpu:
        try:
            model = WhisperModel(name, device="cuda", compute_type="int8_float16", local_files_only=True)
            # Missing CUDA files show up only on the first real call, so make one now
            # and fall back to the CPU here instead of failing in the middle of a job.
            segments, _ = model.transcribe(np.zeros(16000, dtype=np.float32), language="en")
            list(segments)
            return model, "cuda"
        except Exception:
            print("GPU trial failed, using the CPU instead:", flush=True)
            traceback.print_exc()

    threads = max(4, (os.cpu_count() or 4) // 2)
    model = WhisperModel(name, device="cpu", compute_type="int8", cpu_threads=threads,
                         local_files_only=True)
    return model, "cpu"


def load_diarization():
    """Load pyannote from the local cache, on the GPU when that works."""
    import torch
    from pyannote.audio import Pipeline

    pipeline = Pipeline.from_pretrained(DIARIZATION_REPO)
    if pipeline is None:
        raise RuntimeError("speaker model could not be loaded")
    if torch.cuda.is_available():
        try:
            pipeline.to(torch.device("cuda"))
        except Exception:
            print("Speaker identification stays on the CPU:", flush=True)
            traceback.print_exc()
            pipeline.to(torch.device("cpu"))
    return pipeline
