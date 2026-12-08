# คู่มือปฏิบัติการฉบับสมบูรณ์ — vibe-video-producer (`MANUAL.md`)

เอกสารนี้คือคู่มือฉบับเต็มสำหรับการทำ **Vibe Video Production** ด้วย **vibe-video-producer** — ตั้งแต่การเปลี่ยนไอเดีย/มู้ดให้เป็นแผนถ่ายทำระดับสตูดิโอ, การเลือกผู้ให้บริการเสียงพากย์และภาพ/วิดีโอ, การสร้าง **Master Prompt Pack** ไปผลิตวัตถุดิบในแพลตฟอร์มภายนอก, ไปจนถึงการนำไฟล์ Stock ของคุณเองกลับมาประกอบเป็นวิดีโอ **1080p (`30 fps`) มาตรฐาน `-14 LUFS`** พร้อมตรวจสอบคุณภาพจริงด้วย `ffprobe`

---

## สารบัญ (Table of Contents)

1. [บทที่ 1: แนวคิด Vibe Video Production และสถาปัตยกรรม 9 Skills + 8 เสาหลัก](#บทที่-1-แนวคิด-vibe-video-production-และสถาปัตยกรรม-9-skills--8-เสาหลัก)
2. [บทที่ 2: การติดตั้งและตั้งค่า `.env` (Google AI Studio & Pexels)](#บทที่-2-การติดตั้งและตั้งค่า-env-google-ai-studio--pexels)
3. [บทที่ 3: ศิลปะการสั่งงานแบบ Vibe Prompting ผ่าน Antigravity AI Agent](#บทที่-3-ศิลปะการสั่งงานแบบ-vibe-prompting-ผ่าน-antigravity-ai-agent)
4. [บทที่ 4: ระบบเสียงพากย์ Multi-Provider TTS (Edge-TTS / Gemini TTS / Custom)](#บทที่-4-ระบบเสียงพากย์-multi-provider-tts-edge-tts--gemini-tts--custom)
5. [บทที่ 5: ระบบสร้างภาพและวิดีโอ (Pexels / Imagen / AI Studio / Veo / User Stock)](#บทที่-5-ระบบสร้างภาพและวิดีโอ-pexels--imagen--ai-studio--veo--user-stock)
6. [บทที่ 6: Master Prompt Studio และการประกอบไฟล์ Stock ของผู้ใช้ (Hybrid Workflow)](#บทที่-6-master-prompt-studio-และการประกอบไฟล์-stock-ของผู้ใช้-hybrid-workflow)
7. [บทที่ 7: คู่มือ 15 Vibe Themes, Render Modes และโครงสร้าง `scenes.json`](#บทที่-7-คู่มือ-15-vibe-themes-render-modes-และโครงสร้าง-scenesjson)
8. [บทที่ 8: ระบบ Cache, FinOps Guardrails, Visual QC (`stills_grid.jpg`) และ Zero-Test Policy](#บทที่-8-ระบบ-cache-finops-guardrails-visual-qc-stills_gridjpg-และ-zero-test-policy)
9. [บทที่ 9: การแก้ไขปัญหาที่พบบ่อย (Troubleshooting Guide)](#บทที่-9-การแก้ไขปัญหาที่พบบ่อย-troubleshooting-guide)
10. [บทที่ 10: การใช้ Google Colab GPU Offload Worker (SSH/SFTP, Open-Source AI & NVENC)](#บทที่-10-การใช้-google-colab-gpu-offload-worker-sshsftp-open-source-ai--nvenc)

---

## บทที่ 1: แนวคิด Vibe Video Production และสถาปัตยกรรม 9 Skills + 8 เสาหลัก

**Vibe Video Production** คือการทำงานร่วมกับ AI Agent โดยคุณทำหน้าที่เป็น **Creative Director** ที่กำหนด *แก่นเรื่อง (Core Idea)*, *อารมณ์ภาพ (Vibe & Aesthetic)*, *จังหวะการเล่าเรื่อง (Pacing)* และ *ระดับการควบคุม (Auto vs Hybrid)* ส่วนงานเทคนิคที่ซ้ำซ้อน—เช่น การคำนวณจังหวะเสียงพูด, การจัดเฟรม `16:9`/`9:16`, การฝังฟอนต์ไทย, การทำ Crossfade, Sidechain Ducking `-14 LUFS`, และการตรวจสอบไฟล์ปลายทาง—จะถูกจัดการโดย **vibe-video-producer Harness** อย่างแม่นยำและทำซ้ำได้จริง

```mermaid
flowchart LR
    subgraph SkillsLayer["ทีม AI Production Crew — 9 Skills (.agent/skills/)"]
        UVS["universal-video-studio<br/>ผู้กำกับรวมทุกแนว"]
        Router["video-router<br/>ล็อกเส้นทาง Generate / Compose / Edit"]
        Crew["film-crew + hooks + emotion<br/>ออกแบบ Hook, Continuity Bible และ Master Prompts"]
        Tech["netflix-doc + gemini-api-dev + imagen + seo<br/>เอนจินภาพ 1080p, AI Studio SDK และ YouTube SEO"]
    end

    subgraph HarnessLayer["ชั้นควบคุมคุณภาพ 8 เสาหลัก (harness/)"]
        Cache["cache.py<br/>L1 RAM + L2 SQLite WAL (vibe_video_cache.db)"]
        Guard["guardrails.py<br/>Red Flag + FinOps (VIBE_MAX_COST_USD) + JSONL Log"]
        Verify["verifier.py<br/>Grounding Oracle + ffprobe Iron Law"]
        Docs["document.py + mermaid_guardian.py<br/>รายงานและ Prompt Pack สะอาด"]
    end

    subgraph ExecLayer["ชั้นผลิตสื่อและเรนเดอร์ (scripts/)"]
        TTS["auto_tts.py<br/>Edge-TTS / Gemini TTS / Custom Audio"]
        Media["media_gen.py<br/>Pexels / Imagen / AI Studio / Veo / Procedural"]
        Hybrid["prompt_studio.py + stock_assembler.py<br/>Master Prompt Pack + รวม Stock ผู้ใช้"]
        Render["netflix_engine.py + video_mux.py<br/>15 Vibe Themes + Video B-Roll + -14 LUFS"]
    end

    SkillsLayer --> HarnessLayer --> ExecLayer
```

### บทบาทของทั้ง 9 Skills ใน `.agent/skills/`

| ชื่อ Skill | บทบาทใน Vibe Video Production |
| :--- | :--- |
| `universal-video-studio` | แปลง Vibe ของผู้ใช้เป็นแผนผลิตวิดีโอ 15 ธีม เชื่อมตัวเลือก TTS/Media Provider, Master Prompt Pack และ Stock Assembly |
| `video-router` | ตัดสินใจและล็อกเส้นทางหลักก่อนเริ่มผลิต (**Generate** / **Compose** / **Edit Supplied Footage** / **AUTO Hybrid**) |
| `film-crew` | ทีมสร้างหนังเสมือน 7 ตำแหน่ง (Director, Production Designer / Continuity Bible, DP, Gaffer, Editor, Sound, Script Supervisor) สำหรับเขียน Prompt ที่ใช้ได้จริงกับ Veo, Kling, Runway, Sora, Hailuo, Wan, LTX |
| `creative-psychology-hooks` | ออกแบบ Hook 3–5 วินาทีแรกด้วยหลักจิตวิทยาเพื่อหยุดคนดูบน Shorts, Reels, TikTok, Ads และ YouTube |
| `visual-emotion-engineer` | แปลงอารมณ์ที่ต้องการเป็นคู่สี, ตัวอักษร, คอนทราสต์ และจังหวะภาพ |
| `netflix-doc` | เอนจินเรนเดอร์ 1080p พร้อมฟอนต์ไทย `Kanit`, โหมด Evidence Board, Redacted Dossier, CCTV Insert และ Cinema Sound Bed |
| `gemini-api-dev` | มาตรฐานการใช้ Google AI Studio / `google-genai` SDK และโมเดล Gemini ล่าสุด |
| `imagen` | รูปแบบการเรียกใช้ Gemini Image REST API ข้ามแพลตฟอร์ม (Windows/macOS/Linux) |
| `youtube-seo-optimizer` | สร้างชื่อคลิป High-CTR, คำอธิบาย, แท็ก, แฮชแท็ก และ Chapters สำหรับเผยแพร่ |

---

## บทที่ 2: การติดตั้งและตั้งค่า `.env` (Google AI Studio & Pexels)

### 2.1 สิ่งที่ต้องมีในเครื่อง (Prerequisites)

| เครื่องมือ | เวอร์ชันแนะนำ | คำสั่งติดตั้ง |
| :--- | :--- | :--- |
| **Python** | `3.10+` | ดาวน์โหลดจาก `python.org` (เปิดใช้งานใน `PATH`) |
| **FFmpeg & FFprobe** | `6.0+` (แนะนำ `7.x` / `8.x`) | Windows: `winget install Gyan.FFmpeg` \| macOS: `brew install ffmpeg` \| Linux: `sudo apt install ffmpeg -y` |

### 2.2 ติดตั้งและตรวจความพร้อม
```bash
cd vibe-video-producer

# แนะนำ: สร้าง Virtual Environment (เลือกทำได้)
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS / Linux:      source .venv/bin/activate

# ติดตั้งไลบรารี Python + เตรียมโฟลเดอร์ทำงาน + สร้างแคช SQLite อัตโนมัติ
python scripts/setup_env.py

# ตรวจสุขภาพระบบทั้งหมด (9 Skills, FFmpeg, ฟอนต์ไทย, Cache, มาตรฐานเอกสาร)
python scripts/health_check.py
```
เมื่อระบบพร้อมเต็มที่ `health_check.py` จะรายงาน `"overall_status": "HEALTHY"`

### 2.3 การตั้งค่า `.env` (เลือกใส่เฉพาะบริการที่คุณต้องการใช้)
คัดลอก `.env.example` เป็น `.env` แล้วใส่คีย์:

| ตัวแปรใน `.env` | แหล่งขอคีย์ / ค่าเริ่มต้น | ใช้ควบคุมฟีเจอร์ใด |
| :--- | :--- | :--- |
| `GEMINI_API_KEY` | `https://aistudio.google.com/apikey` | **Gemini TTS**, **Gemini Imagen**, **AI Studio Gemini Image (Nano Banana)**, **Veo Video** |
| `GEMINI_TTS_MODEL` | `gemini-2.5-flash-preview-tts` | เปลี่ยนเป็น `gemini-2.5-pro-preview-tts` ได้ตามสิทธิ์บัญชี |
| `GEMINI_IMAGEN_MODEL` | `imagen-3.0-generate-002` | เปลี่ยนเป็น `imagen-4.0-generate-001` ได้ |
| `GEMINI_IMAGE_MODEL` | `gemini-2.5-flash-image` | เปลี่ยนเป็น `gemini-3.1-flash-image-preview` (Nano Banana 2) หรือ `gemini-3-pro-image-preview` ได้ |
| `GEMINI_VEO_MODEL` | `veo-2.0-generate-001` | เปลี่ยนเป็น `veo-3.0-generate-preview` ได้ |
| `PEXELS_API_KEY` | `https://www.pexels.com/api/` (ฟรี) | ดึง **ภาพถ่ายสต็อก** และ **คลิปวิดีโอ HD MP4** จาก Pexels |
| `VIBE_MAX_COST_USD` | `2.00` | เพดานงบประมาณ FinOps สูงสุดต่อการรัน 1 ครั้ง (ป้องกัน API รันเกินงบ) |

---

## บทที่ 3: ศิลปะการสั่งงานแบบ Vibe Prompting ผ่าน Antigravity AI Agent

หัวใจของ **Vibe Video Production** คือการบอกองค์ประกอบ 5 อย่างให้ชัดในข้อความเดียว (สูตร **V-F-P-M-W**):
1. **Vibe (มู้ดและแนว):** เช่น อบอุ่นมินิมอล, ดาร์กสืบสวน, หรูหราพรีเมียม, ไวรัลสนุก, อนิเมะชวนฝัน
2. **Format (สัดส่วนและความยาว):** `16:9` หรือ `9:16` + ความยาว (เช่น 30 วินาที, 60 วินาที, 3 นาที)
3. **Persona / Audience (ผู้ชมและภาษา):** ไทยล้วน, อังกฤษล้วน, หรือข้อความสองภาษา
4. **Media & Voice Choice (ผู้ให้บริการ):** Edge-TTS / Gemini TTS + Pexels / Imagen / AI Studio / Veo / User Stock
5. **Workflow (โหมดงาน):** **Full Auto**, **Master Prompts Only**, หรือ **Hybrid Stock Assembly**

### ตัวอย่าง Vibe Prompts พร้อมคัดลอกไปสั่ง Antigravity

| แนว / Vibe | ตัวอย่างคำสั่งที่พิมพ์ให้ Agent |
| :--- | :--- |
| **Vlog / รีวิวไลฟ์สไตล์ (โทนสว่าง)** | *"ทำคลิป 16:9 Vibe อบอุ่นมินิมอล (`minimal_light`) ยาว 90 วินาที หัวข้อ: 5 เคล็ดลับจัดโต๊ะทำงานให้โฟกัสได้ดีขึ้น ใช้ Gemini TTS เสียง `Zephyr` โทนสบายๆ และคลิปวิดีโอจาก Pexels"* |
| **โฆษณาสินค้าหรูหรา (9:16 + Hybrid)** | *"สร้างคลิป 9:16 Vibe หรูหรา (`product_luxury`) ยาว 30 วินาที โปรโมตนาฬิกาอัตโนมัติ ขอชุด Master Prompt Pack สำหรับ Veo 3, Kling และ Suno ก่อน เดี๋ยวผมไปเจนคลิปแล้วส่งกลับมาประกอบที่ Agent"* |
| **ธุรกิจ / การศึกษา / Explainer** | *"ทำคลิปอธิบาย 16:9 Vibe มืออาชีพ (`corporate_clean`) หัวข้อ: AI Agent ช่วยลดงานซ้ำซ้อนในออฟฟิศได้อย่างไร ใช้ Edge-TTS เสียงชาย พร้อมการ์ดสรุปประเด็น"* |
| **คลิปสั้นไวรัล (Shorts / Reels)** | *"สร้างคลิปสั้น 9:16 Vibe จัดจ้านหยุดนิ้วโป้ง (`viral_shorts`) ยาว 45 วินาที หัวข้อ: 3 ฟีเจอร์ AI ลับที่คนส่วนใหญ่ยังไม่รู้ ใช้ `creative-psychology-hooks` เปิด 3 วิแรกให้แรง แล้วเรนเดอร์ Visual QC ดูก่อน"* |
| **สารคดีสไตล์ Netflix** | *"ทำสารคดีสไตล์ Netflix 16:9 ธีม `scandal` ยาว 3 นาที พร้อมเอกสารคาดดำ, แชทเด้ง และฉาก CCTV Insert"* |
| **ประกอบ Stock ที่สร้างเอง** | *"ผมนำไฟล์ `voiceover.wav` จาก AI Studio, เพลง `bgm.mp3` จาก Suno และคลิป `scene_01.mp4` ถึง `scene_04.mp4` วางใน `workspace/user_stocks/my_vibe_clip/` แล้ว ช่วยประกอบใส่ซับไตเติลไทยและมาสเตอร์เสียง -14 LUFS ให้หน่อย"* |

---

## บทที่ 4: ระบบเสียงพากย์ Multi-Provider TTS (Edge-TTS / Gemini TTS / Custom)

คุณเลือกผู้ให้บริการเสียงได้ผ่าน `--tts-provider` ใน `master_pipeline.py` หรือเรียก `scripts/auto_tts.py` โดยตรง:

| Provider | จุดเด่น | ตัวอย่างคำสั่ง CLI |
| :--- | :--- | :--- |
| **`edge`** (Microsoft Edge-TTS) | ฟรี 100%, ไม่ต้องใช้ API Key, รองรับภาษาไทยและอังกฤษรวดเร็ว | `python scripts/auto_tts.py --provider edge --from-scenes workspace/sample_lifestyle_vlog.json --voice th-TH-PremwadeeNeural --out workspace/vo.mp3` |
| **`gemini`** (Google AI Studio Gemini TTS) | น้ำเสียงธรรมชาติระดับสตูดิโอ, **กำกับอารมณ์การพูดด้วย `--style-prompt` ได้** ผ่าน API ของ `aistudio.google.com` | `python scripts/auto_tts.py --provider gemini --from-scenes workspace/sample_lifestyle_vlog.json --voice Zephyr --style-prompt "พูดด้วยน้ำเสียงอบอุ่น กระชับ เป็นกันเอง" --out workspace/vo.mp3` |
| **`custom`** (Bring Your Own Audio) | นำเข้าไฟล์ `.mp3`/`.wav` ที่คุณเจนจากหน้าเว็บ `aistudio.google.com` (Generate Speech), ElevenLabs, Botnoi หรืออัดเสียงเอง | `python scripts/master_pipeline.py --scenes workspace/sample_lifestyle_vlog.json --audio workspace/my_voice.wav` |

### ตารางเสียงแนะนำตาม Vibe

| ระบบ | รหัสเสียง (`--voice`) | Vibe ที่เข้ากันที่สุด |
| :--- | :--- | :--- |
| **Edge-TTS (ไทย)** | `th-TH-NiwatNeural` (ชาย), `th-TH-PremwadeeNeural` (หญิง) | ใช้งานได้ทุกแนว ฟรี รวดเร็ว |
| **Edge-TTS (อังกฤษ)** | `en-US-ChristopherNeural` (ชาย), `en-US-JennyNeural` (หญิง), `en-GB-RyanNeural` (UK) | สารคดีสากล, ข่าวเทค, พรีเซนเทชัน |
| **Gemini TTS (AI Studio)** | `Zephyr` (สดใสทันสมัย), `Kore` (มั่นคงชัดเจน), `Aoede` (อบอุ่นเล่าเรื่อง), `Puck` (มีพลังคลิปสั้น), `Charon` (ทุ้มลึกสารคดี/นัวร์), `Fenrir` (เทค/เกม), `Sulafat` (หรูหรานุ่มลึก) | ปรับอารมณ์ได้ละเอียดตาม `--tts-style` ทั้งภาษาไทยและอังกฤษ |

---

## บทที่ 5: ระบบสร้างภาพและวิดีโอ (Pexels / Imagen / AI Studio / Veo / User Stock)

กำหนดผู้ให้บริการได้ทั้งระดับทั้งโปรเจกต์ (`--media-provider`, `--media-type`) และกำหนดแยกรายซีนใน `scenes.json`:

| Provider | ชนิดสื่อ (`--media-type`) | API Key ที่ใช้ | การทำงาน |
| :--- | :--- | :--- | :--- |
| **`pexels`** | `image` หรือ `video` | `PEXELS_API_KEY` | ค้นหาและดาวน์โหลดภาพถ่ายหรือ **คลิปวิดีโอ HD MP4** ฟรีตามสัดส่วน `16:9` / `9:16` |
| **`imagen`** | `image` | `GEMINI_API_KEY` | สร้างภาพด้วย **Gemini Imagen 3 / Imagen 4** (`--image-model`) |
| **`gemini_image`** | `image` | `GEMINI_API_KEY` | สร้างภาพด้วยโมเดล **Google AI Studio Gemini Multimodal Image** (เช่น `gemini-2.5-flash-image`, `gemini-3.1-flash-image-preview` / Nano Banana 2, `gemini-3-pro-image-preview`) |
| **`veo`** | `video` | `GEMINI_API_KEY` | สร้างคลิปวิดีโอด้วย **Google AI Studio Veo** (`veo-2.0-generate-001` / `veo-3.0-generate-preview`) พร้อม Polling และ FinOps Guard |
| **`user_stock`** | `image` หรือ `video` | *(ไม่ต้องใช้)* | ใช้ไฟล์ภาพหรือคลิปวิดีโอที่คุณเตรียมไว้เอง 100% |
| **`procedural`** | `image` | *(ไม่ต้องใช้)* | สังเคราะห์งานภาพอาร์ตเวิร์กตามธีมสี (สว่าง/สดใส/มืด) แบบออฟไลน์ฟรี |
| **`auto`** | `image` หรือ `video` | ตามที่มีใน `.env` | ไล่ลำดับอัตโนมัติ: User Stock → Tier-0 Cache → AI Studio/Imagen → Pexels → Style Procedural |

### ตัวอย่างคำสั่งเลือก Provider
```bash
# 1. ดึงคลิปวิดีโอ HD สต็อกจาก Pexels API ทั้งเรื่อง
python scripts/master_pipeline.py --scenes workspace/sample_lifestyle_vlog.json --media-provider pexels --media-type video

# 2. สร้างภาพด้วยโมเดลใน Google AI Studio (Nano Banana 2)
python scripts/master_pipeline.py --scenes workspace/sample_scenes.json --media-provider gemini_image --image-model gemini-3.1-flash-image-preview

# 3. สร้างคลิปวิดีโอด้วย Google AI Studio Veo (ตั้งเพดานงบ --max-cost-usd ให้เหมาะกับจำนวนซีน)
python scripts/master_pipeline.py --scenes workspace/sample_shorts_9x16.json --media-provider veo --media-type video --max-cost-usd 3.00
```

---

## บทที่ 6: Master Prompt Studio และการประกอบไฟล์ Stock ของผู้ใช้ (Hybrid Workflow)

เมื่อคุณต้องการดึงพลังสูงสุดจากแพลตฟอร์ม AI ที่ถนัด (เช่น **Google AI Studio**, **Midjourney**, **Kling**, **Runway**, **Sora**, **Hailuo**, **Suno**, **Udio**, **ElevenLabs**) แล้วนำวัตถุดิบทั้งหมดกลับมาให้ **vibe-video-producer** ตัดต่อใส่กราฟิก ซับไตเติล และมิกซ์เสียง `-14 LUFS` ในขั้นตอนสุดท้าย ให้เดินตาม 4 ก้าวนี้:

```mermaid
flowchart LR
    H1["ก้าวที่ 1: รัน prompt_studio.py<br/>ได้ output/<slug>_master_prompts.md"] --> H2["ก้าวที่ 2: คัดลอก Master Prompts<br/>ไปสร้างภาพ/คลิป/เสียง/เพลง บนแพลตฟอร์มที่ชอบ"]
    H2 --> H3["ก้าวที่ 3: วางไฟล์ลงโฟลเดอร์<br/>workspace/user_stocks/<slug>/"]
    H3 --> H4["ก้าวที่ 4: รัน stock_assembler.py --run<br/>ได้วิดีโอ 1080p -14 LUFS พร้อมรายงาน"]
```

### ก้าวที่ 1: ส่งออกชุด Master Prompt Pack
```bash
python scripts/prompt_studio.py --scenes workspace/sample_lifestyle_vlog.json
```
ระบบจะสร้างไฟล์ `output/<slug>_master_prompts.md` ซึ่งประกอบด้วย:
- **Production & Continuity Bible + Negative Prompt** (คุมตัวละคร แสง และโทนภาพให้เป็นเรื่องเดียวกันทุกซีน)
- **Voiceover Master Prompts** สำหรับ `aistudio.google.com` (แยกช่อง Style Instructions และ Clean Script ชัดเจน) + ElevenLabs / Botnoi / Edge-TTS
- **BGM Music Prompt** สำหรับ Suno AI / Udio ที่ตรงกับ Vibe ของเรื่อง
- **Per-Scene Image & Video Prompts** แยกชุดพร้อมวางสำหรับ Google AI Studio (Imagen / Nano Banana / Veo), Midjourney (`--ar`), Flux, Kling, Runway, Sora, Hailuo, Wan/LTX และคำค้นหา Pexels
- **ตารางเช็กลิสต์ชื่อไฟล์เป้าหมาย** สำหรับนำกลับมาวาง

### ก้าวที่ 2–3: วางไฟล์ Stock ใน `workspace/user_stocks/<slug>/`

| ชื่อไฟล์เป้าหมาย (ตั้งชื่อใดชื่อหนึ่ง) | นามสกุลที่รองรับ | สิ่งที่ระบบทำให้ตอนประกอบงาน |
| :--- | :--- | :--- |
| `voiceover`, `vo`, `narration`, `audio` | `.mp3`, `.wav`, `.m4a`, `.flac` | ใช้เป็นเสียงพากย์หลักและจับจังหวะซีนอัตโนมัติ (ข้าม TTS) |
| `bgm`, `music`, `soundtrack`, `bed` | `.mp3`, `.wav`, `.m4a`, `.flac` | ลูปเพลงให้เต็มความยาวคลิป + Sidechain Ducking ใต้เสียงพูดที่ `-14 LUFS` |
| `bg`, `background`, `story_bg` | `.jpg`, `.png`, `.webp`, `.mp4`, `.mov` | ใช้เป็นฉากหลังหลักของโปรเจกต์ |
| `scene_01`, `scene_1`, `shot_01`, `clip_01`, `01` (ไล่ถึง `scene_NN`) | `.mp4`, `.mov`, `.webm`, `.mkv`, `.jpg`, `.png`, `.webp` | นำคลิปวิดีโอหรือภาพเข้าไทม์ไลน์ (ปรับ Cover-Crop เต็ม 1080p + ลูปหากคลิปสั้นกว่าบทพูด + Crossfade + ซับไตเติล) |

### ก้าวที่ 4: สั่ง Agent ประกอบงาน Production ขั้นสุดท้าย
```bash
# ตรวจรายการ Stock + สร้างแผ่นภาพ Visual QC Contact Sheet ก่อน
python scripts/stock_assembler.py --scenes workspace/sample_lifestyle_vlog.json --run --stills-only

# ประกอบและเรนเดอร์วิดีโอ 1080p + -14 LUFS เต็มรูปแบบ
python scripts/stock_assembler.py --scenes workspace/sample_lifestyle_vlog.json --run

# โหมดเข้มงวด: แจ้งเตือนทันทีหากขาดไฟล์ซีนใดซีนหนึ่ง (ไม่เจนภาพแทนอัตโนมัติ)
python scripts/stock_assembler.py --scenes workspace/sample_lifestyle_vlog.json --strict-stocks --run
```

---

## บทที่ 7: คู่มือ 15 Vibe Themes, Render Modes และโครงสร้าง `scenes.json`

### 7.1 สองโหมดเรนเดอร์หลัก (`render_mode`)
- **`fullscreen_cut`:** ภาพ/คลิปวิดีโอเต็มจอ 100% พร้อม Ken Burns Motion (สำหรับภาพนิ่ง), Crossfade `0.35s` ระหว่างซีน, ป้ายข้อความด้านบน, Lower Third ปรับสว่าง/มืดอัตโนมัติ, Chapter Card, Chat Pop-up และซับไตเติล — **เหมาะกับวิดีโอทุกแนว**
- **`evidence_board`:** บอร์ดหลักฐาน 2.5D เคลื่อนกล้องต่อเนื่องพร้อมการ์ดเอียง เส้นเชื่อมสีแดง เอกสารคาดดำ และแถบ Letterbox `2.39:1` — **เหมาะกับสารคดีสืบสวนสไตล์ Netflix**

### 7.2 ครบทั้ง 15 Vibe Themes (`theme`)

| กลุ่ม Vibe | ค่า `theme` ที่ใช้ได้ | ลักษณะภาพและกราฟิก |
| :--- | :--- | :--- |
| **สว่าง / มินิมอล / ธุรกิจ / การศึกษา / ไลฟ์สไตล์** | `minimal_light`, `corporate_clean`, `education_warm`, `lifestyle_vlog` | พื้นหลังสว่างสะอาด ตัวอักษรสีเข้มคมชัด ป้าย Lower Third กระจกฝ้าสีขาว |
| **เทค / คลิปสั้น / เกม / อนิเมะ** | `tech_neon`, `viral_shorts`, `gaming_cyber`, `anime_vibrant` | สีสันสดจัด คอนทราสต์โดดเด่น เหมาะกับฟีด Shorts / Reels / TikTok |
| **หรูหรา / โฆษณาสินค้า** | `product_luxury` | พื้นดำด้านตัดสีทองแชมเปญ (`#D4AF37`) สไตล์ Luxury Commercial |
| **สารคดี Netflix / ภาพยนตร์ / สยองขวัญ** | `crime`, `scandal`, `news`, `history`, `cinematic_noir`, `horror` | โทนมืดภาพยนตร์ แสงสปอตไลต์ คอนทราสต์ลึก |

### 7.3 ฟิลด์สำคัญใน `scenes.json`

| ฟิลด์ (Root / Scene) | คำอธิบาย |
| :--- | :--- |
| `slug`, `title`, `subtitle` | ชื่อไฟล์โปรเจกต์, ชื่อเรื่องหลัก และคำโปรยย่อย |
| `render_mode`, `theme`, `aspect_ratio`, `letterbox` | โหมดเรนเดอร์, ธีม (15 แบบ), สัดส่วน (`16:9` / `9:16`) และเปิด/ปิดแถบ Letterbox |
| `tts_provider`, `voice`, `gemini_voice`, `tts_style_prompt`, `tts_model` | ตั้งค่าเสียงพากย์และคำสั่งกำกับอารมณ์สำหรับ Gemini TTS |
| `media_provider`, `media_type`, `bgm_path` | แหล่งภาพ/วิดีโอเริ่มต้นและไฟล์เพลง BGM |
| `continuity_bible` | คำอธิบายคุมโทนภาพ/ตัวละครให้คงที่ทุกซีน (ใช้โดย `prompt_studio.py`) |
| `scenes[].narration`, `scenes[].on_screen_text`, `scenes[].visual_prompt` | บทพากย์ (ใช้จับจังหวะและซับไตเติล), ข้อความบนจอ และ Prompt ภาพ |
| `scenes[].media_path`, `scenes[].media_provider`, `scenes[].media_type` | ผสมไฟล์และ Provider รายซีนได้อย่างอิสระ (เช่น ซีน 1 คลิป Veo, ซีน 2 ภาพ Pexels, ซีน 3 คลิปถ่ายเอง) |
| `scenes[].camera_move`, `scenes[].action`, `scenes[].ambient_audio` | การกำกับกล้อง แอ็กชัน และเสียงบรรยากาศสำหรับสร้าง Master Prompt ระดับ `film-crew` |
| `scenes[].chapter_label`, `lower_third`, `chat_messages`, `doc_lines`, `circle_line` | กราฟิกซ้อนทับและการ์ดสรุปประเด็น/เอกสารลับ |

---

## บทที่ 8: ระบบ Cache, FinOps Guardrails, Visual QC (`stills_grid.jpg`) และ Zero-Test Policy

- **Visual QC Contact Sheet (`--stills-only`):** ตรวจสระ/วรรณยุกต์ภาษาไทย (`ิ ี ึ ื ุ ู ่ ้ ๊ ๋ ์`), คอนทราสต์ข้อความบนธีมสว่าง/มืด และ Safe Zone ของ `9:16` ใน `workspace/build_<slug>/stills_grid.jpg` ก่อนเรนเดอร์เต็มทุกครั้ง
- **Tier-0 Dual-Layer Cache (`cache/vibe_video_cache.db`):** แคช L1 RAM + L2 SQLite WAL จดจำเสียงพากย์และภาพ/คลิปที่เคยสร้างไว้ ลดเวลารอและประหยัดค่า API หากต้องการบังคับสร้างใหม่ใช้ `--no-cache`
- **FinOps & Safety Guardrails (`harness/guardrails.py`):** ควบคุมงบประมาณสูงสุดต่อรัน (`VIBE_MAX_COST_USD` / `--max-cost-usd`), จำนวนซีนสูงสุด (60 ซีน), ความยาวสูงสุด (20 นาที), บล็อกคำสั่งอันตรายและภาพความรุนแรงโจ่งแจ้ง
- **Iron Law Verification (`harness/verifier.py`):** ทุกไฟล์ `.mp4` ปลายทางถูกตรวจจริงด้วย `ffprobe` (ขนาดไฟล์, ความละเอียด, แทร็กเสียง, ความยาว) พร้อมส่งออกรายงาน `.md` สะอาดลง `output/` และ JSONL Log ลง `logs/`
- **Zero-Test Policy (`harness/test_guardian.py`):** ระบบทำงานในโหมด Implementation-Only เป็นค่าเริ่มต้นเพื่อประหยัด Token จะเขียนหรือรัน Unit Test เฉพาะเมื่อผู้ใช้ระบุคำสั่งชัดเจน (`"write test"`, `"run tests"`, `"เขียนเทส"`) โดยจำกัดการแก้ไขอัตโนมัติไม่เกิน 2 รอบ

---

## บทที่ 9: การแก้ไขปัญหาที่พบบ่อย (Troubleshooting Guide)

| อาการที่พบ | สาเหตุ | วิธีแก้ไข |
| :--- | :--- | :--- |
| **Gemini TTS / Gemini Image / Veo แจ้งไม่พบ `GEMINI_API_KEY`** | ยังไม่ได้สร้างไฟล์ `.env` หรือยังไม่ได้ใส่คีย์จาก Google AI Studio | คัดลอก `.env.example` เป็น `.env` แล้วใส่คีย์จาก `https://aistudio.google.com/apikey` หรือสลับไปใช้ `--tts-provider edge` / `--media-provider pexels` |
| **ชื่อโมเดล AI Studio แจ้ง 404 / Not Found** | บัญชี AI Studio เปิดสิทธิ์โมเดลคนละเวอร์ชันกับค่าเริ่มต้น | ระบุรหัสโมเดลที่มีในบัญชีผ่าน `--tts-model`, `--image-model`, `--video-model` หรือตั้งค่าใน `.env` |
| **`stock_assembler.py` หาไฟล์ Stock ไม่เจอ** | ชื่อไฟล์ไม่ตรงรูปแบบ หรือวางผิดโฟลเดอร์ `slug` | ตรวจโฟลเดอร์ `workspace/user_stocks/<slug>/` และตั้งชื่อตามตารางใน `workspace/user_stocks/README.md` (เช่น `scene_01.mp4`, `voiceover.wav`, `bgm.mp3`) |
| **คลิปวิดีโอ Stock สั้นกว่าความยาวบทพูดของซีน** | คลิปจาก Veo/Kling/Pexels มักยาว 4–8 วินาที | ไม่ต้องกังวล — เอนจินจะลูปคลิปวิดีโอให้เต็มความยาวซีนอย่างนุ่มนวลโดยอัตโนมัติ |
| **ไม่พบ `ffmpeg` / `ffprobe` หรือ `cv2`** | ยังไม่ได้ติดตั้งเครื่องมือพื้นฐาน | รัน `winget install Gyan.FFmpeg` (Windows) และ `python scripts/setup_env.py` |
| **ภาษาไทยแสดงเป็นสี่เหลี่ยม (`□`)** | ฟอนต์ `Kanit-Bold.ttf` ใน `.agent/skills/netflix-doc/assets/fonts/` หายไป | รัน `python scripts/health_check.py` เพื่อตรวจสอบความสมบูรณ์ของฟอนต์และ Skills |
| **ติด `FinOps Circuit Breaker` เมื่อใช้ Veo หลายซีน** | ค่าประมาณการสร้างวิดีโอ Veo เกินเพดานเริ่มต้น `2.00 USD` | เพิ่มเพดานผ่าน `--max-cost-usd 5.00` (หรือแก้ `VIBE_MAX_COST_USD` ใน `.env`) หรือใช้ `--prompts-only` แล้วประกอบกลับด้วย `stock_assembler.py` |

---

## บทที่ 10: การใช้ Google Colab GPU Offload Worker (SSH/SFTP, Open-Source AI & NVENC)

> **คำเตือนสำคัญ (CRITICAL Google Colab ToS Warning):**
> การทำ **Remote SSH / เปิด Tunnel** บน Google Colab **ผิดข้อกำหนดการใช้งาน (Terms of Service — ToS) ของ Google หากใช้งานบนแพ็กเกจฟรี (Colab Free Tier)** และอาจทำให้บัญชีถูกจำกัดหรือระงับการใช้งานได้
> ฟีเจอร์นี้มีไว้สำหรับผู้ใช้แพ็กเกจแบบเสียเงินที่มีโควตา Compute Units เท่านั้น (**Colab Pro / Pro+ / Google AI Pro / Ultra**) โดยระบบบังคับให้ยืนยันผ่าน `COLAB_PAID_TIER_CONFIRMED=true` ใน `.env` หรือแฟล็ก `--confirm-paid-tier` ทุกครั้งก่อนเชื่อมต่อ

### 10.1 สถาปัตยกรรม Hybrid Local-Cloud Split

เครื่อง Local ทำหน้าที่เป็นสมองวางแผน (9 Skills), ซิงค์แคช และตรวจรับงานตามกฎ **Iron Law (`ffprobe`)** ส่วนงานหนักด้าน GPU ถูกส่งไปประมวลผลบน Colab ผ่าน `scripts/colab_bridge.py`:

```mermaid
flowchart LR
    LocalPlan["เครื่อง Local<br/>1. วางแผน 9 Skills + scenes.json"] --> SyncUp["2. scripts/colab_bridge.py<br/>ซิงค์ผ่าน Google Drive for Desktop (--sync-mode drive)<br/>หรือ SFTP + ส่งคำสั่งผ่าน SSH"]
    SyncUp --> ColabGPU["Google Colab GPU (Paid Tier)<br/>3. worker_entrypoint.py<br/>Flux.1 / Wan 2.1 / F5-TTS / Faster-Whisper + h264_nvenc"]
    ColabGPU --> SyncDown["4. ซิงค์ .mp4 + stills_grid.jpg + cache<br/>กลับผ่าน Google Drive (หรือ SFTP Fallback)"]
    SyncDown --> LocalVerify["เครื่อง Local<br/>5. ตรวจจริงด้วย ffprobe Iron Law<br/>บันทึก colab_compute_minutes ($0 API)"]
```

> **แนะนำอย่างยิ่ง (ติดตั้ง Google Drive for Desktop ก่อนใช้งาน Colab):**
> หากคุณต้องการใช้งาน Colab GPU Worker อย่างเต็มประสิทธิภาพ แนะนำให้ติดตั้ง **Google Drive for Desktop** (`https://www.google.com/drive/download/`) บนเครื่อง Local (Windows / macOS) แล้วตั้งค่า `LOCAL_GDRIVE_SYNC_DIR` ใน `.env` ชี้ไปยังโฟลเดอร์ `My Drive/vibe-video-cache` ที่ซิงค์อยู่บนเครื่อง เพราะจะช่วยให้:
> 1. **ไม่ต้องอัปโหลด/ดาวน์โหลดไฟล์วิดีโอขนาดใหญ่ผ่าน SFTP** — ลดคอขวด Network I/O และไม่หลุดกลางทางเมื่อไฟล์ใหญ่ระดับหลายร้อย MB
> 2. **Resume งานอัตโนมัติหาก Colab Session Timeout** — แคชโมเดล HuggingFace, แคช SQLite (`vibe_video_cache.db`) และไฟล์ผลลัพธ์จะถูกสำรองไว้ใน Drive ตลอดเวลา
> 3. **ทำงานแบบ Auto (`--sync-mode auto`)** — ระบบเลือกใช้ Google Drive Sync ให้อัตโนมัติเมื่อพบ `LOCAL_GDRIVE_SYNC_DIR` และสลับเป็น SFTP ให้อัตโนมัติหากไม่ได้ติดตั้ง Google Drive for Desktop

### 10.2 ความสามารถที่ปลดล็อกเมื่อใช้ Colab GPU Worker

| ด้าน | โมเดล / เครื่องมือบน Colab | ประโยชน์ที่ได้ |
| :--- | :--- | :--- |
| **สร้างภาพ Open-Source (`--media-provider colab_flux`)** | **Flux.1 Schnell / Dev** (`colab/providers/flux_image.py`) | ลดค่า API Imagen เป็น `$0.00` พร้อม CPU Offload สำหรับการ์ดจอ T4 (16GB) |
| **สร้างวิดีโอ Open-Source (`--media-provider colab_wan`)** | **Wan 2.1 / LTX-Video** (`colab/providers/wan_video.py`) | ลดค่า API Veo เป็น `$0.00` รองรับ VAE Tiling และล้าง VRAM อัตโนมัติหลังจบซีน |
| **เสียงพากย์และโคลนเสียง (`--tts-provider colab_f5`)** | **F5-TTS** (`colab/providers/f5_tts_th.py`) | พากย์เสียงไทย/อังกฤษระดับธรรมชาติ (`$0.00` API) และโคลนเสียงเมื่อได้รับอนุญาตจากเจ้าของเสียง |
| **จับจังหวะและซับไตเติลแม่นยำ (`--use-whisper`)** | **Faster-Whisper Large-v3** (`colab/providers/whisper_align.py`) | จับจังหวะคำพูดไทย/อังกฤษระดับมิลลิวินาทีพร้อมส่งออกไฟล์ `.srt` อัตโนมัติ |
| **เร่งความเร็วเรนเดอร์ 5–10 เท่า (`--hwaccel nvenc`)** | **FFmpeg `h264_nvenc`** (`video_mux.py`, `netflix_engine.py`, `cctv_engine.py`) | ใช้การ์ดจอ NVIDIA เข้ารหัส H.264 1080p พร้อมคงระบบ Sidechain Ducking `-14 LUFS` และ Fallback ไป `libx264` อัตโนมัติเมื่อไม่มี GPU |

### 10.3 ขั้นตอนตั้งค่า Colab GPU Worker (ทำครั้งแรก ~5 นาที)

1. **สร้าง SSH Key บนเครื่อง Local** (หากยังไม่มี):
   ```bash
   ssh-keygen -t ed25519 -C "vibe-video-colab"
   ```
   คัดลอกเนื้อหาของไฟล์ Public Key (`.pub`) เก็บไว้ *(ห้ามนำ Private Key ไปวางบน Colab เด็ดขาด)*
2. **เปิด Notebook ตั้งค่าบน Google Colab (Paid Tier):**
   - อัปโหลด `colab/Colab_GPU_Worker_Setup.ipynb` ขึ้น Google Colab และเลือก Runtime Type เป็น **GPU (T4 / L4 / A100)**
   - **Cell 1:** เปลี่ยน `CONFIRM_PAID_COLAB_TIER = True` แล้วรันเพื่อตรวจการ์ดจอ (`nvidia-smi`) และ `h264_nvenc`
   - **Cell 2:** Mount Google Drive เพื่อเก็บแคชโมเดล HuggingFace ไว้ถาวร (ไม่ต้องโหลดโมเดลหลาย GB ซ้ำทุก Session), โคลนโปรเจกต์ `vibe-video-producer` และติดตั้ง `colab/requirements_colab.txt`
   - **Cell 3:** วาง Public Key ของคุณใน `SSH_PUBLIC_KEY` แล้วรันเพื่อเปิด OpenSSH + Cloudflared Tunnel แล้วจดค่า `COLAB_SSH_HOST` ที่แสดงออกมา
3. **ตั้งค่า `.env` บนเครื่อง Local (และติดตั้ง Google Drive for Desktop):**
   - ติดตั้ง **Google Drive for Desktop** (`https://www.google.com/drive/download/`) และตั้งค่า `LOCAL_GDRIVE_SYNC_DIR` ชี้ไปยังโฟลเดอร์ `My Drive/vibe-video-cache` บนเครื่อง (ระบบจะเปิดใช้ `--sync-mode drive` ให้อัตโนมัติเมื่อรัน `--sync-mode auto`)
   - ตั้งค่า `COLAB_PAID_TIER_CONFIRMED=true`
   - ใส่ `COLAB_SSH_HOST`, `COLAB_SSH_USER=root`, `COLAB_KEY_PATH` (ชี้ไปยังไฟล์ Private Key ของคุณ), และ `COLAB_USE_CLOUDFLARED=true`
   - ติดตั้ง `cloudflared` บนเครื่อง Local (Windows: `winget install Cloudflare.cloudflared` \| macOS: `brew install cloudflared`)
4. **ทดสอบการเชื่อมต่อ:**
   ```bash
   python scripts/colab_bridge.py --confirm-paid-tier ping
   ```

### 10.4 คำสั่งใช้งาน Colab GPU Worker

```bash
# 1. ส่งงานไปสร้างภาพด้วย Flux.1 + จับจังหวะด้วย Faster-Whisper + เรนเดอร์ NVENC บน Colab GPU (ซิงค์อัตโนมัติผ่าน Google Drive for Desktop)
python scripts/master_pipeline.py --scenes workspace/sample_lifestyle_vlog.json --worker colab --confirm-paid-tier --sync-mode auto --media-provider colab_flux --use-whisper

# 2. บังคับใช้ Google Drive Sync เพื่อลดคอขวดไฟล์วิดีโอขนาดใหญ่ (เช่น Wan 2.1 หรือ User Stock วิดีโอ)
python scripts/master_pipeline.py --scenes workspace/sample_shorts_9x16.json --worker colab --confirm-paid-tier --sync-mode drive --media-provider colab_wan --media-type video

# 3. ตรวจ Visual QC Stills บน Colab ก่อนเรนเดอร์เต็ม (หรือใช้ --sync-mode sftp หากไม่ได้ลง Google Drive for Desktop)
python scripts/master_pipeline.py --scenes workspace/sample_scenes.json --worker colab --confirm-paid-tier --sync-mode sftp --stills-only
```

### 10.5 การจัดการ VRAM, Network I/O และ Session Timeout

- **ป้องกัน VRAM เต็มบน T4 (16GB):** โมดูลใน `colab/providers/` ทุกตัวใช้ `enable_model_cpu_offload()`, VAE Tiling และเรียก `flush_vram()` (`gc.collect()` + `torch.cuda.empty_cache()`) ทันทีหลังจบแต่ละซีน
- **Resume งานได้ทันทีหาก Session หลุด:** `colab_bridge.py` ซิงค์ไฟล์ `cache/vibe_video_cache.db` ขึ้น-ลงระหว่าง Local และ Colab และ `worker_entrypoint.py` ยังสำรองผลลัพธ์ลงโฟลเดอร์ `COLAB_DRIVE_MOUNT` ใน Google Drive อัตโนมัติ ทำให้รันต่อจากซีนที่ค้างอยู่ได้โดยไม่ต้องเจนใหม่
- **ติดตามการใช้ Compute Units:** ทุกรันจะบันทึก `colab_compute_minutes` ลงใน `logs/trajectory_<slug>.jsonl` และรายงาน `output/<slug>_report.md` โดยบันทึกค่าใช้จ่าย API เป็น `$0.00`

