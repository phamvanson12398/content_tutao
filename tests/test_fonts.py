import pytest

import shortsforge.fonts as fonts_mod


def test_download_uses_mirror_and_reports_failure(tmp_path, monkeypatch):
    monkeypatch.setattr(fonts_mod, "FONT_DIR", tmp_path)
    tried = []

    def fake_fetch(url, dest):
        tried.append(url)
        if url.startswith(fonts_mod.MIRRORS[0]):
            raise OSError("bị chặn")
        dest.write_bytes(b"x" * 20000)

    monkeypatch.setattr(fonts_mod, "_fetch", fake_fetch)
    logs = []
    assert fonts_mod.download_fonts(["Anton-Regular.ttf"], log=logs.append) == []
    assert (tmp_path / "Anton-Regular.ttf").exists() and len(tried) == 2
    assert all(m.isascii() for m in logs)  # in được cả trên console Windows cũ

    monkeypatch.setattr(fonts_mod, "_fetch", lambda u, d: (_ for _ in ()).throw(OSError("mất mạng")))
    assert fonts_mod.download_fonts(["BeVietnamPro-Bold.ttf"], log=logs.append) == ["BeVietnamPro-Bold.ttf"]


def test_create_job_downloads_missing_font(tmp_path, monkeypatch, clip):
    from shortsforge import jobs

    fdir = tmp_path / "fonts"
    monkeypatch.setattr(fonts_mod, "FONT_DIR", fdir)
    monkeypatch.setattr(jobs, "FONT_DIR", fdir)
    monkeypatch.setattr(fonts_mod, "_fetch", lambda u, d: d.write_bytes(b"x" * 20000))
    job = jobs.create_job(tmp_path / "jobs", [clip], "vi")
    assert (job.path / "fonts" / "BeVietnamPro-Black.ttf").exists()

    monkeypatch.setattr(fonts_mod, "_fetch", lambda u, d: (_ for _ in ()).throw(OSError("mất mạng")))
    with pytest.raises(FileNotFoundError, match="Thiếu font"):
        jobs.create_job(tmp_path / "jobs", [clip], "ko")
