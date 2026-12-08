# vibe-video-producer — AI Agent Harness for Vibe Video Production

> **กำกับวิดีโอด้วย Vibe — ไม่ต้องปวดหัวกับไทม์ไลน์**
> **vibe-video-producer** คือระบบ **Agent Harness** ระดับโปรดักชันบน **Antigravity** ที่นำแนวคิด *Vibe Coding* มาสู่โลกการผลิตวิดีโอ (**Vibe Video Production**) — เพียงคุณบอก **ไอเดีย, มู้ด/อารมณ์, กลุ่มผู้ชม และสัดส่วนภาพ** เป็นภาษาธรรมชาติ ทีม AI Production Crew ทั้ง **9 Skills** จะช่วยคิด Hook, วาง Continuity Bible, เขียนบทพากย์, สร้างหรือคัดเลือกภาพ/วิดีโอ, เรนเดอร์ความละเอียด **1080p (`30 fps`)**, มิกซ์เสียงมาตรฐาน YouTube (**`-14 LUFS`**), และตรวจสอบไฟล์จริงด้วย `ffprobe` ให้ครบจบในที่เดียว

รองรับ **ทุกแนว ทุกสไตล์** (Vlog, รีวิวเทค/สินค้า, ข่าว, การศึกษา, ธุรกิจ, โฆษณาหรูหรา, Shorts/Reels, อนิเมะ, ภาพยนตร์สั้น และสารคดีสไตล์ Netflix) ทั้งแนวนอน **`16:9`** (`1920x1080`) และแนวตั้ง **`9:16`** (`1080x1920`) ในภาษาไทย (`TH`), ภาษาอังกฤษ (`EN`) และสองภาษา (`Bilingual`)

---

## Vibe Video Production ทำงานอย่างไร? (3 โหมดอิสระในระบบเดียว)

```mermaid
flowchart TD
    Vibe["1. บอก Vibe ของคุณ<br/>(หัวข้อ / อารมณ์ภาพ / สัดส่วน 16:9 หรือ 9:16)"] --> Crew["2. ทีม AI Crew 9 Skills วางแผน<br/>(Hook + Continuity Bible + Shot List + scenes.json)"]
    Crew --> Mode{"3. เลือกโหมดการผลิต"}
    Mode -- "โหมด A: Full Vibe Auto" --> Auto["สร้างเสียงพากย์ (Edge / Gemini / F5-TTS)<br/>+ ภาพ/วิดีโอ (Pexels / AI Studio / Veo / Colab GPU)"]
    Mode -- "โหมด B: Vibe Master Prompts" --> PromptPack["ส่งออก output/*_master_prompts.md<br/>(Prompt พร้อมวางสำหรับ AI Studio, Midjourney, Veo, Kling, Runway, Sora, Suno)"]
    Mode -- "โหมด D: Colab GPU Offload (Paid Tier)" --> Colab["scripts/colab_bridge.py (SSH/SFTP)<br/>รัน Flux / Wan / Faster-Whisper / h264_nvenc ($0 API)"]
    PromptPack --> DropIn["โหมด C: Hybrid Stock Assembly<br/>วางภาพ/คลิป/เสียง/เพลงของคุณใน workspace/user_stocks/<slug>/"]
    DropIn --> Assemble["scripts/stock_assembler.py<br/>จับคู่และตรวจสอบไฟล์ Stock อัตโนมัติ"]
    Auto --> Render["4. เรนเดอร์ 1080p + ตรวจ Visual QC (stills_grid.jpg)<br/>รองรับ 15 Vibe Themes + คลิปวิดีโอ B-Roll + ซับไตเติลไทย"]
    Assemble --> Render
    Colab --> Master["5. มิกซ์เสียง Sidechain Ducking (-14 LUFS)<br/>+ ตรวจไฟล์จริงด้วย ffprobe (Iron Law บนเครื่อง Local)"]
    Render --> Master
    Master --> Deliver["6. ส่งมอบ output/*.mp4 + output/*_report.md + YouTube SEO"]
```

---

## เลือก Vibe ที่ใช่ใน 5 วินาที (Vibe-to-Style Quick Matrix)

ไม่ต้องเริ่มตั้งค่าสีหรือกราฟิกเอง — เลือก **Vibe** ที่ตรงกับคลิปของคุณแล้วระบบจะปรับพื้นหลัง, สีเน้น, ป้าย Lower Third, ซับไตเติล, เสียงพากย์ และซาวด์ประกอบให้เข้ากันทั้งเรื่อง:

| Vibe / แนววิดีโอที่ต้องการ | Theme (`--theme`) | Render Mode | เสียง Gemini TTS / Edge-TTS แนะนำ |
| :--- | :--- | :--- | :--- |
| **มินิมอล สว่าง สบายตา (รีวิวโต๊ะ / แอป / Editorial)** | `minimal_light` | `fullscreen_cut` | `Zephyr` / `th-TH-PremwadeeNeural` |
| **ไลฟ์สไตล์ อบอุ่น เป็นกันเอง (Vlog / ท่องเที่ยว / คาเฟ่)** | `lifestyle_vlog` | `fullscreen_cut` | `Puck` / `th-TH-PremwadeeNeural` |
| **ความรู้ การศึกษา สอนเข้าใจง่าย (Explainer / คอร์ส)** | `education_warm` | `fullscreen_cut` | `Aoede` / `th-TH-PremwadeeNeural` |
| **องค์กร มืออาชีพ น่าเชื่อถือ (Pitch / Keynote / ธุรกิจ)** | `corporate_clean` | `fullscreen_cut` | `Kore` / `th-TH-NiwatNeural` |
| **เทค ล้ำสมัย นีออนจัดจ้าน (Gadget / AI / เกม)** | `tech_neon` / `gaming_cyber` | `fullscreen_cut` | `Fenrir` / `th-TH-NiwatNeural` |
| **ไวรัล กระชับ หยุดนิ้วโป้ง (Shorts / Reels / TikTok)** | `viral_shorts` | `fullscreen_cut` | `Puck` / `th-TH-PremwadeeNeural` |
| **หรูหรา พรีเมียม (โฆษณาสินค้า / นาฬิกา / น้ำหอม)** | `product_luxury` | `fullscreen_cut` | `Sulafat` / `th-TH-NiwatNeural` |
| **อนิเมะ สดใส ชวนฝัน (Storytelling / เล่าเรื่อง)** | `anime_vibrant` | `fullscreen_cut` | `Aoede` / `th-TH-PremwadeeNeural` |
| **ดาร์ก สืบสวน สารคดีสไตล์ Netflix (อาชญากรรม / ธุรกิจฉาว / ประวัติศาสตร์)** | `crime` / `scandal` / `news` / `history` | `evidence_board` | `Charon` / `th-TH-NiwatNeural` |
| **ภาพยนตร์นัวร์ / ระทึกขวัญ (Short Film / Mystery)** | `cinematic_noir` / `horror` | `fullscreen_cut` | `Charon` / `th-TH-NiwatNeural` |

---

## จุดเด่นหลักของระบบ (Core Capabilities)

| ด้าน | รายละเอียด |
| :--- | :--- |
| **9 Specialist Skills ทำงานร่วมกัน** | `universal-video-studio`, `video-router`, `film-crew`, `creative-psychology-hooks`, `visual-emotion-engineer`, `netflix-doc`, `gemini-api-dev`, `imagen`, `youtube-seo-optimizer` |
| **เลือกผู้ให้บริการเสียงพากย์ได้เอง (Multi-Provider TTS)** | เลือกใช้ **`edge`** (Microsoft Edge-TTS ฟรี ไทย/อังกฤษ), **`gemini`** (Google AI Studio Gemini TTS จาก `aistudio.google.com` พร้อมกำกับอารมณ์น้ำเสียงด้วย `--tts-style`), หรือ **`custom`** (นำเข้าไฟล์ `.mp3`/`.wav` ของคุณเอง) |
| **เลือกผู้ให้บริการภาพและวิดีโอได้เอง (Multi-Provider Media)** | เลือกใช้ **`pexels`** (ภาพถ่ายและวิดีโอ HD ฟรี), **`imagen`** (Gemini Imagen 3/4), **`gemini_image`** (Google AI Studio Gemini Image / Nano Banana), **`veo`** (Google AI Studio Veo Video), **`user_stock`** (ไฟล์ภาพ/คลิปของคุณเอง), หรือ **`procedural`** (ออฟไลน์ครบ 15 ธีม) |
| **Master Prompt Studio สำหรับทุกแพลตฟอร์ม** | ส่งออกชุด Prompt พร้อมคัดลอกที่คุม Continuity ตรงกันทุกซีนสำหรับ **Google AI Studio**, **Midjourney**, **Flux**, **Kling**, **Runway**, **Sora**, **Hailuo**, **Wan/LTX**, **ElevenLabs**, **Suno/Udio** และ **Pexels** |
| **Hybrid Stock Assembly** | วางไฟล์ที่คุณสร้างจากแพลตฟอร์มใดก็ได้ลงใน `workspace/user_stocks/<slug>/` แล้วให้ Agent ตัดต่อใส่กราฟิก/ซับไตเติลไทย ลูปเพลง BGM แบบ Sidechain Ducking `-14 LUFS` และเรนเดอร์ 1080p ให้จบ |
| **Colab GPU Offload Worker (`--worker colab`)** | ส่งงานหนักด้าน AI (**Flux.1**, **Wan 2.1/LTX-Video**, **F5-TTS**, **Faster-Whisper**) และเรนเดอร์ **`h264_nvenc`** ไปประมวลผลบน Colab GPU (`$0.00` ค่า API) รองรับการซิงค์ไฟล์และแคชผ่าน **Google Drive for Desktop (`--sync-mode drive`)** หรือ SFTP *(เฉพาะแพ็กเกจเสียเงินเท่านั้น — ห้ามใช้กับ Colab Free Tier)* |
| **มาตรฐาน Production Harness 8 เสาหลัก** | แคช 2 ชั้น (`cache/vibe_video_cache.db`) + Backoff on 429, FinOps Cap (`VIBE_MAX_COST_USD` + `colab_compute_minutes`), Red Flag Interceptor, Grounding Oracle, ตรวจไฟล์จริงด้วย `ffprobe`, ฟอนต์ไทย `Kanit` ฝังในตัว และ Zero-Test Token Policy |

---

## เริ่มต้นใช้งานด่วนใน 5 นาที (Quick Start)

### ขั้นที่ 1: โคลนโปรเจกต์และติดตั้งเครื่องมือพื้นฐาน
```bash
git clone https://github.com/deawpic/vibe-video-producer.git
cd vibe-video-producer

# ตรวจสอบและติดตั้งไลบรารี Python + เตรียมโฟลเดอร์ + สร้างแคช SQLite อัตโนมัติ
python scripts/setup_env.py

# ตรวจสุขภาพความพร้อมของทั้ง 9 Skills, FFmpeg, ฟอนต์ไทย และมาตรฐานเอกสาร
python scripts/health_check.py
```
> **หมายเหตุ:** ต้องมี **FFmpeg & FFprobe** ในเครื่อง (Windows: `winget install Gyan.FFmpeg` | macOS: `brew install ffmpeg` | Linux: `sudo apt install ffmpeg -y`)

### ขั้นที่ 2: ตั้งค่า `.env` (ไม่บังคับ — ใส่เฉพาะบริการที่ใช้)
คัดลอก `.env.example` เป็น `.env`:
- `GEMINI_API_KEY` (จาก `aistudio.google.com/apikey`) — เปิดใช้ **Gemini TTS**, **Gemini Imagen**, **AI Studio Gemini Image** และ **Veo Video**
- `PEXELS_API_KEY` (ฟรีจาก `pexels.com/api`) — เปิดใช้ **Pexels Stock Photos & HD Stock Videos**
- หากยังไม่ใส่คีย์ใดเลย คุณยังใช้งาน **Edge-TTS + Style Procedural + User Stocks + Master Prompt Studio** ได้ฟรีทันที 100%

### ขั้นที่ 3: เริ่มทำ Vibe Video Production ได้ทันที

#### 1) สั่งผ่าน Antigravity AI Agent (วิธีที่ง่ายและเป็น Vibe ที่สุด)
เปิดโฟลเดอร์ `vibe-video-producer` ใน Antigravity แล้วพิมพ์คุยแบบธรรมชาติได้เลย เช่น:
- *"อยากทำคลิป 16:9 สไตล์ minimal_light อบอุ่นสบายตา ยาว 60 วิ เรื่อง 5 นิสัยเล็กๆ ที่ช่วยให้โฟกัสงานได้ดีขึ้น ใช้เสียง Gemini TTS โทนใจเย็น และคลิปจาก Pexels"*
- *"ขอทำคลิปสั้น 9:16 Vibe หรูหรา product_luxury ยาว 30 วิ โปรโมตกาแฟดริป ช่วยออก Master Prompt Pack ให้ก่อน เดี๋ยวผมไปเจนคลิปใน Veo/Kling แล้วส่งมาให้ตัดต่อจบ"*
- *"ทำสารคดีสไตล์ Netflix 16:9 ธีม crime ยาว 3 นาที พร้อมเอกสารคาดดำและฉาก CCTV"*

#### 2) สั่งผ่าน CLI โดยตรง (`scripts/`)
```bash
# โหมด A: Full Vibe Auto — ตรวจภาพ Visual QC ก่อนเรนเดอร์จริง
python scripts/master_pipeline.py --scenes workspace/sample_lifestyle_vlog.json --stills-only

# โหมด A: เรนเดอร์เต็ม 1080p พร้อม Pexels HD Video + Edge-TTS
python scripts/master_pipeline.py --scenes workspace/sample_lifestyle_vlog.json --tts-provider edge --media-provider pexels --media-type video

# โหมด B: ส่งออก Master Prompt Pack สำหรับทุกแพลตฟอร์ม AI
python scripts/prompt_studio.py --scenes workspace/sample_lifestyle_vlog.json

# โหมด C: นำไฟล์ Stock ที่สร้างเองจาก workspace/user_stocks/<slug>/ มาประกอบเป็นงานจบ 1080p -14 LUFS
python scripts/stock_assembler.py --scenes workspace/sample_lifestyle_vlog.json --run

# โหมด D: ส่งงานไปรัน Open-Source AI (Flux / Wan / Faster-Whisper) + เรนเดอร์ NVENC บน Colab GPU (Paid Tier เท่านั้น)
python scripts/master_pipeline.py --scenes workspace/sample_lifestyle_vlog.json --worker colab --confirm-paid-tier --sync-mode auto --media-provider colab_flux --use-whisper
```

> **คำเตือนสำคัญเรื่อง Google Colab ToS และคำแนะนำ Google Drive for Desktop:**
> - การทำ **Remote SSH / เปิด Tunnel** บน Google Colab **ผิดข้อกำหนดการใช้งาน (ToS) ของ Google หากใช้แพ็กเกจฟรี (Colab Free Tier)** และอาจทำให้บัญชีถูกจำกัดสิทธิ์ ฟีเจอร์ `--worker colab` และ `scripts/colab_bridge.py` ออกแบบมาสำหรับผู้ใช้แพ็กเกจแบบเสียเงิน (**Colab Pro / Pro+ / Compute Units / Google AI Pro / Ultra**) เท่านั้น
> - **แนะนำอย่างยิ่ง:** หากจะใช้งาน Colab GPU Worker ควรติดตั้ง **[Google Drive for Desktop](https://www.google.com/drive/download/)** บนเครื่องของคุณและตั้งค่า `LOCAL_GDRIVE_SYNC_DIR` ใน `.env` เพื่อรับ-ส่งไฟล์วิดีโอ 1080p, Stock คลิปขนาดใหญ่ และแคช `vibe_video_cache.db` ผ่าน Google Drive อัตโนมัติได้เร็วและเสถียรกว่า SFTP ดูคู่มือตั้งค่าอย่างละเอียดใน [MANUAL.md บทที่ 10](MANUAL.md#บทที่-10-การใช้-google-colab-gpu-offload-worker-sshsftp-open-source-ai--nvenc)

---

## โครงสร้างโปรเจกต์ (Project Structure)

| โฟลเดอร์ / ไฟล์ | บทบาทและหน้าที่ |
| :--- | :--- |
| `AGENTS.md` | กฎการทำงานของ AI Agent, นโยบาย Vibe & Provider Selection และมาตรฐาน 8 เสาหลัก |
| `README.md` / `MANUAL.md` | ภาพรวม Quick Start และคู่มือปฏิบัติการ Vibe Video Production ฉบับเต็ม 9 บท |
| `.env.example` / `requirements.txt` / `mcp_config.json` | ตัวแปรสภาพแวดล้อม (`GEMINI_API_KEY`, `PEXELS_API_KEY`, `VIBE_MAX_COST_USD`), ไลบรารี Python และ MCP Servers |
| `.agent/skills/` | คลัง **9 Specialist Skills** ครอบคลุมตั้งแต่ Routing, Hook, Emotion, Film Crew, Gemini API, Netflix Engine และ YouTube SEO |
| `harness/` | Core Middleware: `cache.py` (`cache/vibe_video_cache.db`), `guardrails.py`, `verifier.py`, `mermaid_guardian.py`, `document.py`, `test_guardian.py` |
| `scripts/` | ชุดเครื่องมือ CLI: `setup_env.py`, `master_pipeline.py`, `auto_tts.py`, `media_gen.py`, `prompt_studio.py`, `stock_assembler.py`, `video_mux.py`, `colab_bridge.py`, `health_check.py` |
| `colab/` | ระบบฝั่ง Google Colab GPU Worker: `Colab_GPU_Worker_Setup.ipynb`, `worker_entrypoint.py`, `requirements_colab.txt`, และ `providers/` (`flux_image.py`, `wan_video.py`, `f5_tts_th.py`, `whisper_align.py`, `vram_utils.py`) |
| `workspace/` | ตัวอย่างโปรเจกต์ 3 สไตล์ (`sample_lifestyle_vlog.json`, `sample_scenes.json`, `sample_shorts_9x16.json`) และโฟลเดอร์ `user_stocks/` สำหรับวางไฟล์ของผู้ใช้ |
| `output/` | ไฟล์วิดีโอขั้นสุดท้าย (`*.mp4`), รายงานสรุปการผลิต (`*_report.md`) และ Master Prompt Pack (`*_master_prompts.md`) |
| `cache/` & `logs/` | ฐานข้อมูลแคช SQLite WAL และบันทึกขั้นตอนการทำงานแบบ JSONL (สร้างอัตโนมัติ) |

---

## เอกสารคู่มือฉบับเต็ม (Documentation)

- **[MANUAL.md](MANUAL.md)** — คู่มือปฏิบัติการ **Vibe Video Production** ฉบับสมบูรณ์ 10 บท (รวมบทที่ 10: การใช้ Google Colab GPU Offload Worker, Flux, Wan 2.1, F5-TTS, Faster-Whisper และ NVENC)
- **[AGENTS.md](AGENTS.md)** — กฎการทำงานของ AI Agent และมาตรฐาน Production Harness 8 เสาหลัก
- **[.agent/skills/universal-video-studio/SKILL.md](.agent/skills/universal-video-studio/SKILL.md)** — คู่มือ Orchestrator หลักสำหรับการผลิตวิดีโอทุกแนว
- **[workspace/user_stocks/README.md](workspace/user_stocks/README.md)** — ตารางตั้งชื่อและวิธีวางไฟล์ Stock ของผู้ใช้เพื่อประกอบจบงาน
