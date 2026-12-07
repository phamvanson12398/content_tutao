"""Nối 8 trạm: giao diện → agy phân tích và viết kế hoạch → code dựng hình → OmniVoice → ghép tiếng
→ agy kiểm tra → đầu ra."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

from .agy_client import AgyError, run_agy
from .checks import check_plan_outputs, check_qa, check_voice_lines
from .config import FONT_DIR
from .jobs import Job, create_job
from .media import extract_frame, probe
from .mixer import final_mix
from .asr import transcribe_clips
from .plan import build_timeline, edit_notes, out_to_src, voice_script
from .render import RenderError, render_job
from .tts import synth_lines

STATIONS = {
    1: "Tạo job",
    2: "agy xem và phân tích clip",
    3: "agy viết kế hoạch dựng",
    4: "Dựng video (phân tích, meme, ô chat)",
    5: "OmniVoice đọc",
    6: "Ghép tiếng",
    7: "agy kiểm tra",
    8: "Đầu ra",
}

# progress(station, status, message); status: "run" | "ok" | "skip" | "fail" | "info"
Progress = Callable[[int, str, str], None]


def _noop(station: int, status: str, msg: str) -> None:
    pass


class PipelineError(RuntimeError):
    pass


def _bullets(items: list[str]) -> str:
    return "\n".join(f"- {p}" for p in items)


def _run_fix(job: Job, settings: dict, problems: list[str], progress: Progress) -> None:
    job.write_template("FIX.md", "FIX.md", problems=_bullets(problems))
    (job.out / "DONE").unlink(missing_ok=True)
    progress(2, "run", "Đang nghe lời thoại trong clip…")
    transcribe_clips(job, settings, log=lambda m: (job.log(m), progress(0, "info", m + "\n")))
    progress(2, "run", "agy đang xem clip và viết kế hoạch dựng…")
    run_agy(settings, "Đọc file FIX.md trong thư mục hiện tại và sửa đúng các lỗi trong đó.",
            cwd=job.path, log_file=job.log_dir / "agy.log", add_dirs=[FONT_DIR],
            on_output=lambda c: progress(0, "info", c))


def plan_until_ok(job: Job, settings: dict, progress: Progress = _noop) -> dict:
    """Kiểm tra kế hoạch của agy, gửi lại agy sửa cho tới khi đạt (tối đa agy.retries lần)."""
    problems = check_plan_outputs(job)
    tries = 0
    while problems and tries < int(settings["agy"]["retries"]):
        tries += 1
        job.log(f"Kế hoạch còn {len(problems)} lỗi, gửi lại lần {tries}:\n" + _bullets(problems))
        progress(3, "run", f"Kế hoạch còn {len(problems)} lỗi, nhờ agy sửa (lần {tries})…")
        _run_fix(job, settings, problems, progress)
        problems = check_plan_outputs(job)
    if problems:
        for st in (2, 3):
            progress(st, "fail", "")
        raise PipelineError("agy chưa viết đúng kế hoạch dựng sau khi sửa:\n" + _bullets(problems))
    return json.loads(job.edit_plan.read_text(encoding="utf-8"))


def agy_plan(job: Job, settings: dict, progress: Progress = _noop) -> dict:
    """Trạm 2–3: agy xem, phân tích và viết out/edit_plan.json."""
    for st in (2, 3):
        progress(st, "run", "agy đang xem clip và viết kế hoạch dựng…")
    (job.out / "DONE").unlink(missing_ok=True)
    progress(2, "run", "Đang nghe lời thoại trong clip…")
    transcribe_clips(job, settings, log=lambda m: (job.log(m), progress(0, "info", m + "\n")))
    progress(2, "run", "agy đang xem clip và viết kế hoạch dựng…")
    run_agy(settings, "Đọc file TASK.md trong thư mục hiện tại và làm đúng, đủ mọi yêu cầu trong đó.",
            cwd=job.path, log_file=job.log_dir / "agy.log", add_dirs=[FONT_DIR],
            on_output=lambda chunk: progress(0, "info", chunk))
    plan = plan_until_ok(job, settings, progress)
    counts: dict[str, int] = {}
    for it in plan["items"]:
        counts[it["type"]] = counts.get(it["type"], 0) + 1
    progress(2, "ok", f"{len(plan['segments'])} câu chuyện")
    msg = (f"{counts.get('narration', 0)} lời dẫn, "
           f"{sum(counts.get(k, 0) for k in ('circle', 'arrow', 'zoom'))} phân tích, "
           f"{counts.get('meme', 0)} meme, {counts.get('chat', 0) + counts.get('bubble', 0)} ô chat/bong bóng"
           + (f", {counts['offscreen']} cảnh tái hiện cuộc nói chuyện" if counts.get('offscreen') else ""))
    if job.config.voice_id == "auto":
        msg += f". Giọng AI chọn: {plan['voice_design']}"
        if plan.get("voice_design_reason"):
            msg += f" ({plan['voice_design_reason']})"
    job.log(msg)
    progress(3, "ok", msg)
    return plan


def build_video(job: Job, plan: dict, settings: dict, progress: Progress = _noop) -> dict:
    """Trạm 4: code tự dựng video theo kế hoạch, rồi sinh voice_script.json và edit_notes.json."""
    progress(4, "run", "Đang dựng hình…")
    pieces = build_timeline(plan)
    try:
        render_job(job, plan, settings, progress=lambda m: progress(4, "run", m))
    except RenderError as e:
        progress(4, "fail", str(e))
        raise PipelineError(str(e)) from e
    script = voice_script(plan, pieces)
    job.save_json("voice_script.json", script)
    notes = edit_notes(plan, pieces)
    job.save_json("edit_notes.json", notes)
    progress(4, "ok", f"{notes['duration']:.0f} giây. {notes['duration_reason']}")
    return script


def voice_and_mix(job: Job, settings: dict, progress: Progress = _noop,
                  only_ids: set[int] | None = None) -> Path:
    """Trạm 5–6: OmniVoice đọc rồi ghép vào video."""
    script = job.load_json("voice_script.json")
    progress(5, "run", "Đang nạp OmniVoice…")
    synth_lines(job, script, settings, only_ids=only_ids,
                progress=lambda i, n, text: progress(5, "run", f"Câu {i}/{n}: {text[:60]}"))
    progress(5, "ok", "")
    progress(6, "run", "Đang ghép tiếng…")
    out = final_mix(job, script, settings)
    progress(6, "ok", "")
    return out


def qa_round(job: Job, settings: dict, progress: Progress = _noop) -> list[dict]:
    """Trạm 7: agy chấm bản cuối, trả về các lỗi mức high."""
    progress(7, "run", "agy đang xem bản cuối…")
    (job.out / "qa.json").unlink(missing_ok=True)
    job.write_template("REVIEW.md", "REVIEW.md")
    run_agy(settings, "Đọc file REVIEW.md trong thư mục hiện tại và làm đúng yêu cầu trong đó.",
            cwd=job.path, log_file=job.log_dir / "agy_qa.log",
            on_output=lambda c: progress(0, "info", c))
    qa, problems = check_qa(job)
    if qa is None:
        job.log("Không đọc được qa.json, bỏ qua vòng kiểm tra:\n" + _bullets(problems))
        progress(7, "skip", "agy không trả kết quả chấm hợp lệ, bỏ qua")
        return []
    return [i for i in qa["issues"] if i["severity"] == "high"]


def finish(job: Job, progress: Progress = _noop) -> dict:
    """Trạm 8: ảnh bìa và caption."""
    progress(8, "run", "")
    notes = job.load_json("edit_notes.json")
    duration = probe(job.final)["duration"]
    thumb = extract_frame(job.final, min(notes.get("thumbnail_t", 1.0), max(duration - 0.1, 0)),
                          job.out / "thumbnail.jpg")
    pub = notes["publish"]
    caption = job.out / "caption.txt"
    tags = " ".join(t if t.startswith("#") else f"#{t}" for t in pub.get("hashtags", []))
    caption.write_text(f"{pub['title']}\n\n{pub['caption']}\n\n{tags}\n", encoding="utf-8")
    progress(8, "ok", str(job.final))
    return {"video": job.final, "thumbnail": thumb, "caption": caption, "job": job.path}


def run_pipeline(clips: list[Path], lang: str, voice_id: str | None, max_sec: int | None,
                 settings: dict, qa: bool | None = None, bgm: Path | None = None,
                 progress: Progress = _noop) -> dict:
    qa = settings["qa"]["enabled"] if qa is None else qa
    progress(1, "run", "")
    job = create_job(Path(settings["jobs_dir"]), clips, lang, voice_id, max_sec, qa=qa, bgm=bgm)
    progress(1, "ok", job.path.name)
    try:
        plan = agy_plan(job, settings, progress)
        build_video(job, plan, settings, progress)
        voice_and_mix(job, settings, progress)

        if qa:
            for rnd in range(1, int(settings["qa"]["max_rounds"]) + 1):
                issues = qa_round(job, settings, progress)
                if not issues:
                    progress(7, "ok", "Không còn lỗi nghiêm trọng")
                    break
                job.log(f"QA vòng {rnd}: {len(issues)} lỗi")
                if rnd == int(settings["qa"]["max_rounds"]):
                    progress(7, "ok", f"Còn {len(issues)} lỗi sau {rnd} vòng, xem out/qa.json")
                    break
                fix = [f"[{i['t']:.1f}s] ({i['type']}) {i['desc']}" + (f" → {i['fix']}" if i.get("fix") else "")
                       for i in issues]
                progress(7, "run", f"Vòng {rnd}: {len(issues)} lỗi, nhờ agy sửa kế hoạch…")
                _run_fix(job, settings, fix, progress)
                plan = plan_until_ok(job, settings, progress)
                build_video(job, plan, settings, progress)
                voice_and_mix(job, settings, progress)
        else:
            progress(7, "skip", "Đã tắt")
        return finish(job, progress)
    except (AgyError, PipelineError) as e:
        job.log(f"LỖI: {e}")
        raise


def update_script_and_revoice(job: Job, new_lines: list[dict], settings: dict,
                              progress: Progress = _noop) -> tuple[list[str], Path | None]:
    """Dùng cho giao diện: sửa lời dẫn (chữ, thời gian, đọc hay không), ghi vào kế hoạch, dựng lại hình
    (phụ đề khớp lời mới), chỉ đọc lại các câu thay đổi, rồi ghép lại."""
    script = job.load_json("voice_script.json")
    plan = json.loads(job.edit_plan.read_text(encoding="utf-8"))
    pieces = build_timeline(plan)
    old = {l["id"]: l for l in script["lines"]}
    changed: set[int] = set()
    problems: list[str] = []
    for nl in new_lines:
        ol = old.get(nl["id"])
        if ol is None:
            problems.append(f"Câu {nl['id']}: không thêm câu mới ở đây được, chỉ sửa câu có sẵn.")
            continue
        if ol["text"] == nl["text"] and ol["t"] == nl["t"] and ol.get("voice", True) == nl.get("voice", True):
            continue
        changed.add(nl["id"])
        item = plan["items"][ol["item"]]
        item["text"] = nl["text"]
        item["voice"] = nl.get("voice", True)
        if nl["t"] != ol["t"]:
            a = out_to_src(pieces, item["seg"], nl["t"][0])
            b = out_to_src(pieces, item["seg"], nl["t"][1])
            if a is None or b is None or b <= a:
                problems.append(f"Câu {nl['id']}: thời gian {nl['t']} phải nằm trong câu chuyện của nó "
                                "và không rơi vào đoạn phát lại chậm.")
                continue
            item["t"] = [a, b]
    if problems:
        return problems, None
    new_script = voice_script(plan, pieces)
    problems = check_voice_lines(new_script, job.lang, new_script["duration"])
    if problems:
        return problems, None
    job.edit_plan.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    job.log(f"Sửa tay lời đọc: câu {sorted(changed)}")
    build_video(job, plan, settings, progress)
    by_item = {l["item"]: l["id"] for l in job.load_json("voice_script.json")["lines"]}
    moved = any(old[i]["t"] != next(n["t"] for n in new_lines if n["id"] == i) for i in changed)
    # đổi thời gian có thể đổi thứ tự câu (và số thứ tự file đọc), nên đọc lại tất cả cho chắc
    redo = None if moved else {by_item[old[i]["item"]] for i in changed if old[i]["item"] in by_item}
    out = voice_and_mix(job, settings, progress, only_ids=redo)
    finish(job, progress)
    return [], out
