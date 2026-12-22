"""Đọc settings.yaml và các đường dẫn gốc của dự án."""
from __future__ import annotations

import copy
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
LANG_DIR = ROOT / "languages"
SCHEMA_DIR = ROOT / "schemas"
FONT_DIR = ROOT / "assets" / "fonts"
BGM_DIR = ROOT / "assets" / "bgm"
TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"
STYLE_FILE = ROOT / "STYLE.md"
VOICE_DIR = ROOT / "voices"

DEFAULTS: dict = {
    "jobs_dir": "jobs",
    "max_sec": 180,
    "agy": {
        "command": "agy",
        "model": "",
        "print_timeout": "40m",
        "run_timeout_sec": 2700,
        "skip_permissions": True,
        "retries": 3,
        "extra_args": [],
    },
    "tts": {
        "model": "k2-fsa/OmniVoice",
        "device": "cuda:0",
        "dtype": "auto",
        "num_step": 32,
        "fill_ratio": 0.95,
        "attn_implementation": "sdpa",
    },
    "asr": {"enabled": True, "model": "openai/whisper-large-v3-turbo", "device": ""},
    "render": {"encoder": "libx264", "preset": "fast", "crf": 18, "bitrate": "12M"},
    "audio": {"source_gain_db": 0, "duck_db": -14, "voice_gain_db": 0, "music_db": -14, "music_duck_db": -8,
              "loudness_lufs": -14},
}


def _merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for key, val in (over or {}).items():
        if isinstance(val, dict) and isinstance(out.get(key), dict):
            out[key] = _merge(out[key], val)
        else:
            out[key] = val
    return out


def load_settings(path: Path | None = None) -> dict:
    path = path or ROOT / "settings.yaml"
    data = {}
    if path.exists():
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    settings = _merge(DEFAULTS, data)
    jobs = Path(settings["jobs_dir"])
    settings["jobs_dir"] = str(jobs if jobs.is_absolute() else ROOT / jobs)
    return settings
