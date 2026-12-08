# -*- coding: utf-8 -*-
"""vibe-video-producer Environment Setup & Dependency Verifier.

Checks & prepares:
- Required workspace/output/cache/logs directories
- Python dependencies with accurate import mappings (PIL, cv2, google.genai, edge_tts, etc.)
- FFmpeg & FFprobe availability
- Bundled netflix-doc skill assets & Kanit Thai fonts
- Tier-0 SQLite WAL Cache auto-initialization
"""

import argparse
import importlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

# (pip_package_name, python_import_name, required)
PACKAGES = [
    ("edge-tts", "edge_tts", True),
    ("numpy", "numpy", True),
    ("scipy", "scipy", True),
    ("pillow", "PIL", True),
    ("opencv-python", "cv2", True),
    ("requests", "requests", True),
    ("google-genai", "google.genai", False),
]


def load_dotenv(env_path: Path) -> None:
    """Lightweight .env loader without requiring external python-dotenv."""
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        os.environ.setdefault(key.strip(), val.strip().strip('"').strip("'"))


def prepare_directories() -> None:
    print("\n[1/5] Preparing project directories...")
    dirs = [
        ROOT_DIR / "workspace",
        ROOT_DIR / "workspace" / "user_stocks",
        ROOT_DIR / "output",
        ROOT_DIR / "cache",
        ROOT_DIR / "logs",
        ROOT_DIR / ".agent" / "skills" / "netflix-doc",
        ROOT_DIR / ".agent" / "skills" / "universal-video-studio",
    ]
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)
        print(f"  [OK] {d.relative_to(ROOT_DIR)}")


def check_and_install_packages(auto_install: bool = True) -> bool:
    print("\n[2/5] Checking Python libraries...")
    all_ok = True
    for pip_name, import_name, required in PACKAGES:
        try:
            importlib.import_module(import_name)
            print(f"  [OK] {pip_name} ({import_name})")
        except ImportError:
            if auto_install:
                print(f"  [INSTALLING] {pip_name}...")
                try:
                    subprocess.check_call([sys.executable, "-m", "pip", "install", pip_name])
                    print(f"  [OK] Installed {pip_name}")
                except subprocess.CalledProcessError as exc:
                    level = "ERROR" if required else "WARNING"
                    print(f"  [{level}] Failed to install {pip_name}: {exc}")
                    if required:
                        all_ok = False
            else:
                level = "MISSING" if required else "OPTIONAL"
                print(f"  [{level}] {pip_name} ({import_name}) is not installed.")
                if required:
                    all_ok = False
    return all_ok


def check_ffmpeg() -> bool:
    print("\n[3/5] Checking FFmpeg & FFprobe...")
    ok = True
    for binary in ("ffmpeg", "ffprobe"):
        path = shutil.which(binary)
        if path:
            print(f"  [OK] {binary}: {path}")
        else:
            ok = False
            print(f"  [ERROR] {binary} not found in PATH!")
    if not ok:
        if sys.platform == "darwin":
            print("  Install hint: brew install ffmpeg")
        elif sys.platform == "win32":
            print("  Install hint: winget install Gyan.FFmpeg")
        else:
            print("  Install hint: sudo apt update && sudo apt install ffmpeg -y")
    return ok


def check_skill_and_fonts() -> bool:
    print("\n[4/5] Checking netflix-doc Skill & Bundled Thai Fonts...")
    skill_dir = ROOT_DIR / ".agent" / "skills" / "netflix-doc"
    required_files = [
        skill_dir / "SKILL.md",
        skill_dir / "scripts" / "netflix_engine.py",
        skill_dir / "scripts" / "cctv_engine.py",
        skill_dir / "scripts" / "align_timing.py",
        skill_dir / "scripts" / "sound_bed.py",
        skill_dir / "assets" / "fonts" / "Kanit-Bold.ttf",
        skill_dir / "assets" / "fonts" / "Kanit-Regular.ttf",
    ]
    ok = True
    for rf in required_files:
        if rf.exists():
            print(f"  [OK] {rf.relative_to(ROOT_DIR)}")
        else:
            print(f"  [MISSING] {rf.relative_to(ROOT_DIR)}")
            ok = False
    return ok


def init_cache_and_env() -> None:
    print("\n[5/5] Initializing Tier-0 Dual-Layer Cache & Checking API Keys...")
    load_dotenv(ROOT_DIR / ".env")
    from harness.cache import DualLayerCache

    cache = DualLayerCache(db_path=ROOT_DIR / "cache" / "vibe_video_cache.db")
    print(f"  [OK] SQLite WAL Cache ready: {cache.db_path.relative_to(ROOT_DIR)}")

    for key in ("GEMINI_API_KEY", "PEXELS_API_KEY"):
        status = "SET" if os.getenv(key) else "NOT SET (optional - will use fallback)"
        print(f"  [ENV] {key}: {status}")


def main() -> None:
    parser = argparse.ArgumentParser(description="vibe-video-producer Environment Setup")
    parser.add_argument("--check-only", action="store_true", help="Check dependencies without running pip install")
    args = parser.parse_args()

    print("=== vibe-video-producer Harness Environment Setup ===")
    prepare_directories()
    pkg_ok = check_and_install_packages(auto_install=not args.check_only)
    ff_ok = check_ffmpeg()
    skill_ok = check_skill_and_fonts()
    init_cache_and_env()

    if pkg_ok and ff_ok and skill_ok:
        print("\n=== Setup Complete: Harness is 100% READY ===")
    else:
        print("\n=== Setup Finished with Warnings/Errors (see above) ===")
        sys.exit(1)


if __name__ == "__main__":
    main()
