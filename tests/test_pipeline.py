"""Chạy trọn luồng với agy giả và giọng giả."""
import json

import numpy as np
import soundfile as sf

from shortsforge.media import probe
from shortsforge.pipeline import PipelineError, rerender, revise, run
from shortsforge.voice import FakeEngine


def test_full_run(clip, settings):
    steps = []
    res = run([clip], "vi", "auto", None, settings, lambda n, m: steps.append(n))
    job = res["job"]
    info = probe(res["video"])
    assert (info["width"], info["height"]) == (1080, 1920) and info["has_audio"]
    # 3 + 2 (dừng) + 2 + 1.5/0.6 (chiếu chậm) + 3 (dừng) + 3
    assert abs(info["duration"] - 15.5) < 0.2
    assert {1, 2, 3, 4, 5} <= set(steps)
    assert ("design", "male, middle-aged, low pitch") in FakeEngine.calls  # giọng AI chọn
    lines = json.loads((job.path / "work" / "voice_lines.json").read_text(encoding="utf-8"))
    assert [l["t"] for l in lines] == [[0.1, 2.8], [3.1, 4.9], [9.6, 12.4]]
    assert (job.path / "out" / "thumbnail.jpg").exists() and (job.path / "out" / "publish.txt").exists()
    assert (job.path / "TASK.md").read_text(encoding="utf-8").count("police") >= 1

    # tiếng gốc tắt khi dừng hình, có lời đọc thì có tiếng
    audio, sr = sf.read(job.path / "work" / "audio.wav")
    assert np.abs(audio[int(4.92 * sr):int(4.99 * sr)]).max() < 1e-3   # cuối cảnh dừng hình 1, không có lời
    assert np.abs(audio[int(1.0 * sr):int(1.2 * sr)]).max() > 0.05


def test_rerender_reuses_unchanged_lines(clip, settings):
    res = run([clip], "vi", "male, young adult, moderate pitch", 60, settings)
    job = res["job"]
    plan = json.loads(job.plan_file.read_text(encoding="utf-8"))
    plan["stories"][0]["shots"][0]["items"][0]["text"] = "Một chiếc xe chạy vào đường ven sông"
    job.plan_file.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
    FakeEngine.calls.clear()
    rerender(job.path, settings)
    said = [c[1] for c in FakeEngine.calls if c[0] == "say"]
    assert said == ["Một chiếc xe chạy vào đường ven sông"]  # chỉ đọc lại câu đã sửa
    assert not [c for c in FakeEngine.calls if c[0] == "design"]  # giọng đã khoá, không tạo lại


def test_agy_is_asked_to_fix(clip, settings, monkeypatch):
    monkeypatch.setenv("FAKE_AGY_MODE", "bad_first")
    res = run([clip], "vi", "auto", None, settings)
    log = (res["job"].path / "logs" / "job.log").read_text(encoding="utf-8")
    assert "quá nhanh" in log and "dừng hình" in log
    assert (res["job"].path / "FIX.md").exists()


def test_multiple_clips_are_joined_in_order(clip, tmp_path, settings):
    import shutil
    second = tmp_path / "second.mp4"
    shutil.copy(clip, second)
    res = run([clip, second], "vi", "auto", None, settings)
    plan = json.loads(res["job"].plan_file.read_text(encoding="utf-8"))
    assert [s["source"] for s in plan["stories"]] == ["input/01_clip.mp4", "input/02_second.mp4"]
    assert abs(probe(res["video"])["duration"] - 31.0) < 0.3


def test_background_music_is_quiet_and_ducked(clip, tmp_path, settings, monkeypatch):
    import subprocess
    import shortsforge.music as music
    bgm = tmp_path / "bgm"
    bgm.mkdir()
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=880:duration=4",
                    str(bgm / "cang_thang.wav")], check=True)
    (bgm / "bgm.yaml").write_text('cang_thang: "căng thẳng, hồi hộp"\n', encoding="utf-8")
    monkeypatch.setattr(music, "BGM_DIR", bgm)
    res = run([clip], "vi", "auto", None, settings)
    job = res["job"]
    assert "`cang_thang`: căng thẳng, hồi hộp" in (job.path / "TASK.md").read_text(encoding="utf-8")
    plan = json.loads(job.plan_file.read_text(encoding="utf-8"))
    assert plan["stories"][0]["music"] == "cang_thang"
    audio, sr = sf.read(job.path / "work" / "audio.wav")
    # dừng hình không lời (4.92–4.99 s): chỉ còn nhạc nền, nhỏ
    quiet = np.sqrt(np.mean(audio[int(4.92 * sr):int(4.99 * sr)] ** 2))
    assert 0.005 < quiet < 0.05


def test_revise_from_feedback(clip, settings, monkeypatch):
    import pytest
    job = run([clip], "vi", "auto", None, settings)["job"]
    FakeEngine.calls.clear()
    res = revise(job.path, "Câu đầu viết lại cho tự nhiên hơn", settings)
    assert res["video"].exists()
    assert [c[1] for c in FakeEngine.calls if c[0] == "say"] == ["Chiếc xe đang chạy vào đường ven sông"]
    assert "Câu đầu viết lại" in (job.path / "REVISE.md").read_text(encoding="utf-8")
    assert (job.path / "plan.v1.json").exists() and "Lần 1" in (job.path / "feedback.md").read_text(encoding="utf-8")

    # agy sửa hỏng mà không sửa được: trả lại bản trước
    monkeypatch.setenv("FAKE_AGY_MODE", "break_revise")
    settings["agy"]["retries"] = 0
    before = job.plan_file.read_text(encoding="utf-8")
    with pytest.raises(PipelineError):
        revise(job.path, "Bỏ hết dừng hình", settings)
    assert job.plan_file.read_text(encoding="utf-8") == before
    assert "Lần 1" in (job.path / "REVISE.md").read_text(encoding="utf-8")  # góp ý cũ gửi kèm


def test_history_keeps_every_version(clip, settings):
    from pathlib import Path
    from shortsforge.history import list_jobs, versions
    job = run([clip], "vi", "auto", None, settings)["job"]
    revise(job.path, "Câu đầu tự nhiên hơn", settings)
    rerender(job.path, settings)
    vs = versions(job.path)
    assert [(v["n"], v["kind"], v["feedback"]) for v in vs] == [
        (1, "new", ""), (2, "feedback", "Câu đầu tự nhiên hơn"), (3, "manual", "")]
    assert all(Path(v["video"]).exists() for v in vs)
    assert (job.path / "history" / "01" / "plan.json").read_text(encoding="utf-8") != \
        (job.path / "history" / "02" / "plan.json").read_text(encoding="utf-8")
    rows = list_jobs(Path(settings["jobs_dir"]))
    assert rows[0]["id"] == job.id and rows[0]["versions"] == 3 and rows[0]["title"] == "Dây câu ngang đường"
