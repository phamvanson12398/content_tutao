"""Tạo và đọc thư mục job: mỗi lần làm video là một thư mục riêng."""
from __future__ import annotations

import json
import shutil
import string
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

from .config import FONT_DIR, LANG_DIR, SCHEMA_DIR, STYLE_FILE, TEMPLATE_DIR
from .lang import Lang, load_lang
from .frames import grid_frames
from .media import probe
from .silhouette import catalog_markdown as silhouette_list
from .stickers import catalog_markdown

AUTO_VOICE = "auto"  # giọng đọc do AI chọn theo nội dung video


@dataclass
class JobConfig:
    job_id: str
    lang: str
    voice_id: str | None
    max_sec: int | None          # None = AI tự quyết
    clips: list[str]
    qa: bool = True
    bgm: str | None = None


class Job:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.config = JobConfig(**json.loads((self.path / "job.json").read_text(encoding="utf-8")))

    # các đường dẫn hay dùng
    @property
    def out(self) -> Path:
        return self.path / "out"

    @property
    def tts_dir(self) -> Path:
        return self.path / "tts"

    @property
    def log_dir(self) -> Path:
        return self.path / "logs"

    @property
    def video_novoice(self) -> Path:
        return self.out / "video_novoice.mp4"

    @property
    def voice_script(self) -> Path:
        return self.out / "voice_script.json"

    @property
    def edit_plan(self) -> Path:
        return self.out / "edit_plan.json"

    @property
    def edit_notes(self) -> Path:
        return self.out / "edit_notes.json"

    @property
    def final(self) -> Path:
        return self.out / "final.mp4"

    @property
    def lang(self) -> Lang:
        return load_lang(self.config.lang)

    def load_json(self, name: str) -> dict:
        return json.loads((self.out / name).read_text(encoding="utf-8"))

    def save_json(self, name: str, data: dict) -> Path:
        p = self.out / name
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return p

    def log(self, msg: str) -> None:
        stamp = datetime.now().strftime("%H:%M:%S")
        with open(self.log_dir / "job.log", "a", encoding="utf-8") as f:
            f.write(f"[{stamp}] {msg}\n")

    def write_template(self, template: str, out_name: str, **extra) -> Path:
        lang = self.lang
        values = {"job_id": self.config.job_id, "lang_agy_name": lang.agy_name, "lang_code": lang.code}
        values.update(extra)
        text = string.Template((TEMPLATE_DIR / template).read_text(encoding="utf-8")).safe_substitute(values)
        p = self.path / out_name
        p.write_text(text, encoding="utf-8")
        return p


def _duration_rule(max_sec: int | None) -> str:
    if not max_sec:
        return "**Tự động.** Tự quyết theo `STYLE.md` mục 2 (không vượt 180 giây)."
    return f"**Tối đa {max_sec} giây.** Không được vượt. Ưu tiên giữ trọn mạch các câu chuyện mạnh nhất."


def create_job(jobs_dir: Path, clips: list[Path], lang_code: str, voice_id: str | None = None,
               max_sec: int | None = None, qa: bool = True, bgm: Path | None = None) -> Job:
    if not clips:
        raise ValueError("Chưa có clip nào.")
    lang = load_lang(lang_code)
    if voice_id != AUTO_VOICE:
        lang.voice(voice_id)  # kiểm tra giọng có tồn tại

    job_id = datetime.now().strftime("%Y%m%d-%H%M%S")
    path = Path(jobs_dir) / job_id
    n = 1
    while path.exists():
        n += 1
        path = Path(jobs_dir) / f"{job_id}-{n}"
    for sub in ("input", "out", "tts", "logs", "work", "fonts", "schemas"):
        (path / sub).mkdir(parents=True)

    names = []
    for i, clip in enumerate(clips, 1):
        clip = Path(clip)
        name = f"{i:02d}_{clip.stem[:40]}{clip.suffix.lower()}"
        shutil.copy2(clip, path / "input" / name)
        names.append(name)

    shutil.copy2(STYLE_FILE, path / "STYLE.md")
    shutil.copy2(LANG_DIR / f"{lang.code}.yaml", path / "lang.yaml")
    for schema in SCHEMA_DIR.glob("*.json"):
        shutil.copy2(schema, path / "schemas" / schema.name)
    from .fonts import download_fonts, font_ok
    need = [lang.font_file(r) for r in ("title", "subtitle")]
    if not all(font_ok(n) for n in need):
        download_fonts(need, log=lambda m: None)  # thiếu thì tự tải
    missing = []
    for role in ("title", "subtitle"):
        font = FONT_DIR / lang.font_file(role)
        if font.exists():
            shutil.copy2(font, path / "fonts" / font.name)
        else:
            missing.append(font.name)
    if missing:
        raise FileNotFoundError(
            f"Thiếu font {', '.join(missing)} trong assets/fonts và tải tự động không được (kiểm tra mạng). "
            f"Có thể tự tải font từ fonts.google.com rồi chép vào {FONT_DIR}")

    cfg = JobConfig(job_id=path.name, lang=lang.code, voice_id=voice_id, max_sec=max_sec,
                    clips=names, qa=qa, bgm=str(bgm) if bgm else None)
    (path / "job.json").write_text(json.dumps(asdict(cfg), ensure_ascii=False, indent=2), encoding="utf-8")
    job = Job(path)

    clip_lines = []
    for name in names:
        info = probe(path / "input" / name)
        try:
            grid_frames(path / "input" / name, path / "work" / "frames" / Path(name).stem)
        except Exception as e:  # ảnh lưới chỉ để agy tham khảo
            job.log(f"Không tạo được ảnh lưới cho {name}: {e}")
        clip_lines.append(f"  - `input/{name}`: {info['duration']:.1f} giây, {info['width']}×{info['height']}"
                          f"{'' if info['has_audio'] else ', không có tiếng'}")
    job.write_template(
        "TASK.md", "TASK.md",
        duration_rule=_duration_rule(max_sec),
        clip_list="\n".join(clip_lines),
        title_font_file=lang.font_file("title"), title_font_family=lang.font_family("title"),
        sub_font_file=lang.font_file("subtitle"), sub_font_family=lang.font_family("subtitle"),
        max_rate=lang.max_rate, unit_label=lang.unit_label,
        sub_max_chars=lang.sub_max_chars, line_break=lang.line_break,
        voice_rule=("**Tự chọn.** Xem nội dung rồi ghi `voice_design` và `voice_design_reason` (tiếng Việt) "
                    "vào `edit_plan.json`, theo `STYLE.md` mục 8."
                    if voice_id == AUTO_VOICE else "Đã chọn sẵn, không cần ghi `voice_design`."),
        voice_example=('\n  "voice_design": "male, middle-aged, low pitch",\n  "voice_design_reason": "...",'
                       if voice_id == AUTO_VOICE else ""),
        meme_list=catalog_markdown(),
        silhouette_list=silhouette_list(),
    )
    job.log(f"Tạo job: {len(names)} clip, ngôn ngữ {lang.code}, giọng {voice_id}, thời lượng {max_sec or 'tự động'}")
    return job
