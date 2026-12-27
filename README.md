# Audio Transcriber

[العربية](README.ar.md)

**Turn meetings and voice recordings into text, with speaker names and times, on your own computer.**

![New transcript](docs/screenshots/new-en.png)

## About

Audio Transcriber is a complete transcription system, designed to produce written records of meetings, interviews and voice notes. It takes a recording, converts it to text, and lets you review the result, listen to it line by line, and export it.

It supports Arabic and English equally, in both the recordings and the interface. Many transcription services require uploading the audio. This one can run entirely on your computer, so private recordings stay private.

**What the project solves**

| Problem | Solution |
|---|---|
| Recordings are too sensitive to upload | Runs locally, and works offline after setup |
| The text does not show who spoke | Optional speaker identification, with names you can edit |
| Whisper invents phrases during silence | A filter for each language, with a list you can edit. Removed phrases stay visible for review |
| Not every computer has a usable graphics card | Tests the GPU before each model is used, and falls back to the processor |
| Arabic interfaces are often an afterthought | Right-to-left layout and all texts designed for both languages |

**Built with** Python, Streamlit, [faster-whisper](https://github.com/SYSTRAN/faster-whisper) for speech recognition, [pyannote.audio](https://github.com/pyannote/pyannote-audio) for speaker identification, PyTorch and FFmpeg.

## Choose how to use it

| | Option A: On your computer | Option B: In your browser |
|---|---|---|
| **Best for** | Regular use, long or confidential recordings | A quick try with a short recording |
| **You need** | Python, and a few GB of free space | A GitHub account |
| **Your audio** | Never leaves your computer | Is uploaded to your private codespace on GitHub |
| **Internet** | Only for setup | Always |
| **Speed** | Depends on your computer. Fast with an NVIDIA card | Slow, no graphics card |
| **Cost** | Free | Free up to a [monthly limit](https://docs.github.com/en/billing/concepts/product-billing/github-codespaces) on your GitHub account |
| **Start** | [Install it](#option-a-install-on-your-computer) | [Open it](#option-b-run-in-your-browser) |

## Features

- Upload a file (MP3, WAV, M4A, MP4) or record in the browser
- Transcribe the whole file or only a part of it
- Keep the text in the language of the recording, or translate it into English. Translation into Arabic is experimental
- Separate the text by speaker, with times, and name each speaker (optional)
- Listen to any segment while you review it
- Remove phrases the model invents during silence, with a list you can edit
- Keep a history, and export to TXT
- Use an NVIDIA graphics card when it works, otherwise the processor
- Switch the interface between Arabic and English

![Result](docs/screenshots/result-en.png)

*The text in the screenshots is an example.*

## Privacy

**Option A: your audio never leaves your computer.** The app listens only on `localhost`, and has no server of its own.

**Option B: your audio is uploaded to GitHub's cloud.** It is processed in your own codespace, which is private to your GitHub account. Do not use it for confidential recordings.

In both options:

- The app goes online for one thing: downloading a model, when you press the download button. This is done by `download_models.py`.
- Usage statistics in Streamlit, Hugging Face and pyannote.audio are switched off. pyannote.audio would otherwise send the length of each file and the number of speakers.
- Transcripts are saved in the `data` folder, on your computer or in your codespace. Delete them from the History page, or set `"save_history": false` in `config/settings.json`.
- Audio is not kept. The temporary copy is deleted when you remove the file or close the app.

## Option A: Install on your computer

### Requirements

- Windows 10/11, macOS 14 or later with Apple silicon, or Linux
- Python 3.11, 3.12 or 3.13 (64-bit)
- 8 GB of memory or more recommended
- Several GB of free disk space for the program, plus 0.5 GB (small), 1.5 GB (medium) or 3.1 GB (large-v3) per model
- Optional: an NVIDIA graphics card with a recent driver

### Steps

1. Install Python 3.11, 3.12 or 3.13 from [python.org](https://www.python.org/downloads/). On Windows, tick **Add Python to PATH**.
2. On this page press **Code → Download ZIP**, then extract the file.
3. Install, in the extracted folder:
   - **Windows:** double-click `install.bat` and wait for **Done**.
   - **macOS and Linux:** run `bash install.sh` in a terminal.
4. Start the app with `run.bat` or `bash run.sh`. It opens at http://localhost:8501.
5. The first time, choose a model under **More settings** and press **Download model**.

Keep the terminal window open while you use the app, and close it to stop. The **Guide** page in the app explains every step, and you can also [read it here](content/guide.md).

### Which build of torch?

The installer checks for an NVIDIA card and chooses. To choose yourself, add one word, for example `install.bat cu126`:

| Your computer | Build |
|---|---|
| No NVIDIA card | `cpu` |
| RTX 20, 30, 40 or 50 series, GTX 16 series | `cu128` (RTX 50 cards need it) |
| GTX 900 or 10 series | `cu126` (PyTorch 2.8 dropped these cards from cu128) |

On a Mac the word is ignored, and the app uses the processor.

To check: `.venv\Scripts\python -c "import torch; print(torch.__version__, torch.cuda.is_available())"`

## Option B: Run in your browser

GitHub Codespaces runs the app on a computer in the cloud. You install nothing.

1. Sign in to [GitHub](https://github.com).
2. At the top of this page, press **Code**, open the **Codespaces** tab, and press **Create codespace on main**.
3. Wait while it is prepared. The first time can take 10 minutes or more. Keep the page open.
4. The app opens in a new tab. If it does not, allow pop-ups, or open the **Ports** tab and press the link next to port 8501.
5. Upload a short recording and press **Start transcribing**. The `small` model is already selected.

**When you finish**

- Export your text. Then stop or delete the codespace at [github.com/codespaces](https://github.com/codespaces), because a running codespace uses your free hours and a stopped one still uses storage.
- To use it again, open the same codespace from that page. It starts much faster than the first time.
- Deleting the codespace deletes its transcripts and any key saved in it.

By default, GitHub stops a codespace after 30 minutes without activity, and deletes it after 30 days without use. Long recordings are better on your computer.

## Speaker identification (optional)

This shows who said what. It needs a free Hugging Face key, which you set up once. Everything else works without it.

**What is the key?** Hugging Face is the website that hosts the speaker models. The key, also called an access token, shows the website that your account accepted the terms of the models. You need it only to download them.

### Step 1: Create an account

Sign up at [huggingface.co/join](https://huggingface.co/join) and confirm your email.

### Step 2: Accept the model terms

While signed in, open each page below and accept its terms. **All three are required.**

- [speaker-diarization-3.1](https://huggingface.co/pyannote/speaker-diarization-3.1)
- [segmentation-3.0](https://huggingface.co/pyannote/segmentation-3.0)
- [speaker-diarization-community-1](https://huggingface.co/pyannote/speaker-diarization-community-1)

### Step 3: Create the key

1. Open [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens).
2. Create a new token and choose the type **Read**.
3. Copy the token. It starts with `hf_`.

### Step 4: Add the key to the app

1. Open the app. In the settings panel, press **Set up** next to **Identify speakers**.
2. Paste the key into **Hugging Face key**.
3. Press **Save key**.

The key is saved in the `.env` file, on your computer or in your codespace. You can also write it there yourself: `HF_TOKEN=hf_...`

### Step 5: Download the speaker model

1. In the same window, press **Download speaker model**.
2. When it finishes, turn on **Identify speakers**.

**If the download is refused:** check that you accepted the terms on all three pages, using the same account that created the key.

**Keep your key private.** It works like a password. Do not share it, and never upload `.env` to GitHub.

## Settings

| File | Contents |
|---|---|
| `config/settings.json` | Default languages and model, history, confidence threshold |
| `config/hallucinations.json` | Phrases to remove, for each recording language. `common` applies to all |
| `locales/ar.json`, `locales/en.json` | All interface text |
| `content/guide.md` | The Guide page |

Phrases edited in the app are saved in `data/hallucinations.json`, and replace the shipped list.

To download models without the app: `python download_models.py large-v3 --speakers` (use the Python in `.venv`).

## Troubleshooting

| Problem | What to do |
|---|---|
| `Application Control policy has blocked this file` | Windows 11 Smart App Control blocked a file of torch. Windows has no exception for a single app. You can turn it off in **Windows Security → App & browser control → Smart App Control**. This lowers the protection of the whole computer, and on some versions of Windows it cannot be turned on again without resetting Windows. On a work computer, ask the IT department |
| `open() got an unexpected keyword argument 'metadata_errors'` | A new version of `av` was installed. Run the installer again, or `pip install av==16.0.1` |
| Access refused while downloading the speaker model (401 or 403) | Check that the key is correct, and that the same account accepted the terms on **all three** pages |
| The graphics card is not used | See the check above. If it prints `+cpu` or `False`, update the NVIDIA driver and run `install.bat cu128`. The terminal window shows why the GPU trial failed |
| `no kernel image is available` or `not compatible with the current PyTorch` | Wrong build of torch for the card. See the table above |
| The codespace page is blank, or shows error 502 | Wait a minute and reload. If the app has stopped, run `bash .devcontainer/start.sh` in the terminal of the codespace |
| Not enough memory | Choose a smaller model, or a shorter part of the file |
| Python was not found | Install it from [python.org](https://www.python.org/downloads/) and tick **Add Python to PATH** |
| Anything else | The full error is in the terminal window. Remove names and paths before you post it |

## For developers

```
app.py                 Interface (Streamlit)
download_models.py     The only part that goes online
.devcontainer/         Setup for GitHub Codespaces
transcriber/           Audio, models, transcription, filter, history, export
locales/               Interface text in both languages
content/               The Guide page
config/                Settings and phrase lists
tests/                 pip install -r requirements-dev.txt, then: python -m pytest
```

The colors and right-to-left layout depend on Streamlit's page structure. Test the interface again after upgrading Streamlit.

## Limits

Whisper can mishear names, numbers and dialects, and speaker separation is less accurate when people talk over each other. Review the text before relying on it. Get people's consent before recording them.

## License

[MIT](LICENSE). Libraries and models have their own licenses: see [THIRD_PARTY.md](THIRD_PARTY.md).
