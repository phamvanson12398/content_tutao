"""Kế hoạch dựng (edit_plan.json): dòng thời gian, kiểm tra, và sinh voice_script.json / edit_notes.json."""
from __future__ import annotations

from dataclasses import dataclass

REPLAY_SPEED = 0.6
EMPHASIS = ("circle", "arrow", "zoom")
DIALOGUE = ("chat", "bubble", "speaker", "offscreen")
TEXT_TYPES = ("narration", "shout", "bubble", "chat", "speaker", "aside", "sfx", "offscreen")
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
    freeze: int = 0   # >0: đoạn dừng hình số mấy của câu chuyện (hình đứng yên tại giây a)
    hold: float = 0.0  # độ dài đoạn dừng hình

    @property
    def out_len(self) -> float:
        return self.hold if self.freeze else (self.b - self.a) / self.speed

    @property
    def out1(self) -> float:
        return self.out0 + self.out_len

    def to_out(self, t: float) -> float:
        return self.out0 if self.freeze else self.out0 + (t - self.a) / self.speed

    def to_src(self, t_out: float) -> float:
        return self.a if self.freeze else self.a + (t_out - self.out0) * self.speed


def _events(seg: dict) -> list[tuple[float, int, str, int, float]]:
    """Các điểm chèn trong một câu chuyện: dừng hình và phát lại chậm, theo thứ tự giây gốc."""
    ev = []
    for k, f in enumerate(seg.get("freezes") or [], 1):
        if seg["start"] <= f["at"] <= seg["end"] and f["dur"] > 0:
            ev.append((f["at"], 0, "freeze", k, f["dur"]))
    rep = seg.get("replay")
    if rep and seg["start"] <= rep["start"] < rep["end"] <= seg["end"]:
        ev.append((rep["end"], 1, "replay", 0, 0.0))
    return sorted(ev)


def build_timeline(plan: dict) -> list[Piece]:
    pieces: list[Piece] = []
    t = 0.0

    def add(p: Piece) -> None:
        nonlocal t
        if p.out_len > 1e-3:
            pieces.append(p)
            t = p.out1

    for seg in plan["segments"]:
        cur = seg["start"]
        for x, _, kind, k, dur in _events(seg):
            add(Piece(seg, cur, x, 1.0, t))
            cur = x
            if kind == "freeze":
                add(Piece(seg, x, x, 1.0, t, freeze=k, hold=dur))
            else:
                rep = seg["replay"]
                add(Piece(seg, rep["start"], rep["end"], REPLAY_SPEED, t, replay=True))
        add(Piece(seg, cur, seg["end"], 1.0, t))
    return pieces


def total_duration(pieces: list[Piece]) -> float:
    return pieces[-1].out1 if pieces else 0.0


def item_windows(item: dict, pieces: list[Piece]) -> list[tuple[float, float, Piece]]:
    """Các khoảng [bắt đầu, kết thúc] trên video đã dựng mà item hiện ra."""
    out = []
    a, b = item["t"]
    fz = item.get("freeze")
    for p in pieces:
        if p.seg["id"] != item["seg"]:
            continue
        if fz:  # item của đoạn dừng hình: t tính bằng giây kể từ lúc dừng
            if p.freeze == fz and min(b, p.hold) - a > 1e-3:
                out.append((p.out0 + a, p.out0 + min(b, p.hold), p))
            continue
        if p.freeze:  # đoạn dừng hình chỉ giữ lại làm mờ của khung hình đó
            if item["type"] == "blur" and a - TOL <= p.a <= b + TOL:
                out.append((p.out0, p.out1, p))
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
        if p.seg["id"] == seg_id and not p.replay and not p.freeze and p.out0 - TOL <= t_out <= p.out1 + TOL:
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
                  if p.seg["id"] == th["seg"] and not p.replay and not p.freeze and p.a - TOL <= th["t"] <= p.b + TOL),
                 segs[0]["start"] + 1 if segs else 0)
    return {"lang": plan["lang"], "duration": round(total_duration(pieces), 2),
            "duration_reason": plan["duration_reason"], "segments": segs,
            "thumbnail_t": round(thumb, 2), "publish": plan["publish"]}


def _num(x) -> str:
    return f"{x:.2f}".rstrip("0").rstrip(".")


def _check_chat(label: str, msgs: list[dict], a: float, b: float, entrance: bool = False) -> list[str]:
    if any(m.get("at") is None for m in msgs):
        return [f"{label}: mỗi câu cần `at` = giây người đó nói câu này (nghe tiếng gốc, xem "
                "work/transcripts nếu có), để chữ hiện đúng lúc."]
    ats = [float(m["at"]) for m in msgs]
    out = []
    if any(x2 <= x1 for x1, x2 in zip(ats, ats[1:])):
        out.append(f"{label}: `at` của các tin nhắn phải tăng dần (đang {', '.join(_num(x) for x in ats)}).")
    if ats[0] < a - TOL or ats[-1] > b - 1.0 + TOL:
        out.append(f"{label}: `at` của tin nhắn phải nằm trong `t` = [{_num(a)}, {_num(b)}] và tin cuối hiện "
                   "ít nhất 1 giây trước khi ô chat tắt.")
    if entrance and ats[0] - a < 0.8:
        out.append(f"{label}: cho hình bóng hiện to một mình khoảng 1–2 giây: câu đầu `at` ≥ {_num(a + 1)}.")
    if ats[0] - a > (2.5 if entrance else 0.6):
        out.append(f"{label}: ô chat bắt đầu {_num(a)}s nhưng tin đầu {_num(ats[0])}s. Cho `t` bắt đầu đúng lúc tin "
                   "đầu (người bắt đầu nói).")
    if b - ats[-1] > 4.0:
        out.append(f"{label}: ô chat còn hiện {_num(b - ats[-1])}s sau tin cuối. Cho `t` kết thúc khoảng 1,5–3 giây "
                   "sau tin cuối.")
    return out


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
        for k, f in enumerate(seg.get("freezes") or [], 1):
            if not seg["start"] <= f["at"] <= seg["end"]:
                problems.append(f"Câu chuyện {sid}: `freezes[{k - 1}].at` = {f['at']} phải nằm trong "
                                f"[{seg['start']}, {seg['end']}].")
            if not 1.5 <= f["dur"] <= 8:
                problems.append(f"Câu chuyện {sid}: dừng hình số {k} nên dài 1,5–8 giây (đang {_num(f['dur'])}s).")

    pieces = build_timeline(plan)
    total = total_duration(pieces)
    if total > max_sec + 0.5:
        problems.append(f"Video sẽ dài {_num(total)}s (tính cả phát lại chậm), vượt giới hạn {max_sec:.0f}s. "
                        "Bỏ bớt đoạn chết hoặc câu chuyện yếu nhất.")
    if plan["thumbnail"]["seg"] not in segs:
        problems.append("`thumbnail.seg` không trùng id câu chuyện nào.")

    per_seg: dict[int, dict[str, int]] = {sid: {} for sid in segs}
    frozen: dict[tuple[int, int], list[str]] = {}
    emphasis: dict[int, list[tuple[float, float, str]]] = {sid: [] for sid in segs}
    voiced: dict[tuple[int, int], list[tuple[float, float]]] = {}
    chats: dict[tuple[int, int], list[tuple[str, float, float]]] = {}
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
        fz = it.get("freeze")
        freezes = seg.get("freezes") or []
        if fz:
            if fz > len(freezes):
                problems.append(f"{label}: `freeze` = {fz} nhưng câu chuyện {sid} chỉ có {len(freezes)} lần dừng hình.")
                continue
            dur = freezes[fz - 1]["dur"]
            if b > dur + TOL:
                problems.append(f"{label}: trong dừng hình, `t` tính từ lúc dừng (0 → {_num(dur)}), "
                                f"đang là [{_num(a)}, {_num(b)}].")
            if kind in EMPHASIS:
                frozen.setdefault((sid, fz), []).append(kind)
            if kind == "narration":
                frozen.setdefault((sid, fz), []).append(kind)
        elif a < seg["start"] - TOL or b > seg["end"] + TOL:
            problems.append(f"{label}: `t` = [{_num(a)}, {_num(b)}] phải nằm trong câu chuyện {sid} "
                            f"[{_num(seg['start'])}, {_num(seg['end'])}] (giây trong clip gốc).")
        per_seg[sid][kind] = per_seg[sid].get(kind, 0) + 1
        need = {"narration": ["text"], "shout": ["text"], "aside": ["text", "at"], "sfx": ["text"],
                "bubble": ["text", "at"], "speaker": ["name", "text"], "chat": ["messages"],
                "circle": ["at"], "arrow": ["to"], "zoom": ["box"], "meme": ["sticker"], "blur": [],
                "offscreen": ["who", "lines"]}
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
            emphasis[sid].append((fz or 0, a, b, kind))
        if kind == "chat" and it.get("messages"):
            problems += _check_chat(label, it["messages"], a, b)
        if kind == "offscreen" and it.get("lines"):
            problems += _check_chat(label, it["lines"], a, b, entrance=True)
        if kind == "offscreen" and it.get("who"):
            from .silhouette import known as known_who
            if not known_who(it["who"]):
                problems.append(f"{label}: không có hình bóng `{it['who']}`. Chọn trong danh sách ở TASK.md.")
        if kind == "narration" and it.get("voice", True):
            voiced.setdefault((sid, fz or 0), []).append((a, b))
        if kind in ("chat", "offscreen"):
            chats.setdefault((sid, fz or 0), []).append((label, a, b))
        if kind == "narration" and not fz:
            cuts = [f["at"] for f in seg.get("freezes") or []]
            if seg.get("replay"):
                cuts.append(seg["replay"]["end"])
            for x in cuts:
                if a + TOL < x < b - TOL:
                    problems.append(f"{label}: lời dẫn [{_num(a)}, {_num(b)}] bị cắt ngang bởi điểm dừng hình / "
                                    f"phát lại ở {_num(x)}s. Kết thúc câu trước {_num(x)}s, hoặc đặt câu vào trong "
                                    "đoạn dừng hình (`freeze`).")

    # ô chat là lời người trong clip: hiện lúc họ nói, không đè lên lời dẫn có đọc
    for key, lst in chats.items():
        for label, a, b in lst:
            for na, nb in voiced.get(key, []):
                if min(b, nb) - max(a, na) > 0.5:
                    problems.append(f"{label}: lời thoại [{_num(a)}, {_num(b)}] trùng lời dẫn có đọc [{_num(na)}, {_num(nb)}]. "
                                    "Ô chat hiện lúc người trong clip đang nói, khi đó lời dẫn phải im (dời lời dẫn "
                                    "sang trước/sau, hoặc đặt `\"voice\": false`).")

    # Các segment liền nhau cùng tiêu đề là MỘT câu chuyện (ví dụ tua lại để phân tích): tính chung mức tối thiểu
    stories: list[list[int]] = []
    prev_key = None
    for seg in plan["segments"]:
        key = (seg["title_line1"], seg["title_line2"])
        if stories and key == prev_key:
            stories[-1].append(seg["id"])
        else:
            stories.append([seg["id"]])
        prev_key = key
    for ids in stories:
        ids = [x for x in ids if x in per_seg]
        if not ids:
            continue
        name = f"Câu chuyện {ids[0]}" if len(ids) == 1 else f"Câu chuyện (segment {', '.join(map(str, ids))})"
        counts: dict[str, int] = {}
        for x in ids:
            for k, v in per_seg[x].items():
                counts[k] = counts.get(k, 0) + v
        length = sum(segs[x]["end"] - segs[x]["start"] for x in ids)
        if not counts.get("narration"):
            problems.append(f"{name}: chưa có dòng `narration` (lời dẫn) nào.")
        if not any(counts.get(k) for k in EMPHASIS):
            problems.append(f"{name}: chưa có phân tích nào. Thêm ít nhất một `circle`, `arrow` hoặc `zoom` "
                            "vào chi tiết quan trọng (STYLE.md mục 6).")
        if not counts.get("meme"):
            problems.append(f"{name}: chưa có `meme`. Thêm ít nhất một meme phản ứng hợp cảm xúc (STYLE.md mục 6b).")
        if length >= 12 and not any(counts.get(k) for k in DIALOGUE):
            problems.append(f"{name}: chưa có ô chat. Thêm ít nhất một `chat` (hoặc `bubble`) thể hiện "
                            "lời hay suy nghĩ của người trong clip (STYLE.md mục 5.3).")
        if length >= 8 and not any(segs[x].get("freezes") for x in ids):
            problems.append(f"{name}: chưa dừng hình để phân tích. Thêm `freezes` (dừng hình 2–5 giây ở "
                            "khoảnh khắc quan trọng) và các item `freeze` khoanh / chỉ / giải thích trên hình đứng yên "
                            "(STYLE.md mục 6a).")
    for sid, seg in segs.items():
        for k in range(1, len(seg.get("freezes") or []) + 1):
            got = frozen.get((sid, k), [])
            if not any(x in EMPHASIS for x in got):
                problems.append(f"Câu chuyện {sid}: dừng hình số {k} chưa có phân tích. Thêm item `circle`, `arrow`, "
                                f"hoặc `zoom` có `\"freeze\": {k}`.")
            if "narration" not in got:
                problems.append(f"Câu chuyện {sid}: dừng hình số {k} chưa có lời giải thích. Thêm `narration` có "
                                f"`\"freeze\": {k}`.")
        # vòng tròn / mũi tên được hiện cùng lúc và trong lúc zoom (như video mẫu); chỉ không chồng hai lần zoom
        zooms = sorted((f, a, b) for f, a, b, k in emphasis[sid] if k == "zoom")
        for (f1, a1, b1), (f2, a2, b2) in zip(zooms, zooms[1:]):
            if f1 == f2 and a2 < b1 - TOL:
                problems.append(f"Câu chuyện {sid}: hai `zoom` [{_num(a1)}, {_num(b1)}] và [{_num(a2)}, {_num(b2)}] "
                                "chồng nhau.")
    return problems
