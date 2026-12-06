# Engine Guide (Paul Kimmy Netflix-Style Pipeline — VDO-clip-producer Edition)

## 1. `netflix_engine.py`
- **World Space & Aspect Ratio:** `WW x WH` (`5000 x 4100` by default) rendered at `30 fps` in BGR (`cv2`) with PIL RGBA overlays. Supports `ASPECT = "16:9"` (`1920x1080`) or `"9:16"` (`1080x1920`).
- **Cross-Platform Font Resolver (`resolve_font`):** Checks `.agent/skills/netflix-doc/assets/fonts/` first (`Kanit-Bold.ttf`, `Kanit-Regular.ttf`), then Windows (`C:/Windows/Fonts/...`), macOS (`/System/Library/Fonts/...`), and Linux (`/usr/share/fonts/...`). Automatically ensures Thai glyph support without missing boxes (`□`).
- **Data-Driven Rendering (`--config render_config.json`):**
  Instead of editing Python source code manually for every video, `master_pipeline.py` generates a `render_config.json` file passed via `--config`:
  - `aspect`: `"16:9"` or `"9:16"`
  - `theme`: `"crime"`, `"scandal"`, `"news"`, or `"history"`
  - `bg_style`: `"scene"` (recommended), `"map"`, `"spotlight"`, or `"grid"`
  - `bg_map_path`: path to story-specific background image (`workspace/story_bg.jpg`)
  - `duration`: total video duration in seconds
  - `keyframes`: list of `[t, cx, cy, zoom, rot]`
  - `letterbox`: list of `[t_start, t_end]` intervals (`16:9` only)
  - `chapters`: list of `[t_start, dur, label, title]`
  - `lower_thirds`: list of `[t_start, dur, name, subtitle]`
  - `chats`: list of `[t_start, dur, sender, text, is_right]` (animated frosted message pop-ups)
  - `subtitles`: list of `[t_start, t_end, text]` (auto-wrapped clean Thai/EN subtitles)
  - `cards`: list of photo cards (`type: "photo"`) and tracked redacted document cards (`type: "doc"`)
  - `lines` / `ellipses`: precision-anchored crimson/cyan callout overlays
- **CLI Modes:**
  - Stills contact sheet for fast Visual QC:
    `python .agent/skills/netflix-doc/scripts/netflix_engine.py --config workspace/render_config.json stills 1.5,5.0,10.0 --out workspace/stills_grid.jpg`
  - Full render:
    `python .agent/skills/netflix-doc/scripts/netflix_engine.py --config workspace/render_config.json full 0 1800 workspace/board_raw.mp4`
  - Legacy positional mode (without `--config`) remains 100% supported.

## 2. `cctv_engine.py`
- Renders dark surveillance/forensic reconstruction inserts (`REC` blinking indicator, running `HH:MM:SS:FF` timecode, horizontal scanlines, film grain, target-lock reticle, optional background photo).
- **CLI Modes:**
  - `python .agent/skills/netflix-doc/scripts/cctv_engine.py --aspect 16:9 --duration 4.0 --label "CAM-04 // SERVER ROOM" full workspace/cctv_insert.mp4`
  - `python .agent/skills/netflix-doc/scripts/cctv_engine.py --aspect 9:16 --duration 3.0 stills 0.5,1.5,2.5 --out-dir workspace`

## 3. `align_timing.py`
- Measures exact voiceover duration with `ffprobe` and silence boundaries with `ffmpeg silencedetect`, then aligns Thai/English sentence start timestamps using syllable & Thai character-cluster weighting.
- Supports both inline pipe-separated text and `--file <sentences.txt>` (recommended on Windows to avoid shell quoting issues with Thai text).

## 4. `sound_bed.py`
- Reads UTF-8 `cues.json` (`duration`, `boom`, `riser`, `whoosh`, `chat`, `type`, `thud`, `cctv`, `tension`) and synthesizes a `48 kHz` 16-bit PCM WAV cinema sound bed with zero external downloads.
- Usage: `python .agent/skills/netflix-doc/scripts/sound_bed.py workspace/cues.json workspace/sound_bed.wav`

## 5. Splicing & Final Muxing (`scripts/video_mux.py` & `.sh` scripts)
- **Windows & Cross-Platform (Recommended):**
  - Splice CCTV insert: `python scripts/video_mux.py splice main.mp4 insert.mp4 START_FRAME END_FRAME spliced.mp4`
  - Sidechain duck + `-14 LUFS` normalize + H.264 CRF 24 / AAC 192k: `python scripts/video_mux.py mux video.mp4 voiceover.mp3 sound_bed.wav output/final.mp4`
- **Linux/macOS Bash equivalents:** `.agent/skills/netflix-doc/scripts/splice.sh` and `.agent/skills/netflix-doc/scripts/mix_and_mux.sh`.
