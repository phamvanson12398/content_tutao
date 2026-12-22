"""Luật kiểm tra plan.json."""
import copy
import importlib.util
from pathlib import Path

from shortsforge.lang import load_lang
from shortsforge.plan import check_plan, schema_problems, timeline, voice_lines

spec = importlib.util.spec_from_file_location("fake_agy", Path(__file__).parent / "fake_agy.py")
fake = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fake)
VI = load_lang("vi")
CLIPS = {"input/01_clip.mp4": 8.0}


def check(plan, need_voice=False):
    assert schema_problems(plan) == []
    return check_plan(plan, CLIPS, VI, 180, need_voice)


def test_good_plan_passes():
    assert check(fake.good_plan("vi"), need_voice=True) == []


def test_timeline_and_voice_lines():
    shots = timeline(fake.good_plan("vi"))
    assert [round(s.out0, 2) for s in shots] == [0, 3, 5, 7, 9.5, 12.5]
    assert shots[3].src_time(8.5) == 1.5 + 1.5 * 0.6
    assert [l["t"] for l in voice_lines(shots)] == [[0.1, 2.8], [3.1, 4.9], [9.6, 12.4]]


def test_talk_rules():
    plan = fake.good_plan("vi")
    talk = plan["stories"][0]["shots"][5]["items"][3]
    talk["lines"][1]["icon"] = "alien"
    talk["lines"].append({"at": 6.5, "text": "x"})
    probs = " ".join(check(plan))
    assert "alien" in probs and "cần `point`" in probs and "1 giây hiện to" in probs


def test_narration_must_not_talk_over_dialogue_or_be_too_fast():
    plan = fake.good_plan("vi")
    items = plan["stories"][0]["shots"][5]["items"]
    items.append({"type": "narration", "t": [6.0, 6.5], "text": "Một câu đọc rất dài không thể nào kịp"})
    probs = " ".join(check(plan))
    assert "trùng lời dẫn" in probs and "quá nhanh" in probs


def test_story_minimums():
    plan = fake.good_plan("vi")
    story = plan["stories"][0]
    story["shots"] = [sh for sh in story["shots"] if "hold" not in sh]
    for sh in story["shots"]:
        sh["items"] = [it for it in sh["items"] if it["type"] not in ("circle", "arrow", "zoom")]
    probs = " ".join(check(plan))
    assert "chưa dừng hình" in probs and "chưa có phân tích" in probs


def test_items_must_stay_in_their_shot_and_voice_is_checked():
    plan = fake.good_plan("vi")
    plan["stories"][0]["shots"][1]["items"][0]["t"] = [0.5, 2.5]   # dừng hình chỉ 2 giây
    plan["stories"][0]["shots"][0]["items"][0]["t"] = [2.0, 4.0]   # ra ngoài cảnh play [0, 3]
    plan["voice"] = "robot, deep"
    probs = " ".join(check(plan, need_voice=True))
    assert "kể từ lúc dừng hình" in probs and "giây trong clip gốc" in probs and "robot" in probs


def test_schema_rejects_unknown_types():
    plan = copy.deepcopy(fake.good_plan("vi"))
    plan["stories"][0]["shots"][0]["items"].append({"type": "draw", "t": [0, 1]})
    assert schema_problems(plan)


def test_multiple_clips_are_all_used_in_upload_order():
    plan = fake.good_plan("vi")
    clips = {"input/01_clip.mp4": 8.0, "input/02_b.mp4": 8.0}
    probs = " ".join(check_plan(plan, clips, VI, 180))
    assert "Chưa dùng clip: `input/02_b.mp4`" in probs
    second = copy.deepcopy(plan["stories"][0])
    second["source"] = "input/02_b.mp4"
    plan["stories"].insert(0, second)  # clip 2 đứng trước clip 1: sai thứ tự
    assert "đúng thứ tự clip" in " ".join(check_plan(plan, clips, VI, 180))
    plan["stories"].reverse()
    assert check_plan(plan, clips, VI, 180) == []


def test_music_must_come_from_library():
    plan = fake.good_plan("vi")
    assert "thiếu `music`" in " ".join(check_plan(plan, CLIPS, VI, 180, music={"vui"}))
    plan["stories"][0]["music"] = "rock"
    assert "không có bài nhạc `rock`" in " ".join(check_plan(plan, CLIPS, VI, 180, music={"vui"}))
    plan["stories"][0]["music"] = "none"
    assert check_plan(plan, CLIPS, VI, 180, music={"vui"}) == []


def test_task_example_follows_the_rules():
    import json
    import re
    from shortsforge.config import TEMPLATE_DIR
    text = (TEMPLATE_DIR / "TASK.md").read_text(encoding="utf-8").replace("$lang_code", "vi")
    plan = json.loads(re.search(r"```json\n(.*?)```", text, re.S).group(1))
    assert schema_problems(plan) == []
    assert check_plan(plan, {"input/01_clip.mp4": 40.0}, VI, 180, need_voice=True) == []


def test_analysis_must_be_dense():
    plan = fake.good_plan("vi")
    shots = plan["stories"][0]["shots"]
    shots[1]["dur"] = 1.5
    shots[1]["items"][0]["t"] = [0.1, 1.4]
    shots[4]["dur"] = 1.5
    for it in shots[4]["items"]:
        it["t"] = [min(it["t"][0], 0.2), 1.4]
    shots[4]["items"][0]["text"] = "Dây câu"
    shots[3]["speed"] = 1.0
    shots[5]["items"] = [it for it in shots[5]["items"] if it["type"] != "talk"]
    shots.append({"play": [0.0, 3.0], "items": []})  # đoạn phát 12,5 giây
    probs = " ".join(check(plan))
    assert "tổng thời gian dừng hình" in probs and "chiếu chậm" in probs and "chỉ phủ" in probs


def test_cover_box_must_be_inside_frame():
    plan = fake.good_plan("vi")
    plan["stories"][0]["cover"] = [[0.5, 0.9, 0.6, 0.2]]
    assert "`cover`" in " ".join(check(plan))
