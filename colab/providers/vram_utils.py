# -*- coding: utf-8 -*-
"""GPU VRAM Management & Persistent Google Drive Cache Helpers for Colab Worker."""

import gc
import os
from pathlib import Path
from typing import Any, Dict, Optional

DEFAULT_COLAB_DRIVE_MOUNT = "/content/drive/MyDrive/vibe-video-cache"


def resolve_drive_cache_dir() -> Optional[Path]:
    """Auto-detect mounted Google Drive cache directory on Colab (even inside SSH sessions)."""
    configured = os.getenv("COLAB_DRIVE_MOUNT", "").strip()
    candidates = [Path(configured)] if configured else []
    candidates.append(Path(DEFAULT_COLAB_DRIVE_MOUNT))

    for cand in candidates:
        # Parent `/content/drive/MyDrive` must exist (meaning Google Drive is mounted)
        if cand.parent.exists():
            cand.mkdir(parents=True, exist_ok=True)
            return cand
    return None


def configure_drive_hf_cache() -> Optional[Path]:
    """Point HuggingFace & Torch caches to mounted Google Drive when available to avoid re-downloads."""
    drive_dir = resolve_drive_cache_dir()
    if not drive_dir:
        return None
    hf_dir = drive_dir / "hf_cache"
    torch_dir = drive_dir / "torch_cache"
    hf_dir.mkdir(parents=True, exist_ok=True)
    torch_dir.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("HF_HOME", str(hf_dir))
    os.environ.setdefault("TORCH_HOME", str(torch_dir))
    return hf_dir


def get_gpu_info() -> Dict[str, Any]:
    """Return CUDA device name and total/free VRAM in GB."""
    try:
        import torch

        if not torch.cuda.is_available():
            return {"cuda": False, "name": "cpu", "total_gb": 0.0, "free_gb": 0.0}
        free_b, total_b = torch.cuda.mem_get_info()
        return {
            "cuda": True,
            "name": torch.cuda.get_device_name(0),
            "total_gb": round(total_b / (1024 ** 3), 2),
            "free_gb": round(free_b / (1024 ** 3), 2),
        }
    except Exception:
        return {"cuda": False, "name": "unavailable", "total_gb": 0.0, "free_gb": 0.0}


def flush_vram(pipeline_obj: Any = None) -> None:
    """Aggressively release GPU memory after each model stage (critical for 16GB T4 GPUs)."""
    if pipeline_obj is not None:
        try:
            del pipeline_obj
        except Exception:
            pass
    gc.collect()
    try:
        import torch

        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            torch.cuda.ipc_collect()
    except Exception:
        pass
