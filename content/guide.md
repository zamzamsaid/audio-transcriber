Audio Transcriber turns recordings into text. This page covers installation, everyday use, and speaker identification.

*Button names below are in English. To see the same names in the app, switch the interface with the language button at the top.*

### 1. Requirements

These are for installing on your computer. To run the app in your browser instead, you need only a GitHub account: see **Option B** in section 2.

| Item | Needed | Details |
|---|---|---|
| Operating system | Yes | Windows 10 or 11, macOS 14 or later (Apple silicon), or Linux |
| Python | Yes | Version 3.11, 3.12 or 3.13, 64-bit |
| Memory | Yes | 8 GB or more recommended |
| Disk space | Yes | Several GB for the program, plus 0.5 to 3.1 GB for each model |
| Internet | Setup only | To install the program and download models |
| NVIDIA graphics card | Optional | Makes transcription much faster |
| Hugging Face key | Optional | Only for speaker identification |

### 2. Start the program

Already reading this inside the app? Skip to section 3.

#### Option A: On your computer

Best for regular use and for long or confidential recordings. Your audio never leaves your computer.

**Windows**

1. Install Python from [python.org](https://www.python.org/downloads/). On the first screen of the installer, tick **Add Python to PATH**.
2. On the GitHub page of this project, press **Code**, then **Download ZIP**.
3. Right-click the ZIP file and choose **Extract All**.
4. Open the extracted folder and double-click `install.bat`. Wait until it says **Done**. This can take several minutes.
5. Double-click `run.bat`. The app opens in your browser at `http://localhost:8501`.

**macOS and Linux**

1. Install Python 3.11, 3.12 or 3.13.
2. Download the project and extract it.
3. Open a terminal in the project folder and run:

```
bash install.sh
bash run.sh
```

Keep the terminal window open while you use the app. Close it to stop the app. Next time, only run `run.bat` or `bash run.sh`.

#### Option B: In your browser

Best for a quick try with a short recording. **Your audio is uploaded to your private codespace on GitHub**, and transcription is slower.

1. Sign in to GitHub and open the page of this project.
2. Press **Code**, open the **Codespaces** tab, and press **Create codespace on main**.
3. Wait while it is prepared. The first time can take 10 minutes or more.
4. The app opens in a new tab with the `small` model ready.
5. When you finish, export your text, then stop or delete the codespace at [github.com/codespaces](https://github.com/codespaces). It uses your free monthly hours while it runs.

### 3. Download a model

Do this once for each model you want to use.

1. In the settings panel, open **More settings**, then **Speech recognition model**, and choose one:

| Model | Download | Best for |
|---|---|---|
| `small` | 0.5 GB | Quick drafts, or computers without a graphics card |
| `medium` | 1.5 GB | A balance of speed and accuracy |
| `large-v3` | 3.1 GB | The best accuracy, and the slowest |

2. Press **Download model** and keep the page open until it finishes.

After this, the model works without internet.

### 4. Transcribe a recording

1. Set the two languages:
   - **Recording language** is the language spoken in the audio. Keep **Auto** if you are not sure.
   - **Text language** is the language of the result. Keep **Same as the recording** for an exact transcript. Choose English or Arabic to get a translation. Translation into Arabic is experimental.
2. Press **Upload file** and choose an MP3, WAV, M4A or MP4 file. Or press **Record audio** and use the microphone.
3. To transcribe only a part, move the two ends of the range slider.
4. Press **Start transcribing**. To stop, press **Cancel**.
5. Check the text. Press **Listen** next to a line to hear it.
6. Press **Export TXT** to save the result.

Always check names, numbers and dates against the recording. The model can get them wrong.

**For better results**

- Quiet recording: turn on **More settings → Raise quiet audio**.
- Unusual names or terms: type them in **More settings → Expected words**.
- Invented sentences during silence: keep **More settings → Clean up text** on, and add new phrases under **Excluded phrases**.

### 5. Identify speakers (optional)

This shows who said what. It needs a free Hugging Face key.

**What is the key?** Hugging Face is the website that hosts the speaker models. The key, also called an access token, is a line of text that starts with `hf_`. It shows the website that your account accepted the terms of the models. You need it only to download them.

#### Step 1: Create an account

Sign up at [huggingface.co/join](https://huggingface.co/join) and confirm your email.

#### Step 2: Accept the model terms

While signed in, open each page below and accept its terms. **All three are required.**

- [speaker-diarization-3.1](https://huggingface.co/pyannote/speaker-diarization-3.1)
- [segmentation-3.0](https://huggingface.co/pyannote/segmentation-3.0)
- [speaker-diarization-community-1](https://huggingface.co/pyannote/speaker-diarization-community-1)

#### Step 3: Create the key

1. Open [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens).
2. Create a new token and choose the type **Read**.
3. Copy the token. It starts with `hf_`.

#### Step 4: Add the key to the app

1. In the settings panel, press **Set up** next to **Identify speakers**.
2. Paste the key and press **Save key**.

#### Step 5: Download the speaker model

1. In the same window, press **Download speaker model**.
2. When it finishes, turn on **Identify speakers**.
3. Set the minimum and maximum number of speakers. If you know the number, turn on **I know the exact number**.

**If the download is refused:** check that you accepted the terms on all three pages, using the same account that created the key.

After transcribing, type each person's name under **Name the speakers**.

**Keep the key private.** It works like a password. Do not send it to anyone, and never upload the `.env` file to GitHub.

### 6. Your data

- **Audio** is not kept. On your computer (Option A) it never leaves it. In the browser (Option B) it is uploaded to your codespace. The temporary copy is deleted when you remove the file or close the app. After a sudden shutdown, it is deleted at a later start.
- **Transcripts** are saved in the `data` folder inside the program folder. Delete them from the **History** page.
- **The key** is saved only in the `.env` file inside the program folder.

### 7. Common problems

| Problem | Solution |
|---|---|
| The download was refused | Check the key, and that the same account accepted all three pages in section 5 |
| Transcription is very slow | Choose a smaller model or a shorter part. Without an NVIDIA card, long files take a long time |
| Not enough memory | Choose a smaller model and close other programs |
| No speech was found | Check the range, then turn on **Raise quiet audio** |
| Windows blocked a file | See Troubleshooting in `README.md` |
| Any other error | The full message is in the terminal window |
