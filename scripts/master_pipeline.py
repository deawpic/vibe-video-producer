# -*- coding: utf-8 -*-
"""vibe-video-producer Universal Multi-Style & Multi-Provider Master Pipeline.

Orchestrates end-to-end 1080p video production for ANY genre/style:
1. Pre-flight Safety & FinOps Gates (RedFlagInterceptor + RunawayBudgetGuard)
2. Optional Master Prompt Pack Export (--export-prompts / --prompts-only)
3. Optional User Stock Auto-Discovery (--stocks-dir workspace/user_stocks/<slug>)
4. Multi-Provider Voiceover: Edge-TTS / Google AI Studio Gemini TTS / Custom Audio
5. Exact Bilingual Speech Timing Alignment (align_timing.py)
6. Multi-Provider Visual/Video Acquisition: Pexels (Photo & Video) / Gemini Imagen /
   Google AI Studio Gemini Image / Google AI Studio Veo / User Stock / Style Procedural
7. Dual-Mode 1080p Rendering: "fullscreen_cut" (All Styles + Live Video Clips) OR
   "evidence_board" (Netflix 2.5D Documentary Canvas) + Visual QC Contact Sheet
8. Optional CCTV Insert Splice + Cinema Sound Bed OR User BGM (-14 LUFS Mastering)
9. Iron Law Verification (ffprobe) + Clean UTF-8 Production Report + JSONL Trajectory
"""

import argparse
import json
import math
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from harness.document import export_markdown_document
from harness.guardrails import RedFlagInterceptor, RunawayBudgetGuard, TrajectoryLogger
from harness.mermaid_guardian import MermaidUnicodeGuardian
from harness.verifier import GroundingOracle, MediaOutputVerifier

SKILL_SCRIPTS_DIR = ROOT_DIR / ".agent" / "skills" / "netflix-doc" / "scripts"
FPS = 30

ALL_THEMES = [
    "crime", "scandal", "news", "history", "cinematic_noir", "horror",
    "tech_neon", "viral_shorts", "gaming_cyber", "anime_vibrant",
    "minimal_light", "corporate_clean", "education_warm", "lifestyle_vlog", "product_luxury",
]
NETFLIX_BOARD_THEMES = {"crime", "scandal", "history"}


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


def _slugify(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_\-]+", "_", name).strip("_")
    return cleaned or "vibe_production"


def run_step(
    cmd: List[str],
    stage: str,
    tool: str,
    tracer: TrajectoryLogger,
    artifacts: Optional[List[str]] = None,
) -> subprocess.CompletedProcess:
    print(f"\n[{stage}] RUN: {' '.join(cmd)}")
    t0 = time.perf_counter()
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    elapsed = time.perf_counter() - t0
    if res.stdout:
        print(res.stdout.strip())
    if res.returncode != 0:
        if res.stderr:
            print(res.stderr.strip(), file=sys.stderr)
        tracer.log_step(
            stage=stage,
            tool=tool,
            status="error",
            args={"cmd": cmd},
            output=(res.stderr or res.stdout),
            latency_sec=elapsed,
        )
        raise RuntimeError(f"Stage '{stage}' failed (exit code {res.returncode}).")
    tracer.log_step(
        stage=stage,
        tool=tool,
        status="ok",
        args={"cmd": cmd},
        output=res.stdout,
        latency_sec=elapsed,
        artifacts=artifacts,
    )
    return res


def build_render_and_audio_configs(
    scene_data: Dict[str, Any],
    segments: List[Dict[str, Any]],
    total_duration: float,
    aspect: str,
    theme: str,
    render_mode: str,
    bg_path: Optional[Path],
    scene_assets: List[Path],
    enable_subtitles: bool,
) -> tuple[Dict[str, Any], Dict[str, Any]]:
    scenes = scene_data.get("scenes", [])
    n_scenes = max(1, len(scenes))

    keyframes: List[List[float]] = []
    cards: List[Dict[str, Any]] = []
    fullscreen_clips: List[Dict[str, Any]] = []
    chapters: List[List[Any]] = []
    lower_thirds: List[List[Any]] = []
    chats: List[List[Any]] = []
    subtitles: List[List[Any]] = []
    letterbox: List[List[float]] = []

    cues: Dict[str, Any] = {
        "duration": round(total_duration, 2),
        "boom": [],
        "riser": [],
        "whoosh": [],
        "chat": [],
        "type": [],
        "thud": [],
        "cctv": [],
        "tension": [],
    }

    # Optional 2.39:1 letterbox for 16:9 cinematic/documentary styles
    use_letterbox = bool(scene_data.get("letterbox", render_mode == "evidence_board"))
    if aspect == "16:9" and use_letterbox:
        cold_end = min(total_duration * 0.28, 6.0)
        letterbox.append([0.0, round(cold_end, 2)])
        if cold_end > 1.5:
            cues["riser"].append([0.2, round(cold_end - 0.1, 2)])
            cues["boom"].append(round(cold_end, 2))

    project_title = str(scene_data.get("title", "VIDEO PRODUCTION")).strip()
    subtitle_tag = str(scene_data.get("subtitle", theme.upper().replace("_", " "))).strip()
    if scene_data.get("show_opening_lower_third", True):
        lower_thirds.append([0.8, min(3.6, max(1.8, total_duration * 0.28)), project_title[:42], subtitle_tag[:48]])

    base_x = 1700.0
    step_x = min(920.0, 2200.0 / max(1, n_scenes - 1)) if n_scenes > 1 else 0.0
    base_zoom = 1.05 if aspect == "16:9" else 0.92
    card_w = 780 if aspect == "16:9" else 680

    for idx, scene in enumerate(scenes):
        seg = segments[idx] if idx < len(segments) else {
            "start": round(idx * (total_duration / n_scenes), 2),
            "end": round((idx + 1) * (total_duration / n_scenes), 2),
        }
        t_start = float(seg["start"])
        t_end = float(seg["end"])
        span = max(0.8, t_end - t_start)

        cx = base_x + idx * step_x
        cy = 2050.0 + (-140.0 if idx % 2 == 0 else 140.0)
        rot = -2.2 if idx % 2 == 0 else 2.2

        move_t = t_start if idx == 0 else min(t_end - 0.2, t_start + 0.55)
        keyframes.append([round(move_t, 2), round(cx, 1), round(cy, 1), round(base_zoom, 3), round(rot * 0.25, 2)])
        keyframes.append([round(t_end, 2), round(cx + 35.0, 1), round(cy - 15.0, 1), round(base_zoom + 0.08, 3), round(-rot * 0.15, 2)])

        asset_path = str(scene_assets[idx]) if idx < len(scene_assets) else None
        caption = str(scene.get("on_screen_text", "")).strip() or None

        if scene.get("doc_lines"):
            doc_lines = []
            for dl in scene["doc_lines"]:
                if isinstance(dl, (list, tuple)) and len(dl) >= 3:
                    doc_lines.append([str(dl[0]), str(dl[1]), int(dl[2]), bool(dl[3]) if len(dl) > 3 else False])
                else:
                    doc_lines.append([str(dl), "mono_bold", 21, False])
            doc_header = str(scene.get("doc_header", caption or "KEY HIGHLIGHTS"))
            cards.append({
                "type": "doc",
                "header": doc_header,
                "lines": doc_lines,
                "circle_line": scene.get("circle_line", max(0, len(doc_lines) - 1)),
                "ww": card_w,
                "cx": cx,
                "cy": cy,
                "rot": rot,
                "appear_t": max(0.0, round(t_start - 0.1, 2)),
                "connect_prev": idx > 0,
            })
            fullscreen_clips.append({
                "type": "doc",
                "start": round(t_start, 2),
                "end": round(t_end, 2),
                "header": doc_header,
                "lines": doc_lines,
                "caption": caption,
            })
            cues["type"].append([round(t_start + 0.2, 2), min(18, len(doc_lines) * 4)])
            cues["thud"].append(round(t_start + 0.6, 2))
        else:
            cards.append({
                "type": "photo",
                "path": asset_path,
                "caption": caption,
                "ww": card_w,
                "cx": cx,
                "cy": cy,
                "rot": rot,
                "appear_t": max(0.0, round(t_start - 0.1, 2)),
                "connect_prev": idx > 0,
            })
            fullscreen_clips.append({
                "type": "media",
                "start": round(t_start, 2),
                "end": round(t_end, 2),
                "path": asset_path,
                "caption": caption,
            })
            if idx > 0:
                cues["whoosh"].append(round(t_start, 2))

        if scene.get("chapter_label") or scene.get("chapter_title"):
            ch_lbl = str(scene.get("chapter_label", f"CHAPTER {idx + 1:02d}"))
            ch_ttl = str(scene.get("chapter_title", caption or project_title))
            chapters.append([round(t_start, 2), min(1.8, max(1.1, span * 0.35)), ch_lbl, ch_ttl])
            cues["boom"].append(round(t_start, 2))

        lt = scene.get("lower_third")
        if isinstance(lt, dict) and lt.get("name"):
            lower_thirds.append([
                round(t_start + 0.3, 2),
                min(3.8, max(1.6, span - 0.4)),
                str(lt["name"]),
                str(lt.get("subtitle", "")),
            ])

        for c_idx, msg in enumerate(scene.get("chat_messages", [])):
            if isinstance(msg, dict) and msg.get("text"):
                msg_t = round(t_start + 0.4 + c_idx * 1.1, 2)
                if msg_t < t_end:
                    chats.append([
                        msg_t,
                        max(1.5, round(t_end - msg_t, 2)),
                        str(msg.get("sender", "SOURCE")),
                        str(msg["text"]),
                        bool(msg.get("is_right", c_idx % 2 == 1)),
                    ])
                    cues["chat"].append(msg_t)

        if enable_subtitles and scene.get("narration"):
            subtitles.append([round(t_start, 2), round(t_end, 2), str(scene["narration"]).strip()])

        if idx == n_scenes // 2:
            cues["tension"].append(round(t_start + span * 0.5, 2))

    cctv_cfg = scene_data.get("cctv_insert")
    if isinstance(cctv_cfg, dict) and cctv_cfg.get("enabled", False):
        c_start = float(cctv_cfg.get("start_sec", max(1.0, total_duration * 0.5)))
        c_dur = float(cctv_cfg.get("duration_sec", min(3.5, total_duration * 0.25)))
        if c_start + c_dur < total_duration:
            cues["cctv"].append([round(c_start, 2), round(c_start + c_dur, 2)])

    render_cfg = {
        "aspect": aspect,
        "render_mode": render_mode,
        "theme": theme,
        "bg_style": str(scene_data.get("bg_style", "scene")),
        "bg_map_path": str(bg_path) if bg_path else None,
        "duration": round(total_duration, 2),
        "keyframes": keyframes,
        "letterbox": letterbox,
        "chapters": chapters,
        "lower_thirds": lower_thirds,
        "chats": chats,
        "subtitles": subtitles,
        "cards": cards,
        "fullscreen_clips": fullscreen_clips,
    }
    return render_cfg, cues


def export_production_report(
    scene_data: Dict[str, Any],
    output_mp4: Path,
    verify_report: Dict[str, Any],
    oracle_report: Dict[str, Any],
    budget_summary: Dict[str, Any],
    tracer: TrajectoryLogger,
    aspect: str,
    theme: str,
    render_mode: str,
    tts_provider: str,
    media_provider: str,
    bgm_source: str,
) -> Path:
    title = str(scene_data.get("title", "Vibe Video Production Report"))
    scenes = scene_data.get("scenes", [])

    scene_rows = "\n".join(
        f"| {i + 1} | {str(s.get('on_screen_text', '-')).replace('|', '/')} | {str(s.get('narration', ''))[:80].replace('|', '/')} |"
        for i, s in enumerate(scenes)
    )

    body = f"""## 1. Pipeline Execution Overview

```mermaid
flowchart LR
    Step1["1. Safety & FinOps Gate"] --> Step2["2. TTS ({tts_provider}) & Timing"]
    Step2 --> Step3["3. Media ({media_provider}) & Stocks"]
    Step3 --> Step4["4. 1080p Render ({render_mode})"]
    Step4 --> Step5["5. -14 LUFS Mastering & Verify"]
```

## 2. Final Video Verification (Iron Law `ffprobe`)

| Metric | Value |
| :--- | :--- |
| **Output Video** | `{output_mp4.name}` |
| **Verification Status** | `{"PASSED" if verify_report.get("passed") else "FAILED"}` |
| **Resolution / Aspect** | `{verify_report.get("width", 0)}x{verify_report.get("height", 0)}` (`{aspect}`) |
| **Duration** | `{verify_report.get("duration_sec", 0)}s` |
| **Codecs** | Video: `{verify_report.get("video_codec", "-")}` / Audio: `{verify_report.get("audio_codec", "-")}` |
| **File Size** | `{verify_report.get("size_mb", 0)} MB` |
| **Style / Render Mode** | `{theme}` / `{render_mode}` |
| **TTS / Media / BGM** | `{tts_provider}` / `{media_provider}` / `{bgm_source}` |
| **Grounding & Discretion Audit** | `{oracle_report.get("summary", "-")}` |
| **FinOps API Calls / Spend** | `{budget_summary.get("api_calls", 0)}` calls (`\\${budget_summary.get("estimated_cost_usd", 0.0):.2f}`) |
| **Colab GPU Compute Minutes** | `{budget_summary.get("colab_compute_minutes", 0.0):.2f}` min |
| **Trajectory Log** | `{tracer.log_path.name}` |

## 3. Scene Breakdown

| Scene | On-Screen Text | Narration Excerpt |
| :---: | :--- | :--- |
{scene_rows}
"""
    mermaid_audit = MermaidUnicodeGuardian.audit_markdown_text(body)
    return export_markdown_document(
        title=f"Production Report: {title}",
        markdown_content=mermaid_audit["sanitized_markdown"],
        filename=f"{output_mp4.stem}_report.md",
        output_dir=output_mp4.parent,
        include_pdf_guidance=False,
    )


def main() -> None:
    _load_dotenv()
    parser = argparse.ArgumentParser(description="vibe-video-producer Universal Master Pipeline")
    parser.add_argument("--scenes", default="workspace/sample_scenes.json", help="Path to scenes JSON")
    parser.add_argument("--aspect", choices=["16:9", "9:16"], help="Override aspect ratio")
    parser.add_argument("--theme", choices=ALL_THEMES, help="Override visual style theme (15 styles)")
    parser.add_argument("--render-mode", choices=["fullscreen_cut", "evidence_board"], help="Render mode override")
    parser.add_argument("--worker", default="local", choices=["local", "colab"], help="Execution worker: local | colab (PAID Colab SSH only)")
    parser.add_argument("--confirm-paid-tier", action="store_true", help="Confirm PAID Colab tier when using --worker colab (Free Tier SSH violates Google ToS)")
    parser.add_argument("--sync-mode", default="auto", choices=["auto", "drive", "sftp"], help="File sync channel for --worker colab (auto prefers Google Drive for Desktop)")
    parser.add_argument("--hwaccel", default="auto", choices=["auto", "nvenc", "cpu"], help="Video encoding hardware acceleration")
    parser.add_argument("--use-whisper", action="store_true", help="Use GPU Faster-Whisper alignment + SRT export when available")
    parser.add_argument("--tts-provider", choices=["edge", "gemini", "colab_f5", "custom"], help="Voiceover engine: edge | gemini | colab_f5 | custom")
    parser.add_argument("--tts-model", help="Gemini TTS model ID (e.g. gemini-2.5-flash-preview-tts)")
    parser.add_argument("--tts-style", help="Tone/style director instruction for Gemini TTS")
    parser.add_argument("--voice", help="Voice name (Edge-TTS or Gemini TTS)")
    parser.add_argument("--audio", help="Custom voiceover MP3/WAV path (skips TTS generation)")
    parser.add_argument(
        "--media-provider",
        choices=["auto", "pexels", "imagen", "gemini_image", "veo", "colab_flux", "colab_wan", "user_stock", "procedural"],
        help="Image/Video provider choice",
    )
    parser.add_argument("--media-type", choices=["image", "video"], help="Generate/fetch images or video clips")
    parser.add_argument("--image-model", help="Override Gemini Imagen or AI Studio Gemini Image model ID")
    parser.add_argument("--video-model", help="Override Google AI Studio Veo model ID")
    parser.add_argument("--bgm", help="Custom user background music MP3/WAV (Suno/Udio/stock) to duck under voiceover")
    parser.add_argument("--stocks-dir", help="Optional folder of user-created stocks to auto-merge before render")
    parser.add_argument("--export-prompts", action="store_true", help="Also export cross-platform Master Prompt Pack")
    parser.add_argument("--prompts-only", action="store_true", help="Export Master Prompt Pack only and exit")
    parser.add_argument("--output", help="Destination MP4 path")
    parser.add_argument("--stills-only", action="store_true", help="Render Visual QC contact sheet only and exit")
    parser.add_argument("--no-subtitles", action="store_true", help="Disable burned-in cinematic subtitles")
    parser.add_argument("--no-cache", action="store_true", help="Bypass Tier-0 media/TTS cache")
    parser.add_argument("--max-cost-usd", type=float, default=float(os.getenv("VIBE_MAX_COST_USD", "2.00")), help="FinOps USD cap")
    args = parser.parse_args()

    scenes_path = Path(args.scenes)
    if not scenes_path.exists():
        print(f"[ERROR] Scenes file not found: {scenes_path}", file=sys.stderr)
        sys.exit(1)

    if args.export_prompts or args.prompts_only:
        subprocess.run(
            [sys.executable, str(ROOT_DIR / "scripts" / "prompt_studio.py"), "--scenes", str(scenes_path)],
            check=True,
        )
        if args.prompts_only:
            return

    # Optional on-the-fly user stock auto-merge
    audio_override = args.audio
    bgm_override = args.bgm
    if args.stocks_dir:
        from scripts.stock_assembler import assemble_project

        scenes_path, stock_inv = assemble_project(scenes_path, Path(args.stocks_dir), strict_stocks=False)
        if not audio_override and stock_inv.get("voiceover"):
            audio_override = stock_inv["voiceover"]
        if not bgm_override and stock_inv.get("bgm"):
            bgm_override = stock_inv["bgm"]

    data: Dict[str, Any] = json.loads(scenes_path.read_text(encoding="utf-8"))
    scenes = data.get("scenes", [])
    if not scenes:
        print("[ERROR] scenes.json contains no scenes.", file=sys.stderr)
        sys.exit(1)

    aspect = args.aspect or str(data.get("aspect_ratio", "16:9"))
    theme = args.theme or str(data.get("theme", "news"))
    default_mode = "evidence_board" if theme in NETFLIX_BOARD_THEMES else "fullscreen_cut"
    render_mode = args.render_mode or str(data.get("render_mode", default_mode))
    tts_provider = "custom" if audio_override else (args.tts_provider or str(data.get("tts_provider", "edge")))
    media_provider = args.media_provider or str(data.get("media_provider", "auto"))
    media_type = args.media_type or str(data.get("media_type", "image"))
    voice = args.voice or str(data.get("voice", "Kore" if tts_provider == "gemini" else "th-TH-NiwatNeural"))
    slug = _slugify(str(data.get("slug") or scenes_path.stem))

    work_dir = ROOT_DIR / "workspace" / f"build_{slug}"
    work_dir.mkdir(parents=True, exist_ok=True)
    output_mp4 = Path(args.output) if args.output else (ROOT_DIR / "output" / f"{slug}_{aspect.replace(':', 'x')}.mp4")
    output_mp4.parent.mkdir(parents=True, exist_ok=True)

    tracer = TrajectoryLogger(run_id=slug, log_dir=ROOT_DIR / "logs")
    budget = RunawayBudgetGuard(max_cost_usd=args.max_cost_usd)

    # Pre-flight Safety & Grounding Gates
    safety_report = RedFlagInterceptor.enforce_safe_scene_data(data)
    budget.check_scene_plan(scene_count=len(scenes))
    full_script = " ".join(str(s.get("narration", "")).strip() for s in scenes if s.get("narration"))
    oracle = GroundingOracle()
    oracle_report = oracle.audit_text(full_script)
    tracer.log_step(
        stage="preflight",
        tool="guardrails",
        status="ok",
        args={
            "worker": args.worker,
            "hwaccel": args.hwaccel,
            "scenes": len(scenes),
            "aspect": aspect,
            "theme": theme,
            "render_mode": render_mode,
            "tts_provider": tts_provider,
            "media_provider": media_provider,
        },
        output=f"safety={safety_report['safe']}, oracle={oracle_report['summary']}",
    )

    # Optional Remote Offload to PAID Google Colab GPU Worker (SSH/SFTP)
    if args.worker == "colab":
        from scripts.colab_bridge import ColabSSHBridge, enforce_tos_notice

        enforce_tos_notice(confirm_paid_tier=args.confirm_paid_tier)
        extra_remote_args: List[str] = [
            "--aspect", aspect,
            "--theme", theme,
            "--render-mode", render_mode,
            "--tts-provider", tts_provider,
            "--media-provider", media_provider,
            "--media-type", media_type,
            "--voice", voice,
        ]
        if args.use_whisper:
            extra_remote_args.append("--use-whisper")
        if args.no_subtitles:
            extra_remote_args.append("--no-subtitles")
        if args.no_cache:
            extra_remote_args.append("--no-cache")

        bridge = ColabSSHBridge()
        offload_res = bridge.offload_pipeline(
            scenes_path=scenes_path,
            slug=slug,
            aspect=aspect,
            extra_args=extra_remote_args,
            stocks_dir=Path(args.stocks_dir) if args.stocks_dir else None,
            output_mp4=output_mp4,
            stills_only=args.stills_only,
            sync_mode=args.sync_mode,
        )
        budget.record_colab_compute(float(offload_res.get("colab_compute_minutes", 0.0)))
        tracer.log_step(
            stage="colab_offload",
            tool="colab_bridge.py",
            status="ok",
            output=json.dumps(offload_res, ensure_ascii=False),
            artifacts=[p for p in [offload_res.get("output_mp4"), offload_res.get("stills_path")] if p],
        )
        if args.stills_only:
            print(f"\n[QC-READY] Colab stills contact sheet pulled to: {offload_res.get('stills_path')}")
            return

        # Iron Law Verification MUST run locally via ffprobe (never trust remote self-report!)
        verify_report = MediaOutputVerifier.verify_video(output_mp4, expected_aspect=aspect, require_audio=True)
        tracer.log_step(
            stage="verify_delivery_local",
            tool="MediaOutputVerifier",
            status="ok" if verify_report["passed"] else "failed",
            output=json.dumps(verify_report, ensure_ascii=False),
            artifacts=[str(output_mp4)],
        )
        report_path = export_production_report(
            scene_data=data,
            output_mp4=output_mp4,
            verify_report=verify_report,
            oracle_report=oracle_report,
            budget_summary=budget.summary(),
            tracer=tracer,
            aspect=aspect,
            theme=theme,
            render_mode=render_mode,
            tts_provider=tts_provider,
            media_provider=media_provider,
            bgm_source="colab_gpu_worker",
        )
        print("\n================ COLAB HYBRID PRODUCTION COMPLETE ================")
        print(f"Final Video  : {output_mp4}")
        print(f"Report (.md) : {report_path}")
        print(f"Colab Compute: {budget.colab_compute_minutes:.2f} min ($0.00 API)")
        print(f"Verification : {'PASSED' if verify_report['passed'] else 'FAILED'} ({verify_report.get('width')}x{verify_report.get('height')}, {verify_report.get('duration_sec')}s)")
        if not verify_report["passed"]:
            print(f"Issues       : {verify_report.get('issues')}", file=sys.stderr)
            sys.exit(1)
        return

    # Stage 1: Voiceover
    if audio_override:
        voice_path = Path(audio_override)
        if not voice_path.exists():
            print(f"[ERROR] Custom audio file not found: {voice_path}", file=sys.stderr)
            sys.exit(1)
        tracer.log_step(stage="voiceover", tool="custom_audio", status="ok", artifacts=[str(voice_path)])
    else:
        voice_path = work_dir / "voiceover.mp3"
        tts_cmd = [
            sys.executable,
            str(ROOT_DIR / "scripts" / "auto_tts.py"),
            "--provider",
            tts_provider,
            "--from-scenes",
            str(scenes_path),
            "--out",
            str(voice_path),
            "--voice",
            voice,
        ]
        if args.tts_model:
            tts_cmd.extend(["--tts-model", args.tts_model])
        if args.tts_style:
            tts_cmd.extend(["--style-prompt", args.tts_style])
        if args.no_cache:
            tts_cmd.append("--no-cache")
        run_step(tts_cmd, "voiceover", f"auto_tts.py ({tts_provider})", tracer, artifacts=[str(voice_path)])

    # Stage 2: Exact Audio Timing Alignment (Faster-Whisper GPU optional -> align_timing.py fallback)
    timing_json_path = work_dir / "timing.json"
    whisper_script = ROOT_DIR / "colab" / "providers" / "whisper_align.py"
    if args.use_whisper and whisper_script.exists():
        srt_path = output_mp4.with_suffix(".srt")
        run_step(
            [
                sys.executable,
                str(whisper_script),
                str(voice_path),
                "--file", str(scenes_path),
                "--out", str(timing_json_path),
                "--srt", str(srt_path),
            ],
            "timing",
            "whisper_align.py",
            tracer,
            artifacts=[str(timing_json_path), str(srt_path)],
        )
    else:
        run_step(
            [
                sys.executable,
                str(SKILL_SCRIPTS_DIR / "align_timing.py"),
                str(voice_path),
                "--file",
                str(scenes_path),
                "--out",
                str(timing_json_path),
            ],
            "timing",
            "align_timing.py",
            tracer,
            artifacts=[str(timing_json_path)],
        )
    timing_data = json.loads(timing_json_path.read_text(encoding="utf-8"))
    total_duration = float(timing_data.get("duration", 12.0))
    segments = timing_data.get("segments", [])
    budget.check_scene_plan(scene_count=len(scenes), estimated_duration_sec=total_duration)

    # Stage 3: Story Background & Per-Scene Visuals / Videos
    bg_path: Optional[Path] = None
    if data.get("bg_image_path") and Path(str(data["bg_image_path"])).exists():
        bg_path = Path(str(data["bg_image_path"]))
    elif render_mode == "evidence_board" or data.get("bg_prompt"):
        bg_path = work_dir / "story_bg.jpg"
        bg_prompt = str(data.get("bg_prompt", f"atmospheric {theme} background clean framing"))
        bg_provider = "procedural" if media_provider == "user_stock" else media_provider
        budget.record_api_call("media_gen_bg", estimated_cost_usd=0.02 if bg_provider in ("imagen", "gemini_image") else 0.0)
        bg_cmd = [
            sys.executable,
            str(ROOT_DIR / "scripts" / "media_gen.py"),
            "--prompt", bg_prompt,
            "--out", str(bg_path),
            "--aspect", "16:9",
            "--theme", theme,
            "--provider", bg_provider,
            "--media-type", "image",
        ]
        if args.image_model:
            bg_cmd.extend(["--image-model", args.image_model])
        if args.no_cache:
            bg_cmd.append("--no-cache")
        run_step(bg_cmd, "media_bg", "media_gen.py", tracer, artifacts=[str(bg_path)])

    scene_assets: List[Path] = []
    for idx, scene in enumerate(scenes):
        if scene.get("doc_lines"):
            scene_assets.append(work_dir / f"doc_{idx:02d}.placeholder")
            continue
        existing = scene.get("media_path") or scene.get("image_path")
        if existing and Path(str(existing)).exists():
            scene_assets.append(Path(str(existing)))
            continue

        sc_provider = str(scene.get("media_provider") or media_provider)
        sc_type = str(scene.get("media_type") or ("video" if sc_provider in ("veo", "colab_wan") else media_type))
        ext = ".mp4" if sc_type == "video" else ".jpg"
        asset_out = work_dir / f"scene_{idx:02d}{ext}"
        prompt = str(scene.get("visual_prompt", f"{theme} scene {scene.get('on_screen_text', '')}"))

        est_cost = 0.0
        if sc_provider == "veo":
            est_cost = 0.35
        elif sc_provider in ("colab_flux", "colab_wan"):
            est_cost = 0.0
        elif sc_provider in ("imagen", "gemini_image") or (sc_provider == "auto" and os.getenv("GEMINI_API_KEY")):
            est_cost = 0.02
        budget.record_api_call(f"media_scene_{idx}", estimated_cost_usd=est_cost)

        mg_cmd = [
            sys.executable,
            str(ROOT_DIR / "scripts" / "media_gen.py"),
            "--prompt", prompt,
            "--out", str(asset_out),
            "--aspect", aspect,
            "--theme", theme,
            "--provider", sc_provider,
            "--media-type", sc_type,
        ]
        if args.image_model:
            mg_cmd.extend(["--image-model", args.image_model])
        if args.video_model:
            mg_cmd.extend(["--video-model", args.video_model])
        if args.no_cache:
            mg_cmd.append("--no-cache")
        run_step(mg_cmd, f"media_scene_{idx:02d}", f"media_gen.py ({sc_provider}/{sc_type})", tracer)

        # media_gen falls back to .jpg if video API failed/unavailable
        actual_path = asset_out if asset_out.exists() else asset_out.with_suffix(".jpg")
        scene_assets.append(actual_path)

    # Stage 4: Build Render & Cinema Audio Configs
    render_cfg, cues_cfg = build_render_and_audio_configs(
        scene_data=data,
        segments=segments,
        total_duration=total_duration,
        aspect=aspect,
        theme=theme,
        render_mode=render_mode,
        bg_path=bg_path,
        scene_assets=scene_assets,
        enable_subtitles=not args.no_subtitles,
    )
    render_cfg_path = work_dir / "render_config.json"
    cues_path = work_dir / "cues.json"
    render_cfg_path.write_text(json.dumps(render_cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    cues_path.write_text(json.dumps(cues_cfg, ensure_ascii=False, indent=2), encoding="utf-8")

    # Stage 5: Visual QC Contact Sheet
    stills_path = work_dir / "stills_grid.jpg"
    sample_ts = sorted({
        round(min(total_duration - 0.1, max(0.2, total_duration * frac)), 2)
        for frac in (0.08, 0.35, 0.65, 0.90)
    })
    run_step(
        [
            sys.executable,
            str(SKILL_SCRIPTS_DIR / "netflix_engine.py"),
            "--config", str(render_cfg_path),
            "--out", str(stills_path),
            "stills",
            ",".join(str(x) for x in sample_ts),
        ],
        "visual_qc",
        "netflix_engine.py",
        tracer,
        artifacts=[str(stills_path)],
    )

    if args.stills_only:
        print(f"\n[QC-READY] Stills contact sheet generated at: {stills_path}")
        return

    # Stage 6: Full 1080p Render
    board_mp4 = work_dir / "board_raw.mp4"
    total_frames = int(math.ceil(total_duration * FPS))
    run_step(
        [
            sys.executable,
            str(SKILL_SCRIPTS_DIR / "netflix_engine.py"),
            "--config", str(render_cfg_path),
            "--hwaccel", args.hwaccel,
            "--out", str(board_mp4),
            "full", "0", str(total_frames),
        ],
        "render_video",
        "netflix_engine.py",
        tracer,
        artifacts=[str(board_mp4)],
    )
    video_for_mux = board_mp4

    # Stage 6b: Optional CCTV Reconstruction Splice
    cctv_cfg = data.get("cctv_insert")
    if isinstance(cctv_cfg, dict) and cctv_cfg.get("enabled", False):
        c_start = float(cctv_cfg.get("start_sec", max(1.0, total_duration * 0.5)))
        c_dur = float(cctv_cfg.get("duration_sec", min(3.5, total_duration * 0.25)))
        s_frame = int(round(c_start * FPS))
        e_frame = int(round((c_start + c_dur) * FPS))
        if 0 < s_frame < e_frame < total_frames:
            cctv_mp4 = work_dir / "cctv_insert.mp4"
            spliced_mp4 = work_dir / "board_spliced.mp4"
            cctv_cmd = [
                sys.executable,
                str(SKILL_SCRIPTS_DIR / "cctv_engine.py"),
                "--aspect", aspect,
                "--duration", str(c_dur),
                "--hwaccel", args.hwaccel,
                "--label", str(cctv_cfg.get("label", "CAM-04 // EVIDENCE FEED")),
            ]
            if bg_path and bg_path.exists():
                cctv_cmd.extend(["--bg", str(bg_path)])
            cctv_cmd.extend(["full", str(cctv_mp4)])
            run_step(cctv_cmd, "render_cctv", "cctv_engine.py", tracer, artifacts=[str(cctv_mp4)])
            run_step(
                [
                    sys.executable,
                    str(ROOT_DIR / "scripts" / "video_mux.py"),
                    "splice", str(board_mp4), str(cctv_mp4), str(s_frame), str(e_frame), str(spliced_mp4),
                    "--hwaccel", args.hwaccel,
                ],
                "splice_cctv",
                "video_mux.py",
                tracer,
                artifacts=[str(spliced_mp4)],
            )
            video_for_mux = spliced_mp4

    # Stage 7: Cinema Sound Bed OR User BGM
    bgm_file = bgm_override or data.get("bgm_path")
    use_user_bgm = bool(bgm_file and Path(str(bgm_file)).exists())
    if use_user_bgm:
        bed_audio = Path(str(bgm_file))
        bgm_source = f"user_bgm ({bed_audio.name})"
        tracer.log_step(stage="sound_bed", tool="user_bgm", status="ok", artifacts=[str(bed_audio)])
    else:
        bed_audio = work_dir / "sound_bed.wav"
        bgm_source = "sound_bed.py"
        run_step(
            [sys.executable, str(SKILL_SCRIPTS_DIR / "sound_bed.py"), str(cues_path), str(bed_audio)],
            "sound_bed",
            "sound_bed.py",
            tracer,
            artifacts=[str(bed_audio)],
        )

    # Stage 8: Sidechain Duck + -14 LUFS Mastering
    mux_cmd = [
        sys.executable,
        str(ROOT_DIR / "scripts" / "video_mux.py"),
        "mux", str(video_for_mux), str(voice_path), str(bed_audio), str(output_mp4),
        "--hwaccel", args.hwaccel,
    ]
    if use_user_bgm:
        mux_cmd.append("--loop-bed")
    run_step(mux_cmd, "mix_and_mux", "video_mux.py", tracer, artifacts=[str(output_mp4)])

    # Stage 9: Iron Law Verification (ffprobe) & Clean Production Report
    verify_report = MediaOutputVerifier.verify_video(output_mp4, expected_aspect=aspect, require_audio=True)
    tracer.log_step(
        stage="verify_delivery",
        tool="MediaOutputVerifier",
        status="ok" if verify_report["passed"] else "failed",
        output=json.dumps(verify_report, ensure_ascii=False),
        artifacts=[str(output_mp4)],
    )
    report_path = export_production_report(
        scene_data=data,
        output_mp4=output_mp4,
        verify_report=verify_report,
        oracle_report=oracle_report,
        budget_summary=budget.summary(),
        tracer=tracer,
        aspect=aspect,
        theme=theme,
        render_mode=render_mode,
        tts_provider=tts_provider,
        media_provider=media_provider,
        bgm_source=bgm_source,
    )

    print("\n================ PRODUCTION COMPLETE ================")
    print(f"Final Video : {output_mp4}")
    print(f"QC Stills   : {stills_path}")
    print(f"Report (.md): {report_path}")
    print(f"Trace Log   : {tracer.log_path}")
    print(f"Verification: {'PASSED' if verify_report['passed'] else 'FAILED'} ({verify_report.get('width')}x{verify_report.get('height')}, {verify_report.get('duration_sec')}s, {verify_report.get('size_mb')} MB)")
    if not verify_report["passed"]:
        print(f"Issues      : {verify_report.get('issues')}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
