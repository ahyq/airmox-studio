#!/usr/bin/env python3
"""Check the host environment before running training."""
from __future__ import annotations

import os
import platform
import shutil
import sys
from pathlib import Path


def main() -> int:
    print("Airmox Studio environment report")
    print("-" * 38)
    print(f"Python: {sys.version.split()[0]}")
    print(f"Platform: {platform.platform()}")
    try:
        import fastapi
        print(f"FastAPI: {fastapi.__version__}")
    except Exception as exc:
        print(f"FastAPI: MISSING ({exc})")
    try:
        import torch
        print(f"PyTorch: {torch.__version__}")
        print(f"CUDA available: {torch.cuda.is_available()}")
        if torch.cuda.is_available():
            print(f"CUDA device: {torch.cuda.get_device_name(0)}")
        mps = bool(hasattr(torch.backends, "mps") and torch.backends.mps.is_available())
        print(f"Apple MPS available: {mps}")
    except Exception as exc:
        print(f"PyTorch: MISSING ({exc})")
    for folder in (Path("data"), Path("checkpoints"), Path("uploads")):
        folder.mkdir(parents=True, exist_ok=True)
        usage = shutil.disk_usage(folder)
        print(f"{folder}: free {usage.free / (1024**3):.2f} GiB")
    try:
        import psutil  # optional
        memory = psutil.virtual_memory()
        print(f"RAM: {memory.available / (1024**3):.2f} GiB available / {memory.total / (1024**3):.2f} GiB total")
    except ImportError:
        print("RAM: install psutil for a host RAM summary (optional)")
    print(f"AIRM0X_DEFAULT_DEVICE: {os.getenv('AIRM0X_DEFAULT_DEVICE', 'auto')}")
    print("Note: this script reports hardware facts; it does not predict training throughput.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
