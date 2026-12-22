"""Lồng tiếng bằng OmniVoice.

Giọng tạo từ mô tả (voice design, không cần file mẫu). Mô tả được "khoá" một lần: đọc câu mẫu rồi lưu thành
giọng mẫu (.pt), nên mọi câu sau đều cùng một người đọc. Giọng đã khoá lưu ở voices/designs/ và dùng lại.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Callable

import numpy as np
import soundfile as sf

from .config import VOICE_DIR
from .lang import Lang, spoken_text

SR = 24000  # OmniVoice xuất 24 kHz

# transformers 5.x tự tải "hub kernels" (liger-kernels) cần triton, không có bản cho Windows. Tắt đi.
os.environ.setdefault("USE_HUB_KERNELS", "NO")

DESIGN_GROUPS = {
    "Giới tính": ["male", "female"],
    "Tuổi": ["child", "teenager", "young adult", "middle-aged", "elderly"],
    "Cao độ": ["very low pitch", "low pitch", "moderate pitch", "high pitch", "very high pitch"],
    "Kiểu": ["whisper"],
    "Giọng vùng (tiếng Anh)": ["american accent", "british accent", "australian accent", "canadian accent",
                               "indian accent", "chinese accent", "korean accent", "japanese accent",
                               "portuguese accent", "russian accent"],
}


class VoiceError(RuntimeError):
    pass


def normalize_design(design: str) -> str:
    """'Male , Low pitch' -> 'male, low pitch'. Báo lỗi nếu có từ OmniVoice không hiểu."""
    items = [x.strip().lower() for x in design.replace("，", ",").split(",") if x.strip()]
    if not items:
        raise VoiceError("Mô tả giọng đang trống.")
    valid = {w: g for g, words in DESIGN_GROUPS.items() for w in words}
    bad = [x for x in items if x not in valid]
    if bad:
        raise VoiceError(f"Mô tả giọng có từ không hỗ trợ: {', '.join(bad)}. Chỉ dùng: "
                         + "; ".join(", ".join(w) for w in DESIGN_GROUPS.values()))
    groups = [valid[x] for x in items]
    dup = sorted({g for g in groups if groups.count(g) > 1})
    if dup:
        raise VoiceError(f"Mô tả giọng chọn nhiều hơn một giá trị cho: {', '.join(dup)}.")
    return ", ".join(items)


def trim_silence(audio: np.ndarray, sr: int = SR, thresh_db: float = -42.0, pad_ms: int = 40) -> np.ndarray:
    win = max(1, sr // 100)
    n = audio.size // win
    if n == 0:
        return audio
    rms = np.sqrt(np.mean(audio[: n * win].reshape(n, win).astype(np.float64) ** 2, axis=1) + 1e-12)
    loud = np.where(20 * np.log10(rms) > thresh_db)[0]
    if loud.size == 0:
        return audio
    pad = int(sr * pad_ms / 1000)
    return audio[max(0, loud[0] * win - pad): min(audio.size, (loud[-1] + 1) * win + pad)]


def _dtype(torch, cfg: dict):
    """float16 cho RTX trở lên; GTX 10xx (compute < 7) tính float16 rất chậm nên dùng float32."""
    name = str(cfg.get("dtype", "auto"))
    if name != "auto":
        return getattr(torch, name)
    dev = str(cfg.get("device", "cuda:0"))
    if dev.startswith("cuda") and torch.cuda.is_available():
        major, _ = torch.cuda.get_device_capability(int(dev.split(":")[1]) if ":" in dev else 0)
        return torch.float16 if major >= 7 else torch.float32
    return torch.float32


class OmniVoiceEngine:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.models: dict[str, object] = {}
        self.prompts: dict[str, object] = {}

    def model(self, model_id: str):
        if model_id in self.models:
            return self.models[model_id]
        try:
            import torch
            from omnivoice import OmniVoice
        except ImportError as e:
            raise VoiceError("Chưa cài OmniVoice. Chạy lại ShortsForge.bat.") from e
        if self.cfg["device"].startswith("cuda") and not torch.cuda.is_available():
            raise VoiceError("PyTorch không thấy GPU NVIDIA. Cập nhật driver hoặc chạy lại ShortsForge.bat.")
        os.environ["USE_HUB_KERNELS"] = "NO"
        attn = self.cfg.get("attn_implementation", "sdpa")
        kw = {"device_map": self.cfg["device"], "dtype": _dtype(torch, self.cfg)}
        model = None
        for extra in ({"attn_implementation": attn, "use_kernels": False}, {"use_kernels": False}, {}):
            try:
                model = OmniVoice.from_pretrained(model_id, **extra, **kw)
                break
            except (TypeError, ValueError):
                if not extra:
                    raise
        # flex_attention (bật sẵn cho lúc huấn luyện) cần triton: đổi sang sdpa để đọc
        for part in (getattr(model, "llm", None), model):
            conf = getattr(part, "config", None)
            if part is not None and "flex" in str(getattr(conf, "_attn_implementation", "") or "") \
                    and hasattr(part, "set_attn_implementation"):
                part.set_attn_implementation(attn)
        self.models[model_id] = model
        return model

    def design(self, text: str, instruct: str, model_id: str, language: str, seed: int = 0) -> np.ndarray:
        import torch
        torch.manual_seed(seed)
        audio = self.model(model_id).generate(text=text, instruct=instruct, language=language,
                                              num_step=int(self.cfg["num_step"]))
        return np.asarray(audio[0], dtype=np.float32)

    def make_prompt(self, ref_wav: Path, ref_text: str, out: Path, model_id: str) -> None:
        prompt = self.model(model_id).create_voice_clone_prompt(ref_audio=str(ref_wav), ref_text=ref_text)
        prompt.save(str(out))
        self.prompts.pop(str(out), None)

    def say(self, text: str, voice: Path, model_id: str, language: str, duration: float | None) -> np.ndarray:
        if str(voice) not in self.prompts:
            from omnivoice import VoiceClonePrompt
            self.prompts[str(voice)] = VoiceClonePrompt.load(str(voice))
        kw = {"text": text, "voice_clone_prompt": self.prompts[str(voice)], "language": language,
              "num_step": int(self.cfg["num_step"])}
        if duration:
            kw["duration"] = float(duration)
        return np.asarray(self.model(model_id).generate(**kw)[0], dtype=np.float32)


class FakeEngine:
    """Tiếng ù thay giọng thật, để test khi không có GPU (SHORTSFORGE_FAKE_TTS=1)."""

    calls: list = []

    def design(self, text, instruct, model_id, language, seed=0):
        FakeEngine.calls.append(("design", instruct))
        return self.say(text, Path("."), model_id, language, None)

    def make_prompt(self, ref_wav, ref_text, out, model_id):
        out.write_bytes(b"fake")

    def say(self, text, voice, model_id, language, duration):
        FakeEngine.calls.append(("say", text))
        dur = duration or max(0.6, len(text) * 0.06)
        t = np.arange(int(SR * dur)) / SR
        return (0.25 * np.sin(2 * np.pi * 180 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 3 * t))).astype(np.float32)


_ENGINE = None


def engine(settings: dict):
    global _ENGINE
    if os.environ.get("SHORTSFORGE_FAKE_TTS") == "1":
        return FakeEngine()
    if _ENGINE is None:
        _ENGINE = OmniVoiceEngine(settings["tts"])
    return _ENGINE


def model_id(lang: Lang, settings: dict) -> str:
    return lang.tts_model or settings["tts"]["model"]


def locked_voice(lang: Lang, design: str, settings: dict, seed: int = 0) -> Path:
    """Giọng mẫu (.pt) của một mô tả giọng; tạo một lần rồi dùng lại."""
    design = normalize_design(design)
    mid = model_id(lang, settings)
    key = hashlib.sha1(f"{lang.code}|{design}|{seed}|{mid}".encode()).hexdigest()[:12]
    out = VOICE_DIR / "designs" / f"{lang.code}_{key}.pt"
    if out.exists():
        return out
    out.parent.mkdir(parents=True, exist_ok=True)
    eng = engine(settings)
    ref = out.with_suffix(".wav")
    sf.write(ref, trim_silence(eng.design(lang.sample_text, design, mid, lang.code, seed)), SR)
    eng.make_prompt(ref, lang.sample_text, out, mid)
    (out.with_suffix(".txt")).write_text(f"{design}\n{mid}\n", encoding="utf-8")
    return out


def synth(lines: list[dict], voice: Path, lang: Lang, settings: dict, cache_dir: Path,
          progress: Callable[[int, int, str], None] | None = None) -> dict[int, Path]:
    """Đọc từng câu (ép độ dài vừa ô thời gian). Câu đã đọc rồi (cùng chữ, cùng ô, cùng giọng) thì dùng lại."""
    eng = engine(settings)
    mid = model_id(lang, settings)
    fill = float(settings["tts"]["fill_ratio"])
    cache_dir.mkdir(parents=True, exist_ok=True)
    out = {}
    for i, line in enumerate(lines, 1):
        text = spoken_text(line["text"])
        slot = line["t"][1] - line["t"][0]
        key = hashlib.sha1(f"{text}|{slot * fill:.2f}|{voice.name}|{mid}".encode()).hexdigest()[:16]
        wav = cache_dir / f"{key}.wav"
        if progress:
            progress(i, len(lines), text)
        if not wav.exists():
            audio = trim_silence(eng.say(text, voice, mid, lang.code, slot * fill))
            peak = float(np.max(np.abs(audio))) if audio.size else 0.0
            if peak > 0.98:
                audio = audio * (0.98 / peak)
            sf.write(wav, audio, SR)
        out[line["id"]] = wav
    return out
