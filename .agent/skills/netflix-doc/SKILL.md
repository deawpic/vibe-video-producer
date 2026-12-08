---
name: paul-kimmy-netflix-doc
description: >-
  Enhanced Netflix-style 1080p documentary & short-form video pipeline for vibe-video-producer
  (bilingual Thai & English, 16:9 & 9:16). Integrates Paul Kimmy's dark cinematic documentary
  engine (2.39:1 letterbox, chapter cards, glassmorphic lower thirds, chat pop-ups, redacted
  documents, CCTV inserts, glowing maps, sub-bass cinema sound bed, -14 LUFS mastering) with
  autonomous TTS (edge-tts), AI/stock media acquisition (Gemini Imagen / Pexels), and
  Production Harness Master Standards. Use when the user asks to "use this skill",
  "make a netflix documentary", "ทำสารคดีสไตล์ Netflix", "สร้างวิดีโอ", or "สร้างคลิปสั้น".
license: MIT (Paul Kimmy YouTube Channel — Adapted for vibe-video-producer Harness)
---

# Paul Kimmy — Netflix-Style Documentary Pipeline (vibe-video-producer Edition)

End-to-end 1080p (`30 fps`) Netflix-style documentary and short-form video production pipeline supporting **both Thai and English (`TH` / `EN` / `Bilingual`)** across `16:9` (YouTube Landscape `1920x1080`) and `9:16` (Shorts / Reels / TikTok `1080x1920`).

Supported Content Genres:
1. **Recent News & Investigations** (ข่าวเด่นล่าสุด / การสืบสวน)
2. **True Crime & Unsolved Mysteries** (คดีอาชญากรรม / ปริศนา)
3. **Corporate & Financial Scandals** (ธุรกิจฉาว / การเงิน)
4. **Historical Documentaries** (สารคดีประวัติศาสตร์)
5. **Tech, Science & Explainers** (เทคโนโลยี / วิทยาศาสตร์ / รีวิวเชิงลึก — ปรับแต่งเพิ่มเติมสำหรับ vibe-video-producer)

---

## Opening Banner Requirement

Whenever a user explicitly activates this Netflix documentary skill or asks to create a Netflix-style documentary, the **very first line** of your first reply MUST be:

# **NETFLIX-STYLE PIPELINE BY PAUL KIMMY**

Place that exact heading on line 1 before any greeting, language choice, or topic list.

---

## Bundled Scripts & Harness Integration

All core skill scripts live inside `.agent/skills/netflix-doc/scripts/` and connect automatically to `vibe-video-producer/scripts/` and `vibe-video-producer/harness/`:

| Script | Role | Cross-Platform Notes |
| :--- | :--- | :--- |
| `scripts/netflix_engine.py` | Main 1080p (`30 fps`) cinematic documentary renderer: dark obsidian canvas, continuous camera keyframes, `2.39:1` letterbox, chapter title cards, glassmorphic lower thirds, animated chat pop-ups, subtitles, tracked redacted documents, evidence cards (`card_anchor`, `make_doc_tracked`, `text_highlight_world`, `text_circle_world`), and `--config <json>` data-driven rendering. | Bundled `Kanit` Thai fonts + Windows/macOS/Linux fallbacks. |
| `scripts/cctv_engine.py` | Surveillance / dramatic reconstruction insert renderer (`REC`, live timecode, scanlines, target-lock reticle) with `--aspect`, `--duration`, `--label` CLI flags. | Native Python + OpenCV + FFmpeg pipe. |
| `scripts/align_timing.py` | Estimates exact sentence start times from Thai/English voiceover script + `ffmpeg silencedetect` (supports `--file` UTF-8 input). | Native Python + FFmpeg/FFprobe. |
| `scripts/sound_bed.py` | Synthesizes 48 kHz cinema sound bed (sub-bass booms, risers, tension pad, pulse, whooshes, chat pings, typing clicks, CCTV static) from `cues.json` with zero external downloads. | Pure Python + NumPy. |
| `scripts/splice.sh` | Bash helper to splice CCTV insert frames into the main video. | Linux/macOS (on Windows use `scripts/video_mux.py splice`). |
| `scripts/mix_and_mux.sh` | Bash helper to sidechain-duck sound bed under voiceover, normalize to `-14 LUFS`, and export H.264/AAC MP4 (CRF 24). | Linux/macOS (on Windows use `scripts/video_mux.py mux`). |

Read `references/netflix-style-guide.md` before planning shots. Read `references/engine-guide.md` before customizing the renderer.

---

## Guided 4-Stage Workflow (Dual-Mode: Autonomous & Custom Voiceover)

Follow these stages in order unless the user already supplied a complete brief, `scenes.json`, or voiceover audio:

### Stage 1: Opening Banner, Format Settings & Topic Discovery
1. Start with `# **NETFLIX-STYLE PIPELINE BY PAUL KIMMY**` on line 1 (when producing Netflix-style documentaries).
2. Confirm **format & voice mode** before writing the full script:
   - **Aspect Ratio:** `16:9` (YouTube Landscape `1920x1080`) or `9:16` (Shorts / Reels / TikTok `1080x1920`)
   - **Script & Voiceover Language:** `Thai (ไทย)` or `English`
   - **On-Screen Visual Text Language:** `Thai (ไทย)`, `English`, or `Bilingual (TH + EN)`
   - **Voiceover Mode:** **Autonomous TTS** (`scripts/auto_tts.py` via Edge-TTS — default for hands-free production) OR **Custom Audio Upload** (user supplies `.mp3`/`.wav`).
3. If the user has not chosen a topic yet, propose curated options across the 4 signature categories (verified via web search for recent news).

### Stage 2: Duration & Theme Selection (30 Seconds to 20 Minutes)
1. Confirm target duration: **60s Shorts/Teaser**, **3 min**, **5 min**, **10 min**, **20 min**, or custom.
2. Select visual theme preset: `crime`, `scandal`, `news`, or `history`.

### Stage 3: Fact Verification, Story Breakdown, YouTube Pack & Scene JSON
1. Verify timeline, dates, figures, and sources (enforce **Grounding Oracle**: never fabricate citations, dates, statistics, or quotes).
2. Present:
   - **Story & Act Breakdown:** Cold Open → Act 1 (Setup) → Act 2 (Escalation & Twist) → Act 3 (Climax & Aftermath).
   - **YouTube Packaging:** 3 high-CTR Title ideas, 1 Thumbnail visual concept, and YouTube Chapters.
   - **Clean Copy-Paste Voiceover Script:** Continuous narration inside a blockquote with zero timestamps or stage directions.
3. Generate the structured `workspace/<project>_scenes.json` containing all scenes, `visual_prompt`, `on_screen_text`, `chapter_label`, `lower_third`, `chat_messages`, `doc_lines`, and optional `cctv_insert`.

### Stage 4: Full-Potential 1080p Rendering, QC & Mastering
Execute via `scripts/master_pipeline.py` (always using `sys.executable`):
1. **Voiceover & Exact Audio Timing:** Generate TTS via `scripts/auto_tts.py` (or ingest user's `--audio`), then align sentences with `align_timing.py` to lock exact cues and total duration.
2. **Mandatory Story-Specific Background & Scene Visuals:**
   - Never leave `BG_MAP_PATH` empty on a real production. Generate or fetch `story_bg.jpg` plus per-scene images via `scripts/media_gen.py` (Tier-0 cached Gemini Imagen → Pexels → Dark Cinematic Procedural fallback).
   - Use `BG_STYLE = "scene"` (dark-graded photo with depth blur) or `BG_STYLE = "map"`.
3. **Iterative Contact-Sheet Visual QC:**
   - Run `master_pipeline.py --stills-only` (or `netflix_engine.py --config render_config.json stills ...`) to generate `workspace/stills_grid.jpg`.
   - Inspect Thai tone marks (`ิ ี ึ ื ุ ู ่ ้ ๊ ๋ ์`), lower-third margins, letterbox bars, and card alignment before full render.
4. **Full 1080p Render & Optional CCTV Splice:**
   - Render main documentary board with `netflix_engine.py`, render optional surveillance beat with `cctv_engine.py`, and splice cleanly via `scripts/video_mux.py splice` (Windows/cross-platform) or `splice.sh`.
5. **Cinema Sound Design & `-14 LUFS` Mastering:**
   - Synthesize 48 kHz cinema sound bed with `sound_bed.py` from auto-synced `cues.json`.
   - Sidechain-duck under voiceover and normalize to `-14 LUFS` with `scripts/video_mux.py mux` (or `mix_and_mux.sh`), exporting H.264 (CRF 24) + AAC 192k to `output/<name>.mp4`.
6. **Deterministic Delivery Verification (Iron Law):**
   - Verify final MP4 with `ffprobe` via `harness/verifier.py` (resolution, duration, audio stream, file size) and export a clean UTF-8 Production Report to `output/<name>_report.md`.

---

## Core Creative & Safety Rules
- Maintain continuous cinematic camera motion (avoid jarring jump cuts except intentional Chapter Title drops, Cold Open slams, and CCTV inserts).
- Keep the palette disciplined: deep obsidian surfaces (`#0D0F12`), crisp off-white text, and `#E50914` crimson or `#38BDF8` cyber cyan strictly for emphasis.
- Keep sensitive/crime depictions non-graphic: rely on silhouettes, CCTV HUDs, redacted documents, audio cues, and atmospheric lighting.
- Never guarantee viral metrics ("100% viral") or assert unverified legal/criminal guilt as absolute fact.
