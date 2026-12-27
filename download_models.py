"""Downloads models from Hugging Face. This is the only part that goes online.

    python download_models.py small
    python download_models.py large-v3 --speakers
    python download_models.py --speakers

Exit codes: 0 done, 3 key missing or model terms not accepted, 4 other failure.
"""

from __future__ import annotations

import argparse
import os
import sys

os.environ["TRANSCRIBER_ALLOW_DOWNLOAD"] = "1"
for _name in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE"):
    os.environ.pop(_name, None)

from transcriber.config import MODELS, hf_token  # noqa: E402
from transcriber.models import DIARIZATION_FILES, GATED_REPOS, whisper_repo  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Download models for offline use.")
    parser.add_argument("models", nargs="*", metavar="MODEL", help=" | ".join(MODELS))
    parser.add_argument("--speakers", action="store_true", help="speaker identification models")
    args = parser.parse_args()
    unknown = [m for m in args.models if m not in MODELS]
    if unknown or not (args.models or args.speakers):
        parser.error(f"choose from: {', '.join(MODELS)} and/or --speakers")

    from huggingface_hub import hf_hub_download, snapshot_download
    from huggingface_hub.errors import GatedRepoError, HfHubHTTPError

    token = hf_token()
    repo = ""
    try:
        for name in args.models:
            repo = whisper_repo(name)
            print(f"Downloading {repo} ...", flush=True)
            snapshot_download(repo, token=False, allow_patterns=[
                "config.json", "preprocessor_config.json", "model.bin", "tokenizer.json", "vocabulary.*"])
        if args.speakers:
            if not token:
                print("HF_TOKEN is missing. Add it to .env.", file=sys.stderr)
                return 3
            for repo, files in DIARIZATION_FILES.items():
                print(f"Downloading {repo} ...", flush=True)
                for file in files:
                    hf_hub_download(repo, file, token=token)
    except GatedRepoError:
        print(f"No access to {repo}. Accept the terms of these models, then try again:", file=sys.stderr)
        for gated in GATED_REPOS:
            print(f"  https://huggingface.co/{gated}", file=sys.stderr)
        return 3
    except HfHubHTTPError as error:
        print(error, file=sys.stderr)
        return 3 if getattr(error.response, "status_code", None) in (401, 403) else 4
    except Exception as error:
        print(f"{type(error).__name__}: {error}", file=sys.stderr)
        return 4
    print("Done. The app can now work without internet.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
