# -*- coding: utf-8 -*-
"""Paul Kimmy — Netflix-Style Cinema Sound Bed Synthesizer (zero external downloads).
Adapted for vibe-video-producer (UTF-8 & Windows-safe).

Usage:
  python sound_bed.py cues.json out.wav
"""
import json
import sys
import wave
from pathlib import Path
import numpy as np


def synthesize_sound_bed(cues_path: str, out_wav_path: str) -> float:
    """Synthesize a 48 kHz mono 16-bit cinema sound bed WAV from cues.json."""
    with open(cues_path, "r", encoding="utf-8") as f:
        c = json.load(f)

    sr = 48000
    duration = max(1.0, float(c.get("duration", 60.0)))
    n = int(sr * duration)
    t = np.arange(n) / sr
    rng = np.random.default_rng(42)

    # Dark cinema analog tension pad
    pad = sum(
        a * np.sin(2 * np.pi * freq * t + np.sin(2 * np.pi * 0.06 * t) * 1.8)
        for freq, a in [(41.2, 1.0), (55.0, 0.7), (82.4, 0.45), (110.0, 0.25)]
    )
    pad *= 0.55 + 0.45 * np.sin(2 * np.pi * t / 19.0) ** 2
    fade_len = min(2.5, duration * 0.25)
    pad *= np.clip(t / max(0.1, fade_len), 0, 1) * np.clip((duration - t) / max(0.1, fade_len), 0, 1)
    for p in c.get("tension", []):
        pad *= 1.0 + 0.65 * np.exp(-((t - float(p)) / 4.5) ** 2)
    x = pad / (np.abs(pad).max() + 1e-9) * 0.16

    # Subtle cinema pulse
    if duration > 10.0:
        for b in np.arange(8.0, max(8.0, duration - 2.0), 1.5):
            i = int(b * sr)
            length = min(int(0.28 * sr), n - i)
            if length > 0:
                lt = np.arange(length) / sr
                x[i:i + length] += 0.07 * np.sin(2 * np.pi * 46 * lt) * np.exp(-lt * 16)

    def add(sig: np.ndarray, at_sec: float, gain: float) -> None:
        i = int(at_sec * sr)
        if i >= n or i < 0:
            return
        end_idx = min(n, i + len(sig))
        x[i:end_idx] += gain * sig[:end_idx - i]

    # Sub-bass boom
    bt = np.arange(int(1.8 * sr)) / sr
    boom = np.sin(2 * np.pi * (85 * np.exp(-bt * 4.5) + 32) * bt) * np.exp(-bt * 3.2)
    for ts in c.get("boom", []):
        add(boom, float(ts), 0.55)

    # Risers
    for a, b in c.get("riser", []):
        span = max(0.1, float(b) - float(a))
        length = max(1, int(span * sr))
        rt = np.arange(length) / sr
        prog = rt / span
        riser = np.sin(2 * np.pi * (55 + 220 * prog ** 2) * rt) * (prog ** 2)
        riser += 0.25 * rng.normal(0, 1, length) * (prog ** 2)
        add(riser, float(a), 0.22)

    # Whoosh
    def make_whoosh(d: float = 0.55) -> np.ndarray:
        length = int(d * sr)
        r = rng.normal(0, 1, length)
        env = np.sin(np.linspace(0, np.pi, length)) ** 2
        y = np.zeros(length)
        acc = 0.0
        for k in range(length):
            acc += (0.02 + 0.25 * env[k]) * (r[k] - acc)
            y[k] = acc
        return y * env / (np.abs(y).max() + 1e-9)

    w_sfx = make_whoosh()
    for ts in c.get("whoosh", []):
        add(w_sfx, float(ts), 0.25)

    # Chat pop-up ping
    ct = np.arange(int(0.18 * sr)) / sr
    chat_sfx = (np.sin(2 * np.pi * 980 * ct) + 0.5 * np.sin(2 * np.pi * 1470 * ct)) * np.exp(-ct * 28)
    for ts in c.get("chat", []):
        add(chat_sfx, float(ts), 0.20)

    # Typing clicks
    click = rng.normal(0, 1, int(0.025 * sr)) * np.exp(-np.arange(int(0.025 * sr)) / sr * 260)
    for ts, n_chars in c.get("type", []):
        for k in range(int(n_chars)):
            add(click, float(ts) + k * 0.045, 0.10)

    # Thud
    tt = np.arange(int(0.9 * sr)) / sr
    thud = np.sin(2 * np.pi * (75 * np.exp(-tt * 7) + 38) * tt) * np.exp(-tt * 8)
    for ts in c.get("thud", []):
        add(thud, float(ts), 0.42)

    # CCTV hum/static
    for a, b in c.get("cctv", []):
        length = max(1, int((float(b) - float(a)) * sr))
        ct2 = np.arange(length) / sr
        hum = 0.4 * np.sin(2 * np.pi * 60 * ct2) + 0.6 * rng.normal(0, 0.35, length)
        add(hum, float(a), 0.08)

    pcm = np.clip(x, -0.98, 0.98)
    pcm16 = (pcm * 32767.0).astype(np.int16)
    out_path = Path(out_wav_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm16.tobytes())
    print(f"[OK] Wrote cinema sound bed: {out_path} ({duration:.2f}s)")
    return duration


def main() -> None:
    if len(sys.argv) < 3:
        print("Usage: python sound_bed.py cues.json out.wav", file=sys.stderr)
        sys.exit(1)
    synthesize_sound_bed(sys.argv[1], sys.argv[2])


if __name__ == "__main__":
    main()
