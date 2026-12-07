"""Chạy ShortsForge không cần giao diện.

Ví dụ:
  python cli.py run clip1.mp4 clip2.mp4 --lang ko
  python cli.py run input/*.mp4 --lang vi --voice vi_nu --max-sec 90 --no-qa
  python cli.py remix jobs/20261207-101500          (đọc lại toàn bộ và ghép lại)
  python cli.py check                               (kiểm tra máy đã cài đủ chưa)
"""
from __future__ import annotations

import argparse
import glob
import json
import sys
from pathlib import Path

from shortsforge.config import FONT_DIR, load_settings
from shortsforge.jobs import Job
from shortsforge.lang import list_langs
from shortsforge.checks import check_plan_outputs
from shortsforge.pipeline import STATIONS, build_video, finish, run_pipeline, voice_and_mix


def printer(station, status, msg):
    if station == 0:
        return
    print(f"[{station}. {STATIONS[station]}] {status} {msg}".rstrip(), flush=True)


def cmd_run(args, settings):
    clips = []
    for pattern in args.clips:  # Windows không tự mở rộng *.mp4
        clips += [Path(p) for p in (glob.glob(pattern) or [pattern])]
    res = run_pipeline(clips, args.lang, args.voice, args.max_sec, settings,
                       qa=not args.no_qa, bgm=Path(args.bgm) if args.bgm else None, progress=printer)
    print(f"\nXong: {res['video']}\nẢnh bìa: {res['thumbnail']}\nCaption: {res['caption']}")


def cmd_remix(args, settings):
    job = Job(Path(args.job))
    voice_and_mix(job, settings, printer)
    res = finish(job, printer)
    print(f"\nXong: {res['video']}")


def cmd_rerender(args, settings):
    """Dựng lại hình từ out/edit_plan.json (sau khi sửa tay), đọc lại lời và ghép."""
    job = Job(Path(args.job))
    problems = check_plan_outputs(job)
    if problems:
        print("Kế hoạch còn lỗi:\n" + "\n".join(f"- {p}" for p in problems))
        return
    plan = json.loads(job.edit_plan.read_text(encoding="utf-8"))
    build_video(job, plan, settings, printer)
    voice_and_mix(job, settings, printer)
    res = finish(job, printer)
    print(f"\nXong: {res['video']}")


def cmd_check(args, settings):
    import shutil
    ok = True

    def line(good, text):
        nonlocal ok
        ok = ok and good
        print(("[OK]   " if good else "[THIẾU] ") + text)

    line(shutil.which("ffmpeg") is not None, "ffmpeg")
    try:
        from shortsforge.agy_client import agy_version
        line(True, f"agy: {agy_version(settings)}")
    except Exception as e:
        line(False, f"agy: {e}")
    try:
        import torch
        line(torch.cuda.is_available(), f"PyTorch {torch.__version__}, GPU: "
             f"{torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'không thấy'}")
    except ImportError:
        line(False, "PyTorch")
    try:
        import omnivoice  # noqa: F401
        line(True, "OmniVoice")
    except ImportError:
        line(False, "OmniVoice")
    for lang in list_langs():
        for role in ("title", "subtitle"):
            f = FONT_DIR / lang.font_file(role)
            line(f.exists(), f"font {lang.code}/{role}: {f.name}")
        ready = [v["id"] + (" (mô tả)" if v.get("design") else "") for v in lang.voices
                 if v.get("design") or lang.voice_path(v["id"]).exists()]
        print(f"       giọng {lang.code}: {', '.join(ready) if ready else 'chưa có (tab Tạo giọng đọc)'}")
    return 0 if ok else 1


def main():
    p = argparse.ArgumentParser(description="ShortsForge: agy dựng video + OmniVoice lồng tiếng")
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="tạo video từ clip")
    r.add_argument("clips", nargs="+")
    r.add_argument("--lang", default="vi", help="mã ngôn ngữ: " + ", ".join(l.code for l in list_langs()))
    r.add_argument("--voice", default="auto",
                   help="id giọng trong languages/<lang>.yaml, hoặc auto (mặc định: AI chọn giọng theo nội dung)")
    r.add_argument("--max-sec", type=int, default=None, help="thời lượng tối đa; bỏ trống = AI tự quyết")
    r.add_argument("--bgm", default=None, help="file nhạc nền (tuỳ chọn)")
    r.add_argument("--no-qa", action="store_true", help="bỏ bước agy xem lại bản cuối")
    rr = sub.add_parser("rerender", help="dựng lại hình từ out/edit_plan.json đã sửa tay, rồi đọc và ghép")
    rr.add_argument("job")
    m = sub.add_parser("remix", help="đọc lại toàn bộ lời đọc và ghép lại một job có sẵn")
    m.add_argument("job")
    sub.add_parser("check", help="kiểm tra máy đã cài đủ chưa")
    args = p.parse_args()
    settings = load_settings()
    rc = {"run": cmd_run, "remix": cmd_remix, "rerender": cmd_rerender, "check": cmd_check}[args.cmd](args, settings)
    sys.exit(rc or 0)


if __name__ == "__main__":
    main()
