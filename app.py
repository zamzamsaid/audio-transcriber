"""Audio Transcriber - the Streamlit interface. Start it with:  streamlit run app.py"""

from __future__ import annotations

import base64
import html
import subprocess
import sys
import threading
import time
import traceback
from contextlib import contextmanager
from datetime import time as clock
from datetime import timedelta
from pathlib import Path

import streamlit as st

from transcriber import config  # first: it sets the Hugging Face environment
from transcriber import audio, engine, errors, export, filters, history, models
from transcriber.i18n import language_name, translate
from transcriber.styles import SPEAKER_COLORS, css

PAGE_SIZE = 40
LANG_OPTIONS = ("auto", "ar", "en")
OUTPUT_OPTIONS = ("same", "ar", "en")
RTL_LANGUAGES = {"ar", "fa", "he", "ur", "ps", "sd", "yi"}
HF = "https://huggingface.co"  # links the user may open; the app itself does not
SVG_NS = "http://www.w3.org/2000/svg"  # a name, not an address that is opened

ss = st.session_state
ss.setdefault("ui", config.SETTINGS["default_ui_language"])
ss.setdefault("view", "new")
ss.setdefault("upload_no", 0)


def t(key: str, **values) -> str:
    return translate(ss.ui, key, **values)


def esc(value) -> str:
    return html.escape(str(value))


def svg_image(svg: str) -> str:
    """st.html removes inline SVG, so drawings are embedded as images."""
    code = base64.b64encode(svg.replace("<svg", f'<svg xmlns="{SVG_NS}"', 1).encode()).decode()
    return f'<img alt="" src="data:image/svg+xml;base64,{code}">'


def isolate(value) -> str:
    """Keeps a file name or number in its own direction inside Arabic text."""
    return f"\u2068{value}\u2069"


@st.cache_resource(max_entries=1, show_spinner=False)
def cached_whisper(name: str):
    return models.load_whisper(name)


@st.cache_resource(show_spinner=False)
def cached_diarization():
    return models.load_diarization()


@st.cache_resource(show_spinner=False)
def cached_gpu() -> bool:
    return models.gpu_detected()


# ---------------------------------------------------------------- state changes

def drop_source() -> None:
    source = ss.pop("source", None)
    if source:
        audio.remove_temp(source["path"])
    ss.pop("range", None)


def show(view: str) -> None:
    ss.view = view
    ss.pop("undo", None)
    ss.pop("confirm_clear", None)
    ss.pop("error", None)


def new_job() -> None:
    drop_source()
    ss.pop("entry", None)
    ss.upload_no += 1
    show("new")


def open_entry(entry: dict) -> None:
    ss.entry = entry
    ss.seg_page = 1
    show("result")


def start_job(options: engine.Options) -> None:
    # Clear everything from the previous run before the new one begins.
    for key in ("entry", "error", "playing", "seg_page"):
        ss.pop(key, None)
    ss.job = options
    ss.view = "new"


def cancel_job() -> None:
    ss.pop("job", None)


def switch_language() -> None:
    ss.ui = "en" if ss.ui == "ar" else "ar"


# ---------------------------------------------------------------- header

def render_header(busy: bool) -> None:
    logo = (
        '<svg width="34" height="34" viewBox="0 0 34 34">'
        '<g fill="#FF7A45"><rect x="2" y="12" width="4" height="10" rx="2"/>'
        '<rect x="9" y="5" width="4" height="24" rx="2"/></g>'
        '<g fill="#fff"><rect x="17" y="8" width="15" height="4" rx="2"/>'
        '<rect x="17" y="15" width="15" height="4" rx="2"/>'
        '<rect x="17" y="22" width="9" height="4" rx="2"/></g></svg>'
    )
    with st.container(key="topbar", horizontal=True, vertical_alignment="center"):
        st.html(f'<div class="brand">{svg_image(logo)}<span>{esc(t("app_name"))}</span></div>', width="stretch")
        saved = len(history.load_all())
        for view, label in (("new", t("nav_new")), ("history", t("nav_history", n=saved)),
                            ("guide", t("nav_guide"))):
            st.button(label, key=f"nav_{view}", on_click=show, args=(view,), disabled=busy,
                      type="primary" if ss.view == view else "secondary")
        st.button(t("other_language"), key="ui_lang", on_click=switch_language, disabled=busy)


# ---------------------------------------------------------------- downloads

def download(args: list[str], repos: list[str], size_gb: float) -> None:
    """Run download_models.py as a separate process: the only step that goes online."""
    bar = st.progress(0.0, text=t("downloading"))
    process = subprocess.Popen(
        [sys.executable, str(config.ROOT / "download_models.py"), *args],
        cwd=config.ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        text=True, encoding="utf-8", errors="replace",
    )
    try:
        while True:
            try:
                _, problem = process.communicate(timeout=1)
                break
            except subprocess.TimeoutExpired:
                share = sum(map(models.cache_bytes, repos)) / (size_gb * 1e9)
                bar.progress(min(0.99, share), text=t("downloading"))
    finally:
        if process.poll() is None:  # the user clicked something else
            process.kill()
    if process.returncode == 0:
        ss.notice = t("download_done")
        st.rerun()
    bar.empty()
    print(problem, flush=True)
    st.error(t("download_gated" if process.returncode == 3 else "download_failed"))
    with st.expander(t("details")):
        st.code(problem.strip()[-1500:] or f"exit code {process.returncode}", language=None)


# ---------------------------------------------------------------- settings panel

def open_phrases() -> None:
    """A window for the lists of phrases to remove."""
    @st.dialog(t("edit_phrases"), width="medium")
    def window() -> None:
        phrases = filters.load_phrases()

        def save(language: str) -> None:
            lines = [line.strip() for line in ss[f"phrases_{language}"].splitlines()]
            phrases[language] = list(dict.fromkeys(line for line in lines if line))
            filters.save_phrases(phrases)

        def restore() -> None:
            config.USER_PHRASES.unlink(missing_ok=True)
            for language, original in filters.load_phrases().items():
                ss[f"phrases_{language}"] = "\n".join(original)

        st.caption(f"{t('filter_help')} {t('phrases_help')}")
        for language, column in zip(("ar", "en"), st.columns(2)):
            ss.setdefault(f"phrases_{language}", "\n".join(phrases.get(language, [])))
            column.text_area(language_name(ss.ui, language),
                             key=f"phrases_{language}", height=280, on_change=save, args=(language,))
        st.button(t("restore_phrases"), on_click=restore)

    window()


def save_key() -> None:
    key = ss.new_key.strip()
    ss.new_key = ""
    if key.startswith("hf_") and key.isascii() and key.replace("_", "").isalnum() and len(key) > 10:
        config.save_hf_token(key)
        ss.key_bad = False
    else:
        ss.key_bad = True


def open_setup() -> None:
    """A window with every step for speaker identification, in the interface language."""
    @st.dialog(t("setup_title"), width="medium")
    def window() -> None:
        st.markdown(f"**1.** {t('setup_account')}: [huggingface.co/join]({HF}/join)")
        pages = " · ".join(f"[{t('setup_page', n=n)}]({HF}/{repo})" for n, repo in enumerate(models.GATED_REPOS, 1))
        st.markdown(f"**2.** {t('setup_terms')}: {pages}")
        st.markdown(f"**3.** {t('setup_key')}: [huggingface.co/settings/tokens]({HF}/settings/tokens)")
        with st.form("key_form", border=False):
            st.text_input(t("key_label"), type="password", key="new_key", placeholder="hf_...",
                          autocomplete="off", help=t("key_help"))
            st.form_submit_button(t("key_save"), on_click=save_key, key="key_save")
        if ss.pop("key_bad", None):
            st.error(t("key_bad"))
        has_key = bool(config.hf_token())
        if has_key:
            st.success(t("key_present"))
        if st.button(t("download_speakers"), type="primary", key="get_speakers", disabled=not has_key):
            download(["--speakers"], list(models.DIARIZATION_FILES), 0.04)
        with st.expander(t("setup_why_title")):
            st.markdown(t("setup_why"))

    window()


def render_settings(busy: bool) -> tuple[engine.Options, str | None]:
    """Draw the panel. Returns the options and the reason why a job cannot start, if any."""
    problem = None
    names = list(config.MODELS)
    with st.container(key="settings"):
        st.html(f'<h2 class="panel">{esc(t("settings"))}</h2>')
        language = st.segmented_control(
            t("recording_language"), LANG_OPTIONS, key="rec_lang", width="stretch", disabled=busy,
            default=config.SETTINGS["default_recording_language"],
            format_func=lambda code: t(f"opt_{code}"),
        ) or "auto"
        # The browser keeps the old label when only the interface language changes, so each
        # language has its own selectbox and the choice is carried over.
        output = st.selectbox(
            t("text_language"), OUTPUT_OPTIONS, disabled=busy, key=f"output_{ss.ui}",
            index=OUTPUT_OPTIONS.index(ss.get("output", "same")), format_func=lambda code: t(f"out_{code}"),
            help=t("text_language_help"),
        )
        ss.output = output

        diarize = False
        low, high = 1, 5
        if models.diarization_ready():
            diarize = st.toggle(t("diarize"), key="diarize", width="stretch", disabled=busy)
        else:
            # No switch until the feature can be used: a locked switch looks broken.
            with st.container(horizontal=True, vertical_alignment="center"):
                st.html(f'<div class="row">{esc(t("diarize"))}</div>', width="stretch")
                if st.button(t("set_up"), key="setup_open", disabled=busy):
                    open_setup()
        if diarize:
            if st.toggle(t("exact_speakers"), key="exact", width="stretch", disabled=busy):
                low = high = st.number_input(t("speaker_count"), 1, 20, 2, key="count", disabled=busy)
            else:
                left, right = st.columns(2)
                low = left.number_input(t("min_speakers"), 1, 20, 2, key="min_spk", disabled=busy)
                high = right.number_input(t("max_speakers"), 1, 20, 5, key="max_spk", disabled=busy)
                if low > high:
                    problem = t("bad_range")
                    st.error(problem)

        missing_model = st.container()
        with st.expander(t("more_options")):
            model = st.selectbox(
                t("model"), names, disabled=busy, key=f"model_{ss.ui}",
                index=names.index(ss.get("model", config.SETTINGS["default_model"])),
                format_func=lambda name: f"{isolate(name)} ({t(f'model_{name}')})",
            )
            ss.model = model
            level = st.toggle(t("level_audio"), key="level", width="stretch", disabled=busy)
            use_filter = st.toggle(t("filter"), value=True, key="use_filter", width="stretch", disabled=busy)
            if use_filter and st.button(t("edit_phrases"), key="phrases_open", width="stretch", disabled=busy):
                open_phrases()
            hint = st.text_area(t("hint"), key="hint", help=t("hint_help"), disabled=busy)
            device = "GPU" if cached_gpu() else "CPU"
            st.html(f'<div class="row"><span>{esc(t("device"))}</span><b>{esc(device)}</b></div>')

        if not models.whisper_ready(model):
            problem = t("need_model")
            size = config.MODELS[model]["size_gb"]
            with missing_model:
                if st.button(t("download_model", size=size), type="primary", width="stretch",
                             help=t("model_missing"), key="get_model", disabled=busy):
                    download([model], [models.whisper_repo(model)], size)

    options = engine.Options(
        model=model, language=language, output=output, diarize=diarize and low <= high,
        min_speakers=int(low), max_speakers=int(high), level_audio=level, hint=hint,
        use_filter=use_filter, phrases=filters.load_phrases(),
    )
    return options, problem


# ---------------------------------------------------------------- new transcript

def take_source(data, name: str) -> None:
    """Copy the audio to a temporary file and measure it."""
    drop_source()
    path = audio.save_temp(data, Path(name).suffix or ".wav")
    try:
        with st.spinner(t("reading_file")):
            seconds, peaks = audio.scan(path)
    except audio.AudioError:
        audio.remove_temp(path)
        st.error(t("err_audio"))
        return
    ss.source = {"path": path, "name": name, "seconds": seconds, "peaks": peaks}
    st.rerun()


def to_clock(seconds: float) -> clock:
    seconds = min(int(seconds), 86399)
    return clock(seconds // 3600, seconds % 3600 // 60, seconds % 60)


def to_seconds(value: clock) -> int:
    return value.hour * 3600 + value.minute * 60 + value.second


def waveform(peaks: list[float], first: float, last: float) -> str:
    """Bars of the recording; the chosen part is dark. first and last are shares, 0 to 1."""
    count = len(peaks)
    bars = []
    for i, peak in enumerate(peaks):
        tall = max(4.0, peak * 100)
        chosen = first <= (i + 0.5) / count <= last
        bars.append(f'<rect x="{i * 8 + 1}" y="{50 - tall / 2:.1f}" width="6" height="{tall:.1f}" '
                    f'rx="2" fill="{"#0E3B43" if chosen else "#A9C3C6"}"/>')
    svg = f'<svg viewBox="0 0 {count * 8} 100" preserveAspectRatio="none">{"".join(bars)}</svg>'
    return f'<div class="wave">{svg_image(svg)}</div>'


def render_range(source: dict) -> tuple[float, float | None]:
    seconds = source["seconds"]
    top = to_clock(seconds)
    if to_seconds(top) < 2:
        st.html(waveform(source["peaks"], 0, 1))
        return 0.0, None
    ss.setdefault("range", (clock(0), top))
    picture = st.empty()
    first, last = st.slider(t("range"), clock(0), top, step=timedelta(seconds=1),
                            format="HH:mm:ss", key="range")
    start, end = to_seconds(first), to_seconds(last)
    picture.html(waveform(source["peaks"], start / seconds, 1 if last == top else end / seconds))

    return float(start), None if last == top else float(end)


def render_entry_row(entry: dict, prefix: str, can_delete: bool = False) -> None:
    details = [isolate(entry["date"]), isolate(export.fmt_time(entry["end"] - entry["start"])),
               language_name(ss.ui, entry["language"]), isolate(entry["model"])]
    with st.container(horizontal=True, vertical_alignment="center", key=f"{prefix}_{entry['id']}"):
        st.html(f'<div class="item"><b><bdi>{esc(entry["filename"])}</bdi></b>'
                f'<p class="meta">{esc(" · ".join(details))}</p></div>', width="stretch")
        st.button(t("open"), key=f"{prefix}_open_{entry['id']}", on_click=open_entry, args=(entry,))
        if can_delete:
            st.button(t("delete"), key=f"{prefix}_del_{entry['id']}", type="tertiary",
                      on_click=delete_entry, args=(entry,))


def hide_notice() -> None:
    config.NOTICE_HIDDEN.parent.mkdir(parents=True, exist_ok=True)
    config.NOTICE_HIDDEN.touch()


def render_new(options: engine.Options, problem: str | None) -> None:
    st.header(t("title"), anchor=False)
    if config.CLOUD:
        st.warning(t("privacy"))
    else:
        st.html(f'<p class="meta">{esc(t("privacy"))}</p>')

    if error := ss.get("error"):
        st.error(t(error["key"]))
        if error["detail"]:
            with st.expander(t("details")):
                st.code(error["detail"], language=None)

    if not models.diarization_ready() and not config.NOTICE_HIDDEN.exists():
        with st.container(border=True, key="notice", horizontal=True, vertical_alignment="center"):
            st.markdown(t("notice_title"), width="stretch")
            if st.button(t("how_to_enable"), key="notice_setup"):
                open_setup()
            st.button(t("notice_hide"), key="notice_hide", type="tertiary", on_click=hide_notice)

    source = ss.get("source")
    if source is None:
        kind = st.segmented_control(t("title"), ("upload", "record"), default="upload", key="kind",
                                    format_func=t, label_visibility="collapsed") or "upload"
        if kind == "upload":
            data = st.file_uploader(t("upload"), type=config.SETTINGS["upload_types"],
                                    key=f"file_{ss.upload_no}", label_visibility="collapsed")
            st.caption(" · ".join(x.upper() for x in config.SETTINGS["upload_types"]))
            if data is not None:
                take_source(data, data.name)
        else:
            data = st.audio_input(t("record_label"), key=f"mic_{ss.upload_no}")
            if data is not None:
                take_source(data, t("recording_name"))

        recent = history.load_all()[:3]
        if recent:
            st.subheader(t("recent"), anchor=False)
            for entry in recent:
                render_entry_row(entry, "recent")
        return

    with st.container(horizontal=True, vertical_alignment="center"):
        st.html(f'<div class="item"><b><bdi>{esc(source["name"])}</bdi></b> '
                f'<span class="meta">{isolate(export.fmt_time(source["seconds"]))}</span></div>',
                width="stretch")
        st.button(t("remove_file"), type="tertiary", on_click=new_job, key="remove_file")
    st.audio(source["path"])

    options.start, options.end = render_range(source)
    length = (source["seconds"] if options.end is None else options.end) - options.start
    if length < 1:
        problem = problem or t("err_no_speech")
    with st.container(horizontal=True, vertical_alignment="center"):
        st.button(t("start"), type="primary", key="start", disabled=problem is not None,
                  on_click=start_job, args=(options,))
        if options.start or options.end is not None:
            top = to_clock(source["seconds"])
            st.button(t("whole_file"), key="whole", on_click=lambda: ss.update(range=(clock(0), top)))
        if problem:
            st.html(f'<p class="meta">{esc(problem)}</p>')


# ---------------------------------------------------------------- running

@contextmanager
def keep_awake():
    """A codespace stops after 30 minutes without terminal output, so print a line now and then."""
    done = threading.Event()

    def report() -> None:
        while not done.wait(300):
            print("Transcription is still running ...", flush=True)

    if config.CLOUD:
        threading.Thread(target=report, daemon=True).start()
    try:
        yield
    finally:
        done.set()


def render_running() -> None:
    options: engine.Options = ss.job
    source = ss.source
    st.header(t("running"), anchor=False)
    st.html(f'<p class="meta"><bdi>{esc(source["name"])}</bdi></p>')
    stage_now = st.empty()
    bar = st.progress(0.0)
    st.button(t("cancel"), on_click=cancel_job, key="cancel")
    # Streamlit leaves the previous page on screen, greyed out, until the job ends.
    st.html("<style>[data-stale='true']{display:none!important}</style>")
    last = {"stage": "", "at": 0.0}

    def progress(stage: str, share: float) -> None:
        now = time.monotonic()
        if stage == last["stage"] and now - last["at"] < 0.3:
            return
        if stage != last["stage"]:
            stage_now.markdown(f"**{t(f'stage_{stage}')}**")
        last.update(stage=stage, at=now)
        bar.progress(share, text=f"{share:.0%}" if stage == "text" else None)

    try:
        with keep_awake():
            entry = engine.run(source["path"], source["name"], options,
                               cached_whisper, cached_diarization, progress)
    except Exception as error:
        traceback.print_exc()  # full error in the terminal window
        key = errors.message_key(error)
        detail = "" if key == "err_no_speech" else f"{type(error).__name__}: {error}"[:1500]
        ss.error = {"key": key, "detail": detail}
    else:
        if config.SETTINGS["save_history"]:
            history.save(entry)
        source["entry_id"] = entry["id"]
        ss.entry = entry
        ss.seg_page = 1
        ss.view = "result"
    ss.pop("job", None)
    st.rerun()


# ---------------------------------------------------------------- result

def segment_html(entry: dict, segment: dict) -> str:
    who = ""
    if entry["speakers"]:
        color = SPEAKER_COLORS[entry["speakers"].index(segment["speaker"]) % len(SPEAKER_COLORS)]
        name = esc(export.speaker_name(entry, segment["speaker"], ss.ui))
        who = f'<span class="who" style="color:{color}"><bdi>{name}</bdi></span>'
    text = export.segment_text(segment, ss.ui)
    side = "rtl" if entry["language"] in RTL_LANGUAGES else "ltr"
    return (f'<div class="seg" dir="{side}"><div class="head">{who}'
            f'<span class="time">{export.fmt_time(segment["start"])}</span></div>'
            f'<div class="text" dir="auto">{esc(text)}</div></div>')


@st.fragment
def render_segments(entry: dict, source_path: str | None) -> None:
    segments = entry["segments"]
    pages = max(1, -(-len(segments) // PAGE_SIZE))
    page = 1
    if pages > 1:
        page = st.number_input(f"{t('page')} (1–{pages})", 1, pages, key="seg_page", width=160)
    first = (page - 1) * PAGE_SIZE
    shown = segments[first: first + PAGE_SIZE]
    if source_path is None:
        st.html("".join(segment_html(entry, s) for s in shown))
        return
    for i, segment in enumerate(shown, first):
        words, action = st.columns([6, 1], vertical_alignment="center")
        words.html(segment_html(entry, segment))
        if action.button(t("play"), key=f"play_{i}", width="stretch"):
            ss.playing = i
        if ss.get("playing") == i:
            st.audio(audio.extract_clip(source_path, segment["start"], segment["end"]),
                     format="audio/wav", autoplay=True)


def rename_speaker(entry: dict, speaker: str) -> None:
    entry["names"][speaker] = ss[f"name_{entry['id']}_{speaker}"].strip()
    if history.exists(entry["id"]):
        history.save(entry)


def render_facts(entry: dict, has_audio: bool) -> None:
    rows = [(t("model"), entry["model"]), (t("words"), sum(len(s["text"].split()) for s in entry["segments"]))]
    if entry.get("confidence") is not None:
        rows.append((t("confidence"), f"{entry['confidence']}%"))
    if entry.get("elapsed"):
        rows.append((t("took"), export.fmt_time(entry["elapsed"])))
        rows.append((t("device"), t("gpu_found" if entry.get("device") == "cuda" else "gpu_none")))
    st.html("".join(f'<div class="row fact"><span>{esc(name)}</span><b><bdi>{esc(value)}</bdi></b></div>'
                    for name, value in rows))
    if not has_audio:
        st.caption(t("no_audio"))


def render_result() -> None:
    entry = ss.get("entry")
    if entry is None:
        show("new")
        st.rerun()
    st.html(f'<h2 style="margin:0"><bdi>{esc(entry["filename"])}</bdi></h2>')

    spoken = entry.get("spoken_language", entry["language"])
    language = language_name(ss.ui, spoken)
    if entry.get("language_detected"):
        language += f" ({t('detected')})"
    if spoken != entry["language"]:
        language = t("translated", spoken=language, text=language_name(ss.ui, entry["language"]))
    span = isolate(f"{export.fmt_time(entry['start'])} – {export.fmt_time(entry['end'])}")
    st.html(f'<p class="meta">{esc(f"{language} · {span}")}</p>')

    if heard := entry.get("language_mismatch"):
        st.warning(t("mismatch", heard=language_name(ss.ui, heard), chosen=language_name(ss.ui, spoken)))

    source = ss.get("source")
    has_audio = bool(source and source.get("entry_id") == entry["id"] and Path(source["path"]).exists())
    text = export.build_txt(entry, ss.ui)
    with st.container(horizontal=True):
        st.download_button(t("download_txt"), text.encode("utf-8-sig"), type="primary",
                           file_name=f"transcript_{Path(entry['filename']).stem}.txt", mime="text/plain")
        if entry["speakers"]:
            with st.popover(t("name_speakers")):
                for i, speaker in enumerate(entry["speakers"]):
                    default = t("speaker_n", n=i + 1)
                    st.text_input(default, value=entry["names"].get(speaker, ""), placeholder=default,
                                  key=f"name_{entry['id']}_{speaker}", on_change=rename_speaker, args=(entry, speaker))
        with st.popover(t("full_text")):
            st.code(text, language=None, wrap_lines=True, height=300)
        with st.popover(t("facts")):
            render_facts(entry, has_audio)
        st.button(t("new_job"), on_click=new_job, key="again")

    if entry["segments"]:
        render_segments(entry, source["path"] if has_audio else None)
    else:
        st.info(t("nothing_left"))

    removed = entry.get("removed", [])
    if removed:
        with st.expander(t("removed", n=len(removed))):
            st.html("".join(f'<p class="meta" dir="auto">{export.fmt_time(r["start"])} '
                            f'<s>{esc(r["text"])}</s></p>' for r in removed))


# ---------------------------------------------------------------- history

def delete_entry(entry: dict) -> None:
    history.delete(entry["id"])
    if ss.get("entry", {}).get("id") == entry["id"]:
        ss.pop("entry")
    ss.undo = entry


def undo_delete() -> None:
    history.save(ss.pop("undo"))


def clear_history() -> None:
    for entry in history.load_all():
        history.delete(entry["id"])
    show("history")


def render_history() -> None:
    st.header(t("history"), anchor=False)
    if ss.get("undo"):
        with st.container(horizontal=True, vertical_alignment="center", border=True):
            st.markdown(t("deleted"), width="stretch")
            st.button(t("undo"), on_click=undo_delete, key="undo_btn")
    entries = history.load_all()
    if not entries:
        st.info(t("history_empty"))
        return
    for entry in entries:
        render_entry_row(entry, "hist", can_delete=True)
    if ss.get("confirm_clear"):
        st.warning(t("delete_all_warning"))
        with st.container(horizontal=True):
            st.button(t("delete_all_confirm"), on_click=clear_history, type="primary", key="clear_yes")
            st.button(t("cancel"), on_click=lambda: ss.pop("confirm_clear"), key="clear_no")
    else:
        st.button(t("delete_all"), on_click=lambda: ss.update(confirm_clear=True), type="tertiary", key="clear")


# ---------------------------------------------------------------- guide

def render_guide() -> None:
    """The guide is written in English for everyone, so its page always reads left to right."""
    with st.container(key="guide"):
        st.header(translate("en", "nav_guide"), anchor=False)
        st.markdown((config.CONTENT_DIR / "guide.md").read_text(encoding="utf-8"))


# ---------------------------------------------------------------- page

@st.cache_resource(show_spinner=False)
def clean_once() -> None:
    audio.remove_leftovers()


def main() -> None:
    clean_once()
    st.set_page_config(page_title=t("app_name"), page_icon=str(config.ROOT / "assets" / "icon.png"), layout="wide")
    st.html(css("rtl" if ss.ui == "ar" else "ltr", t("drop_here"), t("browse")))
    if "job" in ss and "source" not in ss:
        ss.pop("job")
    busy = "job" in ss

    render_header(busy)
    if notice := ss.pop("notice", None):
        st.toast(notice)
    side, body = st.columns([1, 2.6], gap="large")
    with side:
        options, problem = render_settings(busy)
    with body:
        if busy:
            render_running()
        elif ss.view == "history":
            render_history()
        elif ss.view == "guide":
            render_guide()
        elif ss.view == "result":
            render_result()
        else:
            render_new(options, problem)


main()
