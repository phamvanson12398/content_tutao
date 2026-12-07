"""Ghép lời đọc vào video: tiếng gốc tự hạ khi có lời đọc, nhạc nền, chuẩn hoá âm lượng."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import soundfile as sf

from .config import ROOT
from .media import probe, run
from .tts import SR

FADE_MS = 30


def build_voice_track(job, script: dict) -> Path:
    """Đặt từng câu vào đúng mốc thời gian trên một track mono 24 kHz dài bằng video."""
    total = float(script["duration"])
    track = np.zeros(int(SR * total) + SR, dtype=np.float32)
    voiced = [l for l in script["lines"] if l.get("voice", True)]
    for i, line in enumerate(voiced):
        wav = job.tts_dir / f"{line['id']:03d}.wav"
        if not wav.exists():
            raise FileNotFoundError(f"Thiếu file đọc của câu {line['id']} ({wav.name}).")
        audio, sr = sf.read(wav, dtype="float32")
        if audio.ndim > 1:
            audio = audio.mean(axis=1)
        if sr != SR:
            raise ValueError(f"{wav.name} có tần số {sr}, cần {SR}.")
        start = int(line["t"][0] * SR)
        limit_t = voiced[i + 1]["t"][0] if i + 1 < len(voiced) else total
        max_len = max(0, int(limit_t * SR) - start)
        if audio.size > max_len:  # đọc dài hơn chỗ trống: cắt và fade để không đè câu sau
            audio = audio[:max_len].copy()
            fade = min(audio.size, int(SR * FADE_MS / 1000))
            if fade:
                audio[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)
            job.log(f"Câu {line['id']} đọc dài hơn chỗ trống, đã cắt bớt đuôi.")
        end = min(track.size, start + audio.size)
        track[start:end] += audio[: end - start]
    out = job.out / "voice_track.wav"
    sf.write(out, track[: int(SR * total)], SR)
    return out


def final_mix(job, script: dict, settings: dict) -> Path:
    cfg = settings["mix"]
    video = job.video_novoice
    info = probe(video)
    duration = info["duration"]
    voice = build_voice_track(job, script)

    music = script.get("music") or ({"file": job.config.bgm} if job.config.bgm else None)
    music_path = None
    music_gain = (music or {}).get("gain_db", cfg["bgm_gain_db"])
    if music and music.get("file"):
        p = Path(music["file"])
        music_path = p if p.is_absolute() else (ROOT / p if (ROOT / p).exists() else job.path / p)
        if not music_path.exists():
            job.log(f"Không thấy nhạc nền {music_path}, bỏ qua.")
            music_path = None

    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(video), "-i", str(voice)]
    if not info["has_audio"]:
        cmd += ["-f", "lavfi", "-t", f"{duration:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
        orig = "2:a"
        next_in = 3
    else:
        orig = "0:a"
        next_in = 2
    if music_path:
        cmd += ["-stream_loop", "-1", "-i", str(music_path)]
        music_in = f"{next_in}:a"

    duck = (f"sidechaincompress=threshold={cfg['duck_threshold']}:ratio={cfg['duck_ratio']}"
            f":attack={cfg['duck_attack_ms']}:release={cfg['duck_release_ms']}")
    parts = [
        f"[1:a]aresample=48000,aformat=channel_layouts=stereo,volume={cfg['voice_gain_db']}dB,"
        f"asplit={3 if music_path else 2}[vo][k1]{'[k2]' if music_path else ''}",
        f"[{orig}]aresample=48000,aformat=channel_layouts=stereo[o0]",
        f"[o0][k1]{duck}[orig]",
    ]
    mix_inputs = "[orig][vo]"
    if music_path:
        parts += [f"[{music_in}]aresample=48000,aformat=channel_layouts=stereo,volume={music_gain}dB[m0]",
                  f"[m0][k2]{duck}[m]"]
        mix_inputs += "[m]"
    n = 3 if music_path else 2
    parts.append(f"{mix_inputs}amix=inputs={n}:normalize=0:duration=first,"
                 f"loudnorm=I={cfg['loudness_lufs']}:TP=-1.5:LRA=11,aresample=48000[a]")

    out = job.final
    cmd += ["-filter_complex", ";".join(parts), "-map", "0:v", "-map", "[a]",
            "-c:v", "copy", "-c:a", "aac", "-b:a", str(cfg["audio_bitrate"]),
            "-t", f"{duration:.3f}", "-movflags", "+faststart", str(out)]
    run(cmd, log=job.log_dir / "ffmpeg.log")
    job.log(f"Ghép tiếng xong: {out.name}")
    return out
