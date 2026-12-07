"""Gói ngôn ngữ: đọc languages/<code>.yaml và đo độ dài câu theo cách của từng tiếng."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .config import LANG_DIR, ROOT

UNIT_LABEL = {
    "syllable": "âm tiết",
    "hangul_block": "khối",
    "word": "từ",
    "char": "ký tự",
}

_HANGUL = re.compile(r"[가-힣]")
_CJK = re.compile(r"[぀-ヿ㐀-䶿一-鿿豈-﫿]")
_LATIN_WORD = re.compile(r"[A-Za-z0-9]+(?:['’][A-Za-z]+)?")
_WORD = re.compile(r"[^\W_]+", re.UNICODE)
_ASIDE = re.compile(r"\([^)]*\)|（[^）]*）")


@dataclass
class Lang:
    code: str
    name: str
    agy_name: str
    count_unit: str
    max_rate: float
    sub_max_chars: int
    line_break: str
    fonts: dict
    voices: list = field(default_factory=list)
    sample_text: str = ""
    tts_model: str | None = None

    @property
    def unit_label(self) -> str:
        return UNIT_LABEL.get(self.count_unit, self.count_unit)

    def voice(self, voice_id: str | None) -> dict:
        if not self.voices:
            raise ValueError(f"Ngôn ngữ {self.code} chưa khai báo giọng nào trong languages/{self.code}.yaml")
        if voice_id is None:
            return self.voices[0]
        for v in self.voices:
            if v["id"] == voice_id:
                return v
        raise ValueError(f"Không có giọng '{voice_id}' trong languages/{self.code}.yaml")

    def voice_path(self, voice_id: str | None) -> Path:
        v = self.voice(voice_id)
        p = Path(v.get("file") or f"voices/{self.code}/{v['id']}.pt")
        return p if p.is_absolute() else ROOT / p

    def font_file(self, role: str) -> str:
        return self.fonts[role]["file"]

    def font_family(self, role: str) -> str:
        return self.fonts[role]["family"]


def load_lang(code: str) -> Lang:
    path = LANG_DIR / f"{code}.yaml"
    if not path.exists():
        raise ValueError(f"Chưa có gói ngôn ngữ '{code}' (thiếu {path.name})")
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    known = Lang.__dataclass_fields__.keys()
    return Lang(**{k: v for k, v in data.items() if k in known})


def list_langs() -> list[Lang]:
    return [load_lang(p.stem) for p in sorted(LANG_DIR.glob("*.yaml"))]


def spoken_text(text: str) -> str:
    """Bỏ phần trong ngoặc (câu châm biếm, ghi chú) vì không được đọc."""
    return _ASIDE.sub(" ", text).strip()


def count_units(text: str, unit: str) -> int:
    text = spoken_text(text)
    if unit == "syllable":
        return len(_WORD.findall(text))
    if unit == "hangul_block":
        rest = _HANGUL.sub(" ", text)
        return len(_HANGUL.findall(text)) + len(_LATIN_WORD.findall(rest))
    if unit == "word":
        return len(_LATIN_WORD.findall(text))
    if unit == "char":
        rest = _CJK.sub(" ", text)
        return len(_CJK.findall(text)) + len(_LATIN_WORD.findall(rest))
    raise ValueError(f"Cách đếm không hỗ trợ: {unit}")


def reading_rate(text: str, seconds: float, unit: str) -> float:
    if seconds <= 0:
        return float("inf")
    return count_units(text, unit) / seconds
