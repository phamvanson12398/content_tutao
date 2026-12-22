"""Dòng lệnh ShortsForge.

  python cli.py run clip1.mp4 clip2.mp4 --lang vi [--voice "male, middle-aged, low pitch"] [--max 120]
  python cli.py rerender jobs/20261222-101500      # dựng lại sau khi sửa tay plan.json
  python cli.py revise jobs/20261222-101500 "giây 20 phân tích kỹ hơn"   # agy sửa theo góp ý rồi dựng lại
  python cli.py check jobs/20261222-101500         # chỉ kiểm tra plan.json
  python cli.py still jobs/20261222-101500 12.5    # xuất một khung hình ở giây 12.5 để xem nhanh
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from shortsforge.config import FONT_DIR, load_settings
from shortsforge.pipeline import AUTO, Job, rerender, revise, run


def _progress(n: int, msg: str) -> None:
    if n == 0:
        sys.stdout.write(msg)
    else:
        print(f"[{n}/5] {msg}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="shortsforge")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("clips", nargs="+", type=Path)
    r.add_argument("--lang", default="vi")
    r.add_argument("--voice", default=AUTO, help='"auto" hoặc mô tả giọng')
    r.add_argument("--max", type=int, default=None, help="giây tối đa (bỏ trống = tự động)")
    for name in ("rerender", "check"):
        sub.add_parser(name).add_argument("job", type=Path)
    v = sub.add_parser("revise")
    v.add_argument("job", type=Path)
    v.add_argument("feedback")
    s = sub.add_parser("still")
    s.add_argument("job", type=Path)
    s.add_argument("t", type=float)
    a = ap.parse_args(argv)
    settings = load_settings()

    if a.cmd == "run":
        res = run(a.clips, a.lang, a.voice, a.max, settings, _progress)
        print(f"\nXong: {res['video']}")
    elif a.cmd == "rerender":
        res = rerender(a.job, settings, _progress)
        print(f"\nXong: {res['video']}")
    elif a.cmd == "revise":
        res = revise(a.job, a.feedback, settings, _progress)
        print(f"\nXong: {res['video']}")
    else:
        from shortsforge.plan import timeline, validate
        job = Job(a.job)
        plan, problems = validate(job.plan_file, job.clip_lengths(), job.lang,
                                  job.config.max_sec or settings["max_sec"], job.config.voice == AUTO)
        if problems:
            print("plan.json còn lỗi:\n" + "\n".join(f"- {p}" for p in problems))
            return 1
        if a.cmd == "check":
            print("plan.json hợp lệ.")
        else:
            from shortsforge.render import Renderer
            out = job.path / "work" / f"still_{a.t:.2f}.png"
            Renderer(job.path, plan, timeline(plan), job.lang, FONT_DIR).still(a.t, out)
            print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
