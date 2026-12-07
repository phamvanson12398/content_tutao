"""Ảnh chụp từng giây của clip, có lưới toạ độ 0–1 và mốc giây, để agy chọn đúng vị trí khoanh, mũi tên, làm mờ."""
from __future__ import annotations

from pathlib import Path

import numpy as np


def grid_frames(clip: Path, out_dir: Path, every: float = 1.0, width: int = 768, max_frames: int = 240) -> int:
    import cv2

    out_dir.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(str(clip))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    n_total = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0
    dur = n_total / fps if n_total else 0
    step = max(every, dur / max_frames) if dur else every
    count, t = 0, 0.0
    while True:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, fr = cap.read()
        if not ok:
            break
        h, w = fr.shape[:2]
        img = cv2.resize(fr, (width, int(h * width / w)))
        H, W = img.shape[:2]
        over = img.copy()
        for i in range(1, 10):
            x, y = int(W * i / 10), int(H * i / 10)
            cv2.line(over, (x, 0), (x, H), (0, 255, 255), 1)
            cv2.line(over, (0, y), (W, y), (0, 255, 255), 1)
        img = cv2.addWeighted(over, 0.45, img, 0.55, 0)
        for i in range(1, 10):
            x, y = int(W * i / 10), int(H * i / 10)
            _label(img, f"{i / 10:.1f}", (x + 2, 14))
            _label(img, f"{i / 10:.1f}", (2, y - 3))
        _label(img, f"t={t:.1f}s", (W - 110, H - 10), scale=0.6)
        cv2.imwrite(str(out_dir / f"t{t:07.2f}.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 82])
        count += 1
        t = round(t + step, 2)
        if dur and t > dur:
            break
    cap.release()
    return count


def _label(img: np.ndarray, text: str, org, scale: float = 0.4) -> None:
    import cv2
    cv2.putText(img, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), 3, cv2.LINE_AA)
    cv2.putText(img, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 255, 255), 1, cv2.LINE_AA)
