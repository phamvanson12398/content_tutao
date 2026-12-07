#!/usr/bin/env python3
"""agy giả để test dây chuyền khi không có agy thật.

Đọc prompt (-p) và làm như agy: TASK.md → out/edit_plan.json; FIX.md → sửa kế hoạch; REVIEW.md → qa.json.
FAKE_AGY_MODE=too_fast: lần đầu viết một câu đọc quá nhanh. no_design: lần đầu thiếu voice_design.
no_meme: lần đầu thiếu meme và phân tích. FAKE_AGY_SLEEP=n: chạy chậm n giây (xem giao diện).
"""
import glob
import json
import os
import sys
from pathlib import Path

args = sys.argv[1:]
if "--version" in args:
    print("fake-agy 0.0.1")
    sys.exit(0)
prompt = args[args.index("-p") + 1]
out = Path("out")
out.mkdir(exist_ok=True)
print("fake agy: đang làm việc…", flush=True)
if os.environ.get("FAKE_AGY_SLEEP"):  # chạy chậm để xem giao diện lúc đang chạy
    import time
    for i in range(int(os.environ["FAKE_AGY_SLEEP"])):
        print(f"fake agy: đang xem clip… {i + 1}s", flush=True)
        time.sleep(1)


def write_plan(mode: str | None):
    lang = __import__("yaml").safe_load(open("lang.yaml", encoding="utf-8"))["code"]
    src = sorted(glob.glob("input/*"))[0].replace("\\", "/")
    assert glob.glob("work/frames/*/t*.jpg"), "thiếu ảnh lưới"
    first = ("Tài xế này đang chạy vào con đường ven sông để đi câu cá và gặp chuyện không ngờ tới"
             if mode == "too_fast" else "Tài xế này đang chạy vào con đường ven sông")
    items = [
        {"seg": 1, "t": [0.1, 2.5], "type": "narration", "text": first},
        {"seg": 1, "t": [2.6, 3.1], "type": "shout", "text": "Ơ kìa!"},
        {"seg": 1, "t": [3.3, 4.95], "type": "narration", "text": "Một sợi dây câu chắn ngang đường",
         "highlight": {"word": "dây câu", "color": "yellow"}},
        {"seg": 1, "t": [7.0, 7.9], "type": "narration", "text": "Bạn có thấy không?", "voice": False},
        {"seg": 1, "t": [0.5, 2.0], "type": "zoom", "box": [0.4, 0.3, 0.3, 0.3]},
        {"seg": 1, "t": [3.0, 4.5], "type": "circle", "at": [0.55, 0.5], "r": 0.08},
        {"seg": 1, "t": [4.6, 5.8], "type": "arrow", "to": [0.5, 0.5]},
        {"seg": 1, "t": [3.6, 5.5], "type": "meme", "sticker": "shock", "caption": "Ủa?"},
        {"seg": 1, "t": [5.0, 7.9], "type": "chat", "title": "Bên đường", "messages": [
            {"side": "left", "name": "Ông câu cá", "text": "Dây của tôi đấy!", "at": 5.0},
            {"side": "right", "name": "Tài xế", "text": "Sao lại căng ngang đường hả bác?", "at": 6.4}]},
        {"seg": 1, "t": [6.0, 7.5], "type": "bubble", "text": "Xin lỗi anh ạ!", "at": [0.3, 0.55]},
        {"seg": 1, "t": [1.0, 2.0], "type": "aside", "text": "(đi câu thôi mà)", "at": [0.7, 0.3]},
        {"seg": 1, "t": [2.5, 3.0], "type": "sfx", "text": "KÉTTT!"},
        {"seg": 1, "freeze": 1, "t": [0.1, 2.9], "type": "narration", "text": "Dừng lại, nhìn sợi dây này"},
        {"seg": 1, "freeze": 1, "t": [0.2, 1.5], "type": "circle", "at": [0.5, 0.45], "r": 0.1, "dashed": True},
        {"seg": 1, "freeze": 1, "t": [1.5, 2.9], "type": "arrow", "from": [0.15, 0.85], "to": [0.45, 0.5]},
        {"seg": 1, "t": [5.0, 7.9], "type": "blur"},
        {"seg": 1, "t": [5.0, 7.9], "type": "offscreen", "who": "police",
         "lines": [{"text": "Vụ này thì kiện dân sự nhé", "at": 6.2}]},
        {"seg": 1, "t": [0.0, 3.0], "type": "blur", "box": [0.1, 0.6, 0.15, 0.08], "box_end": [0.2, 0.62, 0.15, 0.08]},
    ]
    if mode == "no_meme":
        items = [i for i in items if i["type"] not in ("meme", "circle", "arrow", "zoom") and not i.get("freeze")]
    plan = {
        "lang": lang, "duration_reason": "Clip ngắn, giữ trọn mạch truyện.",
        "segments": [{"id": 1, "source": src, "start": 0, "end": 8.0, "crop_x": 0.5, "mood": "drama",
                      "emoji": "🚗", "title_line1": "Khoảnh khắc khó tin", "title_line2": "ngay trước mắt",
                      "summary": "Xe vướng dây câu", "replay": {"start": 5.0, "end": 6.9},
                      "freezes": [{"at": 3.2, "dur": 3.0}]}],
        "items": items,
        "thumbnail": {"seg": 1, "t": 4.0},
        "publish": {"title": "Khoảnh khắc khó tin", "caption": "Bạn có thấy sợi dây không?",
                    "hashtags": ["camhanhtrinh", "#giaothong"]},
    }
    if mode != "no_design":
        plan["voice_design"] = "male, middle-aged, low pitch"
        plan["voice_design_reason"] = "Video kịch tính, hợp giọng nam trầm."
    (out / "edit_plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")


if "TASK.md" in prompt:
    write_plan(os.environ.get("FAKE_AGY_MODE"))
    (out / "DONE").touch()
elif "FIX.md" in prompt:
    assert Path("FIX.md").exists()
    write_plan(None)
    (out / "DONE").touch()
elif "REVIEW.md" in prompt:
    assert Path("out/final.mp4").exists()
    (out / "qa.json").write_text(json.dumps({"pass": True, "issues": [
        {"t": 1.0, "severity": "low", "type": "text", "desc": "Phụ đề hơi sát mép", "fix": "Dịch lên 10px"}]}),
        encoding="utf-8")
    (out / "QA_DONE").touch()
print("fake agy: xong", flush=True)
