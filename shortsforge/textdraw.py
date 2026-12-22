"""Vẽ chữ và khung (tiêu đề, phụ đề, ô chat, bong bóng thoại) thành ảnh RGBA bằng Pillow."""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

RED = (227, 20, 27)
DARK_RED = (90, 10, 10)
YELLOW = (255, 225, 0)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
HIGHLIGHT = {"orange": (255, 138, 0), "red": (255, 45, 85), "yellow": (255, 225, 0), "blue": (47, 155, 255)}

_CJK = re.compile(r"[぀-ヿ㐀-䶿一-鿿가-힯]")


@lru_cache(maxsize=64)
def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(str(path), size)
    except OSError:  # font hỏng hoặc thiếu: dùng font mặc định để vẫn dựng được (chữ có thể thiếu dấu)
        return ImageFont.load_default(size)


def text_width(f, text: str) -> float:
    return f.getlength(text)


def wrap(text: str, f, max_px: float, max_chars: int = 0, mode: str = "space") -> list[str]:
    """Ngắt dòng theo độ rộng (px) và số ký tự. mode=char cho tiếng Nhật/Trung."""
    text = " ".join(text.split())
    tokens = list(text) if mode == "char" else text.split(" ")
    sep = "" if mode == "char" else " "
    lines, cur = [], ""
    for tok in tokens:
        cand = (cur + sep + tok) if cur else tok
        too_wide = text_width(f, cand) > max_px or (max_chars and len(cand) > max_chars)
        if cur and too_wide:
            lines.append(cur)
            cur = tok
        else:
            cur = cand
    if cur:
        lines.append(cur)
    return lines


def _runs(line: str, base, highlight: dict | None):
    """Chia dòng thành các đoạn [(chữ, màu)] để tô màu một từ khoá."""
    if not highlight or not highlight.get("word") or highlight["word"] not in line:
        return [(line, base)]
    w = highlight["word"]
    i = line.index(w)
    color = HIGHLIGHT.get(highlight.get("color", "orange"), HIGHLIGHT["orange"])
    return [r for r in ((line[:i], base), (w, color), (line[i + len(w):], base)) if r[0]]


def text_image(lines: list[str], f, fill=WHITE, stroke: int = 0, stroke_fill=BLACK,
               shadow: tuple[int, int] | None = None, bg: tuple | None = None, pad: tuple[int, int] = (0, 0),
               radius: int = 0, align: str = "center", line_gap: float = 0.18,
               highlight: dict | None = None) -> np.ndarray:
    """Ảnh RGBA chứa các dòng chữ, có viền, bóng, nền."""
    asc, desc = f.getmetrics()
    lh = asc + desc
    gap = int(lh * line_gap)
    widths = [text_width(f, ln) for ln in lines]
    tw = int(max(widths) if widths else 0) + 2 * stroke
    th = lh * len(lines) + gap * (len(lines) - 1) + 2 * stroke
    sx, sy = shadow or (0, 0)
    W = tw + 2 * pad[0] + abs(sx)
    H = th + 2 * pad[1] + abs(sy)
    img = Image.new("RGBA", (max(W, 1), max(H, 1)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if bg:
        d.rounded_rectangle([0, 0, W - 1 - abs(sx), H - 1 - abs(sy)], radius=radius, fill=bg)
    y = pad[1] + stroke
    for ln, w in zip(lines, widths):
        if align == "center":
            x = pad[0] + stroke + (tw - 2 * stroke - w) / 2
        else:
            x = pad[0] + stroke
        for passes in (("shadow",) if shadow else ()) + ("text",):
            ox, oy = (sx, sy) if passes == "shadow" else (0, 0)
            cx = x
            for chunk, color in _runs(ln, fill, highlight):
                if passes == "shadow":
                    d.text((cx + ox, y + oy), chunk, font=f, fill=BLACK, stroke_width=stroke, stroke_fill=BLACK)
                else:
                    d.text((cx, y), chunk, font=f, fill=color, stroke_width=stroke, stroke_fill=stroke_fill)
                cx += text_width(f, chunk)
        y += lh + gap
    return np.array(img)


def fit_font(path: Path, text: str, max_px: float, start: int, minimum: int = 40):
    size = start
    while size > minimum and font(str(path), size).getlength(text) > max_px:
        size -= 4
    return font(str(path), size)


def hstack(parts: list[np.ndarray], gap: int = 12) -> np.ndarray:
    h = max(p.shape[0] for p in parts)
    w = sum(p.shape[1] for p in parts) + gap * (len(parts) - 1)
    out = np.zeros((h, w, 4), np.uint8)
    x = 0
    for p in parts:
        y = (h - p.shape[0]) // 2
        out[y:y + p.shape[0], x:x + p.shape[1]] = p
        x += p.shape[1] + gap
    return out


def vstack(parts: list[np.ndarray], gap: int = 0, align: str = "center") -> np.ndarray:
    w = max(p.shape[1] for p in parts)
    h = sum(p.shape[0] for p in parts) + gap * (len(parts) - 1)
    out = np.zeros((h, w, 4), np.uint8)
    y = 0
    for p in parts:
        x = (w - p.shape[1]) // 2 if align == "center" else (0 if align == "left" else w - p.shape[1])
        out[y:y + p.shape[0], x:x + p.shape[1]] = p
        y += p.shape[0] + gap
    return out


def resize_rgba(img: np.ndarray, w: int) -> np.ndarray:
    im = Image.fromarray(img)
    h = max(1, round(im.height * w / im.width))
    return np.array(im.resize((max(1, w), h), Image.LANCZOS))


# ---------------------------------------------------------------- các khối dùng trong video

def title_block(emoji_img: np.ndarray | None, line1: str, line2: str, font_path: Path, width: int = 1040) -> np.ndarray:
    f1 = fit_font(font_path, line1, width - 130, 96, 48)
    f2 = fit_font(font_path, line2, width - 20, 96, 48)
    l1 = text_image([line1], f1, fill=RED, stroke=4, stroke_fill=DARK_RED)
    if emoji_img is not None:
        l1 = hstack([resize_rgba(emoji_img, int(f1.size * 1.05)), l1], gap=14)
    l2 = text_image([line2], f2, fill=YELLOW, stroke=7, stroke_fill=BLACK, shadow=(0, 4))
    return vstack([l1, l2], gap=6)


def narration_block(text: str, font_path: Path, max_chars: int, mode: str, highlight=None) -> np.ndarray:
    f = font(str(font_path), 42)
    lines = wrap(text, f, 960, max_chars, mode)[:3]
    return text_image(lines, f, fill=WHITE, bg=(0, 0, 0, 153), pad=(22, 12), radius=10, highlight=highlight)





def sfx_block(text: str, font_path: Path) -> np.ndarray:
    f = fit_font(font_path, text, 980, 140, 70)
    return text_image([text], f, fill=WHITE, stroke=8, stroke_fill=BLACK)



def bubble_block(text: str, font_path: Path, max_chars: int, mode: str) -> np.ndarray:
    f = font(str(font_path), 38)
    lines = wrap(text, f, 620, max_chars, mode)[:3]
    return text_image(lines, f, fill=WHITE, bg=(15, 15, 15, 235), pad=(24, 14), radius=22)


def meme_caption(text: str, font_path: Path, width: int) -> np.ndarray:
    f = fit_font(font_path, text, width * 1.25, 64, 30)
    return text_image([text], f, fill=WHITE, stroke=6, stroke_fill=BLACK)



def blend(dst: np.ndarray, src: np.ndarray, x: int, y: int, alpha: float = 1.0) -> None:
    """Dán ảnh RGBA src lên dst (RGB hoặc RGBA, cùng thứ tự màu) tại (x, y), tự cắt phần tràn."""
    H, W = dst.shape[:2]
    h, w = src.shape[:2]
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0:
        return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    a = s[..., 3:4].astype(np.float32) / 255.0 * alpha
    region = dst[y0:y1, x0:x1, :3].astype(np.float32)
    dst[y0:y1, x0:x1, :3] = (s[..., :3] * a + region * (1 - a)).astype(np.uint8)
    if dst.shape[2] == 4:
        da = dst[y0:y1, x0:x1, 3:4].astype(np.float32) / 255.0
        dst[y0:y1, x0:x1, 3:4] = ((a + da * (1 - a)) * 255).astype(np.uint8)


def has_cjk(text: str) -> bool:
    return bool(_CJK.search(text))
