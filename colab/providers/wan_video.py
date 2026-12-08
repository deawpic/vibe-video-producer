# -*- coding: utf-8 -*-
"""Open-Source Wan 2.1 / LTX-Video Text-to-Video Generator for Colab GPU Worker.

Features:
- Zero API cost ($0.00) using paid Colab Compute Units (T4 / L4 / A100)
- Supports Wan 2.1 (`WanPipeline`) and LTX-Video (`LTXPipeline`) via Diffusers
- VRAM-safe CPU offload + VAE tiling + mandatory `flush_vram()` cleanup
- Tier-0 Dual-Layer Cache (`cache/vibe_video_cache.db`) integration for Session Resume
"""

import argparse
import os
import shutil
import sys
from pathlib import Path
from typing import Optional

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from colab.providers.vram_utils import configure_drive_hf_cache, flush_vram, get_gpu_info
from harness.cache import DualLayerCache

DEFAULT_NEGATIVE = (
    "blurry, distorted hands, extra fingers, warped face, flicker, morphing artifacts, "
    "text overlay, watermark, logo, low resolution, static frame"
)


def generate_wan_video(
    prompt: str,
    output_path: str,
    aspect: str = "16:9",
    model_id: Optional[str] = None,
    num_frames: int = 49,
    steps: int = 25,
    fps: int = 16,
    seed: int = 42,
    use_cache: bool = True,
) -> Path:
    configure_drive_hf_cache()
    chosen_model = model_id or os.getenv("COLAB_WAN_MODEL", "Wan-AI/Wan2.1-T2V-1.3B-Diffusers")
    out = Path(output_path).with_suffix(".mp4")
    out.parent.mkdir(parents=True, exist_ok=True)

    cache = DualLayerCache(db_path=ROOT_DIR / "cache" / "vibe_video_cache.db")
    cache_key = cache.generate_cache_key(
        "colab_wan",
        "generate_video",
        {
            "prompt": prompt,
            "aspect": aspect,
            "model": chosen_model,
            "num_frames": num_frames,
            "steps": steps,
            "seed": seed,
        },
    )
    media_cache_dir = ROOT_DIR / "cache" / "media_assets"
    media_cache_dir.mkdir(parents=True, exist_ok=True)
    cached_mp4 = media_cache_dir / f"{cache_key[:24]}.mp4"

    if use_cache:
        meta = cache.get(cache_key)
        if meta and cached_mp4.exists() and cached_mp4.stat().st_size > 0:
            shutil.copy2(cached_mp4, out)
            print(f"[CACHE-HIT] Reused Wan/LTX video clip: {out}")
            return out

    gpu = get_gpu_info()
    if not gpu["cuda"]:
        raise RuntimeError("CUDA GPU is required to run colab_wan (Wan 2.1 / LTX-Video). Run on Colab GPU runtime.")

    import torch
    from diffusers.utils import export_to_video

    width, height = (832, 480) if aspect == "16:9" else (480, 832)
    dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16

    pipe = None
    try:
        print(f"[COLAB-VIDEO] Loading {chosen_model} on {gpu['name']} ({gpu['total_gb']} GB VRAM)...")
        if "ltx" in chosen_model.lower():
            from diffusers import LTXPipeline

            pipe = LTXPipeline.from_pretrained(chosen_model, torch_dtype=dtype)
        else:
            from diffusers import WanPipeline

            pipe = WanPipeline.from_pretrained(chosen_model, torch_dtype=dtype)

        if gpu["total_gb"] < 36.0:
            pipe.enable_model_cpu_offload()
            if hasattr(pipe, "vae") and hasattr(pipe.vae, "enable_tiling"):
                pipe.vae.enable_tiling()
        else:
            pipe.to("cuda")

        generator = torch.Generator("cpu").manual_seed(seed)
        result = pipe(
            prompt=prompt,
            negative_prompt=DEFAULT_NEGATIVE,
            width=width,
            height=height,
            num_frames=num_frames,
            num_inference_steps=steps,
            generator=generator,
        )
        frames = result.frames[0]
        export_to_video(frames, str(out), fps=fps)
        print(f"[OK] Generated open-source video clip ($0.00 API): {out}")
    finally:
        flush_vram(pipe)

    if use_cache and out.exists() and out.stat().st_size > 0:
        shutil.copy2(out, cached_mp4)
        cache.set(
            cache_key,
            {"source": "colab_wan", "model": chosen_model, "cached_path": str(cached_mp4)},
            tag="media",
            query_raw=prompt[:120],
        )
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Colab GPU Wan 2.1 / LTX-Video Generator")
    parser.add_argument("--prompt", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--aspect", default="16:9", choices=["16:9", "9:16"])
    parser.add_argument("--model", help="HuggingFace model ID (Wan 2.1 or LTX-Video)")
    parser.add_argument("--frames", type=int, default=49)
    parser.add_argument("--steps", type=int, default=25)
    parser.add_argument("--fps", type=int, default=16)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--no-cache", action="store_true")
    args = parser.parse_args()

    generate_wan_video(
        prompt=args.prompt,
        output_path=args.out,
        aspect=args.aspect,
        model_id=args.model,
        num_frames=args.frames,
        steps=args.steps,
        fps=args.fps,
        seed=args.seed,
        use_cache=not args.no_cache,
    )


if __name__ == "__main__":
    main()
