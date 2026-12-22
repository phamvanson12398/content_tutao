#!/usr/bin/env python3
"""agy giả cho test: viết plan.json như agy thật. FAKE_AGY_MODE=bad_first: lần đầu viết sai, lần sửa viết đúng."""
import json
import os
import sys
from pathlib import Path


def good_plan(lang: str) -> dict:
    return {
        "lang": lang,
        "voice": "male, middle-aged, low pitch",
        "voice_reason": "Giọng trầm hợp phân tích.",
        "stories": [{
            "source": "input/01_clip.mp4", "emoji": "🚗", "title1": "Khoảnh khắc khó tin", "title2": "ngay trước mắt",
            "summary": "Dây câu quăng ngang đường, tài xế không thấy.",
            "cover": [[0.1, 0.86, 0.8, 0.1]], "source_audio": "keep",
            "shots": [
                {"play": [0.0, 3.0], "items": [
                    {"type": "narration", "t": [0.1, 2.8], "text": "Tài xế này đang chạy vào con đường ven sông"},
                    {"type": "blur", "t": [0.0, 3.0], "box": [0.1, 0.6, 0.15, 0.08], "box_end": [0.2, 0.62, 0.15, 0.08]}]},
                {"hold": 3.0, "dur": 2.0, "items": [
                    {"type": "narration", "t": [0.1, 1.9], "text": "Các bạn có thấy gì không?"}]},
                {"play": [3.0, 5.0], "items": [{"type": "sfx", "t": [4.0, 4.8], "text": "KÉTTT!"}]},
                {"play": [1.5, 3.0], "speed": 0.6, "items": [
                    {"type": "circle", "t": [1.6, 2.9], "at": [0.5, 0.45], "r": 0.08}]},
                {"hold": 3.0, "dur": 3.0, "items": [
                    {"type": "narration", "t": [0.1, 2.9], "text": "Một sợi dây câu chắn ngang đường",
                     "highlight": {"word": "dây câu", "color": "orange"}},
                    {"type": "circle", "t": [0.2, 2.9], "at": [0.5, 0.45], "r": 0.1, "dashed": True},
                    {"type": "arrow", "t": [1.5, 2.9], "to": [0.5, 0.45], "r": 0.1}]},
                {"play": [5.0, 8.0], "items": [
                    {"type": "zoom", "t": [5.0, 6.5], "box": [0.4, 0.3, 0.3, 0.3]},
                    {"type": "meme", "t": [5.0, 6.0], "sticker": "shock", "caption": "Ủa?"},
                    {"type": "aside", "t": [5.0, 6.0], "text": "(gì vậy?)", "at": [0.7, 0.3]},
                    {"type": "talk", "t": [5.0, 8.0], "lines": [
                        {"at": 5.1, "text": "Dây của tôi đấy!", "point": [0.35, 0.4]},
                        {"at": 5.9, "text": "Vụ này thì kiện dân sự nhé", "icon": "police", "name": "Cảnh sát"}]}]},
            ],
        }],
        "publish": {"title": "Dây câu ngang đường", "caption": "Bạn có thấy sợi dây không?", "hashtags": ["#giaothong"]},
    }


def main() -> None:
    prompt = sys.argv[sys.argv.index("-p") + 1] if "-p" in sys.argv else ""
    lang = "vi"
    task = Path("TASK.md")
    if task.exists() and '"lang": "' in task.read_text(encoding="utf-8"):
        lang = task.read_text(encoding="utf-8").split('"lang": "')[1].split('"')[0]
    if "REVISE.md" in prompt:  # sửa theo góp ý: đổi câu dẫn đầu tiên
        plan = json.loads(Path("plan.json").read_text(encoding="utf-8"))
        if os.environ.get("FAKE_AGY_MODE") == "break_revise":
            plan["stories"][0]["shots"] = [sh for sh in plan["stories"][0]["shots"] if "hold" not in sh]
        else:
            plan["stories"][0]["shots"][0]["items"][0]["text"] = "Chiếc xe đang chạy vào đường ven sông"
        Path("plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
        return
    plan = good_plan(lang)
    if task.exists() and "## Nhạc nền" in task.read_text(encoding="utf-8"):
        sec = task.read_text(encoding="utf-8").split("## Nhạc nền")[1]
        ids = [l.split("`")[1] for l in sec.splitlines() if l.startswith("- `")]
        if ids and ids[0] != "none":
            plan["stories"][0]["music"] = ids[0]
    clips = sorted(f"input/{c.name}" for c in Path("input").glob("*.mp4")) if Path("input").exists() else []
    if len(clips) > 1:  # mỗi clip một câu chuyện, theo thứ tự
        import copy
        base = plan["stories"][0]
        plan["stories"] = []
        for c in clips:
            st = copy.deepcopy(base)
            st["source"] = c
            plan["stories"].append(st)
    if os.environ.get("FAKE_AGY_MODE") == "bad_first" and "FIX.md" not in prompt:
        story = plan["stories"][0]
        story["shots"] = [sh for sh in story["shots"] if "hold" not in sh]
        story["shots"][0]["items"][0]["t"] = [0.1, 0.9]  # đọc quá nhanh
    Path("plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    print("fake agy: wrote plan.json")


if __name__ == "__main__":
    main()
