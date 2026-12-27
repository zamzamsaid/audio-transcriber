import re
from types import SimpleNamespace

import pytest

from transcriber import audio, engine, errors, export, filters, history
from transcriber.config import LOCALES_DIR, ROOT


def seg(start, end, text, logprob=-0.2):
    return SimpleNamespace(start=start, end=end, text=text, avg_logprob=logprob)


class FakeWhisper:
    def __init__(self, *answers):
        self.answers, self.calls = list(answers), []

    def transcribe(self, samples, **params):
        self.calls.append((len(samples) / 16000, params))
        return iter(self.answers.pop(0) if self.answers else []), None

    def detect_language(self, samples, **params):
        return "en", 0.9, []


class FakePipeline:
    def __init__(self, *turns):
        self.turns = turns

    def __call__(self, file, min_speakers, max_speakers):
        turns = [(SimpleNamespace(start=a, end=b), None, s) for a, b, s in self.turns]
        inner = SimpleNamespace(itertracks=lambda yield_label: iter(turns))
        return SimpleNamespace(speaker_diarization=inner)


def run(wav, fake, pipeline=None, **options):
    options.setdefault("model", "small")
    return engine.run(wav, "a.wav", engine.Options(**options), lambda name: (fake, "cpu"), lambda: pipeline)


def test_times_count_from_the_start_of_the_file(wav):
    entry = run(wav, FakeWhisper([seg(1, 2, "hello")]), start=12, end=20)
    assert entry["segments"][0]["start"] == 13
    assert (entry["start"], entry["end"]) == (12, 20)


@pytest.mark.parametrize("language,sent", [("ar", "ar"), ("en", "en"), ("auto", "en")])
def test_recording_language(wav, language, sent):
    fake = FakeWhisper([seg(0, 1, "hi")])
    entry = run(wav, fake, language=language)
    assert fake.calls[0][1]["language"] == sent == entry["language"]
    assert entry["language_detected"] is (language == "auto")


def test_filter_removes_and_reports(wav, phrases):
    answer = [seg(0, 1, "مرحبا"), seg(1, 2, "اشتركوا في القناة!")]
    entry = run(wav, FakeWhisper(answer), language="ar", phrases=phrases)
    assert [s["text"] for s in entry["segments"]] == ["مرحبا"]
    assert [r["text"] for r in entry["removed"]] == ["اشتركوا في القناة!"]
    kept = run(wav, FakeWhisper(answer), language="ar", phrases=phrases, use_filter=False)
    assert len(kept["segments"]) == 2


def test_unsure_text_is_marked_and_repeats_are_joined(wav):
    entry = run(wav, FakeWhisper([seg(0, 1, "a"), seg(1, 2, "a"), seg(2, 3, "invented", -1.5)]))
    assert [(s["text"], s["unclear"]) for s in entry["segments"]] == [("a", False), ("", True)]
    assert entry["segments"][0]["end"] == 2
    assert "invented" not in export.build_txt(entry, "en")


def test_speakers(wav):
    pipeline = FakePipeline((0, 0.2, "SPEAKER_00"), (1, 4, "SPEAKER_01"), (4.5, 6, "SPEAKER_01"),
                            (8, 12, "SPEAKER_00"))
    fake = FakeWhisper([seg(0, 1, "one")], [seg(0, 1, "two")])
    entry = run(wav, fake, pipeline, diarize=True)
    assert [c[0] for c in fake.calls] == [5, 4]          # short turn dropped, close turns joined
    assert entry["speakers"] == ["SPEAKER_01", "SPEAKER_00"]  # order of appearance
    assert export.speaker_name(entry, "SPEAKER_01", "en") == "Speaker 1"
    entry["names"]["SPEAKER_01"] = "Sara"
    assert "Sara" in export.build_txt(entry, "en")


def test_errors(wav, tmp_path):
    with pytest.raises(ValueError):
        engine.Options(model="small", diarize=True, min_speakers=3, max_speakers=2)
    with pytest.raises(engine.NoSpeechError):
        run(wav, FakeWhisper([]))
    broken = tmp_path / "broken.mp3"
    broken.write_bytes(b"not audio")
    for call in (audio.scan, audio.load_audio):
        with pytest.raises(audio.AudioError) as caught:
            call(str(broken))
        assert errors.message_key(caught.value) == "err_audio"
    blocked = OSError("An Application Control policy has blocked this file")
    assert errors.message_key(blocked) == "err_smart_app_control"


def test_audio(wav):
    seconds, peaks = audio.scan(wav)
    assert abs(seconds - 30) < 0.1 and len(peaks) == 120
    assert max(peaks[:35]) < 0.05 < min(peaks[45:])
    assert audio.load_audio(wav, 5, 8).size == 48000
    assert audio.extract_clip(wav, 11, 12)[:4] == b"RIFF"


def test_filter_matching(phrases):
    f = filters.HallucinationFilter(phrases, "ar")
    assert f.matches("شُكراً للمشاهدة.") and f.matches("ترجمة")
    assert not f.matches("أحتاج ترجمة هذا العقد قبل نهاية الأسبوع")
    assert not filters.HallucinationFilter(phrases, "en").matches("ترجمة")


def test_history(wav):
    entry = run(wav, FakeWhisper([seg(0, 1, "x")]))
    history.save(entry)
    assert history.load_all() == [entry]
    with pytest.raises(ValueError):
        history.delete("../../secret")
    history.delete(entry["id"])
    assert history.load_all() == []


def test_both_languages_have_the_same_texts():
    import json

    ar, en = (json.loads((LOCALES_DIR / f"{x}.json").read_text(encoding="utf-8")) for x in ("ar", "en"))
    assert ar.keys() == en.keys()
    for key in ar:
        assert set(re.findall(r"{(\w+)}", ar[key])) == set(re.findall(r"{(\w+)}", en[key])), key


def test_no_arabic_text_or_web_addresses_in_the_interface_code():
    for file in [ROOT / "app.py", ROOT / "transcriber" / "styles.py"]:
        code = file.read_text(encoding="utf-8")
        assert not re.search("[\u0600-\u06ff]", code), file
        addresses = set(re.findall(r"https?://[^\s\"\'<]+", code)) - {"http://www.w3.org/2000/svg", "https://huggingface.co"}
        assert not addresses and ":material/" not in code, file  # Streamlit fetches those icons online


def test_installed_av_accepts_what_faster_whisper_sends(wav):
    from faster_whisper.audio import decode_audio

    assert decode_audio(wav).size > 0


def test_cloud_version_says_that_audio_is_uploaded(monkeypatch):
    from transcriber import i18n

    assert "never leaves" in i18n.translate("en", "privacy")
    monkeypatch.setattr(i18n, "CLOUD", True)
    assert "uploaded" in i18n.translate("en", "privacy")
    assert i18n.translate("en", "start") == "Start transcribing"


@pytest.mark.parametrize("spoken,output,sent,task,text", [
    ("en", "same", "en", "transcribe", "en"),
    ("ar", "en", "ar", "translate", "en"),
    ("en", "ar", "ar", "transcribe", "ar"),
    ("en", "en", "en", "transcribe", "en"),
])
def test_text_language(wav, spoken, output, sent, task, text):
    fake = FakeWhisper([seg(0, 1, "hi")])
    entry = run(wav, fake, language=spoken, output=output)
    assert (fake.calls[0][1]["language"], fake.calls[0][1]["task"]) == (sent, task)
    assert (entry["spoken_language"], entry["language"]) == (spoken, text)


def test_wrong_language_is_reported(wav):
    assert run(wav, FakeWhisper([seg(0, 1, "x")]), language="ar")["language_mismatch"] == "en"
    assert run(wav, FakeWhisper([seg(0, 1, "x")]), language="en")["language_mismatch"] is None
    assert run(wav, FakeWhisper([seg(0, 1, "x")]), language="auto")["language_mismatch"] is None
