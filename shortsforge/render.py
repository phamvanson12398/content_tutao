"""Dựng hình theo plan.json, giống bố cục video mẫu:

nền trắng 1080×1920, tiêu đề 2 dòng (đỏ / vàng) sát trên video, video ở giữa (clip ngang cắt 4:3, clip dọc
cắt 0.9), phụ đề lời dẫn trong khung video; khoanh tròn, mũi tên chỉ vật, zoom, làm mờ, meme, dừng hình,
chiếu chậm, cảnh hội thoại (nền mờ, bong bóng đen chỉ vào người nói, hình bóng người không có trong hình).
"""
from __future__ import annotations

import math
import subprocess
from pathlib import Path
from typing import Callable

import numpy as np

from . import textdraw as td
from .media import probe, require_ffmpeg
from .plan import ICON_INTRO, Shot, duration
from .silhouette import silhouette
from .stickers import StickerError, load_emoji, load_sticker

W_OUT, H_OUT, FPS = 1080, 1920, 30
RED = (227, 20, 27)
MARGIN = 24
PORTRAIT_MAX = 0.9   # clip dọc cắt về tỉ lệ này
SAFE_BOTTOM = 1560   # chữ không xuống dưới mốc này (nút và mô tả của TikTok / Shorts)
ARROW_LEN = 170
ARROW_GAP = 18


class RenderError(RuntimeError):
    pass


def smooth(x: float) -> float:
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


class Reader:
    """Đọc khung hình theo giây; đọc tuần tự khi có thể (nhanh), tự nhảy khi tua."""

    def __init__(self, path: Path):
        import cv2
        self.cv2 = cv2
        self.cap = cv2.VideoCapture(str(path))
        if not self.cap.isOpened():
            raise RenderError(f"Không mở được clip {path}")
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 30.0
        self.frame, self.t = None, -1.0

    def _read(self) -> bool:
        ok, fr = self.cap.read()
        if not ok:
            return False
        self.frame = self.cv2.cvtColor(fr, self.cv2.COLOR_BGR2RGB)
        self.t = self.cap.get(self.cv2.CAP_PROP_POS_MSEC) / 1000.0
        return True

    def get(self, t: float) -> np.ndarray:
        step = 1.0 / self.fps
        if self.frame is None or t < self.t - step or t > self.t + 2.0:
            self.cap.set(self.cv2.CAP_PROP_POS_MSEC, max(0.0, t) * 1000.0)
            if not self._read() and self.frame is None:
                raise RenderError("Clip không có khung hình nào")
        while self.t + step <= t + 1e-4:
            if not self._read():
                break
        return self.frame

    def close(self) -> None:
        self.cap.release()


class Layout:
    """Vùng cắt trên khung gốc và vị trí video trên màn hình của một câu chuyện."""

    def __init__(self, story: dict, w: int, h: int):
        self.W, self.H = w, h
        aspect = w / h
        target = 4 / 3 if aspect >= 4 / 3 else max(aspect, PORTRAIT_MAX)
        self.vh = min(1200, int(round(W_OUT / target / 2) * 2))
        self.target = W_OUT / self.vh
        self.y0 = 960 - self.vh // 2
        vw = h * self.target if aspect > self.target else w
        vh = w / self.target if aspect < self.target else h
        cx, cy = story.get("crop_x", 0.5) * w, story.get("crop_y", 0.5) * h
        self.base = (min(max(cx - vw / 2, 0), w - vw), min(max(cy - vh / 2, 0), h - vh), vw, vh)
        self.text_bottom = min(self.vh, SAFE_BOTTOM - self.y0) - MARGIN

    def zoom_rect(self, box: list[float]) -> tuple[float, float, float, float]:
        w, h = box[2] * self.W, box[3] * self.H
        w = max(w, h * self.target, self.base[2] * 0.25)
        h = w / self.target
        if h > self.base[3]:
            h, w = self.base[3], self.base[3] * self.target
        cx, cy = (box[0] + box[2] / 2) * self.W, (box[1] + box[3] / 2) * self.H
        return (min(max(cx - w / 2, 0), self.W - w), min(max(cy - h / 2, 0), self.H - h), w, h)


def arrow_points(target, toward, w: int, h: int, gap: float = 0):
    """Mũi tên ngắn chỉ vào vật: đầu mũi dừng ngay trước target, đuôi về phía `toward`
    (không có thì tự chọn hướng chéo sao cho cả mũi tên nằm trong khung)."""
    tx, ty = target
    gap = max(ARROW_GAP, gap + 10)
    dirs = []
    if toward is not None and (toward[0] - tx or toward[1] - ty):
        dirs.append((toward[0] - tx, toward[1] - ty))
    dirs += [(-1, -1), (1, -1), (-1, 1), (1, 1), (-1, 0), (1, 0), (0, -1), (0, 1)]
    best = None
    for dx, dy in dirs:
        nrm = math.hypot(dx, dy)
        ux, uy = dx / nrm, dy / nrm
        tip = (tx + ux * gap, ty + uy * gap)
        tail = (tip[0] + ux * ARROW_LEN, tip[1] + uy * ARROW_LEN)
        if best is None or (8 <= tail[0] <= w - 8 and 8 <= tail[1] <= h - 8):
            best = (tail, tip)
            if 8 <= tail[0] <= w - 8 and 8 <= tail[1] <= h - 8:
                break
    tail, tip = best
    return (int(tail[0]), int(tail[1])), (int(tip[0]), int(tip[1]))


def talk_state(it: dict, local: float) -> tuple[int, bool, float]:
    """Câu đang hiện của cảnh hội thoại: (chỉ số câu hoặc -1, đây có phải lần đầu hình bóng này xuất hiện,
    số giây kể từ khi câu bắt đầu)."""
    lines = it["lines"]
    cur = -1
    for i, l in enumerate(lines):
        if l["at"] <= local + 1e-6:
            cur = i
    if cur < 0:
        return -1, False, 0.0
    icon = lines[cur].get("icon")
    first = bool(icon) and all(l.get("icon") != icon for l in lines[:cur])
    return cur, first, local - lines[cur]["at"]


class Renderer:
    def __init__(self, clips_dir: Path, plan: dict, shots: list[Shot], lang, fonts_dir: Path,
                 progress: Callable[[str], None] | None = None):
        self.clips_dir, self.plan, self.shots, self.lang = clips_dir, plan, shots, lang
        self.progress = progress or (lambda m: None)
        self.f_title = fonts_dir / lang.font_file("title")
        self.f_sub = fonts_dir / lang.font_file("subtitle")
        self.mode = "char" if lang.line_break == "char" else "space"
        self.maxc = int(lang.sub_max_chars)
        self.layouts: dict[str, Layout] = {}
        self.readers: dict[str, Reader] = {}
        self.cache: dict = {}

    # ------------------------------------------------------------ tài nguyên
    def layout(self, shot: Shot) -> Layout:
        key = (shot.si, shot.source)
        if key not in self.layouts:
            info = probe(self.clips_dir / shot.source)
            self.layouts[key] = Layout(shot.story, info["width"], info["height"])
        return self.layouts[key]

    def reader(self, src: str) -> Reader:
        if src not in self.readers:
            self.readers[src] = Reader(self.clips_dir / src)
        return self.readers[src]

    def cached(self, key, make):
        if key not in self.cache:
            if len(self.cache) > 3000:
                self.cache.clear()
            self.cache[key] = make()
        return self.cache[key]

    def title(self, story: dict) -> np.ndarray:
        def make():
            try:
                emo = load_emoji(story["emoji"]) if story.get("emoji") else None
            except StickerError:
                emo = None
            return td.title_block(emo, story["title1"], story["title2"], self.f_title)
        return self.cached(("title", id(story)), make)

    # ------------------------------------------------------------ một khung hình
    def frame(self, t_out: float, shot: Shot) -> np.ndarray:
        import cv2
        lay = self.layout(shot)
        src = self.reader(shot.source).get(shot.src_time(t_out))
        if src.shape[1] != lay.W or src.shape[0] != lay.H:
            src = cv2.resize(src, (lay.W, lay.H))
        local = shot.local(t_out)
        active = [it for it in shot.items if it["t"][0] - 1e-6 <= local < it["t"][1]]

        boxes = []
        # chữ có sẵn trong clip gốc (phụ đề, logo, watermark...): mờ suốt câu chuyện, kể cả lúc dừng hình
        for b in shot.story.get("cover") or []:
            pad = 0.015  # nới ra một chút để không sót mép chữ
            boxes.append(([b[0] - pad, b[1] - pad, b[2] + 2 * pad, b[3] + 2 * pad], 20, 10))
        # làm mờ mặt người / biển số
        for it in active:
            if it["type"] != "blur":
                continue
            b = it["box"]
            if it.get("box_end"):
                k = (local - it["t"][0]) / max(it["t"][1] - it["t"][0], 1e-3)
                b = [x + (y - x) * k for x, y in zip(it["box"], it["box_end"])]
            boxes.append((b, 12, 6))
        for b, block, sigma in boxes:
            x, y = max(0, int(b[0] * lay.W)), max(0, int(b[1] * lay.H))
            w, h = max(2, int(b[2] * lay.W)), max(2, int(b[3] * lay.H))
            roi = src[y:y + h, x:x + w]
            if roi.size:
                src = src.copy() if src is self.readers[shot.source].frame else src
                small = cv2.resize(roi, (max(1, roi.shape[1] // block), max(1, roi.shape[0] // block)),
                                   interpolation=cv2.INTER_AREA)
                src[y:y + h, x:x + w] = cv2.GaussianBlur(cv2.resize(small, (roi.shape[1], roi.shape[0])), (0, 0), sigma)

        # vùng xem: khuôn gốc, chuyển mượt sang vùng zoom
        vx, vy, vw, vh = lay.base
        for it in active:
            if it["type"] == "zoom":
                e = smooth(min((local - it["t"][0]) / 0.3, (it["t"][1] - local) / 0.3, 1.0))
                zx, zy, zw, zh = lay.zoom_rect(it["box"])
                vx, vy, vw, vh = vx + (zx - vx) * e, vy + (zy - vy) * e, vw + (zw - vw) * e, vh + (zh - vh) * e
        crop = src[int(vy):int(vy + vh), int(vx):int(vx + vw)]
        video = cv2.resize(crop, (W_OUT, lay.vh), interpolation=cv2.INTER_AREA if vw > W_OUT else cv2.INTER_LINEAR)

        # cảnh hội thoại: làm mờ cả khung
        talks = [it for it in active if it["type"] == "talk"]
        soft = [it for it in talks if it.get("blur_bg", True)]
        if soft:
            k = max(min((local - it["t"][0]) / 0.3, (it["t"][1] - local) / 0.3, 1.0) for it in soft)
            small = cv2.resize(video, (W_OUT // 10, lay.vh // 10), interpolation=cv2.INTER_AREA)
            fuzzy = cv2.GaussianBlur(cv2.resize(small, (W_OUT, lay.vh)), (0, 0), 4)
            video = fuzzy if k >= 1 else cv2.addWeighted(video, 1 - k, fuzzy, k, 0)

        canvas = np.full((H_OUT, W_OUT, 3), 255, np.uint8)
        canvas[lay.y0:lay.y0 + lay.vh] = video
        box = canvas[lay.y0:lay.y0 + lay.vh]
        scale = W_OUT / vw * lay.W

        def to_box(pt):
            return (int((pt[0] * lay.W - vx) / vw * W_OUT), int((pt[1] * lay.H - vy) / vh * lay.vh))

        # khoanh tròn, mũi tên
        for it in active:
            grow = smooth((local - it["t"][0]) / 0.3)
            if it["type"] == "circle":
                c, r = to_box(it["at"]), int(it.get("r", 0.06) * scale)
                if it.get("dashed"):
                    for a in range(0, int(360 * grow), 24):
                        cv2.ellipse(box, c, (r, r), -90, a, a + 14, RED, 6, cv2.LINE_AA)
                else:
                    cv2.ellipse(box, c, (r, r), -90, 0, 360 * grow, RED, 6, cv2.LINE_AA)
            elif it["type"] == "arrow":
                tail, tip = arrow_points(to_box(it["to"]), to_box(it["from"]) if it.get("from") else None,
                                         W_OUT, lay.vh, it.get("r", 0) * scale)
                d = np.subtract(tip, tail) / ARROW_LEN
                bob = 6 * math.sin(2 * math.pi * 1.6 * max(0.0, local - it["t"][0] - 0.3))
                tail = (int(tail[0] - d[0] * bob), int(tail[1] - d[1] * bob))
                tip = (int(tip[0] - d[0] * bob), int(tip[1] - d[1] * bob))
                pe = (int(tail[0] + (tip[0] - tail[0]) * grow), int(tail[1] + (tip[1] - tail[1]) * grow))
                cv2.arrowedLine(box, tail, pe, (255, 255, 255), 18, cv2.LINE_AA, tipLength=0.38)
                cv2.arrowedLine(box, tail, pe, RED, 11, cv2.LINE_AA, tipLength=0.38)

        for it in active:
            if it["type"] == "meme":
                self.draw_meme(box, it, local - it["t"][0])
        for it in talks:
            self.draw_talk(box, it, local, lay.vh, to_box)
        for it in active:
            if it["type"] == "aside":
                img = self.cached(("aside", id(it)), lambda: td.text_image(
                    [it["text"]], td.font(str(self.f_sub), 36), fill=td.WHITE, stroke=5, stroke_fill=td.BLACK))
                cx, cy = to_box(it["at"])
                td.blend(box, img, clampx(cx - img.shape[1] // 2, img), max(MARGIN, cy - img.shape[0] - 10))
            elif it["type"] == "sfx":
                img = self.cached(("sfx", id(it)), lambda: td.sfx_block(it["text"], self.f_title))
                img = pop(img, local - it["t"][0], 1.3, 0.25)
                td.blend(box, img, (W_OUT - img.shape[1]) // 2, (lay.vh - img.shape[0]) // 2)

        # lời dẫn: phụ đề dưới cùng khung video
        bottom = lay.text_bottom
        for it in active:
            if it["type"] == "narration":
                img = self.cached(("narr", id(it)), lambda: td.narration_block(
                    it["text"], self.f_sub, self.maxc, self.mode, it.get("highlight")))
                bottom -= img.shape[0]
                td.blend(box, img, (W_OUT - img.shape[1]) // 2, bottom)
                bottom -= 12

        if shot.hold:
            badge = self.cached("pause", _pause_badge)
            td.blend(box, badge, MARGIN, MARGIN)
            flash = 1.0 - (t_out - shot.out0) / 0.15  # chớp trắng ngắn lúc dừng hình
            if flash > 0:
                box[:] = (box.astype(np.float32) * (1 - 0.6 * flash) + 255 * 0.6 * flash).astype(np.uint8)
        elif shot.speed < 0.999:
            badge = self.cached(("replay", shot.speed), lambda: td.text_image(
                [f"REPLAY ×{shot.speed:g}"], td.font(str(self.f_title), 40), fill=td.WHITE,
                bg=(227, 20, 27, 230), pad=(18, 8), radius=8))
            td.blend(box, badge, MARGIN, MARGIN)

        title = self.title(shot.story)
        td.blend(canvas, title, (W_OUT - title.shape[1]) // 2, max(16, lay.y0 - 30 - title.shape[0]))
        return canvas

    # ------------------------------------------------------------ các phần vẽ
    def draw_talk(self, box: np.ndarray, it: dict, local: float, vh: int, to_box) -> None:
        """Một câu hội thoại tại một thời điểm, như video mẫu (giây 52–70)."""
        cur, first, age = talk_state(it, local)
        if cur < 0:
            return
        line = it["lines"][cur]
        if line.get("point") is not None:
            img = self.cached(("bubble", id(it), cur), lambda: td.bubble_block(
                line["text"], self.f_sub, self.maxc, self.mode))
            draw_bubble(box, pop(img, age, 0.7, 0.15), to_box(line["point"]), vh)
            return
        # người không có trong hình: hình bóng hiện to giữa khung, thu về góc trái dưới rồi mới nói
        intro = ICON_INTRO if first else 0.0
        k = smooth((age - intro + 0.35) / 0.35) if first else 1.0
        big_h, small_h = int(vh * 0.78), int(vh * 0.42)
        h = int(big_h + (small_h - big_h) * k) // 4 * 4
        sil = self.cached(("sil", line["icon"], h), lambda: silhouette(line["icon"], max(8, h)))
        if first and age < 0.3:
            sil = pop(sil, age, 0.6, 0.3)
        bx, by = (W_OUT - sil.shape[1]) // 2, (vh - sil.shape[0]) // 2
        sx, sy = -int(sil.shape[1] * 0.08), vh - sil.shape[0]
        td.blend(box, sil, int(bx + (sx - bx) * k), int(by + (sy - by) * k))
        if age < intro:
            return
        x0 = int(sil.shape[1] * 0.92)

        def make():
            f = td.font(str(self.f_title), 50)
            rows = td.wrap(line["text"], f, W_OUT - x0 - MARGIN, 0, self.mode)[:3]
            img = td.text_image(rows, f, fill=td.WHITE, stroke=6, stroke_fill=td.BLACK, align="left")
            if line.get("name"):
                tag = td.text_image([line["name"]], td.font(str(self.f_sub), 30), fill=td.BLACK,
                                    bg=(255, 225, 0, 255), pad=(12, 4), radius=6)
                img = td.vstack([tag, img], gap=8, align="left")
            return img
        img = self.cached(("icon_text", id(it), cur), make)
        img = pop(img, age - intro, 0.85, 0.15)
        y = vh - int(sil.shape[0] * 0.62) - img.shape[0] // 2
        td.blend(box, img, min(x0, W_OUT - MARGIN - img.shape[1]), y)

    def draw_meme(self, box: np.ndarray, it: dict, t: float) -> None:
        from PIL import Image
        try:
            st = load_sticker(it["sticker"])
        except StickerError:
            return
        size = int(it.get("size", 0.26) * W_OUT)
        img = self.cached(("meme", it["sticker"], size, id(st.at(t))), lambda: td.resize_rgba(st.at(t), size))
        s = 1.0
        if t < 0.25:
            s = 1.15 * smooth(t / 0.25)
        elif t < 0.35:
            s = 1.15 - 0.15 * smooth((t - 0.25) / 0.1)
        im = Image.fromarray(img)
        if s != 1.0:
            im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.BILINEAR)
        arr = np.array(im.rotate(6 * math.sin(2 * math.pi * 1.1 * t), resample=Image.BICUBIC, expand=True))
        if it.get("caption"):
            cap = self.cached(("meme_cap", it["caption"], size), lambda: td.meme_caption(it["caption"], self.f_title, size))
            arr = td.vstack([cap, arr], gap=0)
        px, py = it.get("place", [0.8, 0.22])
        x = min(max(int(px * W_OUT - arr.shape[1] / 2), 0), W_OUT - arr.shape[1])
        y = min(max(int(py * box.shape[0] - arr.shape[0] / 2), 0), box.shape[0] - arr.shape[0])
        td.blend(box, arr, x, y)

    # ------------------------------------------------------------ ghi video
    def render(self, out: Path, audio: Path, settings: dict, log: Path) -> Path:
        require_ffmpeg()
        cfg = settings["render"]
        total_s = duration(self.shots)
        total = int(round(total_s * FPS))
        cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W_OUT}x{H_OUT}",
               "-r", str(FPS), "-i", "-", "-i", str(audio), "-map", "0:v", "-map", "1:a",
               "-c:v", cfg.get("encoder", "libx264")]
        if cfg.get("encoder", "libx264") == "libx264":
            cmd += ["-preset", cfg.get("preset", "fast"), "-crf", str(cfg.get("crf", 18))]
        else:
            cmd += ["-b:v", str(cfg.get("bitrate", "12M"))]
        lufs = settings["audio"]["loudness_lufs"]
        cmd += ["-pix_fmt", "yuv420p", "-af", f"loudnorm=I={lufs}:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k",
                "-ar", "48000", "-t", f"{total_s:.3f}", "-movflags", "+faststart", str(out)]
        log.parent.mkdir(parents=True, exist_ok=True)
        with open(log, "w", encoding="utf-8") as lf:
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=lf)
            si = 0
            try:
                for n in range(total):
                    t = n / FPS
                    while si < len(self.shots) - 1 and t >= self.shots[si].out1 - 1e-6:
                        si += 1
                    proc.stdin.write(self.frame(t, self.shots[si]).tobytes())
                    if n % FPS == 0:
                        self.progress(f"Dựng hình {t:.0f}/{total_s:.0f}s")
                proc.stdin.close()
                code = proc.wait()
            except BrokenPipeError:
                code = proc.wait()
            finally:
                for r in self.readers.values():
                    r.close()
                self.readers.clear()
        if code != 0:
            raise RenderError(f"FFmpeg không ghi được video. Xem {log}")
        return out

    def still(self, t_out: float, out: Path) -> Path:
        from PIL import Image
        shot = next((s for s in self.shots if s.out0 <= t_out < s.out1), self.shots[-1])
        Image.fromarray(self.frame(min(t_out, shot.out1 - 1e-3), shot)).save(out)
        return out


def pop(img: np.ndarray, t: float, start: float, dur: float) -> np.ndarray:
    if t >= dur:
        return img
    s = start + (1.0 - start) * smooth(t / dur)
    return td.resize_rgba(img, max(1, int(img.shape[1] * s)))


def clampx(x: int, img: np.ndarray) -> int:
    return min(max(x, MARGIN), W_OUT - MARGIN - img.shape[1])


def draw_bubble(box: np.ndarray, img: np.ndarray, at: tuple[int, int], vh: int) -> None:
    """Bong bóng đen có đuôi chỉ vào người nói."""
    import cv2
    ax, ay = at
    h, w = img.shape[:2]
    bx, by = clampx(ax - w // 2, img), ay - h - 70
    if by < MARGIN:  # không đủ chỗ phía trên: đặt bong bóng phía dưới người nói
        by = min(ay + 70, vh - h - MARGIN)
        base_y, tip = by + 4, (ax, ay + 14)
    else:
        base_y, tip = by + h - 4, (ax, ay - 14)
    cx = min(max(ax, bx + 40), bx + w - 40)
    cv2.fillPoly(box, [np.array([[cx - 22, base_y], [cx + 22, base_y], list(tip)], np.int32)], (15, 15, 15),
                 cv2.LINE_AA)
    td.blend(box, img, bx, by)


def _pause_badge() -> np.ndarray:
    import cv2
    b = np.zeros((64, 64, 4), np.uint8)
    cv2.rectangle(b, (0, 0), (63, 63), (227, 20, 27, 230), -1)
    cv2.rectangle(b, (18, 14), (27, 49), (255, 255, 255, 255), -1)
    cv2.rectangle(b, (37, 14), (46, 49), (255, 255, 255, 255), -1)
    return b
