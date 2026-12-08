# -*- coding: utf-8 -*-
"""Multi-Provider Image & Video Media Generator for vibe-video-producer.

Supported Providers (--provider):
1. auto         : User Stock -> Tier-0 Cache -> Gemini Image/Imagen -> Pexels Photo/Video -> Style Procedural
2. pexels       : Pexels Stock Photo API (--media-type image) OR Pexels HD Stock Video API (--media-type video)
3. imagen       : Google Gemini Imagen 3/4 (google-genai generate_images)
4. gemini_image : Google AI Studio Gemini Native Multimodal Image Generation
                  (e.g., gemini-2.5-flash-image, gemini-3.1-flash-image-preview / Nano Banana 2,
                  gemini-3-pro-image-preview / Nano Banana Pro) via SDK or REST
5. veo          : Google AI Studio Veo Video Generation (veo-2.0-generate-001 / veo-3.0-generate-preview)
6. user_stock   : Copy user-supplied local image or video clip directly (zero API calls)
7. procedural   : Offline style-matched procedural artwork for ALL light, vibrant, editorial & dark themes
"""

import argparse
import base64
import hashlib
import json
import os
import shutil
import sys
import time
import urllib.request
from pathlib import Path
from typing import Optional

import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFilter

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from harness.cache import DualLayerCache, backoff_retry

STYLE_PALETTES = {
    # Dark documentary / cinema
    "crime":           ((14, 18, 24),   (229, 9, 20),    (56, 189, 248),  False),
    "scandal":         ((18, 16, 14),   (245, 158, 11),  (229, 9, 20),    False),
    "news":            ((14, 20, 28),   (56, 189, 248),  (229, 9, 20),    False),
    "history":         ((22, 20, 16),   (212, 175, 55),  (180, 70, 50),   False),
    "cinematic_noir":  ((12, 13, 16),   (220, 225, 235), (140, 150, 165), False),
    "horror":          ((10, 8, 10),    (185, 28, 28),   (75, 85, 99),    False),
    # Tech / Shorts / Gaming / Anime
    "tech_neon":       ((10, 14, 28),   (0, 229, 255),   (168, 85, 247),  False),
    "viral_shorts":    ((18, 14, 30),   (255, 64, 129),  (250, 204, 21),  False),
    "gaming_cyber":    ((12, 10, 24),   (34, 211, 238),  (244, 63, 94),   False),
    "anime_vibrant":   ((24, 32, 58),   (251, 146, 60),  (56, 189, 248),  False),
    # Clean / Light / Business / Lifestyle / Education / Product
    "minimal_light":   ((244, 246, 248),(37, 99, 235),   (15, 23, 42),    True),
    "corporate_clean": ((238, 242, 247),(29, 78, 216),   (14, 165, 233),  True),
    "education_warm":  ((250, 246, 238),(217, 119, 6),   (37, 99, 235),   True),
    "lifestyle_vlog":  ((248, 240, 232),(234, 88, 12),   (245, 158, 11),  True),
    "product_luxury":  ((18, 17, 15),   (212, 175, 55),  (245, 235, 210), False),
}


def _load_dotenv() -> None:
    env_path = ROOT_DIR / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def create_style_procedural(
    output_path: str,
    prompt: str,
    width: int = 1920,
    height: int = 1080,
    theme: str = "news",
) -> None:
    """Generate rich procedural artwork tailored to any light, vibrant, or dark style theme."""
    seed = int(hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:8], 16)
    rng = np.random.default_rng(seed)

    base_rgb, accent_rgb, sec_rgb, is_light = STYLE_PALETTES.get(theme, STYLE_PALETTES["news"])
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    cx = width * (0.30 + 0.40 * (seed % 100) / 100.0)
    cy = height * (0.30 + 0.40 * ((seed >> 8) % 100) / 100.0)
    dist = ((xx - cx) / (width * 0.55)) ** 2 + ((yy - cy) / (height * 0.55)) ** 2
    spot = np.exp(-dist * 1.4)[..., None]

    canvas = np.zeros((height, width, 3), dtype=np.float32) + np.array(base_rgb, dtype=np.float32)
    if is_light:
        # Soft editorial studio wash for bright/minimal/corporate themes
        canvas = canvas * (1.0 - spot * 0.14) + np.array(accent_rgb, dtype=np.float32) * (spot * 0.14)
        dist2 = ((xx - (width - cx)) / (width * 0.65)) ** 2 + ((yy - (height - cy)) / (height * 0.65)) ** 2
        spot2 = np.exp(-dist2 * 1.6)[..., None]
        canvas = canvas * (1.0 - spot2 * 0.08) + np.array(sec_rgb, dtype=np.float32) * (spot2 * 0.08)
        grain = rng.normal(0, 2.5, (height, width, 1)).astype(np.float32)
    else:
        canvas += spot * np.array(accent_rgb, dtype=np.float32) * 0.25
        dist2 = ((xx - (width - cx)) / (width * 0.60)) ** 2 + ((yy - (height - cy)) / (height * 0.60)) ** 2
        canvas += np.exp(-dist2 * 1.8)[..., None] * np.array(sec_rgb, dtype=np.float32) * 0.16
        grain = rng.normal(0, 5.5, (height, width, 1)).astype(np.float32)

    canvas = np.clip(canvas + grain, 0, 255).astype(np.uint8)
    img = Image.fromarray(canvas, mode="RGB")
    draw = ImageDraw.Draw(img, "RGBA")

    grid_col = (15, 23, 42, 14) if is_light else (255, 255, 255, 12)
    for gx in range(0, width, 120):
        draw.line([(gx, 0), (gx, height)], fill=grid_col, width=1)
    for gy in range(0, height, 120):
        draw.line([(0, gy), (width, gy)], fill=grid_col, width=1)

    draw.line([(0, int(height * 0.72)), (width, int(height * 0.28))], fill=(*accent_rgb, 48), width=4)
    draw.rectangle([32, 32, width - 32, height - 32], outline=(*sec_rgb, 55), width=2)

    img = img.filter(ImageFilter.GaussianBlur(radius=0.5))
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path, quality=92)
    print(f"[PROCEDURAL] Generated '{theme}' visual artwork: {output_path}")


def fetch_pexels_photo(query: str, output_path: str, aspect: str = "16:9") -> bool:
    api_key = os.getenv("PEXELS_API_KEY")
    if not api_key:
        return False

    orientation = "landscape" if aspect == "16:9" else "portrait"
    url = "https://api.pexels.com/v1/search"
    headers = {"Authorization": api_key}
    params = {"query": query, "per_page": 1, "orientation": orientation}

    def _call() -> bytes:
        res = requests.get(url, headers=headers, params=params, timeout=12)
        if res.status_code == 429:
            raise RuntimeError("HTTP 429: Pexels rate limit exceeded")
        res.raise_for_status()
        photos = res.json().get("photos") or []
        if not photos:
            raise LookupError("No Pexels photo matched query")
        img_url = photos[0]["src"].get("large2x") or photos[0]["src"]["original"]
        img_res = requests.get(img_url, timeout=15)
        img_res.raise_for_status()
        return img_res.content

    try:
        data = backoff_retry(_call, max_attempts=3, base_delay_sec=1.2)
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        Path(output_path).write_bytes(data)
        print(f"[PEXELS-PHOTO] Downloaded stock image: {output_path}")
        return True
    except LookupError:
        print(f"[INFO] Pexels photo search returned no matches for: {query[:60]}")
    except Exception as exc:
        print(f"[WARNING] Pexels Photo API failed: {exc}")
    return False


def fetch_pexels_video(query: str, output_path: str, aspect: str = "16:9") -> bool:
    """Search and download HD stock video clip (MP4) from Pexels Videos API."""
    api_key = os.getenv("PEXELS_API_KEY")
    if not api_key:
        return False

    orientation = "landscape" if aspect == "16:9" else "portrait"
    url = "https://api.pexels.com/videos/search"
    headers = {"Authorization": api_key}
    params = {"query": query, "per_page": 3, "orientation": orientation}

    def _call() -> bytes:
        res = requests.get(url, headers=headers, params=params, timeout=15)
        if res.status_code == 429:
            raise RuntimeError("HTTP 429: Pexels Video rate limit exceeded")
        res.raise_for_status()
        videos = res.json().get("videos") or []
        if not videos:
            raise LookupError("No Pexels video matched query")
        # Pick best HD MP4 closest to 1080p
        best_link = None
        best_score = -1
        for vf in videos[0].get("video_files", []):
            if vf.get("file_type") != "video/mp4":
                continue
            w = int(vf.get("width") or 0)
            h = int(vf.get("height") or 0)
            score = min(w, h) if max(w, h) <= 2160 else 500
            if score > best_score:
                best_score = score
                best_link = vf.get("link")
        if not best_link:
            raise LookupError("No MP4 stream found in Pexels video result")
        vid_res = requests.get(best_link, timeout=45)
        vid_res.raise_for_status()
        return vid_res.content

    try:
        data = backoff_retry(_call, max_attempts=3, base_delay_sec=1.5)
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        Path(output_path).write_bytes(data)
        print(f"[PEXELS-VIDEO] Downloaded HD stock clip: {output_path}")
        return True
    except LookupError:
        print(f"[INFO] Pexels video search returned no matches for: {query[:60]}")
    except Exception as exc:
        print(f"[WARNING] Pexels Video API failed: {exc}")
    return False


def generate_imagen_image(
    prompt: str,
    output_path: str,
    aspect: str = "16:9",
    model_id: Optional[str] = None,
) -> bool:
    """Generate image via Google Gemini Imagen (imagen-3.0-generate-002 / imagen-4.0-generate-001)."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return False
    chosen_model = model_id or os.getenv("GEMINI_IMAGEN_MODEL", "imagen-3.0-generate-002")
    try:
        from google import genai
        from google.genai import types
    except ImportError:
        print("[WARNING] google-genai package not installed; skipping Imagen.")
        return False

    def _call() -> None:
        client = genai.Client(api_key=api_key)
        result = client.models.generate_images(
            model=chosen_model,
            prompt=prompt,
            config=types.GenerateImagesConfig(
                number_of_images=1,
                output_mime_type="image/jpeg",
                aspect_ratio=aspect,
            ),
        )
        if not result.generated_images:
            raise RuntimeError("Imagen returned empty result.")
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        result.generated_images[0].image.save(output_path)

    try:
        backoff_retry(_call, max_attempts=3, base_delay_sec=1.5)
        print(f"[GEMINI-IMAGEN:{chosen_model}] Generated AI visual: {output_path}")
        return True
    except Exception as exc:
        print(f"[WARNING] Gemini Imagen ({chosen_model}) failed: {exc}")
    return False


def generate_aistudio_gemini_image(
    prompt: str,
    output_path: str,
    aspect: str = "16:9",
    model_id: Optional[str] = None,
) -> bool:
    """Generate image via Google AI Studio Gemini Multimodal Image model (e.g., Nano Banana / Gemini Flash Image).
    Works via google-genai SDK or pure REST API fallback.
    """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return False
    chosen_model = model_id or os.getenv("GEMINI_IMAGE_MODEL", "gemini-2.5-flash-image")
    oriented_prompt = f"{prompt}. Composition aspect ratio {aspect}, high production quality, no watermark."

    def _save_raw(raw_bytes: bytes) -> None:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        Path(output_path).write_bytes(raw_bytes)

    try:
        # Try google-genai SDK first
        try:
            from google import genai
            from google.genai import types

            def _sdk_call() -> bytes:
                client = genai.Client(api_key=api_key)
                resp = client.models.generate_content(
                    model=chosen_model,
                    contents=oriented_prompt,
                    config=types.GenerateContentConfig(response_modalities=["IMAGE", "TEXT"]),
                )
                for cand in getattr(resp, "candidates", []) or []:
                    content = getattr(cand, "content", None)
                    for part in getattr(content, "parts", []) or []:
                        inline = getattr(part, "inline_data", None)
                        if inline and getattr(inline, "data", None):
                            raw = inline.data
                            return base64.b64decode(raw) if isinstance(raw, str) else bytes(raw)
                raise RuntimeError("No image returned in Gemini response.")

            img_bytes = backoff_retry(_sdk_call, max_attempts=3, base_delay_sec=1.5)
            _save_raw(img_bytes)
            print(f"[AI-STUDIO-IMAGE:{chosen_model}] Generated visual: {output_path}")
            return True
        except ImportError:
            # REST fallback (zero extra dependencies)
            endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{chosen_model}:generateContent"
            payload = {
                "contents": [{"role": "user", "parts": [{"text": oriented_prompt}]}],
                "generationConfig": {"responseModalities": ["IMAGE", "TEXT"]},
            }
            body = json.dumps(payload).encode("utf-8")

            def _rest_call() -> bytes:
                req = urllib.request.Request(
                    endpoint,
                    data=body,
                    headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=120) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                for cand in data.get("candidates", []):
                    for part in cand.get("content", {}).get("parts", []):
                        inline = part.get("inlineData") or part.get("inline_data")
                        if inline and inline.get("data"):
                            return base64.b64decode(inline["data"])
                raise RuntimeError("No image returned in REST response.")

            img_bytes = backoff_retry(_rest_call, max_attempts=3, base_delay_sec=1.5)
            _save_raw(img_bytes)
            print(f"[AI-STUDIO-IMAGE-REST:{chosen_model}] Generated visual: {output_path}")
            return True
    except Exception as exc:
        print(f"[WARNING] Google AI Studio Gemini Image ({chosen_model}) failed: {exc}")
    return False


def generate_aistudio_veo_video(
    prompt: str,
    output_path: str,
    aspect: str = "16:9",
    model_id: Optional[str] = None,
    max_wait_sec: int = 240,
) -> bool:
    """Generate short video clip (MP4) using Google AI Studio Veo model via google-genai SDK."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("[WARNING] GEMINI_API_KEY not set; cannot call Veo video generation.")
        return False
    chosen_model = model_id or os.getenv("GEMINI_VEO_MODEL", "veo-2.0-generate-001")
    try:
        from google import genai
        from google.genai import types
    except ImportError:
        print("[WARNING] google-genai package required for Veo video generation.")
        return False

    try:
        client = genai.Client(api_key=api_key)
        operation = client.models.generate_videos(
            model=chosen_model,
            prompt=prompt,
            config=types.GenerateVideosConfig(
                aspect_ratio=aspect,
                number_of_videos=1,
            ),
        )
        t0 = time.perf_counter()
        while not operation.done:
            if time.perf_counter() - t0 > max_wait_sec:
                raise TimeoutError(f"Veo generation timed out after {max_wait_sec}s.")
            time.sleep(8)
            operation = client.operations.get(operation)

        response = getattr(operation, "response", None) or getattr(operation, "result", None)
        generated_videos = getattr(response, "generated_videos", None) or []
        if not generated_videos:
            raise RuntimeError("Veo operation completed with no video outputs.")

        vid = generated_videos[0].video
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        client.files.download(file=vid)
        vid.save(output_path)
        print(f"[AI-STUDIO-VEO:{chosen_model}] Generated video clip: {output_path}")
        return True
    except Exception as exc:
        print(f"[WARNING] Google AI Studio Veo ({chosen_model}) failed: {exc}")
    return False


def acquire_media(
    prompt: str,
    output_path: str,
    aspect: str = "16:9",
    theme: str = "news",
    provider: str = "auto",
    media_type: str = "image",
    image_model: Optional[str] = None,
    video_model: Optional[str] = None,
    stock_file: Optional[str] = None,
    use_cache: bool = True,
) -> tuple[str, Path]:
    """Acquire image or video clip using user-selected provider + Tier-0 Cache."""
    _load_dotenv()
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    # 1. Explicit User Stock
    if provider == "user_stock" or (stock_file and Path(stock_file).exists()):
        if not stock_file or not Path(stock_file).exists():
            raise FileNotFoundError(f"User stock file not found: {stock_file}")
        target = out.with_suffix(Path(stock_file).suffix.lower())
        shutil.copy2(stock_file, target)
        print(f"[USER-STOCK] Using user-supplied asset: {stock_file} -> {target}")
        return "user_stock", target

    # Adjust target suffix for video vs image
    if media_type == "video" or provider in ("veo", "colab_wan"):
        target = out.with_suffix(".mp4")
    else:
        target = out

    cache = DualLayerCache(db_path=ROOT_DIR / "cache" / "vibe_video_cache.db")
    cache_key = cache.generate_cache_key(
        "media_gen",
        "acquire",
        {
            "prompt": prompt,
            "aspect": aspect,
            "theme": theme,
            "provider": provider,
            "media_type": media_type,
            "image_model": image_model or "",
            "video_model": video_model or "",
        },
    )
    media_cache_dir = ROOT_DIR / "cache" / "media_assets"
    media_cache_dir.mkdir(parents=True, exist_ok=True)
    cached_asset = media_cache_dir / f"{cache_key[:24]}{target.suffix}"

    if use_cache:
        meta = cache.get(cache_key)
        if meta and cached_asset.exists() and cached_asset.stat().st_size > 0:
            shutil.copy2(cached_asset, target)
            print(f"[CACHE-HIT] Reused cached visual ({meta.get('source', 'cache')}): {target}")
            return str(meta.get("source", "cache")), target

    source = "procedural_fallback"
    ok = False

    if provider == "colab_flux":
        try:
            from colab.providers.flux_image import generate_flux_image

            generate_flux_image(
                prompt=prompt,
                output_path=str(target),
                aspect=aspect,
                model_id=image_model,
                use_cache=use_cache,
            )
            return "colab_flux", target
        except Exception as exc:
            print(f"[WARNING] colab_flux failed ({exc}); falling back to style procedural.")
            ok = False
    elif provider == "colab_wan":
        try:
            from colab.providers.wan_video import generate_wan_video

            out_vid = generate_wan_video(
                prompt=prompt,
                output_path=str(target),
                aspect=aspect,
                model_id=video_model,
                use_cache=use_cache,
            )
            return "colab_wan", out_vid
        except Exception as exc:
            print(f"[WARNING] colab_wan failed ({exc}); falling back to style procedural.")
            ok = False
    elif provider == "veo":
        ok = generate_aistudio_veo_video(prompt, str(target), aspect=aspect, model_id=video_model)
        source = "aistudio_veo" if ok else "fallback"
    elif provider == "pexels":
        if media_type == "video":
            ok = fetch_pexels_video(prompt, str(target), aspect=aspect)
            source = "pexels_video" if ok else "fallback"
        else:
            ok = fetch_pexels_photo(prompt, str(target), aspect=aspect)
            source = "pexels_photo" if ok else "fallback"
    elif provider == "imagen":
        ok = generate_imagen_image(prompt, str(target), aspect=aspect, model_id=image_model)
        source = "gemini_imagen" if ok else "fallback"
    elif provider == "gemini_image":
        ok = generate_aistudio_gemini_image(prompt, str(target), aspect=aspect, model_id=image_model)
        source = "aistudio_gemini_image" if ok else "fallback"
    elif provider == "procedural":
        w, h = (1920, 1080) if aspect == "16:9" else (1080, 1920)
        target = out.with_suffix(".jpg")
        create_style_procedural(str(target), prompt, w, h, theme=theme)
        ok = True
        source = "procedural"
    else:  # "auto" smart cascade
        if media_type == "video":
            if fetch_pexels_video(prompt, str(target), aspect=aspect):
                ok, source = True, "pexels_video"
            elif generate_aistudio_veo_video(prompt, str(target), aspect=aspect, model_id=video_model):
                ok, source = True, "aistudio_veo"
        else:
            if generate_imagen_image(prompt, str(target), aspect=aspect, model_id=image_model):
                ok, source = True, "gemini_imagen"
            elif generate_aistudio_gemini_image(prompt, str(target), aspect=aspect, model_id=image_model):
                ok, source = True, "aistudio_gemini_image"
            elif fetch_pexels_photo(prompt, str(target), aspect=aspect):
                ok, source = True, "pexels_photo"

    if not ok:
        w, h = (1920, 1080) if aspect == "16:9" else (1080, 1920)
        target = out.with_suffix(".jpg")
        create_style_procedural(str(target), prompt, w, h, theme=theme)
        source = "procedural_fallback"

    if use_cache and target.exists() and target.stat().st_size > 0:
        cached_final = media_cache_dir / f"{cache_key[:24]}{target.suffix}"
        shutil.copy2(target, cached_final)
        cache.set(
            cache_key,
            {"source": source, "cached_path": str(cached_final), "aspect": aspect, "suffix": target.suffix},
            tag="media",
            query_raw=prompt[:120],
        )
    return source, target


def main() -> None:
    parser = argparse.ArgumentParser(description="vibe-video-producer Multi-Provider Media Generator")
    parser.add_argument("--prompt", required=True, help="Visual prompt or stock search query")
    parser.add_argument("--out", required=True, help="Destination image (.jpg) or video (.mp4) path")
    parser.add_argument("--aspect", default="16:9", choices=["16:9", "9:16"], help="Aspect ratio")
    parser.add_argument("--theme", default="news", choices=sorted(STYLE_PALETTES.keys()), help="Visual style theme")
    parser.add_argument(
        "--provider",
        default="auto",
        choices=["auto", "pexels", "imagen", "gemini_image", "veo", "colab_flux", "colab_wan", "user_stock", "procedural"],
        help="Media provider choice (includes Colab GPU open-source providers colab_flux & colab_wan)",
    )
    parser.add_argument("--media-type", default="image", choices=["image", "video"], help="Generate/fetch image or video clip")
    parser.add_argument("--image-model", help="Override Imagen or AI Studio Gemini Image model ID")
    parser.add_argument("--video-model", help="Override AI Studio Veo model ID")
    parser.add_argument("--stock-file", help="Local user stock image/video path (for --provider user_stock)")
    parser.add_argument("--no-cache", action="store_true", help="Bypass Tier-0 media cache")
    args = parser.parse_args()

    acquire_media(
        prompt=args.prompt,
        output_path=args.out,
        aspect=args.aspect,
        theme=args.theme,
        provider=args.provider,
        media_type=args.media_type,
        image_model=args.image_model,
        video_model=args.video_model,
        stock_file=args.stock_file,
        use_cache=not args.no_cache,
    )


if __name__ == "__main__":
    main()
