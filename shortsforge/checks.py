"""Kiểm tra kết quả agy trả về. Mọi lỗi được viết thành câu tiếng Việt để gửi lại cho agy sửa."""
from __future__ import annotations

import json
from pathlib import Path

from jsonschema import Draft202012Validator

from .config import SCHEMA_DIR
from .lang import Lang, count_units, spoken_text
from .media import MediaError, probe
from .tts import TTSError, normalize_design

AUTO_VOICE = "auto"  # giống jobs.AUTO_VOICE (tránh import vòng)

OVERLAP_TOL = 0.05
END_TOL = 0.5


def _schema(name: str) -> Draft202012Validator:
    return Draft202012Validator(json.loads((SCHEMA_DIR / name).read_text(encoding="utf-8")))


def schema_errors(data: dict, schema_name: str, file_label: str) -> list[str]:
    out = []
    for err in sorted(_schema(schema_name).iter_errors(data), key=lambda e: list(e.path)):
        where = "/".join(str(p) for p in err.path) or "(gốc)"
        out.append(f"{file_label}: trường `{where}` sai: {err.message}")
    return out


def _load(path: Path, label: str, problems: list[str]) -> dict | None:
    if not path.exists():
        problems.append(f"Thiếu file `{label}`.")
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        problems.append(f"`{label}` không phải JSON hợp lệ: {e}")
        return None


def check_voice_lines(script: dict, lang: Lang, video_duration: float | None) -> list[str]:
    """Kiểm tra mốc thời gian và tốc độ đọc của từng câu."""
    problems = []
    lines = script.get("lines", [])
    prev_end = 0.0
    prev_id = 0
    for line in lines:
        lid = line.get("id")
        t0, t1 = line["t"]
        if lid is not None and lid <= prev_id:
            problems.append(f"Câu {lid}: `id` phải tăng dần.")
        prev_id = lid or prev_id
        if t1 <= t0:
            problems.append(f"Câu {lid}: thời gian kết thúc ({t1}) phải lớn hơn bắt đầu ({t0}).")
            continue
        if video_duration and t1 > video_duration + END_TOL:
            problems.append(f"Câu {lid}: kết thúc ở {t1:.2f}s, vượt độ dài video ({video_duration:.2f}s).")
        if not line.get("voice", True):
            continue
        if t0 < prev_end - OVERLAP_TOL:
            problems.append(f"Câu {lid}: bắt đầu ở {t0:.2f}s, đè lên câu đọc trước (kết thúc {prev_end:.2f}s).")
        prev_end = max(prev_end, t1)
        if not spoken_text(line["text"]):
            problems.append(f"Câu {lid}: có `voice` nhưng không có chữ nào để đọc. Đặt `\"voice\": false`.")
            continue
        units = count_units(line["text"], lang.count_unit)
        rate = units / (t1 - t0)
        if rate > lang.max_rate:
            need = units / lang.max_rate
            problems.append(
                f"Câu {lid} quá nhanh: {units} {lang.unit_label} trong {t1 - t0:.2f}s = {rate:.1f} "
                f"{lang.unit_label}/giây (tối đa {lang.max_rate}). Rút gọn câu, hoặc nới ô thời gian lên ít nhất "
                f"{need:.1f}s nếu không đè câu khác.")
    if not any(l.get("voice", True) for l in lines):
        problems.append("Không có câu nào được đọc (mọi câu đều `voice: false`).")
    return problems


def check_voice_design(script: dict) -> list[str]:
    design = (script.get("voice_design") or "").strip()
    if not design:
        return ["voice_script.json: thiếu `voice_design` (mô tả giọng dẫn chuyện, xem `STYLE.md` mục 8)."]
    try:
        normalize_design(design)
    except TTSError as e:
        return [f"voice_script.json: `voice_design` sai. {e}"]
    return []


def check_edit_outputs(job) -> list[str]:
    problems: list[str] = []
    out: Path = job.out
    lang = job.lang

    duration = None
    if not job.video_novoice.exists():
        problems.append("Thiếu file `out/video_novoice.mp4`.")
    else:
        try:
            info = probe(job.video_novoice)
            duration = info["duration"]
            if not info["has_video"] or duration <= 0:
                problems.append("`out/video_novoice.mp4` không có hình hoặc dài 0 giây.")
            elif (info["width"], info["height"]) != (1080, 1920):
                problems.append(f"`out/video_novoice.mp4` phải là 1080×1920, hiện là {info['width']}×{info['height']}.")
            max_sec = job.config.max_sec or 180
            if duration > max_sec + 1:
                problems.append(f"Video dài {duration:.1f}s, vượt giới hạn {max_sec}s.")
        except MediaError as e:
            problems.append(f"Không đọc được `out/video_novoice.mp4`: {e}")

    script = _load(out / "voice_script.json", "out/voice_script.json", problems)
    if script is not None:
        errs = schema_errors(script, "voice_script.schema.json", "voice_script.json")
        problems += errs
        if not errs:
            if script["lang"] != lang.code:
                problems.append(f"voice_script.json: `lang` phải là \"{lang.code}\", đang là \"{script['lang']}\".")
            if duration and abs(script["duration"] - duration) > 1.0:
                problems.append(f"voice_script.json: `duration` ({script['duration']}) khác độ dài thật của video "
                                f"({duration:.2f}s).")
            problems += check_voice_lines(script, lang, duration)
            if job.config.voice_id == AUTO_VOICE:
                problems += check_voice_design(script)

    notes = _load(out / "edit_notes.json", "out/edit_notes.json", problems)
    if notes is not None:
        problems += schema_errors(notes, "edit_notes.schema.json", "edit_notes.json")
    return problems


def check_qa(job) -> tuple[dict | None, list[str]]:
    problems: list[str] = []
    qa = _load(job.out / "qa.json", "out/qa.json", problems)
    if qa is not None:
        problems += schema_errors(qa, "qa.schema.json", "qa.json")
    return (qa if not problems else None), problems
