# Third-party software and models

This repository contains none of the items below. The installer and the app download them to the user's computer, each under its own license.

## Libraries

| Library | License |
|---|---|
| Streamlit, huggingface-hub | Apache-2.0 |
| faster-whisper, CTranslate2, pyannote.audio, ONNX Runtime | MIT |
| PyTorch, torchaudio, torchcodec, NumPy, PyAV, python-dotenv | BSD-3-Clause (NumPy includes parts under other permissive licenses) |
| imageio-ffmpeg | BSD-2-Clause |
| FFmpeg program inside imageio-ffmpeg, and FFmpeg libraries inside PyAV | LGPL or GPL, depending on the build |
| NVIDIA CUDA files installed with the CUDA build of PyTorch | NVIDIA proprietary license |

## Models

| Model | License | Terms to accept on Hugging Face |
|---|---|---|
| Systran/faster-whisper-small, -medium, -large-v3 | MIT | No |
| pyannote/speaker-diarization-3.1 | MIT | Yes |
| pyannote/segmentation-3.0 | MIT | Yes |
| pyannote/speaker-diarization-community-1 | CC-BY-4.0 (attribution required) | Yes |
| pyannote/wespeaker-voxceleb-resnet34-LM | CC-BY-4.0 (attribution required) | No |

Speaker identification uses models by [pyannote](https://huggingface.co/pyannote) and [WeSpeaker](https://github.com/wenet-e2e/wespeaker). Speech recognition uses [Whisper](https://github.com/openai/whisper) by OpenAI, converted by [SYSTRAN](https://github.com/SYSTRAN/faster-whisper).

This table is a summary, not legal advice. If you bundle any of these files with the app, for example in a ready-made installer, check their licenses first. FFmpeg and the NVIDIA files need the most care.
