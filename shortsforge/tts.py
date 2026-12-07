"""Lồng tiếng bằng OmniVoice: đọc từng câu, ép độ dài khớp ô thời gian."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Callable

import numpy as np
import soundfile as sf

from .lang import Lang, spoken_text

SR = 24000  # OmniVoice xuất 24 kHz

# transformers 5.x tự tải "hub kernels" (như liger-kernels) khi nạp model. Các kernel này cần triton,
# không có bản cho Windows, nên báo "No module named 'triton'". Chỉ đọc thì không cần chúng.
os.environ.setdefault("USE_HUB_KERNELS", "NO")


class TTSError(RuntimeError):
    pass


def trim_silence(audio: np.ndarray, sr: int = SR, thresh_db: float = -42.0, pad_ms: int = 40) -> np.ndarray:
    """Cắt khoảng lặng ở đầu và cuối câu."""
    if audio.size == 0:
        return audio
    win = max(1, sr // 100)  # 10 ms
    n = audio.size // win
    if n == 0:
        return audio
    frames = audio[: n * win].reshape(n, win)
    rms = np.sqrt(np.mean(frames.astype(np.float64) ** 2, axis=1) + 1e-12)
    loud = np.where(20 * np.log10(rms) > thresh_db)[0]
    if loud.size == 0:
        return audio
    pad = int(sr * pad_ms / 1000)
    start = max(0, loud[0] * win - pad)
    end = min(audio.size, (loud[-1] + 1) * win + pad)
    return audio[start:end]


def pick_dtype(torch, cfg: dict):
    """float16 cho card từ RTX 20xx trở lên. Card đời cũ (GTX 10xx, compute < 7.0) tính float16 rất chậm
    nên dùng float32."""
    name = str(cfg.get("dtype", "auto"))
    if name != "auto":
        return getattr(torch, name)
    dev = str(cfg.get("device", "cuda:0"))
    if dev.startswith("cuda") and torch.cuda.is_available():
        idx = int(dev.split(":")[1]) if ":" in dev else 0
        major, _ = torch.cuda.get_device_capability(idx)
        return torch.float16 if major >= 7 else torch.float32
    return torch.float32


def force_attention(model, attn: str = "sdpa") -> None:
    """Không dùng flex_attention khi đọc.

    Cấu hình của OmniVoice có thể bật flex_attention (dành cho lúc huấn luyện). Chế độ này cần thư viện
    triton, mà triton không có bản chính thức cho Windows, nên sẽ báo "No module named 'triton'".
    Khi chỉ đọc thì sdpa (có sẵn trong PyTorch) cho kết quả như nhau.
    """
    if attn == "flex_attention":
        return
    for part in (getattr(model, "llm", None), model):
        cfg = getattr(part, "config", None)
        current = str(getattr(cfg, "_attn_implementation", "") or "")
        if part is not None and "flex" in current and hasattr(part, "set_attn_implementation"):
            part.set_attn_implementation(attn)


class OmniVoiceEngine:
    """Nạp model một lần, dùng lại cho mọi câu."""

    def __init__(self, settings: dict):
        self.cfg = settings["tts"]
        self._models: dict[str, object] = {}
        self._prompts: dict[str, object] = {}

    def _model(self, model_id: str):
        if model_id not in self._models:
            try:
                import torch
                from omnivoice import OmniVoice
            except ImportError as e:
                raise TTSError("Chưa cài OmniVoice. Chạy lại ShortsForge.bat.") from e
            if self.cfg["device"].startswith("cuda") and not torch.cuda.is_available():
                raise TTSError("PyTorch không thấy GPU NVIDIA. Kiểm tra driver, hoặc cài lại torch bản CUDA "
                               "(chạy lại ShortsForge.bat).")
            attn = self.cfg.get("attn_implementation", "sdpa")
            os.environ["USE_HUB_KERNELS"] = "NO"
            kwargs = {"device_map": self.cfg["device"], "dtype": pick_dtype(torch, self.cfg)}
            attempts = [{"attn_implementation": attn, "use_kernels": False}, {"use_kernels": False}, {}]
            for i, extra in enumerate(attempts):
                try:
                    model = OmniVoice.from_pretrained(model_id, **extra, **kwargs)
                    break
                except (TypeError, ValueError):
                    if i == len(attempts) - 1:
                        raise
            force_attention(model, attn)
            self._models[model_id] = model
        return self._models[model_id]

    def _prompt(self, path: Path):
        key = str(path)
        if key not in self._prompts:
            if not path.exists():
                raise TTSError(f"Chưa có giọng mẫu {path}. Tạo bằng: tab Tạo giọng đọc trong giao diện")
            from omnivoice import VoiceClonePrompt
            self._prompts[key] = VoiceClonePrompt.load(str(path))
        return self._prompts[key]

    def say(self, text: str, voice_path: Path, model_id: str, duration: float | None = None) -> np.ndarray:
        model = self._model(model_id)
        kwargs = {"text": text, "voice_clone_prompt": self._prompt(voice_path),
                  "num_step": int(self.cfg["num_step"])}
        if duration:
            kwargs["duration"] = float(duration)
        audio = model.generate(**kwargs)
        return np.asarray(audio[0], dtype=np.float32)

    def make_prompt(self, ref_audio: Path, ref_text: str | None, out: Path, model_id: str) -> Path:
        model = self._model(model_id)
        prompt = model.create_voice_clone_prompt(ref_audio=str(ref_audio), ref_text=ref_text)
        out.parent.mkdir(parents=True, exist_ok=True)
        prompt.save(str(out))
        return out


class FakeEngine:
    """Giọng giả (tiếng ù) để test khi không có GPU. Bật bằng biến môi trường SHORTSFORGE_FAKE_TTS=1."""

    def say(self, text: str, voice_path: Path, model_id: str, duration: float | None = None) -> np.ndarray:
        dur = duration or max(0.6, len(text) * 0.06)
        t = np.arange(int(SR * dur)) / SR
        tone = 0.25 * np.sin(2 * np.pi * 180 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 3 * t))
        return np.concatenate([np.zeros(int(SR * 0.05)), tone, np.zeros(int(SR * 0.05))]).astype(np.float32)

    def make_prompt(self, ref_audio: Path, ref_text: str | None, out: Path, model_id: str) -> Path:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(b"fake-voice-prompt")
        return out


_ENGINE = None


def get_engine(settings: dict):
    global _ENGINE
    if os.environ.get("SHORTSFORGE_FAKE_TTS") == "1":
        return FakeEngine()
    if _ENGINE is None:
        _ENGINE = OmniVoiceEngine(settings)
    return _ENGINE


def model_for(lang: Lang, settings: dict) -> str:
    return lang.tts_model or settings["tts"]["model"]


def synth_lines(job, script: dict, settings: dict, only_ids: set[int] | None = None,
                progress: Callable[[int, int, str], None] | None = None) -> dict[int, float]:
    """Đọc các câu có voice=true. Trả về {id: độ dài giây}."""
    lang = job.lang
    engine = get_engine(settings)
    voice_path = lang.voice_path(job.config.voice_id)
    model_id = model_for(lang, settings)
    fill = float(settings["tts"]["fill_ratio"])
    job.tts_dir.mkdir(exist_ok=True)

    todo = [l for l in script["lines"] if l.get("voice", True) and (only_ids is None or l["id"] in only_ids)]
    lengths: dict[int, float] = {}
    for i, line in enumerate(todo, 1):
        text = spoken_text(line["text"])
        slot = line["t"][1] - line["t"][0]
        if progress:
            progress(i, len(todo), text)
        audio = engine.say(text, voice_path, model_id, duration=slot * fill)
        audio = trim_silence(audio)
        peak = float(np.max(np.abs(audio))) if audio.size else 0.0
        if peak > 0.98:
            audio = audio * (0.98 / peak)
        sf.write(job.tts_dir / f"{line['id']:03d}.wav", audio, SR)
        lengths[line["id"]] = audio.size / SR
        job.log(f"TTS câu {line['id']}: ô {slot:.2f}s, đọc {lengths[line['id']]:.2f}s")
    return lengths


def preview_voice(lang: Lang, voice_id: str | None, settings: dict, out: Path) -> Path:
    engine = get_engine(settings)
    audio = engine.say(lang.sample_text, lang.voice_path(voice_id), model_for(lang, settings))
    sf.write(out, trim_silence(audio), SR)
    return out
