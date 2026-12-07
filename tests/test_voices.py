import shutil

import pytest

import shortsforge.lang as lang_mod
import shortsforge.voices as voices_mod
from shortsforge.config import LANG_DIR


@pytest.fixture
def tmp_langs(tmp_path, monkeypatch):
    d = tmp_path / "languages"
    shutil.copytree(LANG_DIR, d)
    monkeypatch.setattr(lang_mod, "LANG_DIR", d)
    monkeypatch.setattr(voices_mod, "LANG_DIR", d)
    monkeypatch.setattr(lang_mod, "ROOT", tmp_path)
    return d


def test_create_new_voice_appends_to_yaml(tmp_langs, tmp_path, settings):
    ref = tmp_path / "ref.wav"
    ref.write_bytes(b"x")
    out = voices_mod.create_voice("ko", "ko_nu_tre", "Nữ trẻ (ko)", ref, "", settings)
    assert out.exists() and out == tmp_path / "voices/ko/ko_nu_tre.pt"
    text = (tmp_langs / "ko.yaml").read_text(encoding="utf-8")
    assert "ko_nu_tre" in text and "# đếm khối chữ Hangul" in text  # giữ nguyên chú thích
    assert any(v["id"] == "ko_nu_tre" for v in lang_mod.load_lang("ko").voices)
    voices_mod.create_voice("ko", "ko_nu_tre", "Nữ trẻ (ko)", ref, None, settings)  # tạo lại không nhân đôi
    assert (tmp_langs / "ko.yaml").read_text(encoding="utf-8").count("ko_nu_tre,") == 1


def test_builtin_voice_is_designed_once_then_reused(tmp_langs, tmp_path, settings):
    from shortsforge.tts import FakeEngine, ensure_voice

    lang = lang_mod.load_lang("vi")
    p = ensure_voice(lang, "vi_nu", settings)
    assert p.exists() and p.with_suffix(".ref.wav").exists()
    assert FakeEngine.designed == ["female, young adult, moderate pitch"]
    ensure_voice(lang, "vi_nu", settings)
    assert len(FakeEngine.designed) == 1  # đã khoá giọng: không tạo lại


def test_create_designed_voice_and_change_design(tmp_langs, tmp_path, settings):
    from shortsforge.tts import FakeEngine

    voices_mod.create_designed_voice("ko", "ko_ba", "Bà (ko)", "Female, Elderly, low pitch", settings)
    v = next(v for v in lang_mod.load_lang("ko").voices if v["id"] == "ko_ba")
    assert v["design"] == "female, elderly, low pitch"
    voices_mod.create_designed_voice("ko", "ko_ba", "Bà (ko)", "female, elderly, high pitch", settings)
    text = (tmp_langs / "ko.yaml").read_text(encoding="utf-8")
    assert text.count("id: ko_ba,") == 1 and "elderly, high pitch" in text
    assert FakeEngine.designed[-1] == "female, elderly, high pitch"  # đổi mô tả thì tạo lại


def test_bad_design_rejected(tmp_langs, settings):
    from shortsforge.tts import TTSError

    with pytest.raises(TTSError):
        voices_mod.create_designed_voice("vi", "vi_x", "x", "male, giọng ấm", settings)
    with pytest.raises(TTSError):
        voices_mod.create_designed_voice("vi", "vi_x", "x", "male, female", settings)


def test_bad_voice_id_rejected(tmp_langs, tmp_path, settings):
    ref = tmp_path / "ref.wav"
    ref.write_bytes(b"x")
    with pytest.raises(ValueError):
        voices_mod.create_voice("vi", "Giọng Nam!", "x", ref, None, settings)


def test_force_attention_switches_flex_to_sdpa():
    from types import SimpleNamespace

    from shortsforge.tts import force_attention

    class Part:
        def __init__(self, impl):
            self.config = SimpleNamespace(_attn_implementation=impl)

        def set_attn_implementation(self, impl):
            self.config._attn_implementation = impl

    model = Part("sdpa")
    model.llm = Part("omnivoice_flex_attention")
    force_attention(model, "sdpa")
    assert model.llm.config._attn_implementation == "sdpa"
    assert model.config._attn_implementation == "sdpa"


def test_engine_disables_hub_kernels(monkeypatch, settings):
    """transformers không được tải kernel cần triton khi nạp OmniVoice."""
    import os
    import sys
    import types

    from shortsforge import tts

    seen = {}

    class FakeOmni:
        @classmethod
        def from_pretrained(cls, model_id, **kw):
            seen.update(kw, env=os.environ.get("USE_HUB_KERNELS"))
            return types.SimpleNamespace()

    fake_torch = types.SimpleNamespace(cuda=types.SimpleNamespace(is_available=lambda: False), float32="f32")
    monkeypatch.setitem(sys.modules, "torch", fake_torch)
    monkeypatch.setitem(sys.modules, "omnivoice", types.SimpleNamespace(OmniVoice=FakeOmni))
    monkeypatch.delenv("USE_HUB_KERNELS", raising=False)
    cfg = dict(settings, tts=dict(settings["tts"], device="cpu"))
    tts.OmniVoiceEngine(cfg)._model("x")
    assert seen["use_kernels"] is False and seen["env"] == "NO"
    assert seen["attn_implementation"] == "sdpa"
