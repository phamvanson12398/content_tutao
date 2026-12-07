"""Hình bóng đen của người KHÔNG có trong hình (cảnh sát gọi điện, chủ xe ở nơi khác...), như video mẫu.

Có sẵn: police, man, woman. Thêm hình riêng: đặt PNG nền trong suốt vào assets/silhouettes/<id>.png.
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

from .config import ROOT

CUSTOM_DIR = ROOT / "assets" / "silhouettes"
BUILTIN = {
    "police": "cảnh sát / công an (mũ kê-pi, cổ áo, cầu vai)",
    "man": "người đàn ông",
    "woman": "người phụ nữ (tóc dài)",
}
BLACK = (8, 8, 8, 255)
GOLD = (196, 166, 96, 255)
SILVER = (205, 205, 205, 255)
W, H = 600, 700  # khung vẽ gốc, thu nhỏ sau


def known(who: str) -> bool:
    return who in BUILTIN or (CUSTOM_DIR / f"{who}.png").exists()


def catalog_markdown() -> str:
    rows = [f"  - `{k}`: {v}" for k, v in BUILTIN.items()]
    if CUSTOM_DIR.exists():
        rows += [f"  - `{p.stem}`: hình riêng của kênh" for p in sorted(CUSTOM_DIR.glob("*.png"))]
    return "\n".join(rows)


def _body(d: ImageDraw.ImageDraw, outline=None) -> None:
    d.rounded_rectangle((40, 450, 560, 760), radius=150, fill=BLACK, outline=outline, width=6)
    d.rectangle((250, 330, 350, 470), fill=BLACK)
    d.ellipse((185, 150, 415, 410), fill=BLACK)


def _draw(who: str) -> Image.Image:
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if who == "woman":
        d.ellipse((160, 125, 440, 420), fill=BLACK)
        d.rounded_rectangle((165, 260, 435, 520), radius=60, fill=BLACK)
        _body(d)
    elif who == "police":
        _body(d, outline=GOLD)
        d.ellipse((125, 35, 475, 205), fill=BLACK)                # đỉnh mũ
        d.rectangle((170, 160, 430, 222), fill=BLACK)              # thân mũ
        d.line((172, 206, 428, 206), fill=GOLD, width=8)           # viền vàng
        d.ellipse((165, 205, 435, 250), fill=BLACK)                # lưỡi trai
        d.ellipse((268, 78, 332, 142), fill=SILVER)                # huy hiệu
        d.ellipse((280, 90, 320, 130), fill=BLACK)
        d.ellipse((290, 100, 310, 120), fill=SILVER)
        d.line((235, 465, 300, 560, 365, 465), fill=SILVER, width=10, joint="curve")  # cổ áo
        d.line((80, 575, 175, 515), fill=SILVER, width=16)         # cầu vai
        d.line((520, 575, 425, 515), fill=SILVER, width=16)
    else:
        _body(d)
    return im


@lru_cache(maxsize=32)
def _base(who: str) -> Image.Image:
    custom = CUSTOM_DIR / f"{who}.png"
    if custom.exists():
        return Image.open(custom).convert("RGBA")
    return _draw(who if who in BUILTIN else "man")


def silhouette(who: str, height: int) -> np.ndarray:
    """Ảnh RGBA cao `height` px."""
    im = _base(who)
    w = max(1, int(im.width * height / im.height))
    return np.array(im.resize((w, max(1, height)), Image.LANCZOS))
