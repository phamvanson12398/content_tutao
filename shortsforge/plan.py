"""Kế hoạch dựng (plan.json): đọc, kiểm tra và đổi thành dòng thời gian của video.

Cấu trúc: mỗi câu chuyện (story) là một chuỗi cảnh (shot) phát theo đúng thứ tự:
  {"play": [a, b], "speed": 1}  phát đoạn a→b của clip gốc (speed < 1 = chiếu chậm, tắt tiếng gốc)
  {"hold": x, "dur": d}         dừng hình tại giây x trong d giây để phân tích
Item (lời dẫn, khoanh, mũi tên, hội thoại...) nằm trong cảnh của nó. Cảnh play: `t` là giây trong clip gốc;
cảnh hold: `t` tính từ lúc dừng hình.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path

from .config import SCHEMA_DIR

TOL = 0.05
ANALYSIS = ("circle", "arrow", "zoom")
ICON_INTRO = 1.0      # giây hình bóng hiện to một mình trước khi nói câu đầu
REQUIRED = {
    "narration": ["text"], "sfx": ["text"], "aside": ["text", "at"], "circle": ["at"], "arrow": ["to"],
    "zoom": ["box"], "blur": ["box"], "meme": ["sticker"], "talk": ["lines"],
}


class PlanError(ValueError):
    pass


@dataclass
class Shot:
    story: dict
    si: int            # số thứ tự câu chuyện (từ 1)
    k: int             # số thứ tự cảnh trong câu chuyện (từ 1)
    a: float           # giây bắt đầu trong clip gốc (cảnh hold: giây dừng)
    b: float
    speed: float
    hold: bool
    dur: float         # cảnh hold: số giây đứng hình
    out0: float = 0.0  # giây bắt đầu trên video đã dựng
    items: list = field(default_factory=list)

    @property
    def source(self) -> str:
        return self.story["source"]

    @property
    def out_len(self) -> float:
        return self.dur if self.hold else (self.b - self.a) / self.speed

    @property
    def out1(self) -> float:
        return self.out0 + self.out_len

    def src_time(self, t_out: float) -> float:
        """Giây trong clip gốc ứng với một giây trên video đã dựng."""
        return self.a if self.hold else self.a + (t_out - self.out0) * self.speed

    def local(self, t_out: float) -> float:
        """Giây theo hệ của item trong cảnh này (giây gốc, hoặc giây kể từ lúc dừng hình)."""
        return t_out - self.out0 if self.hold else self.src_time(t_out)

    def to_out(self, t: float) -> float:
        return self.out0 + t if self.hold else self.out0 + (t - self.a) / self.speed

    def window(self, it: dict) -> tuple[float, float]:
        """Khoảng hiện của item trên video đã dựng."""
        t0, t1 = it["t"]
        if self.hold:
            return self.out0 + max(t0, 0), self.out0 + min(t1, self.dur)
        return self.to_out(max(t0, self.a)), self.to_out(min(t1, self.b))

    @property
    def label(self) -> str:
        return f"Câu chuyện {self.si}, cảnh {self.k}"


def load_plan(path: Path) -> dict:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except FileNotFoundError as e:
        raise PlanError(f"Chưa có {Path(path).name}.") from e
    except json.JSONDecodeError as e:
        raise PlanError(f"{Path(path).name} không phải JSON hợp lệ: dòng {e.lineno}, cột {e.colno}: {e.msg}") from e


def schema_problems(plan: dict) -> list[str]:
    from jsonschema import Draft202012Validator
    schema = json.loads((SCHEMA_DIR / "plan.schema.json").read_text(encoding="utf-8"))
    out = []
    for err in sorted(Draft202012Validator(schema).iter_errors(plan), key=lambda e: list(e.path)):
        where = "/".join(str(p) for p in err.path) or "(gốc)"
        out.append(f"`{where}`: {err.message}")
    return out[:30]


def timeline(plan: dict) -> list[Shot]:
    shots, t = [], 0.0
    for si, story in enumerate(plan["stories"], 1):
        for k, sh in enumerate(story["shots"], 1):
            if "hold" in sh:
                s = Shot(story, si, k, sh["hold"], sh["hold"], 1.0, True, float(sh.get("dur", 2.0)))
            else:
                a, b = sh["play"]
                s = Shot(story, si, k, a, b, float(sh.get("speed", 1.0)), False, 0.0)
            s.out0, s.items = t, sh.get("items", [])
            t += s.out_len
            shots.append(s)
    return shots


def duration(shots: list[Shot]) -> float:
    return shots[-1].out1 if shots else 0.0


def voice_lines(shots: list[Shot]) -> list[dict]:
    """Các câu lời dẫn cần đọc, theo giây trên video đã dựng."""
    lines = []
    for sh in shots:
        for it in sh.items:
            if it["type"] == "narration" and it.get("voice", True) and it.get("text", "").strip():
                t0, t1 = sh.window(it)
                lines.append({"id": len(lines) + 1, "text": it["text"], "t": [round(t0, 3), round(t1, 3)]})
    lines.sort(key=lambda l: l["t"][0])
    for i, l in enumerate(lines, 1):
        l["id"] = i
    return lines


def _n(x: float) -> str:
    return f"{x:.2f}".rstrip("0").rstrip(".")


def _check_talk(where: str, it: dict, t0: float, t1: float) -> list[str]:
    from .silhouette import known
    out = []
    lines = it.get("lines") or []
    ats = [float(l["at"]) for l in lines]
    if any(b <= a for a, b in zip(ats, ats[1:])):
        out.append(f"{where}: `at` của các câu hội thoại phải tăng dần (đang {', '.join(_n(x) for x in ats)}).")
    if ats and (ats[0] < t0 - TOL or ats[-1] > t1 - 1.0 + TOL):
        out.append(f"{where}: mọi `at` phải nằm trong `t` = [{_n(t0)}, {_n(t1)}], câu cuối hiện ít nhất 1 giây "
                   "trước khi cảnh hội thoại kết thúc.")
    if ats and ats[0] - t0 > 1.5:
        out.append(f"{where}: cảnh hội thoại bắt đầu {_n(t0)} nhưng câu đầu {_n(ats[0])}. Cho `t` bắt đầu ngay trước "
                   "câu đầu.")
    seen_icons = set()
    for n, (l, nxt) in enumerate(zip(lines, lines[1:] + [None])):
        if l.get("point") is None and not l.get("icon"):
            out.append(f"{where}, câu {n + 1}: cần `point` (người trong hình nói, bong bóng chỉ vào họ) hoặc `icon` "
                       "(người không có trong hình, hiện hình bóng).")
        if l.get("point") is not None and l.get("icon"):
            out.append(f"{where}, câu {n + 1}: chỉ ghi một trong `point` hoặc `icon`.")
        if l.get("icon"):
            if not known(l["icon"]):
                out.append(f"{where}, câu {n + 1}: không có hình bóng `{l['icon']}`. Chọn trong danh sách ở TASK.md.")
            if l["icon"] not in seen_icons:  # lần đầu xuất hiện: hình bóng hiện to một mình trước
                seen_icons.add(l["icon"])
                gap = (float(nxt["at"]) if nxt else t1) - float(l["at"])
                if gap < ICON_INTRO + 1.0:
                    out.append(f"{where}, câu {n + 1}: hình bóng `{l['icon']}` xuất hiện lần đầu cần "
                               f"{_n(ICON_INTRO)} giây hiện to rồi mới tới chữ; để câu sau cách câu này ≥ "
                               f"{_n(ICON_INTRO + 1.0)} giây.")
        if len(l["text"]) > 60:
            out.append(f"{where}, câu {n + 1}: câu hội thoại quá dài ({len(l['text'])} ký tự). Viết ngắn, dưới 40 ký tự.")
    return out


def check_plan(plan: dict, clips: dict[str, float], lang, max_sec: float | None,
               need_voice: bool = False, music: set[str] | None = None) -> list[str]:
    """Lỗi nội dung của kế hoạch (sau khi đã đúng schema). Viết cho agy đọc và sửa.

    clips: {"input/01.mp4": độ dài giây}. lang: gói ngôn ngữ (đo tốc độ đọc).
    music: id các bài nhạc nền được chọn (None hoặc rỗng = không dùng nhạc nền).
    """
    from .lang import reading_rate
    from .stickers import known as known_sticker

    p: list[str] = []
    if plan.get("lang") != lang.code:
        p.append(f"`lang` phải là \"{lang.code}\".")
    if need_voice:
        from .voice import VoiceError, normalize_design
        if not plan.get("voice"):
            p.append("Thiếu `voice` (mô tả giọng đọc do bạn chọn theo nội dung, xem STYLE.md mục 8).")
        else:
            try:
                normalize_design(plan["voice"])
            except VoiceError as e:
                p.append(f"`voice`: {e}")

    for si, story in enumerate(plan["stories"], 1):
        src = story["source"].replace("\\", "/")
        story["source"] = src
        if src not in clips:
            p.append(f"Câu chuyện {si}: không có clip `{src}`. Dùng một trong: " + ", ".join(f"`{c}`" for c in clips))
            continue
        clip_len = clips[src]
        if music:
            pick = story.get("music")
            if not pick:
                p.append(f"Câu chuyện {si}: thiếu `music` (nhạc nền hợp không khí, chọn trong danh sách nhạc ở TASK.md, "
                         "hoặc \"none\").")
            elif pick != "none" and pick not in music:
                p.append(f"Câu chuyện {si}: không có bài nhạc `{pick}`. Chọn trong danh sách nhạc ở TASK.md.")
        for b in story.get("cover") or []:
            if b[2] < 0.01 or b[3] < 0.01 or b[0] + b[2] > 1.001 or b[1] + b[3] > 1.001:
                p.append(f"Câu chuyện {si}: `cover` {b} phải nằm trong khung (x+rộng ≤ 1, y+cao ≤ 1).")
        for k, sh in enumerate(story["shots"], 1):
            where = f"Câu chuyện {si}, cảnh {k}"
            if ("play" in sh) == ("hold" in sh):
                p.append(f"{where}: mỗi cảnh ghi đúng một trong `play` (phát đoạn) hoặc `hold` (dừng hình).")
                continue
            if "play" in sh:
                a, b = sh["play"]
                if not 0 <= a < b <= clip_len + 0.1:
                    p.append(f"{where}: `play` = [{_n(a)}, {_n(b)}] phải nằm trong clip (0 → {_n(clip_len)}s) và "
                             "bắt đầu < kết thúc.")
                elif b - a < 0.5:
                    p.append(f"{where}: cảnh quá ngắn ({_n(b - a)}s). Gộp với cảnh bên cạnh.")
                if "dur" in sh:
                    p.append(f"{where}: `dur` chỉ dùng cho cảnh `hold`.")
            else:
                a = b = sh["hold"]
                if a > clip_len:
                    p.append(f"{where}: `hold` = {_n(a)} vượt độ dài clip ({_n(clip_len)}s).")
                if not 1.5 <= sh.get("dur", 0) <= 8:
                    p.append(f"{where}: cảnh dừng hình cần `dur` từ 1,5 đến 8 giây.")
                if "speed" in sh:
                    p.append(f"{where}: `speed` chỉ dùng cho cảnh `play`.")
            lo, hi = (0.0, float(sh.get("dur", 0))) if "hold" in sh else (a, b)
            for n, it in enumerate(sh["items"], 1):
                kind = it["type"]
                w = f"{where}, item {n} ({kind})"
                t0, t1 = it["t"]
                if t1 <= t0:
                    p.append(f"{w}: `t` kết thúc phải lớn hơn bắt đầu.")
                    continue
                if t0 < lo - TOL or t1 > hi + TOL:
                    unit = "giây kể từ lúc dừng hình" if "hold" in sh else "giây trong clip gốc"
                    p.append(f"{w}: `t` = [{_n(t0)}, {_n(t1)}] phải nằm trong cảnh [{_n(lo)}, {_n(hi)}] ({unit}).")
                miss = [f for f in REQUIRED[kind] if it.get(f) in (None, "", [])]
                if miss:
                    p.append(f"{w}: thiếu {', '.join('`' + m + '`' for m in miss)}.")
                    continue
                if kind == "meme" and not known_sticker(it["sticker"]):
                    p.append(f"{w}: không có meme `{it['sticker']}`. Chọn trong danh sách meme ở TASK.md.")
                if kind in ("zoom", "blur"):
                    x, y, bw, bh = it["box"]
                    if bw < 0.02 or bh < 0.02 or x + bw > 1.001 or y + bh > 1.001:
                        p.append(f"{w}: `box` = {it['box']} phải nằm trong khung (x+rộng ≤ 1, y+cao ≤ 1).")
                if kind == "narration" and it.get("voice", True):
                    slot = (t1 - t0) / (1.0 if "hold" in sh else float(sh.get("speed", 1.0)))
                    rate = reading_rate(it["text"], slot, lang.count_unit)
                    if rate > lang.max_rate:
                        p.append(f"{w}: lời dẫn \"{it['text']}\" đọc {rate:.1f} {lang.unit_label}/giây trong "
                                 f"{_n(slot)} giây, quá nhanh (tối đa {lang.max_rate}). Rút gọn câu hoặc kéo dài `t`.")
                if kind == "talk":
                    p += _check_talk(w, it, t0, t1)
            # lời dẫn có đọc không chồng nhau, không đè lên hội thoại
            spans = sorted((it["t"][0], it["t"][1], n) for n, it in enumerate(sh["items"], 1)
                           if it["type"] == "narration" and it.get("voice", True) and it["t"][1] > it["t"][0])
            for (a1, b1, n1), (a2, b2, n2) in zip(spans, spans[1:]):
                if a2 < b1 - TOL:
                    p.append(f"{where}: lời dẫn item {n1} và item {n2} chồng nhau. Câu sau bắt đầu sau khi câu trước "
                             "kết thúc.")
            for n, it in enumerate(sh["items"], 1):
                if it["type"] != "talk":
                    continue
                for a1, b1, n1 in spans:
                    if min(b1, it["t"][1]) - max(a1, it["t"][0]) > 0.3:
                        p.append(f"{where}: hội thoại (item {n}) trùng lời dẫn có đọc (item {n1}). Khi người trong "
                                 "clip nói thì người dẫn im: dời lời dẫn ra trước/sau, hoặc đặt `\"voice\": false`.")
            zooms = sorted(it["t"] for it in sh["items"] if it["type"] == "zoom")
            for (a1, b1), (a2, b2) in zip(zooms, zooms[1:]):
                if a2 < b1 - TOL:
                    p.append(f"{where}: hai `zoom` chồng nhau ([{_n(a1)}, {_n(b1)}] và [{_n(a2)}, {_n(b2)}]).")

        # mức tối thiểu của một câu chuyện
        items = [(sh, it) for sh in story["shots"] for it in sh["items"]]
        kinds = {it["type"] for _, it in items}
        length = sum(sh["play"][1] - sh["play"][0] for sh in story["shots"] if "play" in sh and sh["play"][1] > sh["play"][0])
        name = f"Câu chuyện {si}"
        if not any(it["type"] == "narration" and it.get("voice", True) for _, it in items):
            p.append(f"{name}: chưa có lời dẫn có đọc (`narration`). Video cần giọng đọc phân tích.")
        if not kinds & set(ANALYSIS):
            p.append(f"{name}: chưa có phân tích (`circle`, `arrow` hoặc `zoom`) chỉ vào chi tiết quan trọng.")
        holds = [sh for sh in story["shots"] if "hold" in sh]
        if length >= 8 and not holds:
            p.append(f"{name}: chưa dừng hình để phân tích. Thêm cảnh `hold` (2–5 giây) ở khoảnh khắc quan trọng, "
                     "có khoanh / mũi tên / zoom và lời dẫn giải thích (STYLE.md mục 4).")
        if holds and not any({it["type"] for it in sh["items"]} & set(ANALYSIS) for sh in holds):
            p.append(f"{name}: các cảnh dừng hình chưa có khoanh / mũi tên / zoom. Ít nhất một lần dừng hình phải "
                     "chỉ ra chi tiết (STYLE.md mục 3, nhịp 3).")
        for k, sh in enumerate(story["shots"], 1):
            got = {it["type"] for it in sh["items"]}
            if "hold" in sh and "narration" not in got and "talk" not in got:
                p.append(f"Câu chuyện {si}, cảnh {k} (dừng hình): chưa có lời dẫn giải thích.")
        # phân tích dày: video mới phải dài hơn clip gốc nhờ các đoạn dừng hình / chiếu chậm / lời dẫn
        if length >= 8:
            hold_time = sum(float(sh.get("dur", 0)) for sh in holds)
            need_holds = max(1, math.ceil(length / 12))
            if len(holds) < need_holds:
                p.append(f"{name}: đoạn phát {_n(length)} giây mới có {len(holds)} lần dừng hình; cần ít nhất "
                         f"{need_holds} (khoảng 10–12 giây một lần). Dừng ở mỗi khoảnh khắc đáng nói: hỏi người xem, "
                         "chỉ lỗi, chỉ chi tiết khó thấy, giải thích luật (STYLE.md mục 3–4).")
            if hold_time < 0.35 * length:
                p.append(f"{name}: tổng thời gian dừng hình {_n(hold_time)} giây, cần ít nhất {_n(0.35 * length)} giây "
                         f"(35% đoạn phát {_n(length)} giây). Phân tích kỹ hơn: dừng lâu hơn, giải thích rõ hơn.")
        if length >= 10 and not any("play" in sh and float(sh.get("speed", 1)) < 0.999 for sh in story["shots"]):
            p.append(f"{name}: chưa có cảnh chiếu chậm (`speed` 0.4–0.7) tua lại khoảnh khắc chính.")
        out_len = sum((float(sh["dur"]) if "hold" in sh else (sh["play"][1] - sh["play"][0]) / float(sh.get("speed", 1)))
                      for sh in story["shots"] if "hold" in sh or sh["play"][1] > sh["play"][0])
        spoken = 0.0
        for sh in story["shots"]:
            div = 1.0 if "hold" in sh else float(sh.get("speed", 1))
            spoken += sum((it["t"][1] - it["t"][0]) / div for it in sh["items"]
                          if (it["type"] == "narration" and it.get("voice", True)) or it["type"] == "talk")
        if out_len >= 8 and spoken < 0.55 * out_len:
            p.append(f"{name}: lời dẫn + hội thoại chỉ phủ {_n(spoken)} / {_n(out_len)} giây. Cần ít nhất 55%: kể "
                     "và phân tích liên tục như video mẫu (ai làm gì, vì sao nguy hiểm, ai sai, nên làm gì).")
        if length >= 12 and "talk" not in kinds:
            p.append(f"{name}: chưa có cảnh hội thoại (`talk`). Dựng lại lời người trong clip (bong bóng chỉ vào "
                     "người nói, hình bóng cho người không có trong hình), STYLE.md mục 5.")

    # nhiều clip: dùng hết, nối theo đúng thứ tự tải lên (clip 1 → clip 2 → ...)
    order = list(clips)
    used = [st["source"] for st in plan["stories"] if st["source"] in clips]
    missing = [c for c in order if c not in used]
    if missing:
        p.append("Chưa dùng clip: " + ", ".join(f"`{c}`" for c in missing) + ". Mỗi clip phải có ít nhất một "
                 "câu chuyện; video nối các clip theo thứ tự.")
    idx = [order.index(c) for c in used]
    if any(b < a for a, b in zip(idx, idx[1:])):
        p.append("Các câu chuyện phải theo đúng thứ tự clip: hết câu chuyện của `" + order[0] + "` rồi mới tới clip sau "
                 "(đang: " + " → ".join(f"`{c}`" for c in used) + ").")

    total = duration(timeline(plan))
    if max_sec and total > max_sec + 0.5:
        p.append(f"Video sẽ dài {_n(total)} giây, vượt giới hạn {max_sec:.0f} giây. Bỏ bớt đoạn chết hoặc câu chuyện "
                 "yếu nhất.")
    return p


def validate(path: Path, clips: dict[str, float], lang, max_sec: float | None, need_voice: bool,
             music: set[str] | None = None) -> tuple[dict | None, list[str]]:
    try:
        plan = load_plan(path)
    except PlanError as e:
        return None, [str(e)]
    probs = schema_problems(plan)
    if probs:
        return plan, ["Sai định dạng (schemas/plan.schema.json):"] + probs
    return plan, check_plan(plan, clips, lang, max_sec, need_voice, music)
