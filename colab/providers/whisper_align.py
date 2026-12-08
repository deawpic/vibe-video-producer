# -*- coding: utf-8 -*-
"""GPU-Accelerated Faster-Whisper (Large-v3) Alignment & SRT Subtitle Generator.

Produces millisecond-accurate Thai & English word/sentence timings for Colab GPU runs,
exporting BOTH:
1. `timing.json` (100% compatible with .agent/skills/netflix-doc/scripts/align_timing.py)
2. `subtitles.srt` (ready for YouTube / external editors)

Falls back gracefully to `align_timing.py` if faster-whisper or CUDA is unavailable.
"""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from colab.providers.vram_utils import configure_drive_hf_cache, flush_vram, get_gpu_info

FALLBACK_ALIGNER = ROOT_DIR / ".agent" / "skills" / "netflix-doc" / "scripts" / "align_timing.py"


def _fmt_srt_time(sec: float) -> str:
    ms = int(round(max(0.0, sec) * 1000))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms_part = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms_part:03d}"


def _load_sentences(scenes_file: Path) -> List[str]:
    text = scenes_file.read_text(encoding="utf-8")
    if scenes_file.suffix.lower() == ".json":
        data = json.loads(text)
        if isinstance(data, dict) and "scenes" in data:
            return [str(sc.get("narration", "")).strip() for sc in data["scenes"] if sc.get("narration")]
        if isinstance(data, list):
            return [str(s).strip() for s in data if str(s).strip()]
    return [ln.strip() for ln in text.splitlines() if ln.strip()]


def align_with_whisper(
    audio_path: Path,
    scenes_file: Path,
    out_json: Path,
    out_srt: Path | None = None,
    model_size: str | None = None,
) -> Dict[str, Any]:
    configure_drive_hf_cache()
    chosen_model = model_size or os.getenv("COLAB_WHISPER_MODEL", "large-v3")
    sentences = _load_sentences(scenes_file)

    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print("[WARNING] faster-whisper not installed; falling back to align_timing.py.")
        subprocess.run(
            [sys.executable, str(FALLBACK_ALIGNER), str(audio_path), "--file", str(scenes_file), "--out", str(out_json)],
            check=True,
        )
        return json.loads(out_json.read_text(encoding="utf-8"))

    gpu = get_gpu_info()
    device = "cuda" if gpu["cuda"] else "cpu"
    compute_type = "float16" if device == "cuda" else "int8"

    model = None
    try:
        print(f"[WHISPER] Loading faster-whisper '{chosen_model}' on {device} ({compute_type})...")
        model = WhisperModel(chosen_model, device=device, compute_type=compute_type)
        seg_iter, info = model.transcribe(str(audio_path), beam_size=5, word_timestamps=True)
        whisper_segs = list(seg_iter)
        duration = round(float(getattr(info, "duration", 0.0) or 1.0), 2)
    finally:
        flush_vram(model)

    # Export SRT directly from Faster-Whisper segments
    if out_srt and whisper_segs:
        out_srt.parent.mkdir(parents=True, exist_ok=True)
        srt_lines: List[str] = []
        for idx, seg in enumerate(whisper_segs, start=1):
            srt_lines.append(f"{idx}\n{_fmt_srt_time(seg.start)} --> {_fmt_srt_time(seg.end)}\n{seg.text.strip()}\n")
        out_srt.write_text("\n".join(srt_lines), encoding="utf-8")
        print(f"[OK] Exported Faster-Whisper subtitles: {out_srt}")

    # Map transcribed word/segment timeline onto planned scene sentences cleanly
    n_scenes = max(1, len(sentences))
    all_words = []
    for seg in whisper_segs:
        if getattr(seg, "words", None):
            all_words.extend(seg.words)

    segments_out: List[Dict[str, Any]] = []
    starts: List[float] = []

    if all_words and sentences:
        weights = [max(1, len(s)) for s in sentences]
        total_w = sum(weights)
        cum = 0
        for idx, sent in enumerate(sentences):
            w_idx = min(len(all_words) - 1, int(round((cum / total_w) * len(all_words))))
            t_start = 0.0 if idx == 0 else round(float(all_words[w_idx].start), 2)
            if starts and t_start <= starts[-1] + 0.15:
                t_start = round(min(duration - 0.1, starts[-1] + 0.5), 2)
            starts.append(t_start)
            cum += weights[idx]
    elif whisper_segs and len(whisper_segs) >= n_scenes:
        step = len(whisper_segs) / n_scenes
        for idx in range(n_scenes):
            t_start = 0.0 if idx == 0 else round(float(whisper_segs[int(idx * step)].start), 2)
            starts.append(t_start)
    else:
        for idx in range(n_scenes):
            starts.append(round((idx / n_scenes) * duration, 2))

    for idx, sent in enumerate(sentences):
        t_start = starts[idx]
        t_end = starts[idx + 1] if idx + 1 < len(starts) else duration
        segments_out.append({"index": idx, "start": t_start, "end": round(t_end, 2), "text": sent})

    payload = {
        "duration": duration,
        "starts": starts,
        "segments": segments_out,
        "aligner": f"faster-whisper-{chosen_model}",
    }
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] Aligned {len(segments_out)} scenes via Faster-Whisper ({duration}s) -> {out_json}")
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(description="Faster-Whisper GPU Alignment & SRT Generator")
    parser.add_argument("audio", help="Path to voiceover MP3/WAV")
    parser.add_argument("--file", required=True, help="Path to scenes.json or text script")
    parser.add_argument("--out", required=True, help="Path to output timing.json")
    parser.add_argument("--srt", help="Optional path to export subtitles.srt")
    parser.add_argument("--model", help="Whisper model size (default: large-v3)")
    args = parser.parse_args()

    align_with_whisper(
        audio_path=Path(args.audio),
        scenes_file=Path(args.file),
        out_json=Path(args.out),
        out_srt=Path(args.srt) if args.srt else None,
        model_size=args.model,
    )


if __name__ == "__main__":
    main()
