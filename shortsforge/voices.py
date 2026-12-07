"""Tạo giọng đọc cố định từ một file giọng mẫu, và ghi nó vào gói ngôn ngữ."""
from __future__ import annotations

import re
from pathlib import Path

from .config import LANG_DIR
from .lang import load_lang
from .tts import get_engine, model_for

_ID = re.compile(r"^[a-z0-9_]{2,40}$")


def add_voice_to_lang(code: str, voice_id: str, label: str) -> None:
    """Thêm một dòng vào mục voices (mục cuối) của languages/<code>.yaml, giữ nguyên chú thích."""
    lang = load_lang(code)
    if any(v["id"] == voice_id for v in lang.voices):
        return
    path = LANG_DIR / f"{code}.yaml"
    text = path.read_text(encoding="utf-8")
    if not text.endswith("\n"):
        text += "\n"
    safe_label = label.replace('"', "'")
    text += f'  - {{ id: {voice_id}, file: voices/{code}/{voice_id}.pt, label: "{safe_label}" }}\n'
    path.write_text(text, encoding="utf-8")
    if not any(v["id"] == voice_id for v in load_lang(code).voices):
        raise RuntimeError(f"Không ghi được giọng mới vào {path.name}: mục voices phải nằm cuối file.")


def create_voice(code: str, voice_id: str, label: str, ref_audio: Path, ref_text: str | None,
                 settings: dict) -> Path:
    voice_id = voice_id.strip().lower()
    if not _ID.match(voice_id):
        raise ValueError("Tên giọng chỉ gồm chữ thường không dấu, số và dấu gạch dưới, ví dụ ko_nam_tram.")
    if not Path(ref_audio).exists():
        raise ValueError("Chưa có file giọng mẫu.")
    add_voice_to_lang(code, voice_id, label.strip() or voice_id)
    lang = load_lang(code)
    out = lang.voice_path(voice_id)
    get_engine(settings).make_prompt(Path(ref_audio), (ref_text or "").strip() or None, out,
                                     model_for(lang, settings))
    return out
