# -*- coding: utf-8 -*-
"""Google Colab Remote GPU Worker Entrypoint for vibe-video-producer.

Executed on a PAID Google Colab GPU Runtime (T4 / L4 / A100) via scripts/colab_bridge.py
(or directly in a Colab Terminal).

Responsibilities:
1. Auto-detect mounted Google Drive (`MyDrive/vibe-video-cache`) for persistent HF cache & Drive Sync
2. When `--drive-sync` is active, ingest job payload (`scenes.json`, `user_stocks`, `vibe_video_cache.db`)
   from Google Drive onto fast Colab local SSD before rendering
3. Verify bundled Thai Kanit fonts & NVIDIA GPU / NVENC availability
4. Execute master_pipeline.py locally inside Colab with GPU acceleration (`h264_nvenc`)
5. Track exact `colab_compute_minutes` (`$0.00` external API cost) and mirror outputs, QC stills,
   metrics, and SQLite cache back to Google Drive for automatic local sync via Google Drive for Desktop
"""

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import List, Optional

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from colab.providers.vram_utils import (
    configure_drive_hf_cache,
    flush_vram,
    get_gpu_info,
    resolve_drive_cache_dir,
)


def _ingest_from_drive(drive_dir: Path, slug: str, scenes_path: Path) -> Path:
    """Copy synced job payload (scenes.json, user_stocks, SQLite cache) from Google Drive to Colab SSD."""
    job_dir = drive_dir / "jobs" / slug
    if not job_dir.exists():
        print(f"[DRIVE-SYNC] No Drive job directory found at {job_dir}; using local Colab paths.")
        return scenes_path

    drive_scenes = job_dir / scenes_path.name
    if drive_scenes.exists():
        local_scenes = ROOT_DIR / "workspace" / scenes_path.name
        local_scenes.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(drive_scenes, local_scenes)
        scenes_path = local_scenes
        print(f"[DRIVE-SYNC] Loaded scenes from Drive: {drive_scenes.name}")

    drive_db = drive_dir / "cache" / "vibe_video_cache.db"
    if drive_db.exists():
        local_db = ROOT_DIR / "cache" / "vibe_video_cache.db"
        local_db.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(drive_db, local_db)
        print("[DRIVE-SYNC] Restored SQLite cache from Drive for Session Resume.")

    drive_stocks = job_dir / "user_stocks"
    if drive_stocks.exists():
        local_stocks = ROOT_DIR / "workspace" / "user_stocks" / slug
        local_stocks.mkdir(parents=True, exist_ok=True)
        count = 0
        for item in drive_stocks.rglob("*"):
            if item.is_file():
                rel = item.relative_to(drive_stocks)
                dest = local_stocks / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(item, dest)
                count += 1
        print(f"[DRIVE-SYNC] Loaded {count} user stock files from Drive -> {local_stocks}")

    return scenes_path


def _mirror_to_drive(drive_dir: Optional[Path], files: List[Path], slug: str) -> None:
    if not drive_dir:
        return
    dest = drive_dir / "outputs" / slug
    dest.mkdir(parents=True, exist_ok=True)
    for f in files:
        if f.exists() and f.is_file():
            shutil.copy2(f, dest / f.name)
            print(f"[DRIVE-SYNC] Mirrored {f.name} -> {dest}")

    local_db = ROOT_DIR / "cache" / "vibe_video_cache.db"
    if local_db.exists():
        cache_dest = drive_dir / "cache"
        cache_dest.mkdir(parents=True, exist_ok=True)
        shutil.copy2(local_db, cache_dest / "vibe_video_cache.db")
        print(f"[DRIVE-SYNC] Synced SQLite cache -> {cache_dest / 'vibe_video_cache.db'}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Colab GPU Worker Entrypoint (vibe-video-producer)")
    parser.add_argument("--scenes", required=True, help="Path to scenes.json inside Colab workdir")
    parser.add_argument("--slug", help="Optional project slug override (used for --drive-sync)")
    parser.add_argument("--output", help="Output MP4 path")
    parser.add_argument("--hwaccel", default="nvenc", choices=["auto", "nvenc", "cpu"])
    parser.add_argument("--stills-only", action="store_true")
    parser.add_argument("--use-whisper", action="store_true", help="Use GPU Faster-Whisper alignment")
    parser.add_argument("--drive-sync", action="store_true", help="Ingest inputs from & mirror outputs to Google Drive")
    args, passthrough = parser.parse_known_args()

    t0 = time.perf_counter()
    drive_dir = resolve_drive_cache_dir()
    hf_cache = configure_drive_hf_cache()
    gpu = get_gpu_info()

    scenes_path = Path(args.scenes)
    slug = args.slug or scenes_path.stem
    if args.drive_sync and drive_dir:
        scenes_path = _ingest_from_drive(drive_dir, slug, scenes_path)

    if scenes_path.exists():
        data = json.loads(scenes_path.read_text(encoding="utf-8"))
        slug = str(data.get("slug") or slug)

    kanit_bold = ROOT_DIR / ".agent" / "skills" / "netflix-doc" / "assets" / "fonts" / "Kanit-Bold.ttf"
    print("=== vibe-video-producer Colab GPU Worker ===")
    print(f"  GPU        : {gpu['name']} ({gpu['total_gb']} GB total / {gpu['free_gb']} GB free)")
    print(f"  Thai Font  : {'OK' if kanit_bold.exists() else 'MISSING'} (Kanit-Bold.ttf)")
    print(f"  Drive Sync : {'ACTIVE -> ' + str(drive_dir) if drive_dir else 'Not mounted'}")
    print(f"  HF Cache   : {hf_cache or 'default local'}")

    cmd = [
        sys.executable,
        str(ROOT_DIR / "scripts" / "master_pipeline.py"),
        "--worker", "local",
        "--scenes", str(scenes_path),
        "--hwaccel", args.hwaccel,
    ]
    if args.output:
        cmd.extend(["--output", args.output])
    if args.stills_only:
        cmd.append("--stills-only")
    if args.use_whisper:
        cmd.append("--use-whisper")
    cmd.extend(passthrough)

    print(f"[WORKER] Executing: {' '.join(cmd)}")
    try:
        res = subprocess.run(cmd, check=False)
    finally:
        flush_vram()

    elapsed_min = round((time.perf_counter() - t0) / 60.0, 3)
    build_dir = ROOT_DIR / "workspace" / f"build_{slug}"
    build_dir.mkdir(parents=True, exist_ok=True)
    metrics_path = build_dir / "colab_run_metrics.json"
    metrics = {
        "slug": slug,
        "gpu": gpu,
        "hwaccel": args.hwaccel,
        "drive_sync": bool(drive_dir),
        "colab_compute_minutes": elapsed_min,
        "api_cost_usd": 0.0,
        "exit_code": res.returncode,
    }
    metrics_path.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WORKER] Completed in {elapsed_min} min (exit={res.returncode}). Metrics -> {metrics_path}")

    mirror_list = [metrics_path, build_dir / "stills_grid.jpg"]
    if args.output:
        out_p = Path(args.output)
        mirror_list.append(out_p)
        if out_p.with_suffix(".srt").exists():
            mirror_list.append(out_p.with_suffix(".srt"))
    _mirror_to_drive(drive_dir, mirror_list, slug)

    if res.returncode != 0:
        sys.exit(res.returncode)


if __name__ == "__main__":
    main()
