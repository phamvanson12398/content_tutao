"""Meme và emoji: sticker có sẵn (emoji động Noto của Google, giấy phép Apache 2.0) và meme riêng của bạn.

Meme riêng: chép ảnh .png/.jpg/.gif/.webp vào assets/memes/. Tên file (không đuôi) là id của meme.
Có thể mô tả meme trong assets/memes/memes.yaml để agy biết khi nào dùng, ví dụ:
    hai_huoc_1: "mèo cười lăn lộn, dùng khi tình huống hài"
"""
from __future__ import annotations

import urllib.request
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import yaml

from .config import ROOT

MEME_DIR = ROOT / "assets" / "memes"
EMOJI_DIR = ROOT / "assets" / "emoji"
NOTO = "https://fonts.gstatic.com/s/e/notoemoji/latest/{code}/512.{ext}"

# id: (mã emoji, khi nào dùng)
BUILTIN: dict[str, tuple[str, str]] = {
    "laugh": ("1f602", "cười chảy nước mắt: tình huống hài"),
    "rofl": ("1f923", "cười lăn lộn: rất hài"),
    "shock": ("1f631", "hét lên vì sốc: suýt va chạm, nguy hiểm"),
    "mindblown": ("1f92f", "nổ não: không thể tin nổi"),
    "eyes": ("1f440", "hai con mắt: để ý chi tiết này, hóng"),
    "skull": ("1f480", "đầu lâu: 'chết cười' hoặc tình huống quá tệ"),
    "facepalm": ("1f926", "úp mặt: hành động ngớ ngẩn"),
    "clown": ("1f921", "chú hề: người lái ẩu, làm trò hề"),
    "angry": ("1f621", "giận đỏ mặt: hành vi gây bức xúc"),
    "cry": ("1f62d", "khóc to: thiệt hại, đáng thương"),
    "thinking": ("1f914", "suy nghĩ: chuyện gì đang xảy ra?"),
    "rolling_eyes": ("1f644", "đảo mắt: cạn lời"),
    "sweat": ("1f605", "cười toát mồ hôi: thoát nạn trong gang tấc"),
    "fire": ("1f525", "lửa: căng thẳng, gay cấn"),
    "clap": ("1f44f", "vỗ tay: xử lý hay, đẹp"),
    "ok": ("1f44c", "ok: hoàn hảo, đúng luật"),
    "police": ("1f693", "xe cảnh sát: bị bắt, bị phạt"),
    "siren": ("1f6a8", "còi báo động: cảnh báo, truy đuổi"),
    "warning": ("26a0", "biển cảnh báo: bài học, nguy hiểm"),
    "boom": ("1f4a5", "vụ nổ: va chạm"),
    "question": ("2753", "dấu hỏi: khó hiểu"),
    "hundred": ("1f4af", "100 điểm: chuẩn"),
    "salute": ("1fae1", "chào nghiêm: tôn trọng"),
    "pleading": ("1f97a", "mắt cún: xin xỏ, năn nỉ"),
    "popcorn": ("1f37f", "bỏng ngô: ngồi hóng drama"),
    "snail": ("1f40c", "ốc sên: quá chậm"),
    "rocket": ("1f680", "tên lửa: phóng quá nhanh"),
    "money": ("1f4b8", "tiền bay: mất tiền, bị phạt"),
    "car": ("1f697", "ô tô"),
    "zany": ("1f92a", "mặt điên: hành động khó đỡ"),
}


class StickerError(RuntimeError):
    pass


@dataclass
class Sticker:
    frames: list[np.ndarray]     # ảnh RGBA
    durations: list[float]       # giây mỗi khung (ảnh tĩnh: một khung)

    def at(self, t: float) -> np.ndarray:
        if len(self.frames) == 1:
            return self.frames[0]
        total = sum(self.durations)
        t = t % total
        for f, d in zip(self.frames, self.durations):
            if t < d:
                return f
            t -= d
        return self.frames[-1]


def user_memes() -> dict[str, str]:
    """{id: mô tả} các meme người dùng chép vào assets/memes."""
    desc = {}
    yml = MEME_DIR / "memes.yaml"
    if yml.exists():
        desc = yaml.safe_load(yml.read_text(encoding="utf-8")) or {}
    out = {}
    for p in sorted(MEME_DIR.glob("*")) if MEME_DIR.exists() else []:
        if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".gif", ".webp"):
            out[p.stem] = str(desc.get(p.stem, "meme riêng"))
    return out


def catalog_markdown() -> str:
    lines = [f"- `{k}`: {v[1]}" for k, v in BUILTIN.items()]
    mine = user_memes()
    if mine:
        lines.append("- Meme riêng của kênh (ưu tiên dùng khi hợp):")
        lines += [f"  - `{k}`: {v}" for k, v in mine.items()]
    return "\n".join(lines)


def known(sticker_id: str) -> bool:
    return sticker_id in BUILTIN or sticker_id in user_memes()


def emoji_code(ch: str) -> str:
    return "_".join(f"{ord(c):x}" for c in ch if ord(c) != 0xFE0F) or "2753"


def _download(code: str) -> Path:
    EMOJI_DIR.mkdir(parents=True, exist_ok=True)
    for ext in ("webp", "png"):
        dest = EMOJI_DIR / f"{code}.{ext}"
        if dest.exists() and dest.stat().st_size > 500:
            return dest
    last = None
    for ext in ("webp", "png"):
        dest = EMOJI_DIR / f"{code}.{ext}"
        try:
            req = urllib.request.Request(NOTO.format(code=code, ext=ext),
                                         headers={"User-Agent": "ShortsForge"})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            dest.write_bytes(data)
            return dest
        except Exception as e:  # thử định dạng khác
            last = e
    raise StickerError(f"Không tải được emoji {code}: {last}")


def _load_image(path: Path) -> Sticker:
    from PIL import Image, ImageSequence

    img = Image.open(path)
    frames, durs = [], []
    for fr in ImageSequence.Iterator(img):
        frames.append(np.array(fr.convert("RGBA")))
        durs.append(max(0.02, (fr.info.get("duration") or 100) / 1000))
        if len(frames) >= 90:  # đủ cho một vòng lặp, đỡ tốn bộ nhớ
            break
    return Sticker(frames, durs)


_CACHE: dict[str, Sticker] = {}


def load_sticker(sticker_id: str) -> Sticker:
    if sticker_id not in _CACHE:
        mine = [p for p in MEME_DIR.glob(f"{sticker_id}.*")] if MEME_DIR.exists() else []
        if mine:
            _CACHE[sticker_id] = _load_image(mine[0])
        elif sticker_id in BUILTIN:
            _CACHE[sticker_id] = _load_image(_download(BUILTIN[sticker_id][0]))
        else:
            raise StickerError(f"Không có meme `{sticker_id}`")
    return _CACHE[sticker_id]


def load_emoji(ch: str) -> np.ndarray:
    """Ảnh RGBA tĩnh của một emoji (dùng trong tiêu đề)."""
    key = "emoji:" + ch
    if key not in _CACHE:
        _CACHE[key] = _load_image(_download(emoji_code(ch)))
    return _CACHE[key].frames[0]
