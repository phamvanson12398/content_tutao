import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["SHORTSFORGE_FAKE_TTS"] = "1"

from shortsforge.config import FONT_DIR, load_settings  # noqa: E402


@pytest.fixture
def settings(tmp_path):
    s = load_settings()
    s["jobs_dir"] = str(tmp_path / "jobs")
    fake = ROOT / "tests" / "fake_agy.py"
    fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
    s["agy"]["command"] = str(fake)
    s["agy"]["run_timeout_sec"] = 120
    s["asr"]["enabled"] = False
    return s


@pytest.fixture
def clip(tmp_path):
    p = tmp_path / "clip.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=1280x720:r=30:d=8",
                    "-f", "lavfi", "-i", "sine=frequency=300:duration=8", "-c:v", "libx264",
                    "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(p)], check=True)
    return p


@pytest.fixture(autouse=True)
def fonts():
    """Job cần font tồn tại; trong test dùng file giả nếu chưa tải font thật."""
    FONT_DIR.mkdir(parents=True, exist_ok=True)
    created = []
    from shortsforge.lang import list_langs
    for lang in list_langs():
        for role in ("title", "subtitle"):
            f = FONT_DIR / lang.font_file(role)
            if not f.exists():
                f.write_bytes(b"fake" * 5000)  # lớn hơn ngưỡng file hỏng
                created.append(f)
    yield
    for f in created:
        f.unlink(missing_ok=True)


@pytest.fixture(autouse=True)
def voices_in_tmp(tmp_path, monkeypatch):
    """Giọng tạo trong lúc test nằm trong thư mục tạm, không ghi vào voices/ của dự án."""
    import shortsforge.lang as lang_mod
    monkeypatch.setattr(lang_mod, "ROOT", tmp_path)
    from shortsforge.tts import FakeEngine
    FakeEngine.designed.clear()
