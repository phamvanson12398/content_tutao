"""Lịch sử: mỗi lần dựng xong (tạo mới, góp ý, sửa tay) lưu một phiên bản vào <job>/history/NN/
(video, plan.json, ảnh bìa) và ghi vào <job>/history.json để xem lại sau."""
from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path

KINDS = {"new": "Tạo mới", "feedback": "Góp ý", "manual": "Sửa tay"}


def versions(job_path: Path) -> list[dict]:
    f = Path(job_path) / "history.json"
    if not f.exists():
        return []
    try:
        items = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    for it in items:
        it["video"] = str(Path(job_path) / "history" / f"{it['n']:02d}" / "video.mp4")
    return items


def record(job_path: Path, kind: str, feedback: str, duration: float, title: str) -> dict:
    """Lưu bản vừa dựng (out/final.mp4) thành một phiên bản mới."""
    job_path = Path(job_path)
    items = versions(job_path)
    n = (items[-1]["n"] + 1) if items else 1
    d = job_path / "history" / f"{n:02d}"
    d.mkdir(parents=True, exist_ok=True)
    for src, name in ((job_path / "out" / "final.mp4", "video.mp4"), (job_path / "plan.json", "plan.json"),
                      (job_path / "out" / "thumbnail.jpg", "thumbnail.jpg"),
                      (job_path / "out" / "publish.txt", "publish.txt")):
        if src.exists():
            shutil.copy(src, d / name)
    entry = {"n": n, "time": f"{datetime.now():%Y-%m-%d %H:%M}", "kind": kind, "feedback": feedback,
             "duration": round(duration, 1), "title": title}
    clean = [{k: v for k, v in it.items() if k != "video"} for it in items] + [entry]
    (job_path / "history.json").write_text(json.dumps(clean, ensure_ascii=False, indent=2), encoding="utf-8")
    return entry


def list_jobs(jobs_dir: Path) -> list[dict]:
    """Mọi job, mới nhất trước: id, thời gian, clip, ngôn ngữ, tiêu đề, số phiên bản, trạng thái."""
    out = []
    root = Path(jobs_dir)
    if not root.exists():
        return out
    for p in sorted((d for d in root.iterdir() if (d / "job.json").exists()), reverse=True):
        try:
            cfg = json.loads((p / "job.json").read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        vs = versions(p)
        title = vs[-1]["title"] if vs else ""
        try:
            created = datetime.strptime(p.name[:15], "%Y%m%d-%H%M%S").strftime("%Y-%m-%d %H:%M")
        except ValueError:
            created = p.name
        out.append({"id": p.name, "path": str(p), "created": created, "clips": cfg.get("clips", []),
                    "lang": cfg.get("lang", ""), "title": title, "versions": len(vs),
                    "status": "Xong" if vs else "Chưa xong / lỗi",
                    "last": vs[-1]["time"] if vs else ""})
    return out
