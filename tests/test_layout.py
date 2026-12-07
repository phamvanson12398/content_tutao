"""Bố cục clip dọc, mũi tên chỉ vật, thời điểm ô chat."""
import math

from shortsforge.plan import check_plan
from shortsforge.render import H_OUT, SAFE_BOTTOM, SegLayout, _arrow_points, chat_shown


def test_portrait_clip_keeps_white_space_below():
    lay = SegLayout({}, 1080, 1920)
    assert lay.vh == 1200 and lay.y0 == 360
    assert lay.y0 + lay.vh < H_OUT  # phía dưới để trắng như video mẫu
    assert lay.y0 + lay.text_bottom <= SAFE_BOTTOM
    x, y, w, h = lay.base
    assert w == 1080 and abs(w / h - 0.9) < 0.01


def test_landscape_clip_keeps_4_3_centered():
    lay = SegLayout({}, 1920, 1080)
    assert lay.vh == 810 and lay.y0 == 960 - 405


def test_arrow_is_short_and_stops_before_object():
    tail, tip = _arrow_points((540, 400), None, 1080, 1590)
    assert math.dist(tip, (540, 400)) < 40
    assert 150 < math.dist(tail, tip) < 190
    # vật ở góc trên trái: mũi tên tự quay hướng để nằm trong khung
    tail, tip = _arrow_points((20, 20), None, 1080, 1590)
    assert tail[0] > 0 and tail[1] > 0


def test_chat_messages_appear_at_their_own_time():
    it = {"t": [10, 20], "messages": [{"side": "left", "text": "a", "at": 10.2},
                                      {"side": "right", "text": "b", "at": 16.0}]}
    assert chat_shown(it, 10.0) == 0
    assert chat_shown(it, 12.0) == 1
    assert chat_shown(it, 16.5) == 2


def _plan(items):
    seg = {"id": 1, "source": "input/a.mp4", "start": 0, "end": 7, "mood": "drama", "emoji": "🚗",
           "title_line1": "a", "title_line2": "b", "summary": ""}
    return {"lang": "vi", "duration_reason": "x", "segments": [seg], "items": items,
            "thumbnail": {"seg": 1, "t": 1}, "publish": {"title": "", "caption": "", "hashtags": []}}


def test_chat_must_not_overlap_voiced_narration():
    chat = {"seg": 1, "t": [2, 6], "type": "chat",
            "messages": [{"side": "left", "text": "ơ", "at": 2}, {"side": "right", "text": "à", "at": 3.5}]}
    narr = {"seg": 1, "t": [1, 4], "type": "narration", "text": "x"}
    probs = check_plan(_plan([chat, narr]), {"input/a.mp4": 10}, 180)
    assert any("trùng lời dẫn" in p for p in probs)
    narr["voice"] = False
    assert not any("trùng lời dẫn" in p for p in check_plan(_plan([chat, narr]), {"input/a.mp4": 10}, 180))


def test_chat_timing_checks():
    chat = {"seg": 1, "t": [1, 6.5], "type": "chat",
            "messages": [{"side": "left", "text": "ơ", "at": 3}, {"side": "right", "text": "à", "at": 2}]}
    probs = " ".join(check_plan(_plan([chat]), {"input/a.mp4": 10}, 180))
    assert "tăng dần" in probs and "tin đầu" in probs


def test_offscreen_checks():
    off = {"seg": 1, "t": [1, 6.5], "type": "offscreen", "who": "police",
           "lines": [{"text": "a", "at": 2.2}, {"text": "b", "at": 4.0}]}
    blur = {"seg": 1, "t": [0.5, 6.8], "type": "blur"}
    probs = check_plan(_plan([off, blur]), {"input/a.mp4": 10}, 180)
    assert not any("items[0]" in p or "items[1]" in p for p in probs), probs
    off["who"] = "alien"
    off["lines"][0]["at"] = 1.2
    probs = " ".join(check_plan(_plan([off]), {"input/a.mp4": 10}, 180))
    assert "alien" in probs and "hiện to" in probs


def test_silhouettes_render():
    from shortsforge.silhouette import BUILTIN, silhouette
    for who in BUILTIN:
        img = silhouette(who, 400)
        assert img.shape[0] == 400 and img.shape[2] == 4 and img[..., 3].max() == 255
