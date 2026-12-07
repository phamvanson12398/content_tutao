"""Nối 8 trạm: giao diện → agy (xem, viết, dựng) → OmniVoice → ghép tiếng → agy kiểm tra → đầu ra."""
from __future__ import annotations

from pathlib import Path
from typing import Callable

from .agy_client import AgyError, run_agy
from .checks import check_edit_outputs, check_qa, check_voice_lines
from .config import FONT_DIR
from .jobs import Job, create_job
from .media import extract_frame, probe
from .mixer import final_mix
from .tts import synth_lines

STATIONS = {
    1: "Tạo job",
    2: "agy xem clip",
    3: "agy viết kịch bản",
    4: "agy dựng video",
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


def agy_edit(job: Job, settings: dict, progress: Progress = _noop) -> dict:
    """Trạm 2–4: agy xem, viết và dựng. Kiểm tra kết quả và gửi lại agy sửa nếu sai."""
    for st in (2, 3, 4):
        progress(st, "run", "agy đang làm việc (xem clip, viết kịch bản, dựng video)…")
    out_cb = lambda chunk: progress(0, "info", chunk)  # noqa: E731
    (job.out / "DONE").unlink(missing_ok=True)
    run_agy(settings, "Đọc file TASK.md trong thư mục hiện tại và làm đúng, đủ mọi yêu cầu trong đó.",
            cwd=job.path, log_file=job.log_dir / "agy.log", add_dirs=[FONT_DIR], on_output=out_cb)

    problems = check_edit_outputs(job)
    tries = 0
    while problems and tries < int(settings["agy"]["retries"]):
        tries += 1
        job.log(f"Kết quả agy còn {len(problems)} lỗi, gửi lại lần {tries}:\n" + _bullets(problems))
        progress(4, "run", f"Kết quả còn {len(problems)} lỗi, nhờ agy sửa (lần {tries})…")
        job.write_template("FIX.md", "FIX.md", problems=_bullets(problems))
        (job.out / "DONE").unlink(missing_ok=True)
        run_agy(settings, "Đọc file FIX.md trong thư mục hiện tại và sửa đúng các lỗi trong đó.",
                cwd=job.path, log_file=job.log_dir / "agy.log", add_dirs=[FONT_DIR], on_output=out_cb)
        problems = check_edit_outputs(job)
    if problems:
        for st in (2, 3, 4):
            progress(st, "fail", "")
        raise PipelineError("agy chưa tạo đúng kết quả sau khi sửa:\n" + _bullets(problems))

    notes = job.load_json("edit_notes.json")
    progress(2, "ok", f"{len(notes['segments'])} câu chuyện")
    script = job.load_json("voice_script.json")
    voiced = sum(1 for l in script["lines"] if l.get("voice", True))
    msg = f"{voiced} câu lời đọc"
    if job.config.voice_id == "auto":
        msg += f". Giọng AI chọn: {script['voice_design']}"
        if script.get("voice_design_reason"):
            msg += f" ({script['voice_design_reason']})"
        job.log(msg)
    progress(3, "ok", msg)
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
        agy_edit(job, settings, progress)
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
                job.write_template("FIX.md", "FIX.md", problems=_bullets(fix))
                progress(7, "run", f"Vòng {rnd}: {len(issues)} lỗi, nhờ agy sửa…")
                (job.out / "DONE").unlink(missing_ok=True)
                run_agy(settings, "Đọc file FIX.md trong thư mục hiện tại và sửa đúng các lỗi trong đó.",
                        cwd=job.path, log_file=job.log_dir / "agy.log", add_dirs=[FONT_DIR],
                        on_output=lambda c: progress(0, "info", c))
                problems = check_edit_outputs(job)
                if problems:
                    raise PipelineError("Sau khi sửa theo QA, kết quả agy bị lỗi:\n" + _bullets(problems))
                voice_and_mix(job, settings, progress)
        else:
            progress(7, "skip", "Đã tắt")
        return finish(job, progress)
    except (AgyError, PipelineError) as e:
        job.log(f"LỖI: {e}")
        raise


def update_script_and_revoice(job: Job, new_lines: list[dict], settings: dict,
                              progress: Progress = _noop) -> tuple[list[str], Path | None]:
    """Dùng cho giao diện: lưu lời đọc đã sửa, chỉ đọc lại các câu thay đổi, rồi ghép lại."""
    script = job.load_json("voice_script.json")
    old = {l["id"]: l for l in script["lines"]}
    changed = set()
    for nl in new_lines:
        ol = old.get(nl["id"])
        if ol is None or ol["text"] != nl["text"] or ol["t"] != nl["t"] or ol.get("voice", True) != nl.get("voice", True):
            changed.add(nl["id"])
    script["lines"] = new_lines
    problems = check_voice_lines(script, job.lang, script["duration"])
    if problems:
        return problems, None
    job.save_json("voice_script.json", script)
    voiced_changed = {i for i in changed if any(l["id"] == i and l.get("voice", True) for l in new_lines)}
    job.log(f"Sửa tay lời đọc: câu {sorted(changed)}")
    out = voice_and_mix(job, settings, progress, only_ids=voiced_changed)
    finish(job, progress)
    return [], out
