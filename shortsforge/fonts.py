"""Tải các font mở (giấy phép SIL OFL) từ kho Google Fonts về assets/fonts."""
from __future__ import annotations

import urllib.request
from pathlib import Path
from typing import Callable

from .config import FONT_DIR

MIRRORS = (
    "https://raw.githubusercontent.com/google/fonts/main/ofl/",
    "https://github.com/google/fonts/raw/main/ofl/",
)
SOURCES = {
    "BeVietnamPro-Black.ttf": "bevietnampro/BeVietnamPro-Black.ttf",
    "BeVietnamPro-Bold.ttf": "bevietnampro/BeVietnamPro-Bold.ttf",
    "BlackHanSans-Regular.ttf": "blackhansans/BlackHanSans-Regular.ttf",
    "NanumGothic-Bold.ttf": "nanumgothic/NanumGothic-Bold.ttf",
    "Anton-Regular.ttf": "anton/Anton-Regular.ttf",
    "DelaGothicOne-Regular.ttf": "delagothicone/DelaGothicOne-Regular.ttf",
    "MPLUS1p-Bold.ttf": "mplus1p/MPLUS1p-Bold.ttf",
    "ZCOOLKuaiLe-Regular.ttf": "zcoolkuaile/ZCOOLKuaiLe-Regular.ttf",
}
MIN_SIZE = 10_000  # file nhỏ hơn là tải hỏng


def font_ok(name: str) -> bool:
    p = FONT_DIR / name
    return p.exists() and p.stat().st_size > MIN_SIZE


def _fetch(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "ShortsForge-font-downloader"})
    tmp = dest.with_suffix(dest.suffix + ".part")
    with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
        f.write(r.read())
    if tmp.stat().st_size <= MIN_SIZE:
        tmp.unlink(missing_ok=True)
        raise OSError("file tải về quá nhỏ")
    tmp.replace(dest)


def download_fonts(names, log: Callable[[str], None] = print) -> list[str]:
    """Tải các font còn thiếu. Trả về danh sách font vẫn chưa có."""
    FONT_DIR.mkdir(parents=True, exist_ok=True)
    failed = []
    for name in sorted(set(names)):
        if font_ok(name):
            log(f"co san  {name}")
            continue
        src = SOURCES.get(name)
        if not src:
            log(f"KHONG BIET NGUON cho {name}: tu chep file font vao {FONT_DIR}")
            failed.append(name)
            continue
        err = None
        for base in MIRRORS:
            try:
                _fetch(base + src, FONT_DIR / name)
                log(f"da tai  {name} ({(FONT_DIR / name).stat().st_size // 1024} KB)")
                err = None
                break
            except Exception as e:  # thử nguồn dự phòng
                err = e
        if err is not None:
            log(f"LOI     {name}: {err}")
            failed.append(name)
    return failed
