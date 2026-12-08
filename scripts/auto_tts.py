# -*- coding: utf-8 -*-
"""Multi-Provider Voiceover TTS Generator for vibe-video-producer.

Supported Providers (--provider):
1. edge   : Microsoft Edge-TTS (free neural Thai/English voices)
2. gemini : Google AI Studio Gemini Native TTS (aistudio.google.com API,
            supports tone/style director prompt & Gemini voices via google-genai SDK or REST)
3. custom : Ingest user-provided MP3/WAV voiceover (e.g. downloaded from aistudio.google.com,
            ElevenLabs, Botnoi Voice, or microphone recording)

Features:
- Tier-0 Dual-Layer Cache lookup (avoids regenerating identical voiceovers)
- Exponential Backoff with Jitter for HTTP 429 & transient failures
- Supports --text, --text-file, or --from-scenes JSON
"""

import argparse
import asyncio
import base64
import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
import wave
from pathlib import Path
from typing import Optional

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from harness.cache import DualLayerCache, backoff_retry

GEMINI_VOICES = {
    "Kore", "Puck", "Zephyr", "Charon", "Fenrir", "Aoede",
    "Leda", "Orus", "Sulafat", "Achird", "Gacrux", "Enceladus",
    "Umbriel", "Algieba", "Despina", "Erinome", "Algenib", "Rasalgethi",
    "Laomedeia", "Alnilam", "Schedar", "Pulcherrima", "Zubenelgenubi",
    "Vindemiatrix", "Sadachbia", "Sadaltager", "Callirrhoe", "Autonoe",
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


def _pcm_to_wav_file(pcm_bytes: bytes, wav_path: Path, sample_rate: int = 24000) -> None:
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)


def _convert_wav_to_mp3(wav_path: Path, mp3_path: Path) -> None:
    mp3_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-i", str(wav_path),
            "-c:a", "libmp3lame", "-b:a", "192k",
            str(mp3_path),
        ],
        check=True,
    )


async def _synthesize_edge_async(text: str, output_file: str, voice: str, rate: str, pitch: str) -> None:
    import edge_tts

    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
    await communicate.save(output_file)


def _synthesize_gemini_tts(
    text: str,
    out_path: Path,
    voice: str,
    model_id: str,
    style_prompt: str = "",
) -> None:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is required for --provider gemini. "
            "Set GEMINI_API_KEY in .env (from https://aistudio.google.com/apikey) "
            "or switch to --provider edge / --provider custom."
        )

    gemini_voice = voice if voice in GEMINI_VOICES else "Kore"
    prompt_text = f"{style_prompt.strip()}\n\n{text.strip()}" if style_prompt.strip() else text.strip()

    audio_bytes: Optional[bytes] = None
    mime_type: str = "audio/L16;rate=24000"

    # Attempt 1: Official google-genai SDK
    try:
        from google import genai
        from google.genai import types

        def _sdk_call():
            client = genai.Client(api_key=api_key)
            return client.models.generate_content(
                model=model_id,
                contents=prompt_text,
                config=types.GenerateContentConfig(
                    response_modalities=["AUDIO"],
                    speech_config=types.SpeechConfig(
                        voice_config=types.VoiceConfig(
                            prebuilt_voice_config=types.PrebuiltVoiceConfig(
                                voice_name=gemini_voice,
                            )
                        )
                    ),
                ),
            )

        resp = backoff_retry(_sdk_call, max_attempts=3, base_delay_sec=1.5)
        for cand in getattr(resp, "candidates", []) or []:
            content = getattr(cand, "content", None)
            for part in getattr(content, "parts", []) or []:
                inline = getattr(part, "inline_data", None)
                if inline and getattr(inline, "data", None):
                    raw = inline.data
                    audio_bytes = base64.b64decode(raw) if isinstance(raw, str) else bytes(raw)
                    mime_type = getattr(inline, "mime_type", mime_type) or mime_type
                    break
            if audio_bytes:
                break
    except ImportError:
        # Attempt 2: Zero-dependency Google AI Studio REST API
        endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent"
        payload = {
            "contents": [{"parts": [{"text": prompt_text}]}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {
                    "voiceConfig": {
                        "prebuiltVoiceConfig": {"voiceName": gemini_voice}
                    }
                },
            },
        }
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")

        def _rest_call() -> dict:
            req = urllib.request.Request(
                endpoint,
                data=body,
                headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=120) as resp:
                return json.loads(resp.read().decode("utf-8"))

        data = backoff_retry(_rest_call, max_attempts=3, base_delay_sec=1.5)
        for cand in data.get("candidates", []):
            for part in cand.get("content", {}).get("parts", []):
                inline = part.get("inlineData") or part.get("inline_data")
                if inline and inline.get("data"):
                    audio_bytes = base64.b64decode(inline["data"])
                    mime_type = inline.get("mimeType") or inline.get("mime_type") or mime_type
                    break
            if audio_bytes:
                break

    if not audio_bytes:
        raise RuntimeError(f"Gemini TTS ({model_id}) returned no audio payload.")

    # Save according to mime_type & target extension
    is_pcm = ("l16" in mime_type.lower()) or ("pcm" in mime_type.lower()) or (not audio_bytes.startswith((b"RIFF", b"ID3", b"\xff\xfb")))
    if is_pcm:
        temp_wav = out_path.with_suffix(".gemini_tmp.wav")
        _pcm_to_wav_file(audio_bytes, temp_wav, sample_rate=24000)
        if out_path.suffix.lower() == ".wav":
            shutil.move(str(temp_wav), str(out_path))
        else:
            _convert_wav_to_mp3(temp_wav, out_path)
            temp_wav.unlink(missing_ok=True)
    else:
        out_path.write_bytes(audio_bytes)


def generate_tts(
    text: str,
    output_file: str,
    provider: str = "edge",
    voice: str = "th-TH-NiwatNeural",
    rate: str = "+0%",
    pitch: str = "+0Hz",
    tts_model: Optional[str] = None,
    style_prompt: str = "",
    custom_audio: Optional[str] = None,
    ref_audio: Optional[str] = None,
    ref_text: str = "",
    use_cache: bool = True,
) -> Path:
    _load_dotenv()
    out_path = Path(output_file)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if provider == "colab_f5":
        from colab.providers.f5_tts_th import synthesize_f5_tts

        return synthesize_f5_tts(
            text=text,
            output_file=str(out_path),
            ref_audio=ref_audio,
            ref_text=ref_text,
            use_cache=use_cache,
        )

    if provider == "custom":
        if not custom_audio or not Path(custom_audio).exists():
            raise FileNotFoundError(f"Custom audio file not found: {custom_audio}")
        shutil.copy2(custom_audio, out_path)
        print(f"[CUSTOM-AUDIO] Using user-supplied voiceover: {custom_audio} -> {out_path}")
        return out_path

    model_id = tts_model or os.getenv("GEMINI_TTS_MODEL", "gemini-2.5-flash-preview-tts")
    cache = DualLayerCache(db_path=ROOT_DIR / "cache" / "vibe_video_cache.db")
    cache_key = cache.generate_cache_key(
        f"tts_{provider}",
        "synthesize",
        {
            "text": text,
            "voice": voice,
            "rate": rate,
            "pitch": pitch,
            "model": model_id if provider == "gemini" else "edge",
            "style": style_prompt,
        },
    )
    cached_audio_dir = ROOT_DIR / "cache" / "tts_audio"
    cached_audio_dir.mkdir(parents=True, exist_ok=True)
    ext = out_path.suffix.lower() or ".mp3"
    cached_file = cached_audio_dir / f"{cache_key[:24]}{ext}"

    if use_cache:
        meta = cache.get(cache_key)
        if meta and cached_file.exists() and cached_file.stat().st_size > 0:
            shutil.copy2(cached_file, out_path)
            print(f"[CACHE-HIT] Reused cached voiceover ({provider}): {out_path}")
            return out_path

    if provider == "gemini":
        _synthesize_gemini_tts(
            text=text,
            out_path=out_path,
            voice=voice,
            model_id=model_id,
            style_prompt=style_prompt,
        )
    else:
        def _run_edge() -> None:
            asyncio.run(_synthesize_edge_async(text, str(out_path), voice, rate, pitch))

        backoff_retry(_run_edge, max_attempts=3, base_delay_sec=1.5)

    if not out_path.exists() or out_path.stat().st_size == 0:
        raise RuntimeError(f"TTS ({provider}) failed to produce a valid audio file at {out_path}")

    if use_cache:
        shutil.copy2(out_path, cached_file)
        cache.set(
            cache_key,
            {"cached_path": str(cached_file), "provider": provider, "voice": voice, "chars": len(text)},
            tag="tts",
            query_raw=text[:120],
        )

    print(f"[OK] Generated voiceover [{provider} / {voice}]: {out_path}")
    return out_path


def _extract_script(args: argparse.Namespace) -> tuple[str, dict]:
    scene_meta: dict = {}
    if args.from_scenes:
        scene_meta = json.loads(Path(args.from_scenes).read_text(encoding="utf-8"))
        parts = [str(s.get("narration", "")).strip() for s in scene_meta.get("scenes", []) if s.get("narration")]
        return " ".join(parts), scene_meta
    if args.text_file:
        return Path(args.text_file).read_text(encoding="utf-8").strip(), scene_meta
    if args.text:
        return args.text.strip(), scene_meta
    return "", scene_meta


def main() -> None:
    parser = argparse.ArgumentParser(description="vibe-video-producer Multi-Provider TTS Generator")
    parser.add_argument(
        "--provider",
        choices=["edge", "gemini", "colab_f5", "custom"],
        help="TTS engine: edge (Edge-TTS), gemini (AI Studio Gemini TTS), colab_f5 (Colab GPU F5-TTS), custom (user file)",
    )
    parser.add_argument("--text", help="Voiceover narration text")
    parser.add_argument("--text-file", help="Path to UTF-8 text file containing script")
    parser.add_argument("--from-scenes", help="Path to scenes.json to join scene narrations")
    parser.add_argument("--audio", help="Custom audio file path (used when --provider custom)")
    parser.add_argument("--out", default="workspace/voiceover.mp3", help="Destination MP3/WAV path")
    parser.add_argument(
        "--voice",
        help="Voice name: Edge-TTS (th-TH-NiwatNeural, th-TH-PremwadeeNeural) or Gemini TTS (Kore, Puck, Charon, Zephyr, Aoede, Fenrir)",
    )
    parser.add_argument("--tts-model", help="Gemini TTS model ID (default: gemini-2.5-flash-preview-tts)")
    parser.add_argument("--style-prompt", default="", help="Director tone/style instruction for Gemini TTS")
    parser.add_argument("--ref-audio", help="Optional reference speaker audio for colab_f5 (with speaker consent)")
    parser.add_argument("--ref-text", default="", help="Optional reference transcript for colab_f5")
    parser.add_argument("--rate", default="+0%", help="Edge-TTS speech rate adjustment (e.g., +5%, -5%)")
    parser.add_argument("--pitch", default="+0Hz", help="Edge-TTS pitch adjustment (e.g., -2Hz, +2Hz)")
    parser.add_argument("--no-cache", action="store_true", help="Bypass Tier-0 audio cache")
    args = parser.parse_args()

    script, meta = _extract_script(args)
    provider = args.provider or str(meta.get("tts_provider", "edge"))
    default_voice = "Kore" if provider == "gemini" else "th-TH-NiwatNeural"
    voice = args.voice or str(meta.get("voice", default_voice))
    style_prompt = args.style_prompt or str(meta.get("tts_style_prompt", ""))
    tts_model = args.tts_model or meta.get("tts_model")

    if provider != "custom" and not script:
        print("[ERROR] Narration script is empty. Provide --text, --text-file, or --from-scenes.", file=sys.stderr)
        sys.exit(1)

    generate_tts(
        text=script,
        output_file=args.out,
        provider=provider,
        voice=voice,
        rate=args.rate,
        pitch=args.pitch,
        tts_model=tts_model,
        style_prompt=style_prompt,
        custom_audio=args.audio,
        ref_audio=args.ref_audio,
        ref_text=args.ref_text,
        use_cache=not args.no_cache,
    )


if __name__ == "__main__":
    main()
