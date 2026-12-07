"""Gọi agy CLI (Antigravity) ở chế độ không tương tác.

agy -p có lỗi đã được báo: khi chạy qua subprocess (không có TTY) nó có thể không in gì hoặc bị
treo. Vì vậy agy luôn chạy trong một pseudo-terminal (ConPTY trên Windows qua pywinpty, pty trên
Linux/Mac). Kết quả được đọc từ file agy ghi ra, không dựa vào stdout.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Callable

_ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b\][^\x07]*\x07|\r")
AUTH_HINTS = ("authentication required", "sign in", "login required")


class AgyError(RuntimeError):
    pass


def resolve_command(command: str) -> list[str]:
    found = shutil.which(command) or (command if Path(command).exists() else None)
    if not found:
        raise AgyError(
            f"Không tìm thấy agy ('{command}'). Cài Antigravity CLI, mở cửa sổ dòng lệnh mới và gõ "
            "'agy --version' để kiểm tra, hoặc ghi đường dẫn đầy đủ vào settings.yaml → agy.command.")
    if sys.platform == "win32" and Path(found).suffix.lower() in (".cmd", ".bat"):
        return ["cmd.exe", "/c", found]
    return [found]


def agy_version(settings: dict) -> str:
    cmd = resolve_command(settings["agy"]["command"]) + ["--version"]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30,
                              encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired as e:
        raise AgyError("agy --version không trả lời sau 30 giây.") from e
    return (proc.stdout or proc.stderr).strip()


def build_command(settings: dict, prompt: str, add_dirs: list[Path] | None = None) -> list[str]:
    cfg = settings["agy"]
    cmd = resolve_command(cfg["command"]) + ["-p", prompt, "--print-timeout", str(cfg["print_timeout"])]
    if cfg.get("model"):
        cmd += ["--model", cfg["model"]]
    if cfg.get("skip_permissions"):
        cmd.append("--dangerously-skip-permissions")
    for d in add_dirs or []:
        cmd += ["--add-dir", str(d)]
    cmd += [str(a) for a in cfg.get("extra_args") or []]
    return cmd


def _clean(text: str) -> str:
    return _ANSI.sub("", text)


def _run_winpty(cmd, cwd, timeout, sink) -> int:
    from winpty import PtyProcess  # pywinpty

    proc = PtyProcess.spawn(cmd, cwd=str(cwd), dimensions=(60, 220))

    def reader():
        while True:
            try:
                data = proc.read(4096)
            except EOFError:
                break
            except Exception:
                break
            if data:
                sink(data)

    t = threading.Thread(target=reader, daemon=True)
    t.start()
    deadline = time.monotonic() + timeout
    while proc.isalive():
        if time.monotonic() > deadline:
            proc.terminate(force=True)
            raise AgyError(f"agy chạy quá {timeout} giây và đã bị dừng.")
        time.sleep(0.5)
    t.join(timeout=5)
    return proc.exitstatus if proc.exitstatus is not None else 0


def _run_posix_pty(cmd, cwd, timeout, sink) -> int:
    import pty
    import signal

    master, slave = pty.openpty()
    proc = subprocess.Popen(cmd, cwd=str(cwd), stdin=slave, stdout=slave, stderr=slave,
                            close_fds=True, start_new_session=True)
    os.close(slave)

    def reader():
        while True:
            try:
                data = os.read(master, 4096)
            except OSError:
                break
            if not data:
                break
            sink(data.decode("utf-8", errors="replace"))

    t = threading.Thread(target=reader, daemon=True)
    t.start()
    try:
        code = proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired as e:
        os.killpg(proc.pid, signal.SIGKILL)
        proc.wait()
        raise AgyError(f"agy chạy quá {timeout} giây và đã bị dừng.") from e
    finally:
        t.join(timeout=5)
        try:
            os.close(master)
        except OSError:
            pass
    return code


def _run_plain(cmd, cwd, timeout, sink) -> int:
    proc = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, timeout=timeout,
                          encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
    sink(proc.stdout + proc.stderr)
    return proc.returncode


def run_agy(settings: dict, prompt: str, cwd: Path, log_file: Path,
            add_dirs: list[Path] | None = None,
            on_output: Callable[[str], None] | None = None) -> int:
    """Chạy một lần `agy -p` trong thư mục cwd, ghi toàn bộ output vào log_file."""
    cmd = build_command(settings, prompt, add_dirs)
    timeout = int(settings["agy"]["run_timeout_sec"])
    tail: list[str] = []

    log_file.parent.mkdir(parents=True, exist_ok=True)
    with open(log_file, "a", encoding="utf-8") as log:
        log.write(f"\n===== {time.strftime('%Y-%m-%d %H:%M:%S')} =====\n$ {' '.join(cmd)}\n")

        def sink(chunk: str):
            chunk = _clean(chunk)
            log.write(chunk)
            log.flush()
            tail.append(chunk)
            del tail[:-50]
            if on_output:
                on_output(chunk)

        if sys.platform == "win32":
            try:
                import winpty  # noqa: F401
                runner = _run_winpty
            except ImportError:
                runner = _run_plain
        else:
            runner = _run_posix_pty
        code = runner(cmd, cwd, timeout, sink)
        log.write(f"\n[exit {code}]\n")

    recent = "".join(tail).lower()
    if any(h in recent for h in AUTH_HINTS) and code != 0:
        raise AgyError("agy chưa đăng nhập. Mở cửa sổ dòng lệnh, gõ 'agy' và đăng nhập Google một lần, rồi chạy lại.")
    return code
