import json

import pytest

from shortsforge.checks import check_voice_lines
from shortsforge.jobs import Job, create_job
from shortsforge.lang import load_lang
from shortsforge.media import probe
from shortsforge.pipeline import run_pipeline, update_script_and_revoice


def test_create_job_copies_everything(settings, clip, tmp_path):
    job = create_job(tmp_path / "jobs", [clip], "ko", "ko_nam", None)
    for f in ("STYLE.md", "TASK.md", "lang.yaml", "job.json", "schemas/voice_script.schema.json"):
        assert (job.path / f).exists(), f
    task = (job.path / "TASK.md").read_text(encoding="utf-8")
    assert "Korean" in task and "Tự động" in task
    assert "$" not in task.replace("$ ", "")  # mọi biến đã được thay
    assert (job.path / "fonts" / "BlackHanSans-Regular.ttf").exists()


def test_max_duration_goes_into_task(settings, clip, tmp_path):
    job = create_job(tmp_path / "jobs", [clip], "vi", None, 90)
    assert "Tối đa 90 giây" in (job.path / "TASK.md").read_text(encoding="utf-8")


def test_voice_line_checks():
    lang = load_lang("vi")
    good = {"lines": [{"id": 1, "t": [0, 3], "text": "một hai ba bốn năm"},
                      {"id": 2, "t": [3.2, 4], "text": "(ha ha)", "voice": False}]}
    assert check_voice_lines(good, lang, 5) == []
    bad = {"lines": [{"id": 1, "t": [0, 1], "text": "một hai ba bốn năm sáu bảy tám"},
                     {"id": 2, "t": [0.5, 2], "text": "chín mười"},
                     {"id": 3, "t": [4, 9], "text": "mười một"}]}
    probs = "\n".join(check_voice_lines(bad, lang, 5))
    assert "Câu 1 quá nhanh" in probs and "Câu 2: bắt đầu" in probs and "Câu 3: kết thúc" in probs


def test_full_pipeline_with_fake_agy(settings, clip):
    events = []
    res = run_pipeline([clip], "vi", None, None, settings, qa=True,
                       progress=lambda s, st, m: events.append((s, st)))
    final = probe(res["video"])
    assert (final["width"], final["height"]) == (1080, 1920)
    assert final["has_audio"] and abs(final["duration"] - (8 + 3 + 1.9 / 0.6)) < 0.3  # cộng dừng hình và phát chậm
    assert res["thumbnail"].exists()
    assert "#camhanhtrinh" in res["caption"].read_text(encoding="utf-8")
    assert all((s, "ok") in events for s in range(1, 9))
    job = Job(res["job"])
    assert (job.tts_dir / "003.wav").exists() and not (job.tts_dir / "004.wav").exists()  # câu voice=false không đọc
    lines = job.load_json("voice_script.json")["lines"]
    assert lines[1]["text"].startswith("Dừng lại") and abs(lines[1]["t"][0] - 3.3) < 0.05  # đọc trong lúc dừng hình
    assert {"edit_plan.json", "voice_script.json", "edit_notes.json", "video_novoice.mp4"} <= {
        p.name for p in job.out.iterdir()}


def test_auto_voice_uses_design_chosen_by_agy(settings, clip):
    from shortsforge.tts import FakeEngine

    events = []
    res = run_pipeline([clip], "vi", "auto", None, settings, qa=False,
                       progress=lambda s, st, m: events.append((s, st, m)))
    job = Job(res["job"])
    assert "Tự chọn" in (job.path / "TASK.md").read_text(encoding="utf-8")
    assert (job.tts_dir / "voice.pt").exists()
    assert FakeEngine.designed == ["male, middle-aged, low pitch"]
    assert any(s == 3 and "Giọng AI chọn: male, middle-aged, low pitch" in m for s, st, m in events)


def test_auto_voice_missing_design_goes_to_fix(settings, clip, monkeypatch):
    monkeypatch.setenv("FAKE_AGY_MODE", "no_design")
    res = run_pipeline([clip], "vi", "auto", None, settings, qa=False)
    fix = (Job(res["job"]).path / "FIX.md").read_text(encoding="utf-8")
    assert "thiếu `voice_design`" in fix


def test_agy_retry_on_too_fast_line(settings, clip, monkeypatch):
    monkeypatch.setenv("FAKE_AGY_MODE", "too_fast")
    res = run_pipeline([clip], "vi", None, 60, settings, qa=False)
    job = Job(res["job"])
    assert (job.path / "FIX.md").exists()
    fix = (job.path / "FIX.md").read_text(encoding="utf-8")
    assert "quá nhanh" in fix and "Tài xế này" in fix
    assert "\n- " in (job.path / "FIX.md").read_text(encoding="utf-8")


def test_manual_edit_revoices_only_changed_line(settings, clip):
    res = run_pipeline([clip], "vi", None, None, settings, qa=False)
    job = Job(res["job"])
    before = (job.tts_dir / "001.wav").stat().st_mtime_ns
    lines = job.load_json("voice_script.json")["lines"]
    lines[1]["text"] = "Sợi dây câu chắn ngang"
    problems, out = update_script_and_revoice(job, lines, settings)
    assert problems == [] and out.exists()
    assert (job.tts_dir / "001.wav").stat().st_mtime_ns == before
    assert job.load_json("voice_script.json")["lines"][1]["text"] == "Sợi dây câu chắn ngang"
    plan = json.loads(job.edit_plan.read_text(encoding="utf-8"))
    assert plan["items"][lines[1]["item"]]["text"] == "Sợi dây câu chắn ngang"  # phụ đề trong video cũng đổi theo

    lines[0]["t"] = [0.3, 0.6]  # quá ngắn → bị từ chối, không ghi đè
    problems, out = update_script_and_revoice(job, lines, settings)
    assert out is None and any("quá nhanh" in p for p in problems)


def test_plan_without_analysis_or_meme_goes_to_fix(settings, clip, monkeypatch):
    monkeypatch.setenv("FAKE_AGY_MODE", "no_meme")
    res = run_pipeline([clip], "vi", None, None, settings, qa=False)
    fix = (Job(res["job"]).path / "FIX.md").read_text(encoding="utf-8")
    assert "chưa có `meme`" in fix and "chưa có phân tích" in fix


def test_freeze_frame_timeline_and_checks():
    from shortsforge.plan import build_timeline, check_plan, item_windows

    seg = {"id": 1, "source": "input/a.mp4", "start": 0, "end": 10, "mood": "drama", "emoji": "🚗",
           "title_line1": "a", "title_line2": "b", "summary": "", "freezes": [{"at": 4, "dur": 3}]}
    plan = {"lang": "vi", "duration_reason": "x", "segments": [seg], "thumbnail": {"seg": 1, "t": 1},
            "publish": {"title": "", "caption": "", "hashtags": []},
            "items": [{"seg": 1, "t": [1, 3], "type": "narration", "text": "một hai"},
                      {"seg": 1, "t": [3, 6], "type": "narration", "text": "ba bốn"},
                      {"seg": 1, "t": [5, 6], "type": "meme", "sticker": "shock"},
                      {"seg": 1, "t": [0.5, 2], "type": "circle", "at": [0.5, 0.5], "freeze": 1}]}
    pieces = build_timeline(plan)
    assert [(p.freeze, round(p.out0, 2), round(p.out1, 2)) for p in pieces] == [(0, 0, 4), (1, 4, 7), (0, 7, 13)]
    assert [(a, b) for a, b, _ in item_windows(plan["items"][3], pieces)] == [(4.5, 6)]
    assert [(a, b) for a, b, _ in item_windows(plan["items"][2], pieces)] == [(8, 9)]  # sau dừng hình lùi 3s
    probs = "\n".join(check_plan(plan, {"input/a.mp4": 10}, 180))
    assert "bị cắt ngang bởi điểm dừng hình" in probs and "chưa có lời giải thích" in probs
    assert "chưa có phân tích" not in probs.replace("dừng hình số 1 chưa có phân tích", "")


def test_task_lists_memes_and_grid_frames(settings, clip, tmp_path):
    job = create_job(tmp_path / "jobs", [clip], "vi", None, None)
    task = (job.path / "TASK.md").read_text(encoding="utf-8")
    assert "`shock`" in task and "edit_plan.json" in task
    assert len(list((job.path / "work" / "frames").glob("*/t*.jpg"))) >= 7


def test_missing_voice_id_rejected(clip, tmp_path):
    with pytest.raises(ValueError):
        create_job(tmp_path / "jobs", [clip], "vi", "khong_co", None)


def test_rewind_segments_with_same_title_count_as_one_story():
    from shortsforge.plan import check_plan

    def seg(i, a, b):
        return {"id": i, "source": "input/a.mp4", "start": a, "end": b, "mood": "drama", "emoji": "🚗",
                "title_line1": "a", "title_line2": "b", "summary": ""}
    s1, s2 = seg(1, 0, 6), seg(2, 3, 9)  # đoạn 2 tua lại từ giây 3
    s2["freezes"] = [{"at": 4, "dur": 3}]
    items = [{"seg": 1, "t": [0.5, 2], "type": "narration", "text": "các bạn thấy không"},
             {"seg": 1, "t": [4, 5.5], "type": "meme", "sticker": "eyes"},
             {"seg": 2, "freeze": 1, "t": [0, 2.5], "type": "narration", "text": "nhìn đây"},
             {"seg": 2, "freeze": 1, "t": [0, 2.5], "type": "zoom", "box": [0.4, 0.4, 0.2, 0.2]},
             {"seg": 2, "freeze": 1, "t": [0.5, 2.5], "type": "circle", "at": [0.5, 0.5]},
             {"seg": 2, "freeze": 1, "t": [0.5, 2.5], "type": "circle", "at": [0.3, 0.5]},
             {"seg": 2, "t": [6, 9], "type": "chat", "messages": [{"side": "left", "text": "ơ", "at": 6}]}]
    plan = {"lang": "vi", "duration_reason": "x", "segments": [s1, s2], "items": items,
            "thumbnail": {"seg": 1, "t": 1}, "publish": {"title": "", "caption": "", "hashtags": []}}
    assert check_plan(plan, {"input/a.mp4": 10}, 180) == []  # zoom + 2 vòng cùng lúc là hợp lệ
