# -*- coding: utf-8 -*-
"""Paul Kimmy — Bilingual (Thai & English) Voiceover Timing Aligner.
Adapted for vibe-video-producer (UTF-8 & Windows-safe).

Usage:
  python align_timing.py voiceover.mp3 "Sentence 1|Sentence 2|..."
  python align_timing.py voiceover.mp3 --file sentences.json
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


def get_duration(audio_path: str) -> float:
    """Measure exact audio duration in seconds using ffprobe."""
    res = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            audio_path,
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    raw = (res.stdout or "").strip()
    try:
        return max(0.5, float(raw))
    except ValueError:
        return 60.0


def weight_sentence(sentence: str) -> float:
    """Estimate speaking weight for both Thai (character clusters) and English (syllables)."""
    thai_chars = len(re.findall(r"[\u0E01-\u0E2E\u0E30-\u0E39\u0E40-\u0E44]", sentence))
    en_syl = sum(
        max(1, len(re.findall(r"[aeiouy]+", w.lower())))
        for w in re.findall(r"[A-Za-z0-9]+", sentence)
    )
    return max(1.0, thai_chars * 0.45 + en_syl * 1.0)


def align(audio_path: str, sentences: list[str]) -> tuple[list[float], float]:
    """Align sentence start timestamps against audio silence boundaries."""
    dur = get_duration(audio_path)
    if not sentences:
        return [], dur

    proc = subprocess.run(
        [
            "ffmpeg",
            "-i",
            audio_path,
            "-af",
            "silencedetect=n=-35dB:d=0.2",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    out = proc.stderr or ""
    st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", out)]
    en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", out)]

    speech: list[tuple[float, float]] = []
    t = 0.0
    for a, b in zip(st, en):
        if a > t:
            speech.append((t, a))
        t = b
    if dur > t:
        speech.append((t, dur))
    if not speech:
        speech = [(0.0, dur)]

    tot_speech = max(1e-3, sum(max(0.0, b - a) for a, b in speech))
    weights = [weight_sentence(s) for s in sentences]
    tot_w = max(1.0, sum(weights))

    def map_frac(frac: float) -> float:
        target = frac * tot_speech
        for a, b in speech:
            span = max(0.0, b - a)
            if target <= span:
                return a + target
            target -= span
        return dur

    cur = 0.0
    starts: list[float] = []
    for idx, w in enumerate(weights):
        if idx == 0:
            starts.append(0.0)
            cur += w
            continue
        est = map_frac(cur / tot_w)
        near = min(en + [0.0], key=lambda e: abs(e - est))
        chosen = near if abs(near - est) < 1.2 else est
        # Ensure strictly non-decreasing timestamps
        if starts and chosen <= starts[-1] + 0.15:
            chosen = min(dur - 0.1, starts[-1] + max(0.5, (w / tot_w) * dur * 0.5))
        starts.append(round(max(0.0, min(dur, chosen)), 2))
        cur += w
    return starts, dur


def _load_sentences_from_file(path_str: str) -> list[str]:
    p = Path(path_str)
    text = p.read_text(encoding="utf-8")
    if p.suffix.lower() == ".json":
        data = json.loads(text)
        if isinstance(data, list):
            return [str(s).strip() for s in data if str(s).strip()]
        if isinstance(data, dict) and "scenes" in data:
            return [str(sc.get("narration", "")).strip() for sc in data["scenes"] if sc.get("narration")]
    return [line.strip() for line in text.splitlines() if line.strip()]


def main() -> None:
    parser = argparse.ArgumentParser(description="Bilingual Thai/English Voiceover Timing Aligner")
    parser.add_argument("audio", nargs="?", default="vo.mp3", help="Path to voiceover MP3/WAV")
    parser.add_argument("sentences_raw", nargs="?", default="", help="Pipe-delimited sentences")
    parser.add_argument("--file", dest="sentences_file", help="Path to JSON or newline-delimited sentences file")
    parser.add_argument("--out", help="Optional JSON output path")
    args = parser.parse_args()

    if args.sentences_file:
        sentences = _load_sentences_from_file(args.sentences_file)
    elif args.sentences_raw:
        sentences = [s.strip() for s in args.sentences_raw.split("|") if s.strip()]
    else:
        sentences = ["Sample sentence one.", "Sample sentence two."]

    starts, dur = align(args.audio, sentences)
    payload = {
        "duration": round(dur, 2),
        "starts": starts,
        "segments": [
            {
                "index": i,
                "start": starts[i],
                "end": round(starts[i + 1] if i + 1 < len(starts) else dur, 2),
                "text": sentences[i],
            }
            for i in range(len(sentences))
        ],
    }
    output_json = json.dumps(payload, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(output_json, encoding="utf-8")
    print(output_json)


if __name__ == "__main__":
    main()
