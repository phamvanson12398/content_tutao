"""Tạo giọng đọc (từ mô tả hoặc từ file giọng mẫu) và ghi nó vào gói ngôn ngữ."""
from __future__ import annotations

import re
from pathlib import Path

from .config import LANG_DIR
from .lang import load_lang
from .tts import ensure_voice, get_engine, model_for, normalize_design

_ID = re.compile(r"^[a-z0-9_]{2,40}$")


def add_voice_to_lang(code: str, voice_id: str, label: str, design: str | None = None) -> None:
    """Ghi giọng vào mục voices (mục cuối) của languages/<code>.yaml, giữ nguyên chú thích.

    Giọng đã có thì thay dòng của nó (để đổi mô tả hoặc chuyển sang giọng từ file mẫu)."""
    lang = load_lang(code)
    old = next((v for v in lang.voices if v["id"] == voice_id), None)
    path = LANG_DIR / f"{code}.yaml"
    text = path.read_text(encoding="utf-8")
    if not text.endswith("\n"):
        text += "\n"
    file = (old or {}).get("file") or f"voices/{code}/{voice_id}.pt"
    safe_label = label.replace('"', "'")
    design_part = f'design: "{design}", ' if design else ""
    line = f'  - {{ id: {voice_id}, {design_part}file: {file}, label: "{safe_label}" }}\n'
    if old:
        pat = re.compile(rf"^\s*-\s*\{{\s*id:\s*{re.escape(voice_id)}\s*,.*\n", re.M)
        if not pat.search(text):
            raise RuntimeError(f"Không tìm thấy dòng của giọng {voice_id} trong {path.name} để sửa.")
        text = pat.sub(lambda _: line, text, count=1)
    else:
        text += line
    path.write_text(text, encoding="utf-8")
    if not any(v["id"] == voice_id for v in load_lang(code).voices):
        raise RuntimeError(f"Không ghi được giọng mới vào {path.name}: mục voices phải nằm cuối file.")


def _check_id(voice_id: str) -> str:
    voice_id = voice_id.strip().lower()
    if not _ID.match(voice_id):
        raise ValueError("Tên giọng chỉ gồm chữ thường không dấu, số và dấu gạch dưới, ví dụ ko_nam_tram.")
    return voice_id


def create_designed_voice(code: str, voice_id: str, label: str, design: str, settings: dict) -> Path:
    """Tạo giọng từ mô tả (ví dụ 'female, young adult, moderate pitch'), không cần file mẫu."""
    voice_id = _check_id(voice_id)
    design = normalize_design(design)
    add_voice_to_lang(code, voice_id, label.strip() or voice_id, design=design)
    return ensure_voice(load_lang(code), voice_id, settings)


def create_voice(code: str, voice_id: str, label: str, ref_audio: Path, ref_text: str | None,
                 settings: dict) -> Path:
    voice_id = _check_id(voice_id)
    if not Path(ref_audio).exists():
        raise ValueError("Chưa có file giọng mẫu.")
    add_voice_to_lang(code, voice_id, label.strip() or voice_id)
    lang = load_lang(code)
    out = lang.voice_path(voice_id)
    out.with_suffix(".design.txt").unlink(missing_ok=True)
    get_engine(settings).make_prompt(Path(ref_audio), (ref_text or "").strip() or None, out,
                                     model_for(lang, settings))
    return out
