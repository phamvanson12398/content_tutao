"""Dựng tiếng của video: tiếng gốc theo từng cảnh (tắt khi dừng hình / chiếu chậm), lời đọc đặt đúng mốc,
tiếng gốc tự hạ khi có lời đọc."""
from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf

from .media import probe
from .plan import Shot

SR = 48000


def decode(path: Path) -> np.ndarray:
    """Toàn bộ tiếng của file thành mảng (n, 2) float32, 48 kHz."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "2", "-ar", str(SR),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def _db(x: float) -> float:
    return float(10 ** (x / 20))


def duck_gain(voice: np.ndarray, duck_db: float, attack: float = 0.06, release: float = 0.35) -> np.ndarray:
    """Hệ số nhân cho tiếng gốc: hạ xuống duck_db khi có lời đọc, lên lại từ từ khi hết."""
    hop = SR // 100
    n = len(voice) // hop + 1
    env = np.zeros(n, np.float32)
    mono = np.abs(voice).max(axis=1) if voice.ndim > 1 else np.abs(voice)
    for i in range(n):
        seg = mono[i * hop:(i + 1) * hop]
        env[i] = 1.0 if seg.size and seg.max() > 0.01 else 0.0
    target = np.where(env > 0, _db(duck_db), 1.0).astype(np.float32)
    g = np.ones(n, np.float32)
    a_k, r_k = 1 - np.exp(-1 / (attack * 100)), 1 - np.exp(-1 / (release * 100))
    cur = 1.0
    for i in range(n):
        k = a_k if target[i] < cur else r_k
        cur += (target[i] - cur) * k
        g[i] = cur
    return np.interp(np.arange(len(voice)), np.arange(n) * hop, g).astype(np.float32)


def build_audio(shots: list[Shot], clips_dir: Path, voice_wavs: dict[int, Path], lines: list[dict],
                settings: dict, out: Path) -> Path:
    cfg = settings["audio"]
    total = shots[-1].out1
    n = int(round(total * SR))
    src_track = np.zeros((n, 2), np.float32)
    cache: dict[str, np.ndarray | None] = {}
    for sh in shots:
        if sh.hold or sh.speed < 0.999:
            continue  # dừng hình / chiếu chậm: tắt tiếng gốc như video mẫu
        if sh.source not in cache:
            path = clips_dir / sh.source
            cache[sh.source] = decode(path) if probe(path)["has_audio"] else None
        audio = cache[sh.source]
        if audio is None:
            continue
        seg = audio[int(sh.a * SR):int(sh.b * SR)]
        o = int(round(sh.out0 * SR))
        m = min(len(seg), n - o)
        if m <= 0:
            continue
        seg = seg[:m].copy()
        fade = min(m // 2, int(0.02 * SR))  # tránh tiếng "bụp" ở chỗ nối
        if fade:
            ramp = np.linspace(0, 1, fade, dtype=np.float32)[:, None]
            seg[:fade] *= ramp
            seg[-fade:] *= ramp[::-1]
        src_track[o:o + m] += seg

    voice_track = np.zeros((n, 2), np.float32)
    ordered = sorted(lines, key=lambda l: l["t"][0])
    for i, line in enumerate(ordered):
        wav = voice_wavs.get(line["id"])
        if wav is None:
            continue
        v = decode(wav)
        start = int(line["t"][0] * SR)
        limit = int((ordered[i + 1]["t"][0] if i + 1 < len(ordered) else total) * SR)
        v = v[:max(0, min(len(v), limit - start, n - start))]
        if len(v) == 0:
            continue
        fade = min(len(v), int(0.03 * SR))
        v[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)[:, None]
        voice_track[start:start + len(v)] += v

    gain = duck_gain(voice_track, float(cfg["duck_db"]))[:, None]
    mix = src_track * _db(float(cfg["source_gain_db"])) * gain + voice_track * _db(float(cfg["voice_gain_db"]))
    peak = float(np.max(np.abs(mix))) if mix.size else 0.0
    if peak > 0.99:
        mix *= 0.99 / peak
    out.parent.mkdir(parents=True, exist_ok=True)
    sf.write(out, mix, SR)
    return out
