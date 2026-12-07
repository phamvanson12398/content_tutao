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


def check_plan_outputs(job) -> list[str]:
    """Kiểm tra out/edit_plan.json của agy: đúng schema, đúng clip và mốc giây, đủ phân tích, meme, ô chat,
    lời đọc không quá nhanh. Trả về danh sách lỗi (rỗng = đạt)."""
    from .plan import build_timeline, check_plan, voice_script

    problems: list[str] = []
    plan = _load(job.edit_plan, "out/edit_plan.json", problems)
    if plan is None:
        return problems
    errs = schema_errors(plan, "edit_plan.schema.json", "edit_plan.json")
    if errs:
        return errs[:25]
    lang = job.lang
    if plan["lang"] != lang.code:
        problems.append(f"edit_plan.json: `lang` phải là \"{lang.code}\", đang là \"{plan['lang']}\".")
    clips = {}
    for name in job.config.clips:
        try:
            clips[f"input/{name}"] = probe(job.path / "input" / name)["duration"]
        except MediaError as e:
            problems.append(f"Không đọc được clip input/{name}: {e}")
    problems += check_plan(plan, clips, job.config.max_sec or 180)
    if job.config.voice_id == AUTO_VOICE:
        problems += [p.replace("voice_script.json", "edit_plan.json") for p in check_voice_design(plan)]
    if not problems:
        script = voice_script(plan, build_timeline(plan))
        for p in check_voice_lines(script, lang, script["duration"]):
            # "Câu N" là thứ tự lời đọc; kèm chữ để agy tìm đúng dòng narration
            for line in script["lines"]:
                tag = f"Câu {line['id']}"
                if p.startswith(tag + " ") or p.startswith(tag + ":"):
                    p = f"narration \"{line['text'][:40]}\" (items[{line['item']}]): " + p[len(tag):].lstrip(": ")
                    break
            problems.append(p)
    return problems


def check_qa(job) -> tuple[dict | None, list[str]]:
    problems: list[str] = []
    qa = _load(job.out / "qa.json", "out/qa.json", problems)
    if qa is not None:
        problems += schema_errors(qa, "qa.schema.json", "qa.json")
    return (qa if not problems else None), problems
