# -*- coding: utf-8 -*-
"""Paul Kimmy — CCTV / Surveillance Reconstruction Insert Engine (1080p @ 30fps).
Adapted for vibe-video-producer (CLI flags + optional background image + Windows-safe fonts).
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

import netflix_engine as ne
from netflix_engine import FPS, font, ss

T0, T1 = 0.0, 4.0
CAM_LABEL = "CAM-04 // NORTH CORRIDOR"
BG_IMAGE_PATH: str | None = None
_BG_CACHE: np.ndarray | None = None


def _load_bg_frame(w: int, h: int) -> np.ndarray | None:
    global _BG_CACHE
    if not BG_IMAGE_PATH or not os.path.exists(BG_IMAGE_PATH):
        return None
    if _BG_CACHE is not None and _BG_CACHE.shape[1] == w and _BG_CACHE.shape[0] == h:
        return _BG_CACHE
    raw = cv2.imread(BG_IMAGE_PATH)
    if raw is None:
        return None
    gray = cv2.cvtColor(raw, cv2.COLOR_BGR2GRAY)
    resized = cv2.resize(gray, (w, h), interpolation=cv2.INTER_CUBIC).astype(np.float32) * 0.45
    # Greenish-slate night-vision CCTV tint
    tinted = np.stack([resized * 0.85, resized * 1.05, resized * 0.82], axis=-1)
    _BG_CACHE = np.clip(tinted, 0, 255).astype(np.uint8)
    return _BG_CACHE


def render_cctv_frame(fi: int) -> np.ndarray:
    W, H = ne.W, ne.H
    t = fi / FPS
    lt = t - T0
    rng = np.random.default_rng(fi * 31 + 7)

    bg_img = _load_bg_frame(W, H)
    if bg_img is not None:
        frame = bg_img.copy()
    else:
        frame = np.full((H, W, 3), (14, 18, 16), dtype=np.uint8)

    # Simulated silhouette / subject motion
    px = int(W * 0.22 + W * 0.44 * ss(lt / max(0.5, T1 - T0)))
    py = int(H * 0.48)
    cv2.circle(frame, (px, py), 42, (36, 44, 40), -1)
    cv2.rectangle(frame, (px - 52, py + 45), (px + 52, py + 270), (32, 40, 36), -1)

    # Target lock reticle
    cv2.rectangle(frame, (px - 80, py - 60), (px + 80, py + 290), (20, 20, 229), 2)

    # Horizontal scanlines + grain
    frame[::4, :, :] = (frame[::4, :, :].astype(np.int16) * 0.72).clip(0, 255).astype(np.uint8)
    noise = rng.normal(0, 10, (H, W, 1)).astype(np.int16)
    frame = np.clip(frame.astype(np.int16) + noise, 0, 255).astype(np.uint8)

    pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)).convert("RGBA")
    d = ImageDraw.Draw(pil)
    top_y = 168 if ne.ASPECT == "16:9" else 96
    if ne.ASPECT == "16:9":
        d.rectangle([0, 0, W, 138], fill=(0, 0, 0, 255))
        d.rectangle([0, H - 138, W, H], fill=(0, 0, 0, 255))

    # Blinking REC indicator
    if int(lt * 2) % 2 == 0:
        d.ellipse([54, top_y + 6, 78, top_y + 30], fill=(229, 9, 20, 255))
    hud_font = font("mono_bold", 26 if ne.ASPECT == "9:16" else 30, CAM_LABEL)
    d.text((92, top_y), f"REC  {CAM_LABEL}", font=hud_font, fill=(230, 238, 234, 240))
    tc = f"00:00:{int(max(0, lt)):02d}:{fi % FPS:02d}"
    d.text((W - 260, top_y), tc, font=font("mono_bold", 26 if ne.ASPECT == "9:16" else 30), fill=(230, 238, 234, 240))
    return cv2.cvtColor(np.array(pil.convert("RGB")), cv2.COLOR_RGB2BGR)


def main() -> None:
    global T0, T1, CAM_LABEL, BG_IMAGE_PATH
    parser = argparse.ArgumentParser(description="CCTV Surveillance Reconstruction Insert Engine")
    parser.add_argument("--aspect", default="16:9", choices=["16:9", "9:16"])
    parser.add_argument("--duration", type=float, default=4.0)
    parser.add_argument("--label", default=CAM_LABEL)
    parser.add_argument("--bg", help="Optional background still for CCTV grading")
    parser.add_argument("--out-dir", default=".", help="Directory for stills output")
    parser.add_argument("--hwaccel", default="auto", choices=["auto", "nvenc", "cpu"], help="Video encoder acceleration")
    parser.add_argument("mode", nargs="?", default="stills", choices=["stills", "full"])
    parser.add_argument("rest", nargs="*")
    args = parser.parse_args()

    ne.set_aspect(args.aspect)
    T0, T1 = 0.0, max(0.5, args.duration)
    CAM_LABEL = args.label
    BG_IMAGE_PATH = args.bg

    n_frames = int(round((T1 - T0) * FPS))
    if args.mode == "stills":
        ts_raw = args.rest[0] if args.rest else f"0.5,{T1 * 0.5:.2f},{max(0.5, T1 - 0.4):.2f}"
        ts = [float(x) for x in ts_raw.split(",") if x.strip()]
        out_dir = Path(args.out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        for idx, t in enumerate(ts):
            out_img = out_dir / f"cctv_still_{idx}.jpg"
            cv2.imwrite(str(out_img), render_cctv_frame(int(round(t * FPS))))
        print(f"[OK] Wrote {len(ts)} CCTV stills in {out_dir}")
    elif args.mode == "full":
        out = args.rest[0] if args.rest else "cctv_insert.mp4"
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        vcodec_args, enc_name = ne._select_ffmpeg_encoder(args.hwaccel)
        cmd = [
            "ffmpeg", "-y", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "bgr24",
            "-s", f"{ne.W}x{ne.H}", "-r", str(FPS), "-i", "-",
            *vcodec_args,
            out,
        ]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        assert p.stdin is not None
        for fi in range(n_frames):
            p.stdin.write(render_cctv_frame(fi).tobytes())
        p.stdin.close()
        ret = p.wait()
        if ret != 0:
            raise RuntimeError(f"FFmpeg CCTV render failed with exit code {ret}")
        print(f"[OK] Rendered CCTV insert [{enc_name}]: {out} ({n_frames} frames @ {ne.W}x{ne.H})")


if __name__ == "__main__":
    main()
