"""Look of the page. Only system fonts, so nothing is loaded from the internet."""

SPEAKER_COLORS = ["#0B6472", "#B03F0A", "#6A3B9C", "#1F6B2E", "#A3195B", "#1E4FA3", "#7A5200", "#4A4F57"]


def css(direction: str, upload_text: str, browse_text: str) -> str:
    def quoted(text: str) -> str:
        return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'

    # Selectors were checked with the pinned Streamlit version; test again after upgrading it.
    return """<style>
[data-testid="stHeader"]{display:none}
.stApp,[data-testid="stDialog"],[data-testid="stPopoverBody"],[data-testid="stTooltipContent"]{direction:%(dir)s}
:is([data-testid="stPopoverBody"],[data-testid="stTooltipContent"]) :is(p,label){text-align:start}
[data-testid="stDialog"] :is(p,li,label,h2){text-align:start}
[data-testid="stDialog"] [data-testid="stBaseButton-primary"]{background:#FF7A45;border-color:#FF7A45}
[data-testid="stDialog"] [data-testid="stBaseButton-primary"] p{color:#1C0F08;font-weight:700}
[data-testid="stDialog"] button:disabled{opacity:.45}
[data-testid="stDialog"] input{direction:ltr}
[data-testid="stDialog"] ul{padding-inline-start:1.5rem;margin:0}
.st-key-notice{background:#FFF4EE;border-color:#F0B99E}
[data-testid="stMainBlockContainer"]{max-width:1240px;padding:1rem 1.25rem 3rem}
.stApp p,.stApp h1,.stApp h2,.stApp h3,.stApp li,.stApp label{text-align:start;letter-spacing:0}
.stApp h1,.stApp h2,.stApp h3{line-height:1.35}
.stApp h3{font-size:1.25rem}
.stApp h4{font-size:1.05rem;padding:.5rem 0 .25rem}

.st-key-topbar{background:#0A2D33;border-radius:16px;padding:12px 18px;margin-bottom:8px}
.st-key-topbar .brand{display:flex;align-items:center;gap:12px;color:#fff;font-size:1.25rem;font-weight:700}
.st-key-topbar button{background:transparent;border:1px solid transparent;color:#fff;min-height:44px}
.st-key-topbar button p{font-weight:600}
.st-key-topbar button:disabled,.st-key-topbar button:disabled p{color:#9DB9BD!important}
.st-key-topbar button:hover,.st-key-topbar button:focus-visible{background:#23555E;color:#fff;border-color:#6F979D}
.st-key-topbar button[kind="primary"]{background:#23555E}
.st-key-topbar .st-key-ui_lang button{border-color:#6F979D}

.st-key-settings{background:#0E3B43;border-radius:16px;padding:0 18px 18px;gap:1.1rem}
.st-key-settings .st-key-setup_open button{min-height:36px;padding:2px 18px}
.st-key-settings p,.st-key-settings label,.st-key-settings summary,.st-key-settings summary span,.st-key-settings .row{color:#EEF7F7}
.panel{margin:0 -18px;padding:16px 18px!important;border-bottom:1px solid #2F5C64;font-size:1.1rem!important;
  font-weight:700;color:#fff}
.st-key-settings [data-testid="stWidgetLabel"] p,.row{font-size:.95rem}
[data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] p{color:#47606A!important;opacity:1!important}
.st-key-settings [data-testid="stCaptionContainer"],.st-key-settings [data-testid="stCaptionContainer"] p{color:#C3DADD!important}
.row{display:flex;justify-content:space-between;align-items:center;gap:12px}
.row.fact{padding:6px 0;gap:28px;border-bottom:1px solid #DDE6E7}
.st-key-settings [data-testid="stCheckbox"],.st-key-settings [data-testid="stCheckbox"] label{width:100%%}
.st-key-settings [data-testid="stCheckbox"] label{flex-direction:row-reverse;justify-content:space-between}
.st-key-settings [data-testid="stCheckbox"] label>div:not([data-testid]){direction:ltr;background:#5B8188}
.st-key-settings [data-testid="stCheckbox"] label[data-selected]>div:not([data-testid]){background:#E0561D}
.st-key-settings [data-testid="stExpander"] details{border-color:#4B7780;background:#0A2D33}
.st-key-settings [data-testid="stExpander"] summary{background:#0A2D33!important}
.st-key-settings [data-testid="stExpander"] summary:hover span{color:#FFAB87}
.st-key-settings [data-testid="stTooltipIcon"] :is(button,svg){color:#C3DADD!important;stroke:#C3DADD!important}
button[data-variant="segmented_control"]{border-radius:10px!important;border:1px solid #7F9DA3!important;
  margin:0!important;min-height:44px;background:#fff}
[role="radiogroup"]:has(>button[data-variant]){gap:6px}
button[data-variant="segmented_control"][data-selected]{background:#0E3B43!important}
button[data-variant="segmented_control"][data-selected] p{color:#fff!important;font-weight:700}
.st-key-settings button[data-variant="segmented_control"]{background:#0A2D33;border-color:#4B7780!important}
.st-key-settings button[data-variant="segmented_control"][data-selected]{background:#fff!important}
.st-key-settings button[data-variant="segmented_control"][data-selected] p{color:#0A2D33!important}
.st-key-settings [data-testid="stBaseButton-secondary"]{background:transparent;border-color:#6F979D;min-height:44px}
.st-key-settings [data-testid="stBaseButton-secondary"]:hover{background:#23555E}
.st-key-settings [data-testid="stBaseButton-primary"],.st-key-start button,.st-key-key_save button{
  background:#FF7A45;border-color:#FF7A45;min-height:48px}
.st-key-settings [data-testid="stBaseButton-primary"] p,.st-key-start button p,.st-key-key_save button p{color:#1C0F08;font-weight:700}
.st-key-start button{padding-inline:36px}
.st-key-start button p{font-size:1.1rem}
.st-key-start button:disabled{opacity:.5}

[data-testid="stFileUploaderDropzone"]{border:2px dashed #7F9DA3;border-radius:16px;min-height:230px;
  background:#F1F7F7;flex-direction:column;align-items:center;justify-content:center;gap:14px}
[data-testid="stFileUploaderDropzone"]>div,[data-testid="stFileUploaderDropzone"]>span{flex:none;width:auto;text-align:center;margin:0}
[data-testid="stFileUploaderDropzoneInstructions"]{order:-1}
[data-testid="stFileUploaderDropzoneInstructions"]{font-size:0!important;height:auto}
[data-testid="stFileUploaderDropzoneInstructions"] *{display:none!important}
[data-testid="stFileUploaderDropzoneInstructions"]::after{content:%(drop)s;font-size:1.1rem;font-weight:700;color:#12262B}
[data-testid="stFileUploaderDropzone"] button{background:#0E3B43;border:0;min-height:48px;padding:0 26px;font-size:0!important}
[data-testid="stFileUploaderDropzone"] button *{display:none!important}
[data-testid="stFileUploaderDropzone"] button::after{content:%(browse)s;font-size:1rem;font-weight:700;color:#fff}

.wave{background:#E4F0F0;border-radius:12px;padding:14px 0}
.wave img{display:block;width:100%%;height:120px}
[data-testid="stSlider"] [role="group"]{direction:ltr}
[data-testid="stSliderTickBar"]{display:none}
%(flip)s

.st-key-guide{direction:ltr}
.st-key-guide li{margin-bottom:4px}
.meta{color:#47606A;margin:0}
.seg{display:flex;flex-direction:column;gap:2px;margin-bottom:14px}
.seg .who{font-weight:700}
.seg .time{color:#566E76;font-size:.875rem;font-variant-numeric:tabular-nums;unicode-bidi:isolate;direction:ltr}
.seg .head{display:flex;gap:12px;align-items:baseline}
.seg .text{font-size:1.1rem;line-height:1.85;text-align:start;overflow-wrap:anywhere}
.item b{font-size:1.05rem;overflow-wrap:anywhere}
.stApp [data-testid="stCode"] code{font-family:inherit!important;unicode-bidi:plaintext}
.stApp td,.stApp th{text-align:start!important}
.stApp input[type="password"]{direction:ltr}
code{direction:ltr;unicode-bidi:isolate}
@media(max-width:640px){[data-testid="stColumn"]:has(.st-key-settings){order:2}}
:focus-visible{outline:3px solid #FF7A45!important;outline-offset:2px}
</style>""" % {"dir": direction, "flip": 'summary [data-testid="stIconMaterial"]{transform:scaleX(-1)}' if direction == "rtl" else "",
                   "drop": quoted(upload_text), "browse": quoted(browse_text)}
