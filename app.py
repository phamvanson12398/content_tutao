"""Giao diện ShortsForge. Chạy: python app.py rồi mở http://127.0.0.1:7860"""
from __future__ import annotations

import html
import inspect
import queue
import threading
import time
import traceback
from datetime import datetime
from pathlib import Path

import gradio as gr

from shortsforge.config import ROOT, load_settings
from shortsforge.jobs import Job
from shortsforge.lang import list_langs, load_lang, reading_rate
from shortsforge.pipeline import STATIONS, run_pipeline, update_script_and_revoice
from shortsforge.tts import DESIGN_GROUPS, DESIGN_LABELS, job_voice, preview_voice
from shortsforge.voices import create_designed_voice, create_voice

SETTINGS = load_settings()
LANGS = {l.code: l for l in list_langs()}
AUTO_VOICE = "auto"
AUTO_LABEL = "Tự động (AI chọn giọng theo nội dung video)"
MODE_DESIGN = "Từ mô tả (không cần file mẫu)"
MODE_CLONE = "Từ file giọng mẫu"

DURATIONS = {
    "Tự động (AI quyết theo nội dung)": None,
    "Tối đa 1 phút": 60,
    "Tối đa 2 phút 30": 150,
    "Tối đa 3 phút": 180,
}
ICON = {"wait": "⚪", "run": "🔵", "ok": "🟢", "skip": "⏭️", "fail": "🔴"}
TABLE_HEADERS = ["id", "bắt đầu", "kết thúc", "lời đọc", "đọc?", "tốc độ"]


def report_error(where: str, e: Exception) -> gr.Error:
    """Ghi traceback đầy đủ vào logs/errors.log và trả về lỗi ngắn cho giao diện."""
    log_dir = ROOT / "logs"
    log_dir.mkdir(exist_ok=True)
    from datetime import datetime
    with open(log_dir / "errors.log", "a", encoding="utf-8") as f:
        f.write(f"\n===== {datetime.now():%Y-%m-%d %H:%M:%S} {where} =====\n{traceback.format_exc()}")
    return gr.Error(f"{e} (chi tiết: logs/errors.log)")


def voice_choices(code: str):
    lang = load_lang(code)  # đọc lại để thấy giọng vừa tạo
    def name(v):
        if v.get("design"):
            return f'{v["label"]} · {v["design"]}'
        return v["label"] + ("" if lang.voice_path(v["id"]).exists() else " (chưa tạo)")
    choices = [(AUTO_LABEL, AUTO_VOICE)] + [(name(v), v["id"]) for v in lang.voices]
    return gr.update(choices=choices, value=AUTO_VOICE)


def render_progress(state: dict) -> str:
    rows = []
    for n, name in STATIONS.items():
        status, msg = state.get(n, ("wait", ""))
        rows.append(f"{ICON[status]} **{n}. {name}**" + (f": {msg}" if msg else ""))
    return "\n\n".join(rows)


CSS = """
.sf-status {display:flex; align-items:center; gap:12px; padding:12px 16px; border-radius:10px;
  font-size:16px; font-weight:600; border:1px solid #d0d7de;}
.sf-run {background:#fff8e1; border-color:#f5c518;}
.sf-ok {background:#e8f5e9; border-color:#4caf50;}
.sf-fail {background:#ffebee; border-color:#e53935;}
.sf-spin {width:22px; height:22px; border:3px solid #f5c518; border-top-color:transparent;
  border-radius:50%; animation:sf-rot .8s linear infinite; flex:none;}
@keyframes sf-rot {to {transform:rotate(360deg);}}
.sf-time {margin-left:auto; font-variant-numeric:tabular-nums; opacity:.75;}
"""


def _clock(sec: float) -> str:
    sec = int(sec)
    return f"{sec // 3600:d}:{sec // 60 % 60:02d}:{sec % 60:02d}" if sec >= 3600 else f"{sec // 60:02d}:{sec % 60:02d}"


def render_status(kind: str, text: str, elapsed: float | None = None) -> str:
    """Thanh trạng thái: kind = idle | run | ok | fail."""
    if kind == "idle":
        return '<div class="sf-status">Sẵn sàng. Thả clip rồi bấm <b>&nbsp;Tạo video</b>.</div>'
    icon = {"run": '<div class="sf-spin"></div>', "ok": "✅", "fail": "❌"}[kind]
    t = f'<span class="sf-time">⏱ {_clock(elapsed)}</span>' if elapsed is not None else ""
    return f'<div class="sf-status sf-{kind}">{icon}<span>{html.escape(text)}</span>{t}</div>'


def current_step(state: dict) -> str:
    running = [n for n, (st, _) in state.items() if st == "run"]
    if not running:
        return "Đang khởi động…"
    n = max(running)
    msg = state[n][1]
    return f"Đang chạy {n}/8: {STATIONS[n]}" + (f" · {msg[:80]}" if msg else "")


def script_table(job: Job):
    script = job.load_json("voice_script.json")
    lang = job.lang
    rows = []
    for l in script["lines"]:
        t0, t1 = l["t"]
        voiced = l.get("voice", True)
        rate = reading_rate(l["text"], t1 - t0, lang.count_unit) if voiced else 0
        flag = " ⚠️ quá nhanh" if voiced and rate > lang.max_rate else ""
        rows.append([l["id"], round(t0, 2), round(t1, 2), l["text"], "có" if voiced else "không",
                     f"{rate:.1f} {lang.unit_label}/giây{flag}" if voiced else ""])
    return rows


def notes_md(job: Job) -> str:
    try:
        notes = job.load_json("edit_notes.json")
    except FileNotFoundError:
        return ""
    segs = "\n".join(f"- {s['emoji']} **{s['title_line1']} / {s['title_line2']}** "
                     f"({s['start']:.0f}–{s['end']:.0f}s): {s['summary']}" for s in notes["segments"])
    return f"**Thời lượng {notes['duration']:.0f} giây.** {notes['duration_reason']}\n\n{segs}"


def outputs(job: Job) -> list[str]:
    return [str(p) for p in (job.final, job.out / "thumbnail.jpg", job.out / "caption.txt",
                             job.voice_script) if p.exists()]


def on_run(files, lang_code, voice_id, duration_label, use_qa):
    if not files:
        raise gr.Error("Hãy thả ít nhất một clip.")
    clips = [Path(f if isinstance(f, str) else f.name) for f in files]
    events: queue.Queue = queue.Queue()
    state: dict = {}
    log_lines: list[str] = []
    result: dict = {}
    start = time.time()

    def add_log(text: str, stamp: bool = True) -> None:
        line = f"[{datetime.now():%H:%M:%S}] {text}\n" if stamp else text
        log_lines.append(line)
        del log_lines[:-400]
        print(line, end="", flush=True)  # hiện cả trong cửa sổ đen của ShortsForge.bat

    def progress(station, status, msg):
        events.put((station, status, msg))

    def worker():
        try:
            result["out"] = run_pipeline(clips, lang_code, voice_id, DURATIONS[duration_label],
                                         SETTINGS, qa=use_qa, progress=progress)
        except Exception as e:  # báo lỗi lên giao diện
            result["error"] = f"{e}"
            result["trace"] = traceback.format_exc()
            report_error("Tạo video", e)
        finally:
            events.put(None)

    def log_text() -> str:
        return "".join(log_lines)[-20000:]

    add_log(f"Bắt đầu: {len(clips)} clip, ngôn ngữ {lang_code}, giọng {voice_id}, thời lượng {duration_label}")
    threading.Thread(target=worker, daemon=True).start()
    keep = (gr.update(),) * 5
    yield (render_status("run", "Đang khởi động…", 0), render_progress(state), log_text(),
           None, None, None, "", None)
    while True:
        try:
            item = events.get(timeout=1)  # mỗi giây cập nhật đồng hồ dù chưa có tin mới
        except queue.Empty:
            yield (render_status("run", current_step(state), time.time() - start), gr.update(), gr.update(),
                   *keep)
            continue
        if item is None:
            break
        station, status, msg = item
        if station == 0:
            add_log(msg, stamp=False)
        else:
            state[station] = (status, msg)
            word = {"run": "▶", "ok": "✔", "fail": "✖", "skip": "↷"}.get(status, status)
            add_log(f"{word} {station}. {STATIONS[station]}" + (f": {msg}" if msg else ""))
        yield (render_status("run", current_step(state), time.time() - start), render_progress(state),
               log_text(), *keep)

    elapsed = time.time() - start
    if "error" in result:
        add_log("LỖI: " + result["error"])
        add_log(result["trace"], stamp=False)
        yield (render_status("fail", "Lỗi: " + result["error"][:160], elapsed), render_progress(state),
               log_text(), None, None, None, "", None)
        raise gr.Error(result["error"][:500])
    job = Job(result["out"]["job"])
    add_log(f"Xong sau {_clock(elapsed)}. Video: {job.final}")
    add_log(f"Nhật ký đầy đủ: {job.log_dir}")
    yield (render_status("ok", "Xong! Video đã sẵn sàng bên dưới.", elapsed), render_progress(state), log_text(),
           str(job.final), outputs(job), script_table(job), notes_md(job), str(job.path))


def on_revoice(job_path, table):
    if not job_path:
        raise gr.Error("Chưa có video nào để sửa.")
    job = Job(Path(job_path))
    rows = table.values.tolist() if hasattr(table, "values") else table
    lines = []
    for r in rows:
        if r[0] in (None, "") or str(r[3]).strip() == "":
            continue
        lines.append({"id": int(r[0]), "t": [float(r[1]), float(r[2])], "text": str(r[3]).strip(),
                      "voice": str(r[4]).strip().lower() not in ("không", "khong", "no", "false", "0")})
    lines.sort(key=lambda l: l["t"][0])
    try:
        problems, out = update_script_and_revoice(job, lines, SETTINGS)
    except Exception as e:
        raise report_error("Đọc lại lời", e) from e
    if problems:
        raise gr.Error("Chưa lưu được vì:\n" + "\n".join(problems[:6]))
    return str(out), outputs(job), script_table(job)


def on_preview(lang_code, voice_id, job_path=""):
    lang = load_lang(lang_code)
    job = script = None
    if voice_id == AUTO_VOICE:
        try:
            job = Job(Path(job_path))
            script = job.load_json("voice_script.json")
        except Exception:
            script = None
        if not script or not script.get("voice_design") or job.config.lang != lang_code:
            gr.Info("Giọng sẽ do AI chọn khi làm video. Làm xong video thì bấm Nghe thử để nghe giọng đã chọn.")
            return None
    tmp = Path(SETTINGS["jobs_dir"]) / f"_preview_{lang_code}_{voice_id}.wav"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    try:
        path = job_voice(job, script, SETTINGS) if script else None
        return str(preview_voice(lang, voice_id, SETTINGS, tmp, voice_path=path))
    except Exception as e:
        raise report_error("Nghe thử giọng", e) from e


NO_PICK = "Không chọn"


def design_from_picks(picks) -> str:
    return ", ".join(p for p in picks if p and p != NO_PICK)


def on_create_voice(mode, code, voice_id, label, ref_audio, ref_text, *picks):
    try:
        if mode == MODE_DESIGN:
            design = design_from_picks(picks)
            if not design:
                raise gr.Error("Chọn ít nhất một đặc điểm giọng (ví dụ giới tính).")
            create_designed_voice(code, voice_id, label, design, SETTINGS)
        else:
            if not ref_audio:
                raise gr.Error("Hãy tải lên file giọng mẫu.")
            create_voice(code, voice_id, label, Path(ref_audio), ref_text, SETTINGS)
        lang = load_lang(code)
        tmp = Path(SETTINGS["jobs_dir"]) / f"_preview_{code}_{voice_id}.wav"
        tmp.parent.mkdir(parents=True, exist_ok=True)
        sample = preview_voice(lang, voice_id.strip().lower(), SETTINGS, tmp)
    except gr.Error:
        raise
    except Exception as e:
        raise report_error("Tạo giọng", e) from e
    return str(sample), f"Đã tạo giọng **{voice_id}** cho {lang.name}. Quay lại tab Làm video và chọn giọng này."


class _Busy:
    """Bấm nút: đổi chữ nút thành 'Đang…' và khoá lại, rồi mới chạy việc chính."""

    def __init__(self, btn, label):
        self.btn, self.label = btn, label

    def click(self, fn, inputs, outputs):
        return self.btn.click(lambda: gr.update(value=self.label, interactive=False), outputs=self.btn,
                              queue=False).then(fn, inputs=inputs, outputs=outputs)


def busy(btn, label, _old=""):
    return _Busy(btn, label)


def idle(btn, label):
    """Tham số cho .then(): trả nút về như cũ (chạy cả khi bước trước lỗi)."""
    return (lambda: gr.update(value=label, interactive=True), None, btn)


_TB = inspect.signature(gr.Textbox.__init__).parameters
COPY_KW = ({"buttons": ["copy"]} if "buttons" in _TB else {"show_copy_button": True} if "show_copy_button" in _TB else {})


def build_ui() -> gr.Blocks:
    first = "vi" if "vi" in LANGS else next(iter(LANGS))
    lang_choices = [(l.name, l.code) for l in LANGS.values()]
    css_kw = {"css": CSS} if "css" in inspect.signature(gr.Blocks.__init__).parameters else {}
    with gr.Blocks(title="ShortsForge", **css_kw) as demo:
        gr.Markdown("# ShortsForge\nThả clip, chọn ngôn ngữ, bấm **Tạo video**. agy dựng hình, OmniVoice đọc lời.")
        status = gr.HTML(render_status("idle", ""))
        job_path = gr.State("")
        with gr.Tab("Làm video"):
            with gr.Row():
                with gr.Column(scale=1):
                    files = gr.File(label="1. Clip nguồn (kéo thả MP4)", file_count="multiple",
                                    file_types=[".mp4", ".mov", ".mkv", ".webm"])
                    lang = gr.Dropdown(label="Ngôn ngữ video", value=first, choices=lang_choices)
                    with gr.Row():
                        voice = gr.Dropdown(label="Giọng đọc", scale=3)
                        btn_prev = gr.Button("Nghe thử", scale=1)
                    preview = gr.Audio(label="Giọng mẫu", interactive=False)
                    duration = gr.Dropdown(label="Thời lượng", choices=list(DURATIONS),
                                           value=next(iter(DURATIONS)),
                                           info="Để Tự động thì agy giữ trọn từng câu chuyện và chỉ cắt đoạn thừa.")
                    use_qa = gr.Checkbox(label="Cho agy xem lại bản cuối và tự sửa", value=SETTINGS["qa"]["enabled"])
                    btn_run = gr.Button("Tạo video", variant="primary", size="lg")
                    log = gr.Textbox(label="Nhật ký (log) chạy trực tiếp", lines=18, max_lines=18,
                                     autoscroll=True, **COPY_KW,
                                     placeholder="Bấm Tạo video: các bước và output của agy hiện ở đây.")
                with gr.Column(scale=1):
                    prog = gr.Markdown(render_progress({}), label="Tiến độ")
                    video = gr.Video(label="Video hoàn chỉnh", height=560)
                    files_out = gr.File(label="Tải về", file_count="multiple")
            notes = gr.Markdown()
            with gr.Accordion("Lời đọc: sửa từng câu rồi bấm đọc lại", open=False):
                table = gr.Dataframe(headers=TABLE_HEADERS,
                                     datatype=["number", "number", "number", "str", "str", "str"],
                                     interactive=True, wrap=True)
                gr.Markdown("Sửa chữ hoặc thời gian. Cột **đọc?** ghi `có` hoặc `không`. Chỉ các câu đã sửa được đọc lại.")
                btn_revoice = gr.Button("Lưu, đọc lại câu đã sửa và ghép lại", variant="primary")

        with gr.Tab("Tạo giọng đọc"):
            gr.Markdown(
                "Các ngôn ngữ đã có sẵn giọng **Nam** và **Nữ** tạo từ mô tả, dùng được ngay. "
                "Ở đây bạn tạo thêm giọng: **mô tả giọng** (không cần file), hoặc **nhân bản từ file mẫu** "
                "(chỉ dùng giọng của bạn hoặc của người đã đồng ý).")
            with gr.Row():
                with gr.Column():
                    v_mode = gr.Radio([MODE_DESIGN, MODE_CLONE], value=MODE_DESIGN, label="Cách tạo")
                    v_lang = gr.Dropdown(label="Ngôn ngữ của giọng", value=first, choices=lang_choices)
                    v_id = gr.Textbox(label="Tên giọng (chữ thường, không dấu)", value="vi_nam_2",
                                      info="Trùng tên có sẵn thì tạo lại giọng đó; tên mới thì thêm vào danh sách.")
                    v_label = gr.Textbox(label="Tên hiển thị", value="Nam 2 (vi)")
                    with gr.Group(visible=True) as g_design:
                        picks = []
                        for group, words in DESIGN_GROUPS.items():
                            opts = [NO_PICK] + [(DESIGN_LABELS.get(w, w), w) for w in words]
                            picks.append(gr.Dropdown(label=group, choices=opts, value=NO_PICK))
                        gr.Markdown("Giọng vùng chỉ dành cho tiếng Anh. Mỗi lần tạo có thể ra một người hơi khác; "
                                    "chưa ưng thì bấm **Tạo giọng** lại để thử.")
                    with gr.Group(visible=False) as g_clone:
                        v_audio = gr.Audio(label="File giọng mẫu 10–20 giây (tải lên hoặc thu âm)",
                                           type="filepath", sources=["upload", "microphone"])
                        v_text = gr.Textbox(label="Lời trong file mẫu (không bắt buộc)", lines=2,
                                            info="Bỏ trống thì OmniVoice tự nghe.")
                    btn_voice = gr.Button("Tạo giọng", variant="primary")
                with gr.Column():
                    v_msg = gr.Markdown()
                    v_sample = gr.Audio(label="Nghe thử giọng vừa tạo", interactive=False)

        demo.load(voice_choices, inputs=lang, outputs=voice)
        lang.change(voice_choices, inputs=lang, outputs=voice)
        busy(btn_prev, "⏳ Đang đọc…", "Nghe thử").click(
            on_preview, inputs=[lang, voice, job_path], outputs=preview).then(
            *idle(btn_prev, "Nghe thử"))
        busy(btn_run, "⏳ Đang tạo video…", "Tạo video").click(
            on_run, inputs=[files, lang, voice, duration, use_qa],
            outputs=[status, prog, log, video, files_out, table, notes, job_path]).then(
            *idle(btn_run, "Tạo video"))
        busy(btn_revoice, "⏳ Đang đọc lại…", "").click(
            on_revoice, inputs=[job_path, table], outputs=[video, files_out, table]).then(
            *idle(btn_revoice, "Lưu, đọc lại câu đã sửa và ghép lại"))
        v_mode.change(lambda m: (gr.update(visible=m == MODE_DESIGN), gr.update(visible=m == MODE_CLONE)),
                      inputs=v_mode, outputs=[g_design, g_clone])
        v_lang.change(lambda c: (f"{c}_nam_2", f"Nam 2 ({c})"), inputs=v_lang, outputs=[v_id, v_label])
        busy(btn_voice, "⏳ Đang tạo giọng (lần đầu nạp model hơi lâu)…", "").click(
            on_create_voice, inputs=[v_mode, v_lang, v_id, v_label, v_audio, v_text, *picks],
            outputs=[v_sample, v_msg]).then(*idle(btn_voice, "Tạo giọng")).then(
            voice_choices, inputs=lang, outputs=voice)
    return demo


if __name__ == "__main__":
    launch_kw = {"css": CSS} if "css" in inspect.signature(gr.Blocks.launch).parameters else {}
    build_ui().queue().launch(server_name="127.0.0.1", server_port=7860, inbrowser=True, **launch_kw)
