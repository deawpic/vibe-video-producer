# VDO-clip-producer — Universal Multi-Style AI Video Production Harness

ระบบ **Agent Harness** ระดับโปรดักชันบน **Antigravity** สำหรับผลิตวิดีโอ **ได้ทุกแนว ทุกสไตล์** (ไม่จำกัดแค่สารคดี Netflix) ความละเอียด **1080p (`30 fps`)** ทั้งแนวนอน `16:9` และแนวตั้ง `9:16` รองรับภาษาไทย (`TH`) และภาษาอังกฤษ (`EN`) แบบครบวงจร — พร้อมทางเลือกให้ผู้ใช้กำหนดเองได้ทั้งระบบเสียงพากย์ ระบบสร้างภาพ/วิดีโอ การส่งออก **Master Prompt Pack** สำหรับทุกแพลตฟอร์ม AI และการนำไฟล์ **Stock ของผู้ใช้เอง** มาประกอบเป็นวิดีโอจบงานมาตรฐาน YouTube (`-14 LUFS`)

> ผสาน **9 Specialist Skills** (`universal-video-studio`, `video-router`, `film-crew`, `creative-psychology-hooks`, `visual-emotion-engineer`, `netflix-doc`, `gemini-api-dev`, `imagen`, `youtube-seo-optimizer`) เข้ากับมาตรฐาน **Production Harness 8 เสาหลัก** (Tier-0 Cache, FinOps Guardrails, Red Flag Interceptor, Grounding Oracle, `ffprobe` Iron Law, และ Zero-Test Token Policy)

---

## จุดเด่นหลักของระบบ (Key Capabilities)

| ความสามารถ | รายละเอียด |
| :--- | :--- |
| **สร้างวิดีโอได้ทุกแนว ทุกสไตล์ (15 Themes + 2 Render Modes)** | รองรับทั้งโหมด **`fullscreen_cut`** (วิดีโอคลิปเต็มจอ + Ken Burns + Crossfade สำหรับ Vlog, รีวิวสินค้า/เทค, ข่าว, การศึกษา, ธุรกิจ, โฆษณา, Shorts/Reels, อนิเมะ, ภาพยนตร์สั้น) และ **`evidence_board`** (สารคดีสืบสวนสไตล์ Netflix 2.5D + Letterbox `2.39:1` + CCTV Insert) |
| **เลือกผู้ให้บริการเสียงพากย์ได้เอง (Multi-Provider TTS)** | เลือกได้ระหว่าง **`edge`** (Edge-TTS ฟรี ไทย/อังกฤษ), **`gemini`** (Google AI Studio Gemini Native TTS จาก `aistudio.google.com` พร้อมกำกับอารมณ์น้ำเสียง), หรือ **`custom`** (อัปโหลดไฟล์เสียง `.mp3`/`.wav` เอง) |
| **เลือกผู้ให้บริการภาพและวิดีโอได้เอง (Multi-Provider Visuals)** | เลือกใช้ **`pexels`** (ภาพถ่ายและวิดีโอ HD ฟรี), **`imagen`** (Gemini Imagen 3/4), **`gemini_image`** (Google AI Studio Gemini Image / Nano Banana), **`veo`** (Google AI Studio Veo Video), **`user_stock`** (ไฟล์ภาพ/คลิปของผู้ใช้เอง), หรือ **`procedural`** (ออฟไลน์ทุกโทนสี) |
| **สร้าง Master Prompt Pack สำหรับทุกแพลตฟอร์ม** | สคริปต์ `scripts/prompt_studio.py` ส่งออกชุด Prompt พร้อมคัดลอกสำหรับ **Google AI Studio (TTS / Imagen / Nano Banana / Veo)**, **Midjourney**, **Flux**, **Kling**, **Runway**, **Sora**, **Hailuo**, **Wan/LTX**, **ElevenLabs**, **Suno/Udio** พร้อม Continuity Bible |
| **นำไฟล์ Stock ของผู้ใช้มาประกอบจบงานที่ Agent** | วางภาพ (`.jpg`/`.png`), คลิปวิดีโอ (`.mp4`/`.mov`), เสียงพากย์ (`.mp3`/`.wav`) และเพลง BGM ที่สร้างจากแพลตฟอร์มใดก็ได้ลงใน `workspace/user_stocks/<slug>/` แล้วสั่ง `scripts/stock_assembler.py --run` ประกอบเป็นไฟล์ 1080p `-14 LUFS` อัตโนมัติ |
| **รองรับภาษาไทยสมบูรณ์ + คุณภาพตรวจได้จริง** | ฝังฟอนต์ `Kanit` ไทย/อังกฤษ (ไม่มีสี่เหลี่ยม `□`), ตรวจ Visual QC (`stills_grid.jpg`) ก่อนเรนเดอร์เต็ม, มิกซ์เสียง Sidechain Ducking `-14 LUFS`, ตรวจไฟล์ด้วย `ffprobe` Iron Law และบันทึก JSONL Trace |

---

## สถาปัตยกรรมระบบ (Universal Hybrid Architecture)

```mermaid
flowchart TD
    UserReq["คำสั่งผู้ใช้ (หัวข้อ / แนว / สัดส่วน / Provider)"] --> Crew["1. Planning & Skills Crew<br/>(universal-video-studio + video-router + film-crew + hooks)"]
    Crew --> Mode{"เลือกโหมดผลิต"}
    Mode -- "Full Auto" --> AutoAssets["2A. สร้างสื่ออัตโนมัติ<br/>TTS: Edge-TTS / Gemini TTS<br/>Media: Pexels / Imagen / AI Studio / Veo"]
    Mode -- "Master Prompts + User Stocks" --> Prompts["2B. scripts/prompt_studio.py<br/>ส่งออก output/*_master_prompts.md"]
    Prompts --> DropIn["3. ผู้ใช้สร้างภาพ/คลิป/เสียง/เพลง<br/>วางใน workspace/user_stocks/<slug>/"]
    DropIn --> Assemble["4. scripts/stock_assembler.py<br/>จับคู่และตรวจสอบไฟล์ Stock"]
    AutoAssets --> Render["5. 1080p Render (fullscreen_cut / evidence_board)<br/>15 Themes + Video Clips + Subtitles + QC Stills"]
    Assemble --> Render
    Render --> Mux["6. มิกซ์เสียง -14 LUFS (BGM / sound_bed.py)<br/>+ ตรวจสอบจริงด้วย ffprobe"]
    Mux --> Output["7. ส่งมอบ output/*.mp4 + output/*_report.md + logs/*.jsonl"]
```

---

## โครงสร้างโปรเจกต์ (Project Structure)

| โฟลเดอร์ / ไฟล์ | บทบาทและหน้าที่ |
| :--- | :--- |
| `AGENTS.md` | กฎการทำงานของ AI Agent, นโยบายเลือก Provider และมาตรฐาน 8 เสาหลัก |
| `README.md` / `MANUAL.md` | เอกสารภาพรวม Quick Start และคู่มือปฏิบัติการฉบับเต็ม 9 บท |
| `.env.example` / `requirements.txt` / `mcp_config.json` | เทมเพลต API Keys (`GEMINI_API_KEY`, `PEXELS_API_KEY`, Model Overrides), ไลบรารี Python และ MCP Servers |
| `.agent/skills/` | คลัง **9 Skills**: `universal-video-studio`, `video-router`, `film-crew`, `creative-psychology-hooks`, `visual-emotion-engineer`, `netflix-doc`, `gemini-api-dev`, `imagen`, `youtube-seo-optimizer` |
| `harness/` | Core Middleware: `cache.py` (L1+L2 SQLite WAL), `guardrails.py` (Red Flag/FinOps/Log), `verifier.py` (`ffprobe` + Oracle), `mermaid_guardian.py`, `document.py`, `test_guardian.py` |
| `scripts/` | ชุดเครื่องมือ CLI: `setup_env.py`, `master_pipeline.py`, `auto_tts.py`, `media_gen.py`, `prompt_studio.py`, `stock_assembler.py`, `video_mux.py`, `health_check.py` |
| `workspace/` | ตัวอย่างโปรเจกต์ (`sample_lifestyle_vlog.json`, `sample_scenes.json`, `sample_shorts_9x16.json`) และโฟลเดอร์ `user_stocks/` สำหรับวางไฟล์ของผู้ใช้ |
| `output/` | ไฟล์วิดีโอขั้นสุดท้าย (`*.mp4`), รายงานสรุปการผลิต (`*_report.md`) และ Master Prompt Pack (`*_master_prompts.md`) |
| `cache/` & `logs/` | ฐานข้อมูลแคช SQLite WAL และบันทึกขั้นตอนการทำงานแบบ JSONL (สร้างอัตโนมัติ) |

---

## เริ่มต้นใช้งานด่วน (Quick Start)

### 1. ติดตั้ง FFmpeg และไลบรารี Python
```bash
# ตรวจสอบและติดตั้งไลบรารี Python + เตรียมโฟลเดอร์ + แคช SQLite
python scripts/setup_env.py

# ตรวจสอบสุขภาพและมาตรฐาน Harness ทั้งหมด
python scripts/health_check.py
```

### 2. ตั้งค่า API Key (เลือกใส่เฉพาะที่ใช้)
คัดลอก `.env.example` เป็น `.env`:
- `GEMINI_API_KEY` (จาก `aistudio.google.com/apikey`) — เปิดใช้งาน **Gemini TTS**, **Gemini Imagen**, **AI Studio Gemini Image (Nano Banana)** และ **Veo Video**
- `PEXELS_API_KEY` (ฟรีจาก `pexels.com/api`) — เปิดใช้งาน **Pexels Stock Photos & HD Stock Videos**
- หากยังไม่ใส่คีย์ใดเลย ระบบยังใช้ **Edge-TTS** + **Style Procedural Artwork** หรือไฟล์ **User Stocks** ของคุณได้ทันที 100%

### 3. ตัวอย่างการใช้งาน 3 รูปแบบยอดนิยม

#### รูปแบบที่ 1: สร้างวิดีโออัตโนมัติสไตล์ใดก็ได้ (เลือก Provider เองได้)
```bash
# สไตล์มินิมอลสว่าง 16:9 (Vlog / Tech Review) ใช้ Edge-TTS + Pexels Video
python scripts/master_pipeline.py --scenes workspace/sample_lifestyle_vlog.json --tts-provider edge --media-provider pexels --media-type video

# สไตล์สารคดี Netflix 16:9 ใช้ Gemini TTS (AI Studio) + Gemini Image
python scripts/master_pipeline.py --scenes workspace/sample_scenes.json --tts-provider gemini --voice Charon --media-provider gemini_image

# คลิปสั้น 9:16 (Shorts / Reels) ตรวจภาพ QC ก่อนเรนเดอร์เต็ม
python scripts/master_pipeline.py --scenes workspace/sample_shorts_9x16.json --stills-only
```

#### รูปแบบที่ 2: สร้าง Master Prompt Pack เพื่อไปสร้างภาพ/เสียง/วิดีโอในแพลตฟอร์มที่คุณชอบ
```bash
python scripts/prompt_studio.py --scenes workspace/sample_lifestyle_vlog.json
```
ระบบจะสร้างไฟล์ `output/minimal_tech_review_16x9_master_prompts.md` รวม Prompt พร้อมวางสำหรับ Google AI Studio (TTS / Imagen / Veo), Midjourney, Kling, Runway, Sora, Hailuo, Suno/Udio ครบทุกซีน

#### รูปแบบที่ 3: นำไฟล์ Stock ที่คุณสร้างเองมาประกอบเป็นงาน Production จบที่ Agent
1. วางไฟล์ที่สร้างไว้ (เช่น `voiceover.wav`, `bgm.mp3`, `scene_01.mp4`, `scene_02.mp4`, `scene_03.jpg`) ใน `workspace/user_stocks/minimal_tech_review_16x9/`
2. สั่งประกอบและมาสเตอริง `-14 LUFS` ในคำสั่งเดียว:
```bash
python scripts/stock_assembler.py --scenes workspace/sample_lifestyle_vlog.json --run
```

---

## เอกสารคู่มือฉบับเต็ม

- **[MANUAL.md](MANUAL.md)** — คู่มือปฏิบัติการละเอียด 9 บท (ครบทุก Skill, 15 ธีม, วิธีใช้ Gemini TTS / AI Studio / Pexels / Veo, วิธีใช้ Master Prompt Studio & Stock Assembler, Schema `scenes.json`, และการแก้ปัญหา)
- **[AGENTS.md](AGENTS.md)** — กฎการทำงานของ AI Agent และมาตรฐาน Production Harness 8 เสาหลัก
- **[.agent/skills/universal-video-studio/SKILL.md](.agent/skills/universal-video-studio/SKILL.md)** — คู่มือ Orchestrator หลักสำหรับการผลิตวิดีโอทุกแนว
- **[workspace/user_stocks/README.md](workspace/user_stocks/README.md)** — คู่มือการตั้งชื่อและวางไฟล์ Stock ของผู้ใช้
