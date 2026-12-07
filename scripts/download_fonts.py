"""Tải các font mở (giấy phép SIL OFL) từ kho Google Fonts về assets/fonts."""
from __future__ import annotations

import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from shortsforge.config import FONT_DIR  # noqa: E402
from shortsforge.lang import list_langs  # noqa: E402

BASE = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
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


def main() -> int:
    FONT_DIR.mkdir(parents=True, exist_ok=True)
    needed = {lang.font_file(r) for lang in list_langs() for r in ("title", "subtitle")}
    failed = []
    for name in sorted(needed):
        dest = FONT_DIR / name
        if dest.exists() and dest.stat().st_size > 10_000:
            print(f"có sẵn  {name}")
            continue
        src = SOURCES.get(name)
        if not src:
            print(f"KHÔNG BIẾT NGUỒN cho {name}: tự chép file font vào {FONT_DIR}")
            failed.append(name)
            continue
        try:
            urllib.request.urlretrieve(BASE + src, dest)
            print(f"đã tải  {name} ({dest.stat().st_size // 1024} KB)")
        except Exception as e:
            print(f"LỖI     {name}: {e}")
            failed.append(name)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
