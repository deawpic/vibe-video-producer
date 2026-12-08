# -*- coding: utf-8 -*-
"""Open-Source F5-TTS Thai/English Voiceover & Zero-Shot Voice Cloning for Colab GPU.

Features:
- Runs F5-TTS locally on Colab GPU ($0.00 API cost)
- Supports optional reference audio (`--ref-audio`) + reference text (`--ref-text`) for voice cloning
  (Use ONLY with explicit speaker consent!)
- Explicit VRAM cleanup (`flush_vram`) + Tier-0 SQLite Cache (`cache/vibe_video_cache.db`)
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from colab.providers.vram_utils import configure_drive_hf_cache, flush_vram
from harness.cache import DualLayerCache


def synthesize_f5_tts(
    text: str,
    output_file: str,
    ref_audio: Optional[str] = None,
    ref_text: str = "",
    model_name: str = "F5TTS_v1_Base",
    use_cache: bool = True,
) -> Path:
    configure_drive_hf_cache()
    out_path = Path(output_file)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    cache = DualLayerCache(db_path=ROOT_DIR / "cache" / "vibe_video_cache.db")
    cache_key = cache.generate_cache_key(
        "colab_f5",
        "synthesize",
        {"text": text, "ref_audio": ref_audio or "", "ref_text": ref_text, "model": model_name},
    )
    cached_dir = ROOT_DIR / "cache" / "tts_audio"
    cached_dir.mkdir(parents=True, exist_ok=True)
    ext = out_path.suffix.lower() or ".wav"
    cached_file = cached_dir / f"{cache_key[:24]}{ext}"

    if use_cache:
        meta = cache.get(cache_key)
        if meta and cached_file.exists() and cached_file.stat().st_size > 0:
            shutil.copy2(cached_file, out_path)
            print(f"[CACHE-HIT] Reused F5-TTS voiceover: {out_path}")
            return out_path

    temp_wav = out_path.with_suffix(".f5_tmp.wav")
    try:
        # Prefer installed f5-tts CLI (f5-tts_infer-cli) when available
        cli = shutil.which("f5-tts_infer-cli")
        if cli:
            cmd = [
                cli,
                "--model", model_name,
                "--gen_text", text,
                "--output_dir", str(temp_wav.parent),
                "--output_file", temp_wav.name,
            ]
            if ref_audio and Path(ref_audio).exists():
                cmd.extend(["--ref_audio", str(ref_audio)])
            if ref_text:
                cmd.extend(["--ref_text", ref_text])
            subprocess.run(cmd, check=True)
        else:
            from f5_tts.api import F5TTS

            f5 = F5TTS(model=model_name)
            try:
                f5.infer(
                    ref_file=ref_audio or "",
                    ref_text=ref_text,
                    gen_text=text,
                    file_wave=str(temp_wav),
                )
            finally:
                flush_vram(f5)
    finally:
        flush_vram()

    if not temp_wav.exists() or temp_wav.stat().st_size == 0:
        raise RuntimeError(
            "F5-TTS did not produce audio. Ensure `pip install f5-tts` is installed on Colab GPU "
            "or switch to --tts-provider edge / gemini."
        )

    if out_path.suffix.lower() == ".wav":
        shutil.move(str(temp_wav), str(out_path))
    else:
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(temp_wav), "-c:a", "libmp3lame", "-b:a", "192k", str(out_path)],
            check=True,
        )
        temp_wav.unlink(missing_ok=True)

    if use_cache and out_path.exists() and out_path.stat().st_size > 0:
        shutil.copy2(out_path, cached_file)
        cache.set(
            cache_key,
            {"source": "colab_f5", "model": model_name, "cached_path": str(cached_file)},
            tag="tts",
            query_raw=text[:120],
        )

    print(f"[OK] Synthesized F5-TTS voiceover ($0.00 API): {out_path}")
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Colab GPU F5-TTS Voiceover Synthesizer")
    parser.add_argument("--text", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--ref-audio", help="Optional reference speaker audio for cloning (with speaker consent)")
    parser.add_argument("--ref-text", default="", help="Transcript of reference audio")
    parser.add_argument("--model", default="F5TTS_v1_Base")
    parser.add_argument("--no-cache", action="store_true")
    args = parser.parse_args()

    synthesize_f5_tts(
        text=args.text,
        output_file=args.out,
        ref_audio=args.ref_audio,
        ref_text=args.ref_text,
        model_name=args.model,
        use_cache=not args.no_cache,
    )


if __name__ == "__main__":
    main()
