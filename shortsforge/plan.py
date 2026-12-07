"""Kế hoạch dựng (edit_plan.json): dòng thời gian, kiểm tra, và sinh voice_script.json / edit_notes.json."""
from __future__ import annotations

from dataclasses import dataclass

REPLAY_SPEED = 0.6
EMPHASIS = ("circle", "arrow", "zoom")
DIALOGUE = ("chat", "bubble", "speaker")
TEXT_TYPES = ("narration", "shout", "bubble", "chat", "speaker", "aside", "sfx")
VISUAL_IN_REPLAY = ("circle", "arrow", "zoom", "blur", "meme")  # lặp lại trong đoạn phát chậm
TOL = 0.05


@dataclass
class Piece:
    seg: dict
    a: float          # giây trong clip gốc
    b: float
    speed: float
    out0: float       # giây bắt đầu trên video đã dựng
    replay: bool = False

    @property
    def out_len(self) -> float:
        return (self.b - self.a) / self.speed

    @property
    def out1(self) -> float:
        return self.out0 + self.out_len

    def to_out(self, t: float) -> float:
        return self.out0 + (t - self.a) / self.speed

    def to_src(self, t_out: float) -> float:
        return self.a + (t_out - self.out0) * self.speed


def build_timeline(plan: dict) -> list[Piece]:
    pieces: list[Piece] = []
    t = 0.0
    for seg in plan["segments"]:
        rep = seg.get("replay")
        if rep and seg["start"] <= rep["start"] < rep["end"] <= seg["end"]:
            parts = [(seg["start"], rep["end"], 1.0, False), (rep["start"], rep["end"], REPLAY_SPEED, True),
                     (rep["end"], seg["end"], 1.0, False)]
        else:
            parts = [(seg["start"], seg["end"], 1.0, False)]
        for a, b, sp, is_rep in parts:
            if b - a <= 1e-3:
                continue
            p = Piece(seg, a, b, sp, t, is_rep)
            pieces.append(p)
            t = p.out1
    return pieces


def total_duration(pieces: list[Piece]) -> float:
    return pieces[-1].out1 if pieces else 0.0


def item_windows(item: dict, pieces: list[Piece]) -> list[tuple[float, float, Piece]]:
    """Các khoảng [bắt đầu, kết thúc] trên video đã dựng mà item hiện ra."""
    out = []
    a, b = item["t"]
    for p in pieces:
        if p.seg["id"] != item["seg"]:
            continue
        if p.replay and item["type"] not in VISUAL_IN_REPLAY:
            continue
        lo, hi = max(a, p.a), min(b, p.b)
        if hi - lo > 1e-3:
            out.append((p.to_out(lo), p.to_out(hi), p))
    return out


def out_to_src(pieces: list[Piece], seg_id: int, t_out: float) -> float | None:
    """Đổi giây trên video đã dựng về giây trong clip gốc (bỏ qua đoạn phát chậm)."""
    for p in pieces:
        if p.seg["id"] == seg_id and not p.replay and p.out0 - TOL <= t_out <= p.out1 + TOL:
            return round(min(max(p.to_src(t_out), p.a), p.b), 3)
    return None


def voice_script(plan: dict, pieces: list[Piece]) -> dict:
    """Lời đọc lấy từ các dòng narration, mốc thời gian theo video đã dựng."""
    rows = []
    for idx, it in enumerate(plan["items"]):
        if it["type"] != "narration":
            continue
        wins = item_windows(it, pieces)
        if not wins:
            continue
        t0, t1 = wins[0][0], wins[-1][1]
        rows.append((t0, t1, idx, it))
    rows.sort(key=lambda r: r[0])
    lines = []
    for n, (t0, t1, idx, it) in enumerate(rows, 1):
        lines.append({"id": n, "t": [round(t0, 2), round(t1, 2)], "text": it.get("text", ""),
                      "voice": it.get("voice", True), "segment": it["seg"], "item": idx})
    out = {"lang": plan["lang"], "video": "out/video_novoice.mp4",
           "duration": round(total_duration(pieces), 2), "lines": lines}
    for k in ("voice_design", "voice_design_reason"):
        if plan.get(k):
            out[k] = plan[k]
    return out


def edit_notes(plan: dict, pieces: list[Piece]) -> dict:
    segs = []
    for seg in plan["segments"]:
        ps = [p for p in pieces if p.seg["id"] == seg["id"]]
        if not ps:
            continue
        segs.append({"id": seg["id"], "source": seg["source"], "source_in": seg["start"], "source_out": seg["end"],
                     "start": round(ps[0].out0, 2), "end": round(ps[-1].out1, 2), "mood": seg["mood"],
                     "emoji": seg["emoji"], "title_line1": seg["title_line1"], "title_line2": seg["title_line2"],
                     "summary": seg.get("summary", "")})
    th = plan["thumbnail"]
    thumb = next((p.to_out(min(max(th["t"], p.a), p.b)) for p in pieces
                  if p.seg["id"] == th["seg"] and not p.replay and p.a - TOL <= th["t"] <= p.b + TOL),
                 segs[0]["start"] + 1 if segs else 0)
    return {"lang": plan["lang"], "duration": round(total_duration(pieces), 2),
            "duration_reason": plan["duration_reason"], "segments": segs,
            "thumbnail_t": round(thumb, 2), "publish": plan["publish"]}


def _num(x) -> str:
    return f"{x:.2f}".rstrip("0").rstrip(".")


def check_plan(plan: dict, clip_durations: dict[str, float], max_sec: float) -> list[str]:
    """Lỗi về nội dung kế hoạch (sau khi đã đúng schema). Thông báo viết cho agy đọc và sửa."""
    problems: list[str] = []
    segs = {}
    for seg in plan["segments"]:
        sid = seg["id"]
        if sid in segs:
            problems.append(f"segments: id {sid} bị trùng.")
        segs[sid] = seg
        src = seg["source"].replace("\\", "/")
        dur = clip_durations.get(src)
        if dur is None:
            problems.append(f"Câu chuyện {sid}: không có clip `{src}`. Dùng một trong: "
                            + ", ".join(f"`{k}`" for k in clip_durations))
            continue
        if not seg["start"] < seg["end"]:
            problems.append(f"Câu chuyện {sid}: `start` ({seg['start']}) phải nhỏ hơn `end` ({seg['end']}).")
        if seg["end"] > dur + 0.1:
            problems.append(f"Câu chuyện {sid}: `end` = {seg['end']}s vượt độ dài clip ({_num(dur)}s).")
        rep = seg.get("replay")
        if rep:
            if not (seg["start"] <= rep["start"] < rep["end"] <= seg["end"]):
                problems.append(f"Câu chuyện {sid}: `replay` phải nằm trong [{seg['start']}, {seg['end']}].")
            elif not 1.0 <= rep["end"] - rep["start"] <= 5.0:
                problems.append(f"Câu chuyện {sid}: đoạn `replay` nên dài 1–5 giây (đang {_num(rep['end'] - rep['start'])}s).")

    pieces = build_timeline(plan)
    total = total_duration(pieces)
    if total > max_sec + 0.5:
        problems.append(f"Video sẽ dài {_num(total)}s (tính cả phát lại chậm), vượt giới hạn {max_sec:.0f}s. "
                        "Bỏ bớt đoạn chết hoặc câu chuyện yếu nhất.")
    if plan["thumbnail"]["seg"] not in segs:
        problems.append("`thumbnail.seg` không trùng id câu chuyện nào.")

    per_seg: dict[int, dict[str, int]] = {sid: {} for sid in segs}
    emphasis: dict[int, list[tuple[float, float, str]]] = {sid: [] for sid in segs}
    for n, it in enumerate(plan["items"], 1):
        kind, sid = it["type"], it["seg"]
        label = f"items[{n - 1}] ({kind})"
        seg = segs.get(sid)
        if seg is None:
            problems.append(f"{label}: `seg` = {sid} không có trong segments.")
            continue
        a, b = it["t"]
        if b <= a:
            problems.append(f"{label}: `t` kết thúc phải lớn hơn bắt đầu.")
            continue
        if a < seg["start"] - TOL or b > seg["end"] + TOL:
            problems.append(f"{label}: `t` = [{_num(a)}, {_num(b)}] phải nằm trong câu chuyện {sid} "
                            f"[{_num(seg['start'])}, {_num(seg['end'])}] (giây trong clip gốc).")
        per_seg[sid][kind] = per_seg[sid].get(kind, 0) + 1
        need = {"narration": ["text"], "shout": ["text"], "aside": ["text", "at"], "sfx": ["text"],
                "bubble": ["text", "at"], "speaker": ["name", "text"], "chat": ["messages"],
                "circle": ["at"], "arrow": ["from", "to"], "zoom": ["box"], "meme": ["sticker"], "blur": ["box"]}
        miss = [k for k in need[kind] if not it.get(k)]
        if miss:
            problems.append(f"{label}: thiếu {', '.join('`' + m + '`' for m in miss)}.")
        if kind == "meme" and it.get("sticker"):
            from .stickers import known
            if not known(it["sticker"]):
                problems.append(f"{label}: không có meme `{it['sticker']}`. Chọn trong danh sách meme ở TASK.md.")
        if kind in ("zoom", "blur") and it.get("box"):
            x, y, w, h = it["box"]
            if w <= 0.02 or h <= 0.02 or x + w > 1.001 or y + h > 1.001:
                problems.append(f"{label}: `box` = {it['box']} phải nằm trong khung (x+rộng ≤ 1, y+cao ≤ 1).")
        if kind in EMPHASIS:
            emphasis[sid].append((a, b, kind))

    for sid, counts in per_seg.items():
        if not counts.get("narration"):
            problems.append(f"Câu chuyện {sid}: chưa có dòng `narration` (lời dẫn) nào.")
        if not any(counts.get(k) for k in EMPHASIS):
            problems.append(f"Câu chuyện {sid}: chưa có phân tích nào. Thêm ít nhất một `circle`, `arrow` hoặc "
                            "`zoom` vào chi tiết quan trọng (STYLE.md mục 6).")
        if not counts.get("meme"):
            problems.append(f"Câu chuyện {sid}: chưa có `meme`. Thêm ít nhất một meme phản ứng hợp cảm xúc "
                            "(STYLE.md mục 6b).")
        seg = segs[sid]
        if seg["end"] - seg["start"] >= 12 and not any(counts.get(k) for k in DIALOGUE):
            problems.append(f"Câu chuyện {sid}: chưa có ô chat. Thêm ít nhất một `chat` (hoặc `bubble`) thể hiện "
                            "lời hay suy nghĩ của người trong clip (STYLE.md mục 5.3).")
        spans = sorted(emphasis[sid])
        for (a1, b1, k1), (a2, b2, k2) in zip(spans, spans[1:]):
            if a2 < b1 - TOL:
                problems.append(f"Câu chuyện {sid}: `{k1}` [{_num(a1)}, {_num(b1)}] và `{k2}` [{_num(a2)}, {_num(b2)}] "
                                "chồng nhau. Mỗi lúc chỉ một hiệu ứng nhấn mạnh.")
    return problems
