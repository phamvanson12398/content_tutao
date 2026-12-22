"""Thư viện nhạc nền: các file nhạc bạn chép vào assets/bgm/, agy chọn bài hợp không khí từng câu chuyện.

Mô tả từng bài trong assets/bgm/bgm.yaml (không bắt buộc), ví dụ:
  cang_thang: "căng thẳng, hồi hộp, trống trầm (va chạm, cãi nhau)"
  vui_nhon: "vui nhộn, tinh nghịch (tình huống hài)"
Bài không có mô tả thì agy chỉ thấy tên file, nên đặt tên file dễ hiểu (ví dụ cang-thang-trong-dap.mp3).
Chỉ dùng nhạc bạn có quyền dùng (ví dụ YouTube Audio Library, nhạc mua bản quyền).
"""
from __future__ import annotations

from pathlib import Path

import yaml

from .config import BGM_DIR

AUDIO_EXT = (".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac")
NONE = "none"


def library() -> dict[str, tuple[Path, str]]:
    """{id: (file, mô tả)}; id = tên file không đuôi."""
    if not BGM_DIR.exists():
        return {}
    desc = {}
    yml = BGM_DIR / "bgm.yaml"
    if yml.exists():
        desc = yaml.safe_load(yml.read_text(encoding="utf-8")) or {}
    out = {}
    for p in sorted(BGM_DIR.iterdir()):
        if p.suffix.lower() in AUDIO_EXT:
            out[p.stem] = (p, str(desc.get(p.stem, p.stem.replace("_", " ").replace("-", " "))))
    return out


def catalog_markdown() -> str:
    lib = library()
    if not lib:
        return "(Thư viện nhạc đang trống: không ghi `music`.)"
    return "\n".join(f"- `{k}`: {d}" for k, (_, d) in lib.items()) + f"\n- `{NONE}`: không có nhạc"
