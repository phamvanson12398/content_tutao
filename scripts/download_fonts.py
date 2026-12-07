"""Tải các font mở (giấy phép SIL OFL) từ kho Google Fonts về assets/fonts."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from shortsforge.config import FONT_DIR  # noqa: E402
from shortsforge.fonts import download_fonts  # noqa: E402
from shortsforge.lang import list_langs  # noqa: E402


def main() -> int:
    needed = {lang.font_file(r) for lang in list_langs() for r in ("title", "subtitle")}
    failed = download_fonts(needed)
    if failed:
        print(f"Chua co: {', '.join(failed)}. Kiem tra mang, hoac tu chep file font vao {FONT_DIR}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
