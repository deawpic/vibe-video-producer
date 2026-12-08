# Paul Kimmy — Netflix-Style Documentary Style Guide (vibe-video-producer Edition)

## 1. Visual Grammar (Always)
- **Dark Cinematic World:** Continuous camera over a deep obsidian/charcoal canvas (`#0D0F12` / BGR `(18, 15, 13)`) with soft radial spotlight falloff and subtle vignette.
- **Controlled Accent Palette:**
  - **Netflix Crimson (`#E50914`):** Target locks, redacted bars, warning stamps, chapter dividers, and critical highlights.
  - **Forensic Cyan (`#38BDF8`):** Digital timelines, cyber/AI data callouts, chat timestamps, and satellite/map telemetry.
- **Cinematic Letterbox (`2.39:1`):** Smoothly animate top/bottom black bars (`138 px` each at `1920x1080`) during the Cold Open, dramatic twists, and CCTV inserts; open back to full `16:9` when inspecting documents or maps. For `9:16` vertical Shorts/Reels, omit letterbox bars and maximize vertical focal cards + safe caption margins.
- **Depth & Glassmorphism:** Cards sit at shallow angles (`-4°` to `+4°`) with soft dark drop shadows and thin `#2A303C` borders. Lower thirds use semi-transparent frosted dark panels (`rgba(15, 18, 24, 0.84)`) with a crisp `6px` crimson left accent bar.

## 2. Beat Recipes

| Beat Name | Visual Treatment | Audio / SFX Sync |
| :--- | :--- | :--- |
| **COLD_OPEN** | `2.39:1` letterbox, slow push-in on key evidence visual, stark hook headline | Sub-bass `riser` → hard cut to `boom` |
| **CHAPTER_CARD** | Full-screen dark fade (`0.35s` in/out), crimson `CHAPTER 01` label, bold white title, expanding horizontal divider | `whoosh` + `thud` |
| **LOWER_THIRD** | Slides in from left with smoothstep ease, holds `3.5s–4.5s`, `NAME` (bold white) + `ROLE / CONTEXT` (accent cyan) | Subtle `whoosh` |
| **CHAT_POPUP** | Frosted dark/blue message bubbles popping sequentially in world/screen space with sender label | `chat` UI ping per bubble |
| **REDACTED_REVEAL** | Tracked confidential document card with black redaction bars and crimson circle/highlight callouts | `type` clicks + `thud` |
| **GLOW_MAP** | Dark desaturated map or story scene with glowing route lines and pulsing location anchors | `tension` pad swell |
| **CCTV_INSERT** | Surveillance/bodycam reconstruction (`REC`, live `HH:MM:SS:FF` timecode, scanlines, grain, target reticle) | `cctv` 60 Hz hum + static |
| **FINALE_EPILOGUE** | Camera pulls back gently across evidence board with thesis subtitle and clean fade | Tension pad fade-out |

## 3. Category Surface Presets

| Category / Theme | Theme Key | Primary Accent | Secondary Accent | Recommended BG Mood | Signature Insert |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Recent News & Investigations** | `news` | Crimson `#E50914` | Cyan `#38BDF8` | Dark slate + newsroom glass | Breaking headline + Chat/Social pop-ups |
| **True Crime & Mysteries** | `crime` | Crimson `#E50914` | Cyan `#38BDF8` | Midnight obsidian + forensic grid | CCTV/Bodycam HUD + Redacted dossier |
| **Corporate & Financial Scandals** | `scandal` | Amber `#F59E0B` | Crimson `#E50914` | Deep charcoal + ticker grid | Leaked Slack/email pop-up + Metric card |
| **Historical Documentaries** | `history` | Warm Gold `#D4AF37` | Crimson `#E50914` | Sepia-dark archival slate | Archival dossier + Glowing campaign map |

## 4. Bilingual Typography & Cross-Platform Fonts (TH + EN)
- **Bundled Primary Thai + Latin Sans:** `assets/fonts/Kanit-Bold.ttf` and `assets/fonts/Kanit-Regular.ttf` (guaranteed zero missing-box `□` glyphs on Windows, macOS, and Linux).
- **Mono / Telemetry / Timestamps:** Automatically checks `assets/fonts/MonoBold.ttf`, Windows (`Consolas Bold`, `Tahoma Bold`, `Leelawadee UI Bold`), macOS (`Ayuthaya`), and Linux (`FreeMonoBold`, `DejaVuSansMono-Bold`), falling back gracefully to `Kanit-Bold.ttf` if Thai text appears in telemetry labels.
- **Visual QC Rule:** Always inspect `stills_grid.jpg` before full rendering to verify Thai vowels and tone marks (`ิ ี ึ ื ุ ู ่ ้ ๊ ๋ ์`) have zero clipping or overlap.

## 5. Framing Safe Zones (`16:9` vs `9:16`)

| Element | `16:9` Landscape (`1920x1080`) | `9:16` Vertical (`1080x1920`) |
| :--- | :--- | :--- |
| **Safe Top Margin** | `150 px` (clears letterbox `138 px`) | `220 px` (clears Shorts/Reels top UI) |
| **Safe Bottom Margin** | `160 px` (clears letterbox + captions) | `380 px` (clears Shorts/TikTok caption & buttons) |
| **Lower Third Y-Position** | `H - 260` | `H - 420` |
| **Subtitle Y-Position** | `H - 110` | `H - 300` |
| **Camera Default Zoom** | `0.95 – 1.35` | `0.80 – 1.15` (wider fit for narrow viewport) |
