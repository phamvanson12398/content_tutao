"""Bố cục, mũi tên, hình bóng, cảnh hội thoại."""
import math

from shortsforge.render import H_OUT, SAFE_BOTTOM, Layout, arrow_points, talk_state


def test_landscape_is_4_3_centered():
    lay = Layout({}, 1920, 1080)
    assert lay.vh == 810 and lay.y0 == 960 - 405


def test_portrait_is_cropped_with_white_below():
    lay = Layout({}, 1080, 1920)
    assert lay.vh == 1200 and lay.y0 + lay.vh < H_OUT and lay.y0 + lay.text_bottom <= SAFE_BOTTOM


def test_arrow_is_short_and_stops_before_object():
    tail, tip = arrow_points((540, 400), None, 1080, 810)
    assert math.dist(tip, (540, 400)) < 40 and 150 < math.dist(tail, tip) < 190
    tail, _ = arrow_points((20, 20), None, 1080, 810)
    assert tail[0] > 0 and tail[1] > 0


def test_talk_state_shows_icon_intro_once():
    it = {"lines": [{"at": 1, "text": "a", "point": [0.5, 0.5]}, {"at": 3, "text": "b", "icon": "police"},
                    {"at": 6, "text": "c", "point": [0.5, 0.5]}, {"at": 8, "text": "d", "icon": "police"}]}
    assert talk_state(it, 0.5)[0] == -1
    assert talk_state(it, 3.5)[:2] == (1, True)
    assert talk_state(it, 8.2)[:2] == (3, False)


def test_silhouettes():
    from shortsforge.silhouette import BUILTIN, silhouette
    for who in BUILTIN:
        img = silhouette(who, 400)
        assert img.shape[0] == 400 and img[..., 3].max() == 255
