"""Nghe tiếng gốc của clip (Whisper) và ghi lời thoại kèm mốc giây vào work/transcripts/<clip>.txt.

agy dùng file này để biết người trong clip nói gì, nói lúc nào, rồi đặt ô chat đúng lúc.
Chỉ là tài liệu tham khảo: lỗi ở đây không làm hỏng job.
"""
from __future__ import annotations

import gc
import subprocess
from pathlib import Path
from typing import Callable

import numpy as np

from .media import probe

SR = 16000


def _audio(clip: Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(clip), "-vn", "-ac", "1", "-ar", str(SR),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def _format(chunks: list[dict]) -> str:
    lines = []
    for c in chunks:
        a, b = c.get("timestamp") or (None, None)
        text = (c.get("text") or "").strip()
        if not text or a is None:
            continue
        lines.append(f"[{a:6.2f} – {(b if b is not None else a):6.2f}] {text}")
    return "\n".join(lines) + "\n"


def transcribe_clips(job, settings: dict, log: Callable[[str], None] = print) -> list[Path]:
    cfg = settings.get("asr") or {}
    if not cfg.get("enabled", True):
        return []
    out_dir = job.path / "work" / "transcripts"
    todo = []
    for name in job.config.clips:
        clip = job.path / "input" / name
        dst = out_dir / (Path(name).stem + ".txt")
        if dst.exists():
            continue
        try:
            if probe(clip)["has_audio"]:
                todo.append((clip, dst))
        except Exception:
            continue
    if not todo:
        return []
    try:
        import torch
        from transformers import pipeline
    except Exception as e:  # noqa: BLE001
        log(f"Bỏ qua nghe lời thoại (thiếu thư viện: {e})")
        return []
    device = cfg.get("device") or settings["tts"].get("device", "cuda:0")
    if str(device).startswith("cuda") and not torch.cuda.is_available():
        device = "cpu"
    dtype = torch.float16 if str(device).startswith("cuda") and torch.cuda.get_device_capability()[0] >= 7 \
        else torch.float32
    model_id = cfg.get("model", "openai/whisper-large-v3-turbo")
    log(f"Đang nghe lời thoại trong clip ({model_id})…")
    done = []
    asr = None
    try:
        asr = pipeline("automatic-speech-recognition", model=model_id, device=device, torch_dtype=dtype)
        for clip, dst in todo:
            try:
                res = asr({"raw": _audio(clip), "sampling_rate": SR}, return_timestamps=True,
                          chunk_length_s=30, batch_size=4)
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_text(_format(res.get("chunks") or []), encoding="utf-8")
                done.append(dst)
                log(f"Lời thoại {clip.name}: {len(res.get('chunks') or [])} câu")
            except Exception as e:  # noqa: BLE001
                log(f"Không nghe được lời thoại {clip.name}: {e}")
    except Exception as e:  # noqa: BLE001
        log(f"Bỏ qua nghe lời thoại: {e}")
    finally:
        del asr
        gc.collect()
        try:
            torch.cuda.empty_cache()
        except Exception:  # noqa: BLE001
            pass
    return done
