# -*- coding: utf-8 -*-
"""Open-Source Flux.1 (Schnell / Dev) Image Generator for Colab GPU Worker.

Features:
- Zero API cost ($0.00) using paid Colab Compute Units (T4 / L4 / A100)
- Memory-safe sequential/model CPU offload for 16GB T4 GPUs
- Explicit VRAM cleanup (`flush_vram`) after generation
- Full Tier-0 Dual-Layer Cache (`cache/vibe_video_cache.db`) integration for Session Resume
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


def generate_flux_image(
    prompt: str,
    output_path: str,
    aspect: str = "16:9",
    model_id: Optional[str] = None,
    steps: int = 4,
    seed: int = 42,
    use_cache: bool = True,
) -> Path:
    configure_drive_hf_cache()
    chosen_model = model_id or os.getenv("COLAB_FLUX_MODEL", "black-forest-labs/FLUX.1-schnell")
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    cache = DualLayerCache(db_path=ROOT_DIR / "cache" / "vibe_video_cache.db")
    cache_key = cache.generate_cache_key(
        "colab_flux",
        "generate",
        {"prompt": prompt, "aspect": aspect, "model": chosen_model, "steps": steps, "seed": seed},
    )
    media_cache_dir = ROOT_DIR / "cache" / "media_assets"
    media_cache_dir.mkdir(parents=True, exist_ok=True)
    cached_jpg = media_cache_dir / f"{cache_key[:24]}.jpg"

    if use_cache:
        meta = cache.get(cache_key)
        if meta and cached_jpg.exists() and cached_jpg.stat().st_size > 0:
            shutil.copy2(cached_jpg, out)
            print(f"[CACHE-HIT] Reused Flux visual: {out}")
            return out

    gpu = get_gpu_info()
    if not gpu["cuda"]:
        raise RuntimeError("CUDA GPU is required to run colab_flux (Flux.1). Run on Colab GPU runtime.")

    import torch
    from diffusers import FluxPipeline

    # 16:9 -> 1344x768 (upscaled cleanly to 1920x1080); 9:16 -> 768x1344
    width, height = (1344, 768) if aspect == "16:9" else (768, 1344)
    dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16

    pipe = None
    try:
        print(f"[COLAB-FLUX] Loading {chosen_model} on {gpu['name']} ({gpu['total_gb']} GB VRAM)...")
        pipe = FluxPipeline.from_pretrained(chosen_model, torch_dtype=dtype)
        # Essential for T4 (16GB) & L4 (24GB) VRAM safety
        if gpu["total_gb"] < 36.0:
            pipe.enable_model_cpu_offload()
            pipe.vae.enable_slicing()
            pipe.vae.enable_tiling()
        else:
            pipe.to("cuda")

        generator = torch.Generator("cpu").manual_seed(seed)
        guidance = 0.0 if "schnell" in chosen_model.lower() else 3.5
        image = pipe(
            prompt=prompt,
            width=width,
            height=height,
            num_inference_steps=steps,
            guidance_scale=guidance,
            generator=generator,
        ).images[0]

        target_size = (1920, 1080) if aspect == "16:9" else (1080, 1920)
        image = image.resize(target_size)
        image.save(str(out), quality=94)
        print(f"[OK] Generated Flux.1 image ($0.00 API): {out}")
    finally:
        flush_vram(pipe)

    if use_cache and out.exists() and out.stat().st_size > 0:
        shutil.copy2(out, cached_jpg)
        cache.set(
            cache_key,
            {"source": "colab_flux", "model": chosen_model, "cached_path": str(cached_jpg)},
            tag="media",
            query_raw=prompt[:120],
        )
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Colab GPU Flux.1 Image Generator")
    parser.add_argument("--prompt", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--aspect", default="16:9", choices=["16:9", "9:16"])
    parser.add_argument("--model", help="HuggingFace model ID (default: black-forest-labs/FLUX.1-schnell)")
    parser.add_argument("--steps", type=int, default=4)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--no-cache", action="store_true")
    args = parser.parse_args()

    generate_flux_image(
        prompt=args.prompt,
        output_path=args.out,
        aspect=args.aspect,
        model_id=args.model,
        steps=args.steps,
        seed=args.seed,
        use_cache=not args.no_cache,
    )


if __name__ == "__main__":
    main()
