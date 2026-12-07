"""Chọn và kiểm tra bản PyTorch hợp với card NVIDIA của máy.

  python scripts/check_torch.py index    in ra link cài PyTorch hợp với card (không cần torch)
  python scripts/check_torch.py verify   thoát 0 nếu PyTorch đã cài chạy được trên card, 1 nếu phải cài lại

PyTorch bản CUDA 12.8 bỏ hỗ trợ card đời cũ (Maxwell, Pascal như GTX 10xx, cũng như Volta). Card có
compute capability dưới 7.5 phải dùng bản CUDA 12.6. Card RTX 50xx (Blackwell) lại cần bản 12.8.
"""
from __future__ import annotations

import subprocess
import sys

CU126 = "https://download.pytorch.org/whl/cu126"
CU128 = "https://download.pytorch.org/whl/cu128"
OLD_NAMES = ("GTX 9", "GTX 10", "GTX 16", "TITAN X", "TITAN XP", "QUADRO P", "TESLA P", "TITAN V", "TESLA V")


def gpu_info() -> tuple[str, float | None]:
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=name,compute_cap", "--format=csv,noheader"],
                             capture_output=True, text=True, timeout=20).stdout.strip().splitlines()
    except (OSError, subprocess.TimeoutExpired):
        return "", None
    if not out:
        return "", None
    parts = [p.strip() for p in out[0].split(",")]
    name = parts[0]
    try:
        return name, float(parts[1])
    except (IndexError, ValueError):
        return name, None


def pick_index() -> str:
    name, cap = gpu_info()
    if cap is not None:
        return CU126 if cap < 7.5 else CU128
    # driver cũ không trả compute_cap: đoán theo tên card
    upper = name.upper()
    if any(k in upper for k in OLD_NAMES):
        return CU126
    if "RTX 50" in upper:
        return CU128
    return CU126  # an toàn cho phần lớn card từ GTX 10xx tới RTX 40xx


def verify() -> int:
    try:
        import torch
    except ImportError:
        print("Chưa cài PyTorch")
        return 1
    if not torch.version.cuda or not torch.cuda.is_available():
        print(f"PyTorch {torch.__version__} không dùng được GPU")
        return 1
    major, minor = torch.cuda.get_device_capability(0)
    archs = torch.cuda.get_arch_list()
    ok = False
    for a in archs:  # ví dụ sm_61, sm_86, sm_120, compute_90
        kind, _, num = a.partition("_")
        digits = "".join(c for c in num if c.isdigit())
        if len(digits) < 2:
            continue
        amaj, amin = int(digits[:-1]), int(digits[-1])
        if kind == "sm" and amaj == major and amin <= minor:
            ok = True
        if kind == "compute" and (amaj, amin) <= (major, minor):
            ok = True  # có PTX để biên dịch lúc chạy
    name = torch.cuda.get_device_name(0)
    print(f"{name} (sm_{major}{minor}), PyTorch {torch.__version__}: {'OK' if ok else 'KHONG HO TRO'}")
    return 0 if ok else 1


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "verify"
    if cmd == "index":
        print(pick_index())
        sys.exit(0)
    sys.exit(verify())
