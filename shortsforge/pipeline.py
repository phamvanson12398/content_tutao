"""Luồng làm một video:

1. Chuẩn bị: chép clip vào job, chụp ảnh lưới từng giây, nghe lời thoại (Whisper), viết TASK.md cho agy.
2. agy xem clip, phân tích tình huống, viết plan.json (cảnh, lời dẫn, khoanh, mũi tên, hội thoại...).
3. Code kiểm tra plan.json; sai thì gửi agy sửa (FIX.md).
4. OmniVoice đọc lời dẫn (giọng AI chọn hoặc giọng bạn chọn).
5. Code dựng hình + ghép tiếng thành out/final.mp4.
"""
from __future__ import annotations

import json
import re
import shutil
import string
import time
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable

from .agy_client import run_agy
from .asr import transcribe_clips
from .config import FONT_DIR, SCHEMA_DIR, STYLE_FILE, TEMPLATE_DIR
from .fonts import download_fonts, font_ok
from .frames import grid_frames
from .history import record
from .lang import Lang, load_lang
from .media import MediaError, probe, require_ffmpeg
from .music import catalog_markdown as music_list, library as music_library
from .plan import timeline, validate, voice_lines
from .render import Renderer
from .silhouette import catalog_markdown as icon_list
from .stickers import catalog_markdown as meme_list
from .voice import locked_voice, normalize_design, synth

AUTO = "auto"
STEPS = {1: "Chuẩn bị clip", 2: "agy xem và phân tích", 3: "Kiểm tra kế hoạch", 4: "Lồng giọng", 5: "Dựng video"}
Progress = Callable[[int, str], None]


class PipelineError(RuntimeError):
    pass


@dataclass
class JobConfig:
    lang: str
    voice: str            # "auto" = AI chọn, hoặc mô tả giọng
    max_sec: int | None   # None = tự động (tối đa settings.max_sec)
    clips: list


class Job:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.config = JobConfig(**json.loads((self.path / "job.json").read_text(encoding="utf-8")))

    @property
    def id(self) -> str:
        return self.path.name

    @property
    def lang(self) -> Lang:
        return load_lang(self.config.lang)

    @property
    def plan_file(self) -> Path:
        return self.path / "plan.json"

    @property
    def final(self) -> Path:
        return self.path / "out" / "final.mp4"

    def log(self, msg: str) -> None:
        (self.path / "logs").mkdir(exist_ok=True)
        with open(self.path / "logs" / "job.log", "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now():%H:%M:%S}] {msg}\n")

    def clip_lengths(self) -> dict[str, float]:
        return {f"input/{n}": probe(self.path / "input" / n)["duration"] for n in self.config.clips}


def _safe(name: str) -> str:
    stem = re.sub(r"[^\w.-]+", "_", Path(name).stem, flags=re.UNICODE).strip("_")[:40] or "clip"
    return stem + Path(name).suffix.lower()


def _template(name: str, **values) -> str:
    return string.Template((TEMPLATE_DIR / name).read_text(encoding="utf-8")).safe_substitute(**values)


def create_job(clips: list[Path], lang_code: str, voice: str, max_sec: int | None, settings: dict,
               log: Callable[[str], None] = print) -> Job:
    require_ffmpeg()
    if not clips:
        raise PipelineError("Chưa có clip nào.")
    lang = load_lang(lang_code)
    if voice != AUTO:
        voice = normalize_design(voice)
    missing = [lang.font_file(r) for r in ("title", "subtitle") if not font_ok(lang.font_file(r))]
    if missing:
        download_fonts(missing, log)
        if any(not font_ok(m) for m in missing):
            raise PipelineError(f"Thiếu font {', '.join(missing)} và không tải được (kiểm tra mạng). "
                                f"Tải từ fonts.google.com rồi chép vào {FONT_DIR}")

    path = Path(settings["jobs_dir"]) / datetime.now().strftime("%Y%m%d-%H%M%S")
    while path.exists():
        path = path.with_name(path.name + "_")
    (path / "input").mkdir(parents=True)
    names = []
    for i, clip in enumerate(clips, 1):
        clip = Path(clip)
        info = probe(clip)
        if not info["has_video"]:
            raise MediaError(f"{clip.name} không có hình.")
        name = f"{i:02d}_{_safe(clip.name)}"
        shutil.copy2(clip, path / "input" / name)
        names.append(name)
    cfg = JobConfig(lang=lang.code, voice=voice, max_sec=max_sec, clips=names)
    (path / "job.json").write_text(json.dumps(asdict(cfg), ensure_ascii=False, indent=2), encoding="utf-8")
    job = Job(path)

    shutil.copy2(STYLE_FILE, path / "STYLE.md")
    shutil.copy2(SCHEMA_DIR / "plan.schema.json", path / "plan.schema.json")
    clip_lines = []
    for name in names:
        info = probe(path / "input" / name)
        try:
            grid_frames(path / "input" / name, path / "work" / "frames" / Path(name).stem)
        except Exception as e:  # noqa: BLE001  ảnh lưới chỉ để agy tham khảo
            job.log(f"Không tạo được ảnh lưới cho {name}: {e}")
        clip_lines.append(f"- `input/{name}`: {info['duration']:.1f} giây, {info['width']}×{info['height']}"
                          + ("" if info["has_audio"] else ", không có tiếng"))
    limit = max_sec or int(settings["max_sec"])
    (path / "TASK.md").write_text(_template(
        "TASK.md", job_id=job.id, lang_code=lang.code, lang_name=lang.agy_name, clip_list="\n".join(clip_lines),
        duration_rule=(f"tối đa **{max_sec} giây**" if max_sec else
                       f"**tự quyết** theo nội dung: giữ trọn mạch chuyện, cắt đoạn chết, phân tích kỹ nên video thường **dài hơn "
                       f"clip gốc** (tối đa {limit} giây)"),
        voice_rule=("**Bạn tự chọn**: ghi `voice` (mô tả giọng) và `voice_reason` theo STYLE.md mục 8."
                    if voice == AUTO else f"Đã chọn sẵn ({voice}), không ghi `voice`."),
        max_rate=lang.max_rate, unit_label=lang.unit_label, sub_max_chars=lang.sub_max_chars,
        meme_list=meme_list(), icon_list=icon_list(), music_list=music_list(),
    ), encoding="utf-8")
    job.log(f"Tạo job {job.id}: {len(names)} clip, ngôn ngữ {lang.code}, giọng {voice}, "
            f"thời lượng {max_sec or 'tự động'}")
    return job


def _bullets(items: list[str]) -> str:
    return "\n".join(f"- {x}" for x in items)


def _agy(job: Job, settings: dict, prompt: str, progress: Progress) -> None:
    run_agy(settings, prompt, cwd=job.path, log_file=job.path / "logs" / "agy.log",
            on_output=lambda chunk: progress(0, chunk))


def _check_loop(job: Job, settings: dict, progress: Progress) -> dict:
    """Kiểm tra plan.json; còn lỗi thì gửi agy sửa, tối đa agy.retries lần."""
    lang = job.lang
    clips = job.clip_lengths()
    limit = job.config.max_sec or int(settings["max_sec"])
    need_voice = job.config.voice == AUTO
    tries = 0
    while True:
        progress(3, "Đang kiểm tra plan.json…")
        plan, problems = validate(job.plan_file, clips, lang, limit, need_voice, set(music_library()))
        if not problems:
            break
        tries += 1
        job.log(f"Kế hoạch còn {len(problems)} lỗi (lần {tries}):\n" + _bullets(problems))
        if tries > int(settings["agy"]["retries"]):
            raise PipelineError("agy chưa viết đúng kế hoạch sau khi sửa:\n" + _bullets(problems))
        progress(3, f"Kế hoạch còn {len(problems)} lỗi, nhờ agy sửa (lần {tries})…")
        (job.path / "FIX.md").write_text(_template("FIX.md", lang_name=lang.agy_name, problems=_bullets(problems)),
                                         encoding="utf-8")
        _agy(job, settings, "Đọc file FIX.md trong thư mục hiện tại và sửa plan.json đúng như yêu cầu.", progress)
    return plan


def plan_job(job: Job, settings: dict, progress: Progress) -> dict:
    """agy viết plan.json; code kiểm tra và gửi sửa tới khi đúng."""
    progress(2, "Đang nghe lời thoại trong clip…")
    transcribe_clips(job, settings, log=lambda m: (job.log(m), progress(0, m + "\n")))
    progress(2, "agy đang xem clip, phân tích tình huống và viết kế hoạch…")
    job.plan_file.unlink(missing_ok=True)
    _agy(job, settings, "Đọc file TASK.md trong thư mục hiện tại và làm đúng, đủ mọi yêu cầu trong đó.", progress)
    plan = _check_loop(job, settings, progress)
    kinds: dict[str, int] = {}
    for st in plan["stories"]:
        for sh in st["shots"]:
            kinds["hold"] = kinds.get("hold", 0) + ("hold" in sh)
            for it in sh["items"]:
                kinds[it["type"]] = kinds.get(it["type"], 0) + 1
    msg = (f"{len(plan['stories'])} câu chuyện, {kinds.get('hold', 0)} lần dừng hình, "
           f"{sum(kinds.get(k, 0) for k in ('circle', 'arrow', 'zoom'))} khoanh/mũi tên/zoom, "
           f"{kinds.get('narration', 0)} câu dẫn, {kinds.get('talk', 0)} cảnh hội thoại")
    if job.config.voice == AUTO:
        msg += f". Giọng AI chọn: {plan['voice']}"
    job.log(msg)
    progress(3, msg)
    return plan


def produce(job: Job, plan: dict, settings: dict, progress: Progress, kind: str = "new", feedback: str = "") -> dict:
    """Lồng giọng và dựng video từ plan.json đã đúng, rồi lưu thành một phiên bản trong lịch sử."""
    from .audio import build_audio
    lang = job.lang
    shots = timeline(plan)
    lines = voice_lines(shots)
    design = plan["voice"] if job.config.voice == AUTO else job.config.voice
    progress(4, f"Tạo giọng đọc ({design})…")
    voice = locked_voice(lang, design, settings)
    wavs = synth(lines, voice, lang, settings, job.path / "work" / "tts",
                 progress=lambda i, n, text: progress(4, f"Đọc câu {i}/{n}: {text[:60]}"))
    audio = build_audio(shots, job.path, wavs, lines, settings, job.path / "work" / "audio.wav",
                        {k: f for k, (f, _) in music_library().items()})
    (job.path / "out").mkdir(exist_ok=True)
    (job.path / "work" / "voice_lines.json").write_text(json.dumps(lines, ensure_ascii=False, indent=2),
                                                        encoding="utf-8")
    progress(5, "Đang dựng hình…")
    r = Renderer(job.path, plan, shots, lang, FONT_DIR, progress=lambda m: progress(5, m))
    r.render(job.final, audio, settings, job.path / "logs" / "render.log")
    try:
        r.still(_thumb_time(shots), job.path / "out" / "thumbnail.jpg")
    except Exception as e:  # noqa: BLE001
        job.log(f"Không tạo được ảnh bìa: {e}")
    pub = plan["publish"]
    (job.path / "out" / "publish.txt").write_text(
        f"{pub['title']}\n\n{pub['caption']}\n\n{' '.join(pub['hashtags'])}\n", encoding="utf-8")
    total = shots[-1].out1
    entry = record(job.path, kind, feedback, total, pub["title"])
    job.log(f"Xong: {job.final} ({total:.1f} giây), lưu phiên bản {entry['n']} vào lịch sử")
    progress(5, f"Xong, video dài {total:.0f} giây")
    return {"job": job, "video": job.final, "duration": total, "plan": plan}


def _thumb_time(shots) -> float:
    for s in shots:  # khung dừng hình đầu tiên thường là khoảnh khắc đắt nhất
        if s.hold:
            return s.out0 + min(1.5, s.out_len / 2)
    return shots[0].out0 + shots[0].out_len / 2


def run(clips: list[Path], lang_code: str, voice: str, max_sec: int | None, settings: dict,
        progress: Progress = lambda s, m: None) -> dict:
    start = time.time()
    progress(1, "Đang chép clip, chụp ảnh lưới…")
    job = create_job(clips, lang_code, voice, max_sec, settings, log=lambda m: progress(0, m + "\n"))
    progress(1, f"Job {job.id}")
    plan = plan_job(job, settings, progress)
    result = produce(job, plan, settings, progress)
    job.log(f"Tổng thời gian {time.time() - start:.0f} giây")
    return result


def rerender(job_path: Path, settings: dict, progress: Progress = lambda s, m: None) -> dict:
    """Dựng lại sau khi sửa tay plan.json (không gọi agy). Câu đọc không đổi thì không đọc lại."""
    job = Job(job_path)
    limit = job.config.max_sec or int(settings["max_sec"])
    plan, problems = validate(job.plan_file, job.clip_lengths(), job.lang, limit, job.config.voice == AUTO,
                              set(music_library()))
    if problems:
        raise PipelineError("plan.json còn lỗi:\n" + _bullets(problems))
    return produce(job, plan, settings, progress, kind="manual")


def revise(job_path: Path, feedback: str, settings: dict, progress: Progress = lambda s, m: None) -> dict:
    """Sửa tiếp theo góp ý: agy sửa plan.json của job này theo góp ý, code kiểm tra rồi dựng lại.
    Câu đọc không đổi thì không đọc lại. Bản trước được giữ ở plan.vN.json; agy làm hỏng thì trả lại bản trước."""
    feedback = feedback.strip()
    if not feedback:
        raise PipelineError("Hãy viết góp ý trước khi bấm Sửa tiếp.")
    job = Job(job_path)
    if not job.plan_file.exists():
        raise PipelineError(f"Không thấy plan.json trong {job.path}.")
    n = 1
    while (job.path / f"plan.v{n}.json").exists():
        n += 1
    backup = job.path / f"plan.v{n}.json"
    shutil.copy(job.plan_file, backup)
    history = job.path / "feedback.md"
    old = history.read_text(encoding="utf-8") if history.exists() else ""
    history.write_text(old + f"\n## Lần {n} ({datetime.now():%Y-%m-%d %H:%M})\n{feedback}\n", encoding="utf-8")
    job.log(f"Góp ý lần {n}: {feedback}")
    (job.path / "REVISE.md").write_text(_template(
        "REVISE.md", lang_name=job.lang.agy_name, feedback=feedback,
        history=old.strip() or "(chưa có)"), encoding="utf-8")
    progress(2, f"agy đang sửa theo góp ý (lần {n})…")
    _agy(job, settings, "Đọc file REVISE.md trong thư mục hiện tại và sửa plan.json đúng như góp ý.", progress)
    try:
        plan = _check_loop(job, settings, progress)
    except PipelineError:
        shutil.copy(backup, job.plan_file)
        raise
    return produce(job, plan, settings, progress, kind="feedback", feedback=feedback)
