# -*- coding: utf-8 -*-
"""User Stock Auto-Discovery, Validation & Final Production Assembler.

Allows users to create images, video clips, voiceovers, or BGM on ANY external platform
(Google AI Studio, Midjourney, Veo, Kling, Runway, Sora, Suno, ElevenLabs, Pexels, or
camera recordings), drop them into `workspace/user_stocks/<slug>/`, and assemble them
into a verified 1080p -14 LUFS final video through master_pipeline.py.
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
VIDEO_EXTS = {".mp4", ".mov", ".webm", ".mkv", ".avi", ".m4v"}
AUDIO_EXTS = {".mp3", ".wav", ".m4a", ".flac", ".ogg", ".aac"}
VISUAL_EXTS = VIDEO_EXTS | IMAGE_EXTS


def _slugify(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_\-]+", "_", name).strip("_")
    return cleaned or "vibe_project"


def _find_by_stems(folder: Path, stems: List[str], allowed_exts: set[str]) -> Optional[Path]:
    """Find first matching file by stem preference (preferring video over image when both exist)."""
    if not folder.exists():
        return None
    files = [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in allowed_exts]
    # Sort so video clips take precedence over static images if user provides both for the same slot
    files.sort(key=lambda p: (0 if p.suffix.lower() in VIDEO_EXTS else 1, p.name.lower()))
    for stem in stems:
        stem_low = stem.lower()
        for f in files:
            if f.stem.lower() == stem_low:
                return f
    return None


def scan_user_stocks(stocks_dir: Path, scene_count: int) -> Dict[str, Any]:
    """Scan user stock directory and map files to voiceover, BGM, background, and scenes 1..N."""
    voiceover = _find_by_stems(stocks_dir, ["voiceover", "vo", "narration", "audio", "speech"], AUDIO_EXTS)
    bgm = _find_by_stems(stocks_dir, ["bgm", "music", "soundtrack", "bed"], AUDIO_EXTS)
    bg = _find_by_stems(stocks_dir, ["bg", "background", "story_bg", "backdrop"], VISUAL_EXTS)

    scene_map: Dict[int, Optional[Path]] = {}
    for idx in range(1, scene_count + 1):
        stems = [
            f"scene_{idx:02d}",
            f"scene_{idx}",
            f"shot_{idx:02d}",
            f"shot_{idx}",
            f"clip_{idx:02d}",
            f"clip_{idx}",
            f"{idx:02d}",
            f"{idx}",
        ]
        scene_map[idx] = _find_by_stems(stocks_dir, stems, VISUAL_EXTS)

    return {
        "stocks_dir": str(stocks_dir),
        "voiceover": str(voiceover) if voiceover else None,
        "bgm": str(bgm) if bgm else None,
        "bg": str(bg) if bg else None,
        "scenes": {str(k): (str(v) if v else None) for k, v in scene_map.items()},
    }


def assemble_project(
    scenes_path: Path,
    stocks_dir: Path,
    strict_stocks: bool = False,
) -> tuple[Path, Dict[str, Any]]:
    """Merge discovered user stock paths into an assembled scenes JSON file."""
    data = json.loads(scenes_path.read_text(encoding="utf-8"))
    scenes = data.get("scenes", [])
    slug = _slugify(str(data.get("slug") or scenes_path.stem))

    stocks_dir.mkdir(parents=True, exist_ok=True)
    inventory = scan_user_stocks(stocks_dir, len(scenes))

    missing: List[str] = []
    if inventory["bg"]:
        data["bg_image_path"] = inventory["bg"]

    for idx, sc in enumerate(scenes, start=1):
        matched = inventory["scenes"].get(str(idx))
        if matched:
            sc["media_path"] = matched
            sc["image_path"] = matched
        elif not sc.get("doc_lines") and not sc.get("media_path") and not sc.get("image_path"):
            missing.append(f"scene_{idx:02d}")

    if strict_stocks and missing:
        raise FileNotFoundError(
            f"Strict stock mode enabled, but missing files in {stocks_dir}: {', '.join(missing)}"
        )

    build_dir = ROOT_DIR / "workspace" / f"build_{slug}"
    build_dir.mkdir(parents=True, exist_ok=True)
    assembled_path = build_dir / "scenes_assembled.json"
    assembled_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    manifest_path = build_dir / "stock_manifest.json"
    manifest_path.write_text(json.dumps(inventory, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== User Stock Inventory ===")
    print(f"  Folder    : {stocks_dir}")
    print(f"  Voiceover : {inventory['voiceover'] or '(will generate via TTS)'}")
    print(f"  BGM Music : {inventory['bgm'] or '(will use sound_bed.py)'}")
    print(f"  Background: {inventory['bg'] or '(auto)'}")
    for k, v in inventory["scenes"].items():
        print(f"  Scene {int(k):02d}  : {v or '(missing -> fallback to media_provider)'}")
    print(f"[OK] Wrote assembled scenes config: {assembled_path}")
    return assembled_path, inventory


def main() -> None:
    parser = argparse.ArgumentParser(description="User Stock Auto-Discovery & Final Production Assembler")
    parser.add_argument("--scenes", required=True, help="Path to base scenes.json")
    parser.add_argument("--stocks-dir", help="Directory containing user-supplied stock files")
    parser.add_argument("--strict-stocks", action="store_true", help="Fail if any scene stock file is missing")
    parser.add_argument("--run", action="store_true", help="Immediately invoke master_pipeline.py after assembly")
    parser.add_argument("--stills-only", action="store_true", help="Pass --stills-only to master_pipeline.py")
    parser.add_argument("--tts-provider", choices=["edge", "gemini", "custom"], help="Fallback TTS if voiceover missing")
    parser.add_argument(
        "--media-provider",
        choices=["auto", "pexels", "imagen", "gemini_image", "veo", "user_stock", "procedural"],
        help="Fallback visual provider for any scene without a user stock file",
    )
    parser.add_argument("--aspect", choices=["16:9", "9:16"], help="Optional aspect ratio override")
    parser.add_argument("--theme", help="Optional theme override")
    parser.add_argument("--render-mode", choices=["fullscreen_cut", "evidence_board"], help="Optional render mode override")
    parser.add_argument("--output", help="Optional output MP4 path override")
    args = parser.parse_args()

    scenes_path = Path(args.scenes)
    if not scenes_path.exists():
        print(f"[ERROR] Scenes file not found: {scenes_path}", file=sys.stderr)
        sys.exit(1)

    data = json.loads(scenes_path.read_text(encoding="utf-8"))
    slug = _slugify(str(data.get("slug") or scenes_path.stem))
    stocks_dir = Path(args.stocks_dir) if args.stocks_dir else (ROOT_DIR / "workspace" / "user_stocks" / slug)

    assembled_path, inventory = assemble_project(
        scenes_path=scenes_path,
        stocks_dir=stocks_dir,
        strict_stocks=args.strict_stocks,
    )

    if not args.run:
        return

    cmd = [
        sys.executable,
        str(ROOT_DIR / "scripts" / "master_pipeline.py"),
        "--scenes",
        str(assembled_path),
    ]
    if inventory.get("voiceover"):
        cmd.extend(["--audio", inventory["voiceover"]])
    elif args.tts_provider:
        cmd.extend(["--tts-provider", args.tts_provider])

    if inventory.get("bgm"):
        cmd.extend(["--bgm", inventory["bgm"]])
    if args.media_provider:
        cmd.extend(["--media-provider", args.media_provider])
    if args.aspect:
        cmd.extend(["--aspect", args.aspect])
    if args.theme:
        cmd.extend(["--theme", args.theme])
    if args.render_mode:
        cmd.extend(["--render-mode", args.render_mode])
    if args.output:
        cmd.extend(["--output", args.output])
    if args.stills_only:
        cmd.append("--stills-only")

    print(f"\n[ASSEMBLER] Launching master pipeline: {' '.join(cmd)}")
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
