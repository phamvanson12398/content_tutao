"""Dựng video theo edit_plan.json: cắt khuôn 9:16 như video mẫu, vẽ tiêu đề, phụ đề, ô chat, bong bóng,
vòng tròn, mũi tên, zoom, làm mờ, meme; ghép tiếng gốc (tắt tiếng đoạn phát chậm)."""
from __future__ import annotations

import math
import subprocess
from pathlib import Path
from typing import Callable

import numpy as np
import soundfile as sf

from . import textdraw as td
from .media import probe, require_ffmpeg
from .plan import Piece, build_timeline, item_windows, total_duration
from .silhouette import silhouette
from .stickers import StickerError, load_emoji, load_sticker

W_OUT, H_OUT, FPS, SR = 1080, 1920, 30, 48000
RED_RGB = (227, 20, 27)
MARGIN = 24
PORTRAIT_MAX = 0.9   # clip dọc bị cắt về tỉ lệ này
SAFE_BOTTOM = 1560   # chữ dưới cùng đặt trên mốc này (phía dưới là nút và mô tả của TikTok / Shorts)
ARROW_LEN = 170      # độ dài mũi tên (px trên video đã dựng)
ARROW_GAP = 18       # mũi tên dừng cách vật bấy nhiêu px


class RenderError(RuntimeError):
    pass


def _smooth(x: float) -> float:
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


class Reader:
    """Đọc khung hình theo giây, ưu tiên đọc tuần tự (nhanh), tự nhảy khi cần."""

    def __init__(self, path: Path):
        import cv2
        self.cv2 = cv2
        self.cap = cv2.VideoCapture(str(path))
        if not self.cap.isOpened():
            raise RenderError(f"Không mở được clip {path}")
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 30.0
        self.frame = None
        self.t = -1.0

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


class SegLayout:
    """Khuôn của một câu chuyện: vùng cắt trên khung gốc và vị trí video trên màn 1080×1920."""

    def __init__(self, seg: dict, src_w: int, src_h: int):
        self.W, self.H = src_w, src_h
        aspect = src_w / src_h
        # khuôn như video mẫu: clip ngang cắt về 4:3, clip gần vuông giữ nguyên, clip dọc cắt về 0.9
        # (cao tối đa 1200); video nằm giữa màn hình, phía dưới để trắng
        target = 4 / 3 if aspect >= 4 / 3 else max(aspect, PORTRAIT_MAX)
        self.vh = min(1200, int(round(W_OUT / target / 2) * 2))
        target = W_OUT / self.vh
        self.y0 = 960 - self.vh // 2
        self.target = target
        vw = src_h * target if aspect > target else src_w
        vh = src_w / target if aspect < target else src_h
        cx = seg.get("crop_x", 0.5) * src_w
        cy = seg.get("crop_y", 0.5) * src_h
        self.base = (min(max(cx - vw / 2, 0), src_w - vw), min(max(cy - vh / 2, 0), src_h - vh), vw, vh)
        # chữ dưới cùng không xuống vùng nút / mô tả của TikTok, Shorts
        self.text_bottom = min(self.vh, SAFE_BOTTOM - self.y0) - MARGIN

    def zoom_rect(self, box: list[float]) -> tuple[float, float, float, float]:
        x, y, w, h = box[0] * self.W, box[1] * self.H, box[2] * self.W, box[3] * self.H
        bw, bh = self.base[2], self.base[3]
        w = max(w, h * self.target, bw * 0.25)
        h = w / self.target
        if h > bh:
            h, w = bh, bh * self.target
        cx, cy = x + box[2] * self.W / 2, y + box[3] * self.H / 2
        rx = min(max(cx - w / 2, 0), self.W - w)
        ry = min(max(cy - h / 2, 0), self.H - h)
        return rx, ry, w, h


class Renderer:
    def __init__(self, job, plan: dict, settings: dict, progress: Callable[[str], None] | None = None):
        self.job, self.plan, self.settings = job, plan, settings
        self.progress = progress or (lambda m: None)
        self.lang = job.lang
        self.pieces: list[Piece] = build_timeline(plan)
        self.duration = total_duration(self.pieces)
        fonts = job.path / "fonts"
        self.f_title = fonts / self.lang.font_file("title")
        self.f_sub = fonts / self.lang.font_file("subtitle")
        self.mode = "char" if self.lang.line_break == "char" else "space"
        self.maxc = int(self.lang.sub_max_chars)
        self.layouts: dict[int, SegLayout] = {}
        self.readers: dict[str, Reader] = {}
        self.cache: dict = {}
        self.windows = []  # (t0, t1, index, item, piece)
        for idx, it in enumerate(plan["items"]):
            for t0, t1, p in item_windows(it, self.pieces):
                self.windows.append((t0, t1, idx, it, p))

    # ------------------------------------------------------------- chuẩn bị
    def _layout(self, seg: dict) -> SegLayout:
        if seg["id"] not in self.layouts:
            info = probe(self.job.path / seg["source"])
            self.layouts[seg["id"]] = SegLayout(seg, info["width"], info["height"])
        return self.layouts[seg["id"]]

    def _reader(self, src: str) -> Reader:
        if src not in self.readers:
            self.readers[src] = Reader(self.job.path / src)
        return self.readers[src]

    def _title(self, seg: dict) -> np.ndarray:
        key = ("title", seg["id"])
        if key not in self.cache:
            try:
                emo = load_emoji(seg["emoji"]) if seg.get("emoji") else None
            except StickerError:
                emo = None
            self.cache[key] = td.title_block(emo, seg["title_line1"], seg["title_line2"], self.f_title)
        return self.cache[key]

    def _text(self, idx: int, it: dict) -> np.ndarray:
        key = ("item", idx)
        if key not in self.cache:
            k = it["type"]
            text = it.get("text", "")
            if k == "narration":
                img = td.narration_block(text, self.f_sub, self.maxc, self.mode, it.get("highlight"))
            elif k == "shout":
                img = td.shout_block(text, self.f_sub, self.maxc, self.mode)
            elif k == "aside":
                img = td.aside_block(text, self.f_sub)
            elif k == "sfx":
                img = td.sfx_block(text, self.f_title)
            elif k == "speaker":
                img = td.speaker_block(it.get("name", ""), text, self.f_sub, self.maxc, self.mode)
            elif k == "bubble":
                img = td.bubble_block(text, self.f_sub, self.maxc, self.mode)
            else:
                raise RenderError(f"Không vẽ được loại chữ {k}")
            self.cache[key] = img
        return self.cache[key]

    def _chat(self, idx: int, it: dict, shown: int, max_h: int) -> np.ndarray:
        key = ("chat", idx, shown)
        if key not in self.cache:
            img = td.chat_panel(it["messages"], shown, self.f_sub, it.get("title"), self.mode)
            if img.shape[0] > max_h:
                img = td.resize_rgba(img, int(img.shape[1] * max_h / img.shape[0]))
            self.cache[key] = img
        return self.cache[key]

    # ------------------------------------------------------------- một khung hình
    def frame(self, t_out: float, piece: Piece) -> np.ndarray:
        import cv2
        seg = piece.seg
        lay = self._layout(seg)
        t_src = piece.to_src(t_out)
        src = self._reader(seg["source"]).get(t_src)
        if src.shape[1] != lay.W or src.shape[0] != lay.H:
            src = cv2.resize(src, (lay.W, lay.H))
        active = [w for w in self.windows if w[4] is piece and w[0] - 1e-6 <= t_out < w[1]]

        # làm mờ mặt người / biển số trên khung gốc
        blurred = False
        for t0, t1, idx, it, _ in active:
            if it["type"] != "blur" or not it.get("box"):
                continue
            box = it["box"]
            if it.get("box_end"):
                k = (t_out - t0) / max(t1 - t0, 1e-3)
                box = [a + (b - a) * k for a, b in zip(it["box"], it["box_end"])]
            x, y = int(box[0] * lay.W), int(box[1] * lay.H)
            w, h = max(2, int(box[2] * lay.W)), max(2, int(box[3] * lay.H))
            if not blurred:
                src = src.copy()
                blurred = True
            roi = src[y:y + h, x:x + w]
            if roi.size:
                small = cv2.resize(roi, (max(1, w // 12), max(1, h // 12)), interpolation=cv2.INTER_LINEAR)
                src[y:y + h, x:x + w] = cv2.GaussianBlur(cv2.resize(small, (roi.shape[1], roi.shape[0])), (0, 0), 6)

        # vùng xem: khuôn gốc, chuyển mượt sang vùng zoom
        vx, vy, vw, vh = lay.base
        for t0, t1, idx, it, _ in active:
            if it["type"] == "zoom":
                e = _smooth(min((t_out - t0) / 0.3, (t1 - t_out) / 0.3, 1.0))
                zx, zy, zw, zh = lay.zoom_rect(it["box"])
                vx, vy, vw, vh = vx + (zx - vx) * e, vy + (zy - vy) * e, vw + (zw - vw) * e, vh + (zh - vh) * e
        crop = src[int(vy):int(vy + vh), int(vx):int(vx + vw)]
        video = cv2.resize(crop, (W_OUT, lay.vh), interpolation=cv2.INTER_AREA if vw > W_OUT else cv2.INTER_LINEAR)
        # tái hiện cuộc nói chuyện: làm mờ cả khung (blur không có box, hoặc có người ngoài hình đang nói)
        soft = [(t0, t1) for t0, t1, _, it, _ in active
                if it["type"] == "offscreen" or (it["type"] == "blur" and not it.get("box"))]
        if soft:
            k = max(min((t_out - t0) / 0.3, (t1 - t_out) / 0.3, 1.0) for t0, t1 in soft)
            small = cv2.resize(video, (W_OUT // 10, lay.vh // 10), interpolation=cv2.INTER_AREA)
            fuzzy = cv2.GaussianBlur(cv2.resize(small, (W_OUT, lay.vh), interpolation=cv2.INTER_LINEAR), (0, 0), 4)
            video = fuzzy if k >= 1 else cv2.addWeighted(video, 1 - k, fuzzy, k, 0)

        canvas = np.full((H_OUT, W_OUT, 3), 255, np.uint8)
        y0 = lay.y0
        canvas[y0:y0 + lay.vh] = video
        box = canvas[y0:y0 + lay.vh]  # vẽ trong khung video, phần tràn tự bị cắt

        def to_box(pt):
            return (int((pt[0] * lay.W - vx) / vw * W_OUT), int((pt[1] * lay.H - vy) / vh * lay.vh))

        scale = W_OUT / vw * lay.W

        # vòng tròn, mũi tên
        for t0, t1, idx, it, _ in active:
            grow = _smooth((t_out - t0) / 0.3)
            if it["type"] == "circle":
                c = to_box(it["at"])
                r = int(it.get("r", 0.06) * scale)
                if it.get("dashed"):
                    for a in range(0, int(360 * grow), 24):
                        cv2.ellipse(box, c, (r, r), -90, a, a + 14, RED_RGB, 6, cv2.LINE_AA)
                else:
                    cv2.ellipse(box, c, (r, r), -90, 0, 360 * grow, RED_RGB, 6, cv2.LINE_AA)
            elif it["type"] == "arrow":
                tail, tip = _arrow_points(to_box(it["to"]), to_box(it["from"]) if it.get("from") else None,
                                          W_OUT, lay.vh, it.get("r", 0) * scale)
                d = np.subtract(tip, tail) / ARROW_LEN
                bob = 6 * math.sin(2 * math.pi * 1.6 * max(0.0, t_out - t0 - 0.3))  # nhấp nhô nhẹ chỉ vào vật
                tail = (int(tail[0] - d[0] * bob), int(tail[1] - d[1] * bob))
                pe = (int(tail[0] + (tip[0] - d[0] * bob - tail[0]) * grow), int(tail[1] + (tip[1] - d[1] * bob - tail[1]) * grow))
                cv2.arrowedLine(box, tail, pe, (255, 255, 255), 18, cv2.LINE_AA, tipLength=0.38)
                cv2.arrowedLine(box, tail, pe, RED_RGB, 11, cv2.LINE_AA, tipLength=0.38)

        # meme
        for t0, t1, idx, it, _ in active:
            if it["type"] == "meme":
                self._draw_meme(box, it, t_out - t0)

        # người ngoài hình (nằm dưới mọi chữ khác)
        for t0, t1, idx, it, _ in active:
            if it["type"] == "offscreen":
                local = t_out - piece.out0 if it.get("freeze") else t_src
                self._draw_offscreen(box, idx, it, local, t_out - t0, lay.vh)

        # chữ trong khung video
        bottom = lay.text_bottom
        stack = {"narration": [], "speaker": [], "shout": []}
        chat_items = []
        for t0, t1, idx, it, _ in active:
            k = it["type"]
            if k in stack:
                stack[k].append((t0, idx, it))
            elif k == "chat":
                chat_items.append((t0, t1, idx, it))
            elif k == "aside":
                img = self._text(idx, it)
                cx, cy = to_box(it["at"])
                td.blend(box, img, _clampx(cx - img.shape[1] // 2, img), max(MARGIN, cy - img.shape[0] - 10))
            elif k == "sfx":
                img = self._pop(self._text(idx, it), t_out - t0, 1.3, 0.25)
                td.blend(box, img, (W_OUT - img.shape[1]) // 2, (lay.vh - img.shape[0]) // 2)
            elif k == "bubble":
                self._draw_bubble(box, self._text(idx, it), to_box(it["at"]), lay.vh)
        for kind in ("narration", "speaker", "shout"):
            for t0, idx, it in stack[kind]:
                img = self._text(idx, it)
                if kind == "shout":
                    img = self._pop(img, t_out - t0, 1.1, 0.2)
                x = (W_OUT - img.shape[1]) // 2 if kind == "narration" else MARGIN
                bottom -= img.shape[0]
                td.blend(box, img, x, bottom)
                bottom -= 12
        for t0, t1, idx, it in chat_items:
            # giờ của item: giây gốc (không hiện lại từ đầu sau phát chậm), hoặc giây kể từ lúc dừng hình
            local = t_out - piece.out0 if it.get("freeze") else t_src
            shown = chat_shown(it, local)
            if shown <= 0:
                continue
            if it.get("pos") == "bottom":
                img = self._chat(idx, it, shown, max(120, bottom - MARGIN))
                td.blend(box, img, W_OUT - MARGIN - img.shape[1], bottom - img.shape[0])
            else:
                img = self._chat(idx, it, shown, int(lay.vh * 0.62))
                td.blend(box, img, W_OUT - MARGIN - img.shape[1], MARGIN)

        if piece.freeze:
            badge = self.cache.get("pause")
            if badge is None:
                badge = np.zeros((64, 64, 4), np.uint8)
                cv2.rectangle(badge, (0, 0), (63, 63), (227, 20, 27, 230), -1)
                cv2.rectangle(badge, (18, 14), (27, 49), (255, 255, 255, 255), -1)
                cv2.rectangle(badge, (37, 14), (46, 49), (255, 255, 255, 255), -1)
                self.cache["pause"] = badge
            td.blend(box, badge, MARGIN, MARGIN)
            flash = 1.0 - (t_out - piece.out0) / 0.15  # chớp trắng ngắn lúc dừng hình
            if flash > 0:
                box[:] = (box.astype(np.float32) * (1 - 0.6 * flash) + 255 * 0.6 * flash).astype(np.uint8)
        if piece.replay:
            badge = self.cache.get("replay")
            if badge is None:
                badge = self.cache["replay"] = td.text_image(
                    ["REPLAY ×0.6"], td.font(str(self.f_title), 40), fill=td.WHITE,
                    bg=(227, 20, 27, 230), pad=(18, 8), radius=8)
            td.blend(box, badge, MARGIN, MARGIN)

        title = self._title(seg)
        td.blend(canvas, title, (W_OUT - title.shape[1]) // 2, max(16, y0 - 30 - title.shape[0]))
        return canvas

    def _draw_offscreen(self, box: np.ndarray, idx: int, it: dict, local: float, age: float, vh: int) -> None:
        """Người không có trong hình: hình bóng hiện to giữa khung, rồi thu về góc trái dưới,
        lời nói hiện chữ trắng viền đen bên cạnh (đổi theo `at` của từng câu)."""
        lines = it.get("lines") or []
        first = lines[0]["at"] if lines else it["t"][1] + 1
        big_h, small_h = int(vh * 0.78), int(vh * 0.42)
        k = _smooth((local - (first - 0.35)) / 0.35) if lines else 0.0
        h = int(big_h + (small_h - big_h) * k)
        key = ("sil", it.get("who", "man"), h // 4)
        sil = self.cache.get(key)
        if sil is None:
            sil = self.cache[key] = silhouette(it.get("who", "man"), max(8, h // 4 * 4))
        if age < 0.3:
            sil = self._pop(sil, age, 0.6, 0.3)
        bx, by = (W_OUT - sil.shape[1]) // 2, (vh - sil.shape[0]) // 2
        sx, sy = -int(sil.shape[1] * 0.08), vh - sil.shape[0]
        td.blend(box, sil, int(bx + (sx - bx) * k), int(by + (sy - by) * k))
        if k < 1:
            return
        cur = [n for n, ln in enumerate(lines) if ln["at"] <= local + 1e-6]
        if not cur:
            return
        n = cur[-1]
        tkey = ("offline", idx, n)
        img = self.cache.get(tkey)
        if img is None:
            f = td.font(str(self.f_title), 50)
            x0 = int(sil.shape[1] * 0.92)
            rows = td.wrap(lines[n]["text"], f, W_OUT - x0 - MARGIN, 0, self.mode)[:3]
            img = self.cache[tkey] = td.text_image(rows, f, fill=td.WHITE, stroke=6, stroke_fill=td.BLACK, align="left")
        x = int(sil.shape[1] * 0.92)
        y = vh - int(sil.shape[0] * 0.62) - img.shape[0] // 2
        td.blend(box, self._pop(img, local - lines[n]["at"], 0.85, 0.15), min(x, W_OUT - MARGIN - img.shape[1]), y)

    def _pop(self, img: np.ndarray, t: float, start: float, dur: float) -> np.ndarray:
        if t >= dur:
            return img
        s = start + (1.0 - start) * _smooth(t / dur)
        return td.resize_rgba(img, max(1, int(img.shape[1] * s)))

    def _draw_bubble(self, box: np.ndarray, img: np.ndarray, at: tuple[int, int], vh: int) -> None:
        import cv2
        ax, ay = at
        h, w = img.shape[:2]
        bx = _clampx(ax - w // 2, img)
        by = ay - h - 70
        if by < MARGIN:  # không đủ chỗ phía trên: đặt bong bóng phía dưới người nói
            by = min(ay + 70, vh - h - MARGIN)
            base_y, tip = by + 4, (ax, ay + 14)
        else:
            base_y, tip = by + h - 4, (ax, ay - 14)
        cx = min(max(ax, bx + 40), bx + w - 40)
        pts = np.array([[cx - 22, base_y], [cx + 22, base_y], list(tip)], np.int32)
        cv2.fillPoly(box, [pts], (15, 15, 15), cv2.LINE_AA)
        td.blend(box, img, bx, by)

    def _draw_meme(self, box: np.ndarray, it: dict, t: float) -> None:
        from PIL import Image
        try:
            st = load_sticker(it["sticker"])
        except StickerError:
            return
        size = int(it.get("size", 0.26) * W_OUT)
        key = ("meme", it["sticker"], size, id(st.at(t)))
        img = self.cache.get(key)
        if img is None:
            img = td.resize_rgba(st.at(t), size)
            if len(self.cache) < 4000:
                self.cache[key] = img
        pop = 0.0 if t >= 0.35 else 1.0
        s = 1.0 if not pop else (1.15 * _smooth(t / 0.25) if t < 0.25 else 1.15 - 0.15 * _smooth((t - 0.25) / 0.1))
        ang = 6 * math.sin(2 * math.pi * 1.1 * t)
        im = Image.fromarray(img)
        if s != 1.0:
            im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.BILINEAR)
        im = im.rotate(ang, resample=Image.BICUBIC, expand=True)
        arr = np.array(im)
        if it.get("caption"):
            ck = ("meme_cap", it["caption"], size)
            if ck not in self.cache:
                self.cache[ck] = td.meme_caption(it["caption"], self.f_title, size)
            arr = td.vstack([self.cache[ck], arr], gap=0)
        px, py = it.get("place", [0.8, 0.22])
        x = int(px * W_OUT - arr.shape[1] / 2)
        y = int(py * box.shape[0] - arr.shape[0] / 2)
        x = min(max(x, 0), W_OUT - arr.shape[1])
        y = min(max(y, 0), box.shape[0] - arr.shape[0])
        td.blend(box, arr, x, y)

    # ------------------------------------------------------------- tiếng
    def build_audio(self, out: Path) -> Path:
        work = self.job.path / "work" / "audio"
        work.mkdir(parents=True, exist_ok=True)
        chunks = []
        has_audio: dict[str, bool] = {}
        for i, p in enumerate(self.pieces):
            n = int(round(p.out_len * SR))
            src = p.seg["source"]
            if src not in has_audio:
                has_audio[src] = probe(self.job.path / src)["has_audio"]
            if p.replay or p.freeze or not has_audio[src]:
                chunks.append(np.zeros((n, 2), np.float32))
                continue
            wav = work / f"p{i:03d}.wav"
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{p.a:.3f}", "-t", f"{p.b - p.a:.3f}",
                            "-i", str(self.job.path / src), "-vn", "-ac", "2", "-ar", str(SR), str(wav)],
                           check=True)
            data, _ = sf.read(wav, dtype="float32", always_2d=True)
            data = data[:n] if len(data) >= n else np.vstack([data, np.zeros((n - len(data), 2), np.float32)])
            f = min(len(data) // 2, int(SR * 0.01))
            if f:
                ramp = np.linspace(0, 1, f, dtype=np.float32)[:, None]
                data[:f] *= ramp
                data[-f:] *= ramp[::-1]
            chunks.append(data)
        audio = np.vstack(chunks) if chunks else np.zeros((SR, 2), np.float32)
        sf.write(out, audio, SR)
        return out

    # ------------------------------------------------------------- toàn bộ
    def render(self, out: Path) -> Path:
        require_ffmpeg()
        cfg = self.settings.get("render", {})
        audio = self.build_audio(self.job.path / "work" / "source_audio.wav")
        total = int(round(self.duration * FPS))
        cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W_OUT}x{H_OUT}",
               "-r", str(FPS), "-i", "-", "-i", str(audio), "-map", "0:v", "-map", "1:a",
               "-c:v", cfg.get("encoder", "libx264")]
        if cfg.get("encoder", "libx264") == "libx264":
            cmd += ["-preset", cfg.get("preset", "fast"), "-crf", str(cfg.get("crf", 18))]
        else:
            cmd += ["-b:v", cfg.get("bitrate", "12M")]
        cmd += ["-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-t", f"{self.duration:.3f}",
                "-movflags", "+faststart", str(out)]
        log = open(self.job.log_dir / "render.log", "w", encoding="utf-8")
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=log)
        pi = 0
        try:
            for k in range(total):
                t = k / FPS
                while pi < len(self.pieces) - 1 and t >= self.pieces[pi].out1 - 1e-6:
                    pi += 1
                proc.stdin.write(self.frame(t, self.pieces[pi]).tobytes())
                if k % FPS == 0:
                    self.progress(f"Dựng hình {t:.0f}/{self.duration:.0f}s")
            proc.stdin.close()
            code = proc.wait()
        except BrokenPipeError:
            code = proc.wait()
        finally:
            log.close()
            for r in self.readers.values():
                r.close()
        if code != 0:
            raise RenderError("FFmpeg không ghi được video. Xem " + str(self.job.log_dir / "render.log"))
        return out


def chat_times(it: dict) -> list[float]:
    """Mốc hiện từng tin nhắn: `at` của tin (lúc người trong clip nói câu đó); tin thiếu `at` chia đều."""
    a, b = it["t"]
    msgs = it["messages"]
    n = len(msgs)
    out = []
    for i, m in enumerate(msgs):
        out.append(float(m["at"]) if m.get("at") is not None else a + (b - a) * i / n)
    return out


def chat_shown(it: dict, local: float) -> int:
    return sum(1 for x in chat_times(it) if x <= local + 1e-6)


def _arrow_points(target: tuple[int, int], toward: tuple[int, int] | None, w: int, h: int,
                  gap: float = 0) -> tuple[tuple[int, int], tuple[int, int]]:
    """Mũi tên ngắn chỉ vào vật: đầu mũi dừng ngay trước `target`, đuôi nằm về phía `toward`
    (nếu không có thì tự chọn hướng chéo sao cho cả mũi tên nằm trong khung)."""
    tx, ty = target
    gap = max(ARROW_GAP, gap + 10)
    dirs = []
    if toward is not None and (toward[0] - tx or toward[1] - ty):
        dirs.append((toward[0] - tx, toward[1] - ty))
    dirs += [(-1, -1), (1, -1), (-1, 1), (1, 1), (-1, 0), (1, 0), (0, -1), (0, 1)]
    best = None
    for dx, dy in dirs:
        n = math.hypot(dx, dy)
        ux, uy = dx / n, dy / n
        tip = (tx + ux * gap, ty + uy * gap)
        tail = (tip[0] + ux * ARROW_LEN, tip[1] + uy * ARROW_LEN)
        inside = 8 <= tail[0] <= w - 8 and 8 <= tail[1] <= h - 8
        if best is None:
            best = (tip, tail)
        if inside:
            best = (tip, tail)
            break
    tip, tail = best
    return (int(tail[0]), int(tail[1])), (int(tip[0]), int(tip[1]))


def _clampx(x: int, img: np.ndarray) -> int:
    return min(max(x, MARGIN), W_OUT - MARGIN - img.shape[1])


def render_job(job, plan: dict, settings: dict, progress: Callable[[str], None] | None = None) -> Path:
    return Renderer(job, plan, settings, progress).render(job.video_novoice)


def preview_frame(job, plan: dict, settings: dict, t_out: float, out: Path) -> Path:
    """Vẽ một khung hình (để agy hoặc test xem nhanh)."""
    from PIL import Image
    r = Renderer(job, plan, settings)
    piece = next(p for p in r.pieces if p.out0 <= t_out < p.out1 + 1e-6)
    Image.fromarray(r.frame(t_out, piece)).save(out)
    return out
