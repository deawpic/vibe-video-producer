---
name: universal-video-studio
description: >-
  Master multi-genre, multi-style, multi-provider video production orchestrator for vibe-video-producer.
  Supports ANY video genre (Cinematic, Documentary, Tech Review, News, Education, Corporate, Vlog,
  Product Ad, Viral Shorts/Reels, Anime, Storytelling, Horror) in 16:9 or 9:16 (TH/EN/Bilingual).
  Lets users choose TTS provider (Edge-TTS, Google AI Studio Gemini TTS, or Custom Audio),
  visual/video provider (Pexels Photo/Video, Gemini Imagen, AI Studio Gemini Image, AI Studio Veo,
  or User Stocks), generates cross-platform Master Prompt Packs for external AI platforms, and
  assembles user-supplied stock media into a verified 1080p -14 LUFS final MP4.
---

# Universal Video Studio — Multi-Genre & Hybrid Production Orchestrator

This is the flagship production skill of **vibe-video-producer**. It coordinates all bundled specialist skills in `.agent/skills/` so the agent can create **any style or genre of video** — not limited to dark Netflix documentaries.

---

## 1. Integrated Skill Roster (How the Crew Works Together)

| Skill | Role in Production | When to Activate |
| :--- | :--- | :--- |
| `video-router` | Locks the primary production axis (**Generate**, **Compose**, **Edit Supplied Footage**, or **AUTO Hybrid**). | Always at Intake (Stage 1) before planning shots. |
| `creative-psychology-hooks` | Designs high-retention opening hooks (first 3–5 seconds) for Shorts, Reels, Ads, and YouTube. | Stage 1–2 for Shorts, Ads, Explainers, and YouTube videos. |
| `visual-emotion-engineer` | Selects color palette, typography, mood, and light/dark theme matching the desired audience emotion. | Stage 2 when choosing among the 12+ style presets. |
| `film-crew` | Runs Director, Production Designer (Continuity Bible), DP, Gaffer, Editor, Sound, and Script Supervisor to craft model-ready prompts (Veo, Kling, Runway, Sora, Hailuo, Wan, LTX). | Stage 3 when generating cross-platform **Master Prompts** (`scripts/prompt_studio.py`). |
| `netflix-doc` | Specialized dark cinematic investigative documentary engine (`2.39:1` letterbox, evidence board, redacted dossiers, CCTV inserts). | Whenever the user specifically asks for Netflix-style documentary (`render_mode: "evidence_board"`). |
| `gemini-api-dev` & `imagen` | Current Google AI Studio / Gemini SDK standards (`google-genai`, Gemini TTS, Gemini Nano Banana Image, Imagen 3/4, Veo 2/3). | Whenever calling Google AI Studio APIs via `auto_tts.py` or `media_gen.py`. |
| `youtube-seo-optimizer` | Produces high-CTR titles, descriptions, chapters, tags, and hashtags. | Stage 3 & Stage 5 final delivery pack. |

---

## 2. Universal Style & Render Mode Presets (All Genres Supported)

### Render Modes (`render_mode`)
- **`fullscreen_cut`** *(Default for General Videos, Vlogs, Ads, Reviews, Reels, Explainers, Cinematic Films)*: Full-bleed 1080p video clips or Ken Burns animated images with smooth crossfades, clean lower thirds, chapter cards, chat overlays, and safe-zone subtitles.
- **`evidence_board`** *(Signature Netflix Documentary Style)*: Continuous 2.5D dark world camera (`5000x4100`) with angled photo/evidence cards, precision connecting lines, redacted dossiers, and `2.39:1` letterbox.

### 12+ Built-In Themes (`theme`)

| Category | Theme Keys | Visual Aesthetic |
| :--- | :--- | :--- |
| **Dark Documentary & Cinema** | `crime`, `scandal`, `news`, `history`, `cinematic_noir`, `horror` | Deep obsidian/slate, high-contrast crimson/amber/cyan/gold accents |
| **Modern Tech, Gaming & Shorts** | `tech_neon`, `viral_shorts`, `gaming_cyber` | Vivid cyan/magenta/electric-lime energy, punchy bold captions |
| **Bright, Clean & Editorial** | `minimal_light`, `corporate_clean`, `education_warm` | Clean ivory/white/navy surfaces, crisp dark typography, modern studio feel |
| **Lifestyle, Luxury & Creative** | `lifestyle_vlog`, `product_luxury`, `anime_vibrant` | Warm golden-hour tones, champagne-gold luxury, or vibrant anime palette |

---

## 3. User-Selectable Production Providers

Always confirm (or respect user defaults for) these 4 choices in a single compact intake message:

| Choice | Available Options | CLI / JSON Flag |
| :--- | :--- | :--- |
| **1. Production Workflow** | **Full Auto** / **Master Prompts Only** / **Hybrid Stock Assembly** / **Colab GPU Offload (`--worker colab`, Paid Tier Only)** | `prompt_studio.py`, `stock_assembler.py`, `colab_bridge.py`, `master_pipeline.py` |
| **2. TTS Voiceover Provider** | `edge` (Microsoft Edge-TTS, free TH/EN) / `gemini` (Google AI Studio Gemini TTS) / `colab_f5` (Open-Source F5-TTS on Colab GPU, `$0.00` API) / `custom` (User-supplied `.mp3`/`.wav`) | `--tts-provider edge\|gemini\|colab_f5\|custom` |
| **3. Visual & Video Provider** | `auto` / `pexels` (Photo & HD Video) / `imagen` / `gemini_image` / `veo` / `colab_flux` (Flux.1 on Colab GPU) / `colab_wan` (Wan 2.1 / LTX-Video on Colab GPU) / `user_stock` / `procedural` | `--media-provider ... --media-type image\|video` |
| **4. Music / Sound Bed & GPU** | Local `sound_bed.py` OR user BGM (`bgm.mp3`) + optional NVIDIA `h264_nvenc` (`--hwaccel nvenc`) & GPU Faster-Whisper alignment (`--use-whisper`) | `--bgm`, `--hwaccel`, `--use-whisper` |

> **MANDATORY GOOGLE COLAB ToS WARNING & GOOGLE DRIVE RECOMMENDATION:**
> - Whenever discussing or invoking `--worker colab` or `scripts/colab_bridge.py`, you **MUST ALWAYS** warn the user that **Remote SSH / tunneling on Google Colab VIOLATES Google's Terms of Service (ToS) on the Free Tier**. Remote SSH offload is strictly for **paid plans** (Colab Pro / Pro+ / Compute Units / Google AI Pro / Ultra). Always require paid-tier confirmation (`COLAB_PAID_TIER_CONFIRMED=true` or `--confirm-paid-tier`) and verify returned MP4 files locally via `ffprobe` Iron Law.
> - **Always recommend installing Google Drive for Desktop** and configuring `LOCAL_GDRIVE_SYNC_DIR` in `.env` so large 1080p renders, user stock clips, HuggingFace weights, and `vibe_video_cache.db` sync seamlessly via `--sync-mode auto|drive` instead of slower SFTP transfers.

---

## 4. Two Signature Workflows

### Workflow A: End-to-End Autonomous Production
1. Route brief with `video-router`, design hook with `creative-psychology-hooks`, pick theme with `visual-emotion-engineer`.
2. Generate `workspace/<slug>_scenes.json`.
3. Run Visual QC: `python scripts/master_pipeline.py --scenes workspace/<slug>_scenes.json --stills-only`.
4. Render & master (`-14 LUFS` + `ffprobe` Iron Law): `python scripts/master_pipeline.py --scenes workspace/<slug>_scenes.json`.

### Workflow B: Master Prompt Pack → External Platform Creation → Agent Final Assembly
1. Design Continuity Bible & shot list using `film-crew` rules and save `workspace/<slug>_scenes.json`.
2. Export cross-platform **Master Prompt Pack**:
   `python scripts/prompt_studio.py --scenes workspace/<slug>_scenes.json`
   → Outputs clean Markdown at `output/<slug>_master_prompts.md` with copy-paste prompts for Google AI Studio (Gemini TTS, Nano Banana / Imagen, Veo), Midjourney, Flux, Kling, Runway, Sora, Hailuo, Suno/Udio, plus exact drop-in filenames.
3. User creates any combination of images (`.jpg`/`.png`), video clips (`.mp4`/`.mov`), voiceover (`.mp3`/`.wav` from `aistudio.google.com` or elsewhere), and BGM (`.mp3`/`.wav`), placing them in `workspace/user_stocks/<slug>/`.
4. Run final assembly:
   `python scripts/stock_assembler.py --scenes workspace/<slug>_scenes.json --stocks-dir workspace/user_stocks/<slug> --run`
   → Automatically matches all user files, fills any missing slots cleanly (or enforces `--strict-stocks`), composites video clips + overlays + subtitles, ducks BGM/sound bed under voiceover to `-14 LUFS`, verifies via `ffprobe`, and delivers final 1080p MP4 + YouTube SEO pack (`youtube-seo-optimizer`).
