"""Giao diện ShortsForge. Chạy: python app.py rồi mở http://127.0.0.1:6868"""
from __future__ import annotations

import html
import inspect
import json
import os
import queue
import shutil
import threading
import time
import traceback
from datetime import datetime
from pathlib import Path

import gradio as gr

from shortsforge.config import ROOT, load_settings
from shortsforge.history import KINDS, list_jobs, versions
from shortsforge.lang import list_langs, load_lang
from shortsforge.pipeline import AUTO, STEPS, rerender, revise, run

SETTINGS = load_settings()
LANGS = {l.code: l for l in list_langs()}
DURATIONS = {"Tự động (AI quyết theo nội dung)": None, "Tối đa 1 phút": 60, "Tối đa 2 phút": 120,
             "Tối đa 3 phút": 180}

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


def status(kind: str, text: str, elapsed: float | None = None) -> str:
    if kind == "idle":
        return '<div class="sf-status">Sẵn sàng. Thả clip rồi bấm <b>&nbsp;Tạo video</b>.</div>'
    icon = {"run": '<div class="sf-spin"></div>', "ok": "✅", "fail": "❌"}[kind]
    t = ""
    if elapsed is not None:
        s = int(elapsed)
        t = f'<span class="sf-time">⏱ {s // 60:02d}:{s % 60:02d}</span>'
    return f'<div class="sf-status sf-{kind}">{icon}<span>{html.escape(text)}</span>{t}</div>'


def save_error(where: str) -> str:
    (ROOT / "logs").mkdir(exist_ok=True)
    with open(ROOT / "logs" / "errors.log", "a", encoding="utf-8") as f:
        f.write(f"\n===== {datetime.now():%Y-%m-%d %H:%M:%S} {where} =====\n{traceback.format_exc()}")
    return "logs/errors.log"


def voice_choices(code: str):
    lang = load_lang(code)
    choices = [("Tự động (AI chọn giọng theo nội dung)", AUTO)]
    choices += [(f"{v.get('label', v['id'])} · {v['design']}", v["design"]) for v in lang.voices if v.get("design")]
    return gr.update(choices=choices, value=AUTO)


def files_of(job_path: str) -> list[str]:
    p = Path(job_path)
    return [str(f) for f in (p / "out" / "final.mp4", p / "out" / "thumbnail.jpg", p / "out" / "publish.txt",
                             p / "plan.json") if f.exists()]


def _work(task, *args):
    """Chạy task trong luồng riêng; trả về generator cập nhật trạng thái + log mỗi giây."""
    events: queue.Queue = queue.Queue()
    result: dict = {}
    log: list[str] = []
    step = {"n": 1, "msg": "Đang khởi động…"}
    start = time.time()

    def progress(n: int, msg: str) -> None:
        events.put((n, msg))

    def target():
        try:
            result["ok"] = task(*args, progress)
        except Exception as e:  # noqa: BLE001
            result["err"] = f"{e}\n(chi tiết: {save_error(task.__name__)})"

    th = threading.Thread(target=target, daemon=True)
    th.start()
    while th.is_alive() or not events.empty():
        try:
            n, msg = events.get(timeout=1)
            if n == 0:  # output thô của agy
                log.append(msg.rstrip())
            else:
                step.update(n=n, msg=msg)
                log.append(f"[{time.strftime('%H:%M:%S')}] {n}/5 {STEPS[n]}: {msg}")
            del log[:-400]
        except queue.Empty:
            pass
        text = f"Bước {step['n']}/5 · {STEPS[step['n']]}: {step['msg'][:90]}"
        yield "run", text, time.time() - start, "\n".join(log), result
    yield ("fail" if "err" in result else "ok"), result.get("err", ""), time.time() - start, "\n".join(log), result


def on_run(files, lang_code, voice, duration_label):
    if not files:
        raise gr.Error("Hãy thả ít nhất một clip.")
    clips = [Path(f if isinstance(f, str) else f.name) for f in files]
    max_sec = DURATIONS.get(duration_label)
    for kind, text, el, log, res in _work(run, clips, lang_code, voice or AUTO, max_sec, SETTINGS):
        if kind == "run":
            yield status("run", text, el), log, None, [], "", gr.update()
        elif kind == "fail":
            yield status("fail", "Lỗi: " + text.splitlines()[0], el), log + "\n\nLỖI:\n" + text, None, [], "", gr.update()
        else:
            r = res["ok"]
            job = str(r["job"].path)
            plan = r["plan"]
            notes = "\n".join(f"- {s['emoji']} **{s['title1']} / {s['title2']}**: {s['summary']}" for s in plan["stories"])
            yield (status("ok", f"Xong! Video {r['duration']:.0f} giây · job {r['job'].id}", el), log,
                   str(r["video"]), files_of(job), notes, job)


def on_rerender(job_path):
    if not job_path or not Path(job_path).exists():
        raise gr.Error("Chưa có job. Tạo video trước, hoặc dán đường dẫn thư mục job.")
    for kind, text, el, log, res in _work(rerender, Path(job_path), SETTINGS):
        if kind == "run":
            yield status("run", text, el), log, None, []
        elif kind == "fail":
            yield status("fail", "Lỗi: " + text.splitlines()[0], el), log + "\n\nLỖI:\n" + text, None, []
        else:
            yield status("ok", f"Dựng lại xong ({res['ok']['duration']:.0f} giây)", el), log, \
                str(res["ok"]["video"]), files_of(job_path)


def on_revise(job_path, feedback):
    if not job_path or not Path(job_path).exists():
        raise gr.Error("Chưa có video để sửa. Tạo video trước, hoặc dán đường dẫn thư mục job.")
    if not (feedback or "").strip():
        raise gr.Error("Hãy viết góp ý trước, ví dụ: đoạn giây 20 phân tích kỹ hơn, vòng tròn lệch sang phải.")
    for kind, text, el, log, res in _work(revise, Path(job_path), feedback, SETTINGS):
        if kind == "run":
            yield status("run", text, el), log, None, [], feedback
        elif kind == "fail":
            yield status("fail", "Lỗi: " + text.splitlines()[0], el), log + "\n\nLỖI:\n" + text, None, [], feedback
        else:
            yield status("ok", f"Đã sửa theo góp ý ({res['ok']['duration']:.0f} giây). Còn gì thì góp ý tiếp.", el), \
                log, str(res["ok"]["video"]), files_of(job_path), ""


# ---------------------------------------------------------------- lịch sử
def jobs_dir() -> Path:
    d = Path(SETTINGS["jobs_dir"])
    return d if d.is_absolute() else ROOT / d


def job_choices(selected: str | None = None):
    rows = list_jobs(jobs_dir())
    choices = [(f"{r['created']} · {r['title'] or ', '.join(r['clips'])[:50]} · {r['versions']} bản · {r['status']}",
                r["path"]) for r in rows]
    value = selected if selected in [c[1] for c in choices] else (choices[0][1] if choices else None)
    return gr.update(choices=choices, value=value)


def version_choices(job_path: str | None):
    vs = versions(Path(job_path)) if job_path else []
    choices = [(f"Bản {v['n']} · {KINDS.get(v['kind'], v['kind'])} · {v['time']} · {v['duration']:.0f} giây",
                v["n"]) for v in reversed(vs)]
    return gr.update(choices=choices, value=choices[0][1] if choices else None)


def show_version(job_path: str | None, n):
    if not job_path:
        return None, "Chưa có video nào.", []
    p = Path(job_path)
    vs = versions(p)
    try:
        cfg = json.loads((p / "job.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cfg = {}
    lines = [f"**Job:** `{p}`",
             f"**Clip:** {', '.join(cfg.get('clips', [])) or '—'} · **Ngôn ngữ:** {cfg.get('lang', '')} · "
             f"**Giọng:** {cfg.get('voice', '')}"]
    if not vs:
        lines.append("\nVideo này chưa dựng xong (có thể bị lỗi). Xem `logs/job.log` trong thư mục job.")
        return None, "\n\n".join(lines), []
    lines.append("\n**Các phiên bản:**")
    for v in vs:
        mark = " ◀ đang xem" if v["n"] == n else ""
        what = f": {v['feedback']}" if v.get("feedback") else ""
        lines.append(f"- Bản {v['n']} ({v['time']}, {v['duration']:.0f} giây) · "
                     f"{KINDS.get(v['kind'], v['kind'])}{html.escape(what)}{mark}")
    cur = next((v for v in vs if v["n"] == n), vs[-1])
    d = p / "history" / f"{cur['n']:02d}"
    pub = d / "publish.txt"
    if pub.exists():
        lines.append("\n**Tiêu đề / mô tả đăng:**\n```\n" + pub.read_text(encoding="utf-8").strip() + "\n```")
    files = [str(f) for f in (d / "video.mp4", d / "thumbnail.jpg", d / "publish.txt", d / "plan.json") if f.exists()]
    video = str(d / "video.mp4") if (d / "video.mp4").exists() else None
    return video, "\n\n".join(lines[:2]) + "\n" + "\n".join(lines[2:]), files


def restore_version(job_path: str | None, n):
    """Quay lại bản cũ: lấy plan.json và video của bản đó làm bản hiện tại để góp ý tiếp từ đó."""
    if not job_path or not n:
        raise gr.Error("Chọn video và phiên bản trước.")
    d = Path(job_path) / "history" / f"{int(n):02d}"
    shutil.copy(d / "plan.json", Path(job_path) / "plan.json")
    (Path(job_path) / "out").mkdir(exist_ok=True)
    if (d / "video.mp4").exists():
        shutil.copy(d / "video.mp4", Path(job_path) / "out" / "final.mp4")
    gr.Info(f"Đã lấy bản {n} làm bản hiện tại. Góp ý tiếp sẽ sửa từ bản này.")
    return open_in_editor(job_path)


def open_in_editor(job_path: str | None):
    if not job_path:
        raise gr.Error("Chọn một video trước.")
    final = Path(job_path) / "out" / "final.mp4"
    return (gr.update(selected="make"), job_path, str(final) if final.exists() else None, files_of(job_path),
            status("ok", "Đã mở video từ lịch sử. Gõ góp ý rồi bấm Sửa tiếp theo góp ý."))


def build_ui() -> gr.Blocks:
    first = "vi" if "vi" in LANGS else next(iter(LANGS))
    copy_kw = {"buttons": ["copy"]} if "buttons" in inspect.signature(gr.Textbox.__init__).parameters \
        else {"show_copy_button": True}
    with gr.Blocks(title="ShortsForge") as ui:
        gr.Markdown("# ShortsForge\nVideo giao thông có phân tích: agy xem clip và viết kế hoạch, "
                    "OmniVoice lồng giọng, ShortsForge tự dựng.")
        with gr.Tabs() as tabs:
          with gr.Tab("Làm video", id="make"):
            with gr.Row():
              with gr.Column(scale=1):
                files = gr.File(label="Clip nguồn (nhiều clip thì dựng từng clip rồi nối theo thứ tự trong ô này)", file_count="multiple",
                                file_types=["video"])
                lang = gr.Dropdown([(l.name, l.code) for l in LANGS.values()], value=first, label="Ngôn ngữ video")
                voice = gr.Dropdown(label="Giọng đọc", allow_custom_value=True,
                                    info="Hoặc gõ mô tả, ví dụ: male, young adult, moderate pitch")
                duration = gr.Dropdown(list(DURATIONS), value=next(iter(DURATIONS)), label="Thời lượng")
                go = gr.Button("Tạo video", variant="primary", size="lg")
                state = gr.HTML(status("idle", ""))
                log = gr.Textbox(label="Nhật ký", lines=14, max_lines=14, autoscroll=True, **copy_kw)
              with gr.Column(scale=1):
                video = gr.Video(label="Kết quả", height=640)
                out_files = gr.File(label="Tải về", file_count="multiple")
                notes = gr.Markdown()
                feedback = gr.Textbox(label="Góp ý để sửa tiếp", lines=4,
                                      placeholder="Ví dụ: giây 20 dừng lại phân tích kỹ hơn; vòng tròn ở giây 35 lệch, "
                                                  "phải khoanh chiếc xe máy; phụ đề gốc ở góc trên chưa mờ; giọng đọc "
                                                  "chậm lại.")
                fix = gr.Button("Sửa tiếp theo góp ý", variant="primary")
                with gr.Accordion("Sửa tay rồi dựng lại", open=False):
                    gr.Markdown("Mở `plan.json` trong thư mục job, sửa chữ / mốc giây / toạ độ, lưu lại rồi bấm "
                                "Dựng lại. Không gọi lại agy; câu đọc không đổi thì không đọc lại.")
                    job_path = gr.Textbox(label="Thư mục job")
                    again = gr.Button("Dựng lại từ plan.json")
          with gr.Tab("Lịch sử", id="history") as tab_hist:
            gr.Markdown("Mọi video đã làm, mỗi lần tạo / góp ý / sửa tay là một **phiên bản** riêng, xem lại được.")
            with gr.Row():
              with gr.Column(scale=1):
                with gr.Row():
                    pick_job = gr.Dropdown(label="Video đã làm (mới nhất trước)", scale=4)
                    refresh = gr.Button("Làm mới", scale=1)
                pick_ver = gr.Dropdown(label="Phiên bản")
                h_info = gr.Markdown()
                with gr.Row():
                    open_btn = gr.Button("Mở để góp ý tiếp", variant="primary")
                    restore_btn = gr.Button("Quay lại bản này")
              with gr.Column(scale=1):
                h_video = gr.Video(label="Xem lại", height=640)
                h_files = gr.File(label="Tải về bản này", file_count="multiple")
        lang.change(voice_choices, lang, voice)
        ui.load(voice_choices, lang, voice)
        go.click(on_run, [files, lang, voice, duration], [state, log, video, out_files, notes, job_path])
        again.click(on_rerender, [job_path], [state, log, video, out_files])
        fix.click(on_revise, [job_path, feedback], [state, log, video, out_files, feedback])

        tab_hist.select(job_choices, pick_job, pick_job)
        refresh.click(job_choices, pick_job, pick_job)
        pick_job.change(version_choices, pick_job, pick_ver)
        pick_ver.change(show_version, [pick_job, pick_ver], [h_video, h_info, h_files])
        open_btn.click(open_in_editor, pick_job, [tabs, job_path, video, out_files, state])
        restore_btn.click(restore_version, [pick_job, pick_ver], [tabs, job_path, video, out_files, state])
    return ui


if __name__ == "__main__":
    kw = {"css": CSS} if "css" in inspect.signature(gr.Blocks.launch).parameters else {}
    # ChayServer.bat đặt các biến này: SHORTSFORGE_HOST=0.0.0.0 để máy khác trong mạng LAN mở được
    host = os.environ.get("SHORTSFORGE_HOST", "127.0.0.1")
    port = int(os.environ.get("SHORTSFORGE_PORT", "6868"))
    browser = os.environ.get("SHORTSFORGE_BROWSER", "1") != "0"
    build_ui().queue().launch(server_name=host, server_port=port, inbrowser=browser, **kw)
