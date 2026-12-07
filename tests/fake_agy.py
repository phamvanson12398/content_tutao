#!/usr/bin/env python3
"""agy giả để test dây chuyền khi không có agy thật.

Đọc prompt (-p) và làm như agy: TASK.md → dựng video + 2 file JSON; FIX.md → sửa; REVIEW.md → qa.json.
FAKE_AGY_MODE=too_fast: lần đầu cố tình viết một câu quá nhanh để test vòng sửa.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

args = sys.argv[1:]
if "--version" in args:
    print("fake-agy 0.0.1")
    sys.exit(0)
prompt = args[args.index("-p") + 1]
out = Path("out")
out.mkdir(exist_ok=True)
DUR = 6.0
print("fake agy: đang làm việc…", flush=True)
if os.environ.get("FAKE_AGY_SLEEP"):  # chạy chậm để xem giao diện lúc đang chạy
    import time
    for i in range(int(os.environ["FAKE_AGY_SLEEP"])):
        print(f"fake agy: đang xem clip… {i + 1}s", flush=True)
        time.sleep(1)


def make_video():
    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-f", "lavfi", "-i", f"color=c=white:s=1080x1920:r=30:d={DUR}",
        "-f", "lavfi", "-i", f"sine=frequency=440:sample_rate=48000:duration={DUR}",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "ultrafast",
        "-c:a", "aac", "-ac", "2", "-shortest", str(out / "video_novoice.mp4")], check=True)


def write_script(fast: bool, design: bool = True):
    lang = json.loads(json.dumps(__import__("yaml").safe_load(open("lang.yaml", encoding="utf-8"))))["code"]
    first = ("Tài xế này đang chạy vào con đường ven sông để đi câu cá và gặp chuyện không ngờ tới"
             if fast else "Tài xế này đang chạy vào con đường ven sông")
    script = {
        "lang": lang, "video": "out/video_novoice.mp4", "duration": DUR,
        "lines": [
            {"id": 1, "t": [0.1, 2.5], "text": first, "segment": 1},
            {"id": 2, "t": [2.6, 3.4], "text": "(Xin lỗi anh ạ!)", "voice": False, "segment": 1},
            {"id": 3, "t": [3.5, 5.6], "text": "Một sợi dây câu chắn ngang đường", "segment": 1},
        ],
    }
    if design:
        script["voice_design"] = "male, middle-aged, low pitch"
        script["voice_design_reason"] = "Video kịch tính, hợp giọng nam trầm."
    (out / "voice_script.json").write_text(json.dumps(script, ensure_ascii=False, indent=2), encoding="utf-8")
    notes = {
        "lang": lang, "duration": DUR, "duration_reason": "Clip ngắn, giữ trọn mạch truyện.",
        "segments": [{"id": 1, "source": "input/01_clip.mp4", "start": 0, "end": DUR, "mood": "drama",
                      "emoji": "🚗", "title_line1": "Khoảnh khắc khó tin", "title_line2": "ngay trước mắt",
                      "summary": "Xe vướng dây câu", "climax": 3.6}],
        "thumbnail_t": 3.6,
        "publish": {"title": "Khoảnh khắc khó tin", "caption": "Bạn có thấy sợi dây không?",
                    "hashtags": ["camhanhtrinh", "#giaothong"]},
    }
    (out / "edit_notes.json").write_text(json.dumps(notes, ensure_ascii=False, indent=2), encoding="utf-8")


if "TASK.md" in prompt:
    make_video()
    mode = os.environ.get("FAKE_AGY_MODE")
    write_script(fast=mode == "too_fast", design=mode != "no_design")
    (out / "DONE").touch()
elif "FIX.md" in prompt:
    assert Path("FIX.md").exists()
    write_script(fast=False)
    (out / "DONE").touch()
elif "REVIEW.md" in prompt:
    (out / "qa.json").write_text(json.dumps({"pass": True, "issues": [
        {"t": 1.0, "severity": "low", "type": "text", "desc": "Phụ đề hơi sát mép", "fix": "Dịch lên 10px"}]}),
        encoding="utf-8")
    (out / "QA_DONE").touch()
print("fake agy: xong", flush=True)
