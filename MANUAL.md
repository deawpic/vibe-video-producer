# คู่มือการใช้งานฉบับสมบูรณ์ — VDO-clip-producer Universal Video Harness (`MANUAL.md`)

เอกสารนี้เป็นคู่มือปฏิบัติการฉบับเต็มสำหรับใช้งาน ปรับแต่ง และควบคุมระบบ **VDO-clip-producer** เพื่อผลิตวิดีโอ **ทุกแนว ทุกสไตล์** (16:9 และ 9:16, ภาษาไทยและภาษาอังกฤษ) ทั้งแบบ **อัตโนมัติเต็มรูปแบบ** และแบบ **Hybrid (สร้าง Master Prompt → สร้าง Stock ภายนอก → ประกอบงานจบที่ Agent)**

---

## สารบัญ (Table of Contents)

1. [บทที่ 1: ภาพรวมระบบ, 9 Skills และสถาปัตยกรรม 8 เสาหลัก](#บทที่-1-ภาพรวมระบบ-9-skills-และสถาปัตยกรรม-8-เสาหลัก)
2. [บทที่ 2: การติดตั้งและตั้งค่า API Keys (`.env` & Google AI Studio)](#บทที่-2-การติดตั้งและตั้งค่า-api-keys-env--google-ai-studio)
3. [บทที่ 3: การสั่งงานผ่าน Antigravity AI Agent (ทุกแนว ทุกสไตล์)](#บทที่-3-การสั่งงานผ่าน-antigravity-ai-agent-ทุกแนว-ทุกสไตล์)
4. [บทที่ 4: ระบบเสียงพากย์ Multi-Provider TTS (Edge-TTS / Gemini TTS / Custom)](#บทที่-4-ระบบเสียงพากย์-multi-provider-tts-edge-tts--gemini-tts--custom)
5. [บทที่ 5: ระบบสร้างภาพและวิดีโอ (Pexels / Imagen / AI Studio / Veo / User Stock)](#บทที่-5-ระบบสร้างภาพและวิดีโอ-pexels--imagen--ai-studio--veo--user-stock)
6. [บทที่ 6: Master Prompt Studio และการประกอบไฟล์ Stock ของผู้ใช้ (Hybrid Workflow)](#บทที่-6-master-prompt-studio-และการประกอบไฟล์-stock-ของผู้ใช้-hybrid-workflow)
7. [บทที่ 7: โครงสร้างไฟล์ `scenes.json` และ 15 สไตล์ภาพ (`fullscreen_cut` vs `evidence_board`)](#บทที่-7-โครงสร้างไฟล์-scenesjson-และ-15-สไตล์ภาพ-fullscreen_cut-vs-evidence_board)
8. [บทที่ 8: ระบบ Cache, FinOps Guardrails, Visual QC (`stills_grid.jpg`) และ Zero-Test Policy](#บทที่-8-ระบบ-cache-finops-guardrails-visual-qc-stills_gridjpg-และ-zero-test-policy)
9. [บทที่ 9: การแก้ไขปัญหาที่พบบ่อย (Troubleshooting Guide)](#บทที่-9-การแก้ไขปัญหาที่พบบ่อย-troubleshooting-guide)

---

## บทที่ 1: ภาพรวมระบบ, 9 Skills และสถาปัตยกรรม 8 เสาหลัก

**VDO-clip-producer** ยกระดับจากการทำสารคดีแนวเดียวให้เป็น **Universal Video Production Harness** โดยรวม 9 Specialist Skills (รวม 7 Skills ที่คัดสรรจาก `C:\ai_skills`) เข้ากับ Middleware ควบคุมคุณภาพ 8 เสาหลัก:

```mermaid
flowchart LR
    subgraph SkillsLayer["คลัง 9 Specialist Skills (.agent/skills/)"]
        UVS["universal-video-studio<br/>ตัวคุมงานทุกแนว"]
        Router["video-router<br/>ล็อกเส้นทาง Generate/Compose/Edit"]
        Crew["film-crew + hooks + emotion<br/>เขียนช็อต บท และ Prompt ข้ามแพลตฟอร์ม"]
        Doc["netflix-doc + gemini-api-dev + imagen + seo<br/>เอนจินภาพ AI Studio และ SEO"]
    end

    subgraph HarnessLayer["ชั้นควบคุมคุณภาพ (harness/)"]
        Cache["cache.py<br/>L1 RAM + L2 SQLite WAL"]
        Guard["guardrails.py<br/>Red Flag + FinOps + JSONL Log"]
        Verify["verifier.py<br/>Oracle + ffprobe Iron Law"]
        Docs["document.py + mermaid_guardian.py<br/>รายงานและ Prompt Pack สะอาด"]
    end

    subgraph ExecLayer["ชั้นผลิตสื่อ (scripts/)"]
        TTS["auto_tts.py<br/>Edge / Gemini TTS / Custom"]
        Media["media_gen.py<br/>Pexels / Imagen / AI Studio / Veo"]
        Prompt["prompt_studio.py + stock_assembler.py<br/>Master Prompts + รวม Stock ผู้ใช้"]
        Render["netflix_engine.py + video_mux.py<br/>15 Themes + Video Clips + -14 LUFS"]
    end

    SkillsLayer --> HarnessLayer --> ExecLayer
```

### สรุปหน้าที่ของทั้ง 9 Skills ใน `.agent/skills/`

| ชื่อ Skill | ที่มา | บทบาทในงานผลิตวิดีโอ |
| :--- | :--- | :--- |
| `universal-video-studio` | สร้างขึ้นเฉพาะระบบ | ควบคุมการผลิตวิดีโอทุกแนว 15 ธีม, ตัวเลือก TTS/Media Provider, และโหมด Hybrid Stock |
| `video-router` | `C:\ai_skills` (MIT) | เลือกและล็อกเส้นทางการผลิตก่อนเริ่ม (Generate / Compose / Edit Supplied Footage / AUTO) |
| `film-crew` | `C:\ai_skills` (MIT) | ทีมสร้างหนังเสมือน (Director, Continuity Bible, DP, Gaffer, Editor, Script Supervisor) สำหรับเขียน Master Prompt ระดับมืออาชีพ |
| `creative-psychology-hooks` | `C:\ai_skills` (MIT) | ออกแบบ Hook 3–5 วินาทีแรกให้หยุดคนดูสำหรับ Shorts, Reels, Ads และ YouTube |
| `visual-emotion-engineer` | `C:\ai_skills` | กำหนดคู่สี ฟอนต์ และอารมณ์ภาพให้ตรงกลุ่มเป้าหมายในทุกสไตล์ |
| `netflix-doc` | `paul-kimmy-netflix-doc` (MIT) | เอนจินภาพ 1080p, ฟอนต์ไทย `Kanit`, ฉาก Evidence Board, Redacted Dossier, CCTV และ Cinema Sound Bed |
| `gemini-api-dev` | `C:\ai_skills` (Apache-2.0) | มาตรฐานการใช้ Google AI Studio / `google-genai` SDK และโมเดล Gemini ล่าสุด |
| `imagen` | `C:\ai_skills` (Apache-2.0) | รูปแบบการเรียกใช้ Gemini Image REST API แบบข้ามแพลตฟอร์ม |
| `youtube-seo-optimizer` | `C:\ai_skills` | จัดทำชื่อคลิป คำอธิบาย แท็ก แฮชแท็ก และ Chapters สำหรับอัปโหลด |

---

## บทที่ 2: การติดตั้งและตั้งค่า API Keys (`.env` & Google AI Studio)

### 2.1 สิ่งที่ต้องมีในเครื่อง
- **Python 3.10+** (รองรับ Windows, macOS, Linux)
- **FFmpeg และ FFprobe** (Windows: `winget install Gyan.FFmpeg` | macOS: `brew install ffmpeg` | Linux: `sudo apt install ffmpeg -y`)

### 2.2 คำสั่งติดตั้งและตรวจสุขภาพระบบ
```bash
# ติดตั้งไลบรารี Python ทั้งหมดและสร้างโฟลเดอร์ทำงาน + แคช SQLite อัตโนมัติ
python scripts/setup_env.py

# ตรวจความพร้อมของ FFmpeg, ฟอนต์ไทย, 9 Skills, Cache และมาตรฐานเอกสาร
python scripts/health_check.py
```

### 2.3 การตั้งค่า `.env` (เลือกใส่เฉพาะบริการที่ต้องการ)
คัดลอก `.env.example` เป็น `.env` แล้วกรอกคีย์:

| ตัวแปร | แหล่งขอคีย์ | ใช้กับฟีเจอร์ใดบ้าง |
| :--- | :--- | :--- |
| `GEMINI_API_KEY` | `https://aistudio.google.com/apikey` | **Gemini TTS**, **Gemini Imagen**, **AI Studio Gemini Image (Nano Banana)**, **Veo Video** |
| `GEMINI_TTS_MODEL` | *(ตั้งค่าเริ่มต้นไว้แล้ว)* | ค่าเริ่มต้น `gemini-2.5-flash-preview-tts` (เปลี่ยนเป็น `gemini-2.5-pro-preview-tts` ได้) |
| `GEMINI_IMAGEN_MODEL` | *(ตั้งค่าเริ่มต้นไว้แล้ว)* | ค่าเริ่มต้น `imagen-3.0-generate-002` (หรือ `imagen-4.0-generate-001`) |
| `GEMINI_IMAGE_MODEL` | *(ตั้งค่าเริ่มต้นไว้แล้ว)* | ค่าเริ่มต้น `gemini-2.5-flash-image` (หรือ `gemini-3.1-flash-image-preview` / `gemini-3-pro-image-preview`) |
| `GEMINI_VEO_MODEL` | *(ตั้งค่าเริ่มต้นไว้แล้ว)* | ค่าเริ่มต้น `veo-2.0-generate-001` (หรือ `veo-3.0-generate-preview`) |
| `PEXELS_API_KEY` | `https://www.pexels.com/api/` (ฟรี) | ดึง **ภาพถ่ายสต็อก** และ **คลิปวิดีโอ HD สต็อก** จาก Pexels |
| `VDO_MAX_COST_USD` | *(ค่าเริ่มต้น `2.00`)* | เพดานงบประมาณ FinOps สูงสุดต่อการรัน 1 ครั้ง |

---

## บทที่ 3: การสั่งงานผ่าน Antigravity AI Agent (ทุกแนว ทุกสไตล์)

เปิดโฟลเดอร์ `VDO-clip-producer` ใน Antigravity แล้วพิมพ์สั่งงานสไตล์ใดก็ได้ตามตัวอย่าง:

| แนววิดีโอ | ตัวอย่าง Prompt ที่สั่งให้ Agent |
| :--- | :--- |
| **Vlog / รีวิวไลฟ์สไตล์ (โทนสว่าง)** | *"สร้างวิดีโอ 16:9 สไตล์ minimal_light ความยาว 90 วินาที หัวข้อ: 5 เคล็ดลับจัดโต๊ะทำงาน ใช้เสียง Gemini TTS โทนอบอุ่น และภาพจาก Pexels Video"* |
| **โฆษณาสินค้าหรูหรา (9:16)** | *"สร้างคลิปโฆษณา 9:16 สไตล์ product_luxury ความยาว 30 วินาที ขอเป็น Master Prompt Pack ก่อน เดี๋ยวผมไปเจนคลิปใน Veo/Kling แล้วส่งมาให้ตัดต่อจบ"* |
| **ความรู้ / การศึกษา / ธุรกิจ** | *"ทำคลิปอธิบาย 16:9 สไตล์ corporate_clean หัวข้อ: AI Agent ช่วยลดต้นทุนองค์กรอย่างไร ใช้ Edge-TTS เสียงผู้ชาย พร้อมการ์ดสรุปประเด็น"* |
| **สารคดีสไตล์ Netflix** | *"ทำสารคดีสไตล์ Netflix แนวนอน 16:9 ธีม scandal ความยาว 3 นาที พร้อมฉาก CCTV Insert และเอกสารคาดดำ"* |
| **ประกอบไฟล์ Stock ของตัวเอง** | *"ผมวางไฟล์ voiceover.wav จาก AI Studio, เพลง bgm.mp3 จาก Suno และคลิป scene_01.mp4 ถึง scene_04.mp4 ไว้ใน workspace/user_stocks/my_clip แล้ว ช่วยตัดต่อใส่ซับและมิกซ์เสียง -14 LUFS ให้หน่อย"* |

---

## บทที่ 4: ระบบเสียงพากย์ Multi-Provider TTS (Edge-TTS / Gemini TTS / Custom)

คุณสามารถเลือกเครื่องมือสร้างเสียงพากย์ผ่าน `--tts-provider` ใน `master_pipeline.py` หรือเรียก `scripts/auto_tts.py` โดยตรง:

| Provider (`--provider`) | จุดเด่น | ตัวอย่างคำสั่ง |
| :--- | :--- | :--- |
| **`edge`** (Microsoft Edge-TTS) | ฟรี 100%, ไม่ต้องใช้ API Key, รองรับไทย/อังกฤษดีเยี่ยม | `python scripts/auto_tts.py --provider edge --from-scenes workspace/sample_scenes.json --voice th-TH-NiwatNeural --out workspace/vo.mp3` |
| **`gemini`** (Google AI Studio Gemini TTS) | น้ำเสียงเป็นธรรมชาติระดับสตูดิโอ, **กำกับอารมณ์ด้วย Style Prompt ได้** ผ่าน `aistudio.google.com` API | `python scripts/auto_tts.py --provider gemini --from-scenes workspace/sample_lifestyle_vlog.json --voice Zephyr --style-prompt "พูดด้วยน้ำเสียงอบอุ่น กระชับ เป็นธรรมชาติ" --out workspace/vo.mp3` |
| **`custom`** (สร้างเองจากเว็บหรืออัดเอง) | ดาวน์โหลดเสียงจากหน้าเว็บ `aistudio.google.com` (Generate Speech), ElevenLabs, Botnoi หรือไมค์ของคุณเอง | `python scripts/master_pipeline.py --scenes workspace/sample_scenes.json --audio workspace/my_aistudio_voice.wav` |

### รายชื่อเสียงแนะนำ (Edge-TTS & Google AI Studio Gemini TTS)

| ระบบ | รหัสเสียง (`--voice`) | บุคลิกและงานที่เหมาะสม |
| :--- | :--- | :--- |
| **Edge-TTS (ไทย)** | `th-TH-NiwatNeural` (ชาย), `th-TH-PremwadeeNeural` (หญิง) | สารคดี, ข่าว, รีวิว, คลิปสั้น, การศึกษา |
| **Edge-TTS (อังกฤษ)** | `en-US-ChristopherNeural` (ชาย), `en-US-JennyNeural` (หญิง), `en-GB-RyanNeural` (ชาย UK) | สารคดีสากล, ข่าวเทค, อธิบายสินค้า |
| **Gemini TTS (AI Studio)** | `Kore` (มั่นคงชัดเจน), `Charon` (ทุ้มลึกสารคดี), `Zephyr` (สดใสทันสมัย), `Puck` (มีพลังคลิปสั้น), `Aoede` (อบอุ่นเล่าเรื่อง), `Fenrir` (เทค/เกม), `Sulafat` (หรูหรานุ่มลึก) | ใช้ได้ทั้งภาษาไทยและอังกฤษ พร้อมปรับอารมณ์ด้วย `--tts-style` |

---

## บทที่ 5: ระบบสร้างภาพและวิดีโอ (Pexels / Imagen / AI Studio / Veo / User Stock)

เลือกผู้ให้บริการผ่าน `--media-provider` และ `--media-type` (`image` หรือ `video`) ได้ทั้งระดับทั้งโปรเจกต์และแยกรายซีนใน `scenes.json`:

| Provider (`--media-provider`) | ชนิดสื่อ (`--media-type`) | API Key ที่ใช้ | ลักษณะการทำงาน |
| :--- | :--- | :--- | :--- |
| **`pexels`** | `image` หรือ `video` | `PEXELS_API_KEY` | ค้นหาและดาวน์โหลดภาพถ่ายหรือ **คลิปวิดีโอ HD MP4** ฟรีตามสัดส่วน `16:9` / `9:16` |
| **`imagen`** | `image` | `GEMINI_API_KEY` | สร้างภาพด้วย **Gemini Imagen 3 / Imagen 4** (`--image-model`) |
| **`gemini_image`** | `image` | `GEMINI_API_KEY` | สร้างภาพด้วยโมเดล **Google AI Studio Gemini Multimodal Image** (เช่น `gemini-2.5-flash-image`, `gemini-3.1-flash-image-preview` / Nano Banana 2, `gemini-3-pro-image-preview` / Nano Banana Pro) |
| **`veo`** | `video` | `GEMINI_API_KEY` | สร้างคลิปวิดีโอด้วย **Google AI Studio Veo** (`veo-2.0-generate-001` / `veo-3.0-generate-preview`) พร้อม Polling และ FinOps Guard |
| **`user_stock`** | `image` หรือ `video` | *(ไม่ต้องใช้)* | ใช้ไฟล์ภาพหรือคลิปวิดีโอที่คุณจัดหามาเอง 100% |
| **`procedural`** | `image` | *(ไม่ต้องใช้)* | สังเคราะห์งานภาพอาร์ตเวิร์กตามธีมสี (สว่าง/สดใส/มืด) แบบออฟไลน์ฟรี |
| **`auto`** | `image` หรือ `video` | ตามที่มีใน `.env` | เลือกลำดับอัตโนมัติ: User Stock → Cache → AI Studio/Imagen → Pexels → Style Procedural |

### ตัวอย่างคำสั่งเลือก Provider ด้วยตัวเอง
```bash
# 1. ใช้คลิปวิดีโอสต็อกจาก Pexels API ทั้งเรื่อง
python scripts/master_pipeline.py --scenes workspace/sample_lifestyle_vlog.json --media-provider pexels --media-type video

# 2. ใช้โมเดลใน Google AI Studio (Nano Banana 2) สร้างภาพประกอบ
python scripts/master_pipeline.py --scenes workspace/sample_scenes.json --media-provider gemini_image --image-model gemini-3.1-flash-image-preview

# 3. ใช้ Google AI Studio Veo สร้างคลิปวิดีโอ (อย่าลืมปรับเพดาน --max-cost-usd ตามจำนวนซีน)
python scripts/master_pipeline.py --scenes workspace/sample_shorts_9x16.json --media-provider veo --media-type video --max-cost-usd 3.00
```

---

## บทที่ 6: Master Prompt Studio และการประกอบไฟล์ Stock ของผู้ใช้ (Hybrid Workflow)

หากคุณต้องการสร้างภาพ เสียง วิดีโอ หรือเพลงเองบนแพลตฟอร์มที่ถนัด (เช่น **Google AI Studio**, **Midjourney**, **Kling**, **Runway**, **Sora**, **Hailuo**, **Suno**, **Udio**, **ElevenLabs**) แล้วนำกลับมาให้ Agent ตัดต่อใส่ซับไตเติล กราฟิก และมิกซ์เสียง `-14 LUFS` จบในขั้นตอนสุดท้าย ให้ทำตาม 3 ขั้นตอนนี้:

```mermaid
flowchart LR
    H1["ขั้นที่ 1: รัน prompt_studio.py<br/>ได้ output/<slug>_master_prompts.md"] --> H2["ขั้นที่ 2: นำ Master Prompts ไปสร้าง<br/>ภาพ/คลิป/เสียง/เพลง จากทุกแพลตฟอร์ม"]
    H2 --> H3["ขั้นที่ 3: วางไฟล์ใน<br/>workspace/user_stocks/<slug>/"]
    H3 --> H4["ขั้นที่ 4: รัน stock_assembler.py --run<br/>ได้วิดีโอ 1080p -14 LUFS พร้อมรายงาน"]
```

### ขั้นที่ 1: สร้างชุด Master Prompt Pack
```bash
python scripts/prompt_studio.py --scenes workspace/sample_lifestyle_vlog.json
```
ไฟล์ที่ได้คือ `output/minimal_tech_review_16x9_master_prompts.md` ซึ่งประกอบด้วย:
- **Continuity Bible & Negative Prompt** (คุมตัวละคร แสง และโทนภาพให้ตรงกันทุกซีนตามมาตรฐาน `film-crew`)
- **Voiceover Prompt** สำหรับ `aistudio.google.com` (มีทั้งช่อง Style Instructions และ Clean Script) + ElevenLabs / Botnoi / Edge-TTS
- **BGM Music Prompt** สำหรับ Suno AI / Udio
- **Per-Scene Image & Video Prompts** แยกชุดพร้อมวางสำหรับ Google AI Studio (Imagen / Nano Banana / Veo), Midjourney (`--ar`), Flux, Kling, Runway, Sora, Hailuo, Wan/LTX และคำค้นหา Pexels
- **ตารางเช็กลิสต์ชื่อไฟล์เป้าหมาย** สำหรับนำกลับมาวาง

### ขั้นที่ 2: วางไฟล์ Stock ของคุณลงโฟลเดอร์ `workspace/user_stocks/<slug>/`

| ไฟล์ที่วาง | นามสกุลที่รองรับ | สิ่งที่ระบบทำให้ตอนประกอบงาน |
| :--- | :--- | :--- |
| `voiceover.mp3` หรือ `voiceover.wav` | `.mp3`, `.wav`, `.m4a`, `.flac` | ใช้เป็นเสียงพากย์หลักและจับจังหวะซีนอัตโนมัติ (ข้าม TTS) |
| `bgm.mp3` หรือ `bgm.wav` | `.mp3`, `.wav`, `.m4a`, `.flac` | ลูปเพลงให้เต็มความยาวคลิป + Sidechain Duck ใต้เสียงพูดที่ `-14 LUFS` |
| `bg.jpg` หรือ `bg.mp4` | ภาพหรือวิดีโอ | ใช้เป็นฉากหลังหลักของโปรเจกต์ |
| `scene_01.mp4` (หรือ `scene_01.jpg`), `scene_02.mp4`, ... | `.mp4`, `.mov`, `.webm`, `.mkv`, `.jpg`, `.png`, `.webp` | นำคลิปวิดีโอหรือภาพของคุณเข้าไทม์ไลน์ (ปรับสัดส่วน Cover-Crop ให้เต็ม 1080p อัตโนมัติ พร้อม Crossfade, Lower Thirds, Chapter Cards และซับไตเติล) |

### ขั้นที่ 3: สั่ง Agent ประกอบงาน Production ขั้นสุดท้าย
```bash
# ตรวจรายการไฟล์ Stock + เรนเดอร์ Visual QC Contact Sheet ก่อน
python scripts/stock_assembler.py --scenes workspace/sample_lifestyle_vlog.json --run --stills-only

# ประกอบและเรนเดอร์งานจริง 1080p + -14 LUFS
python scripts/stock_assembler.py --scenes workspace/sample_lifestyle_vlog.json --run

# หากต้องการบังคับให้มีไฟล์ครบทุกซีน (ไม่ให้ระบบเจนซีนที่ขาดแทน)
python scripts/stock_assembler.py --scenes workspace/sample_lifestyle_vlog.json --strict-stocks --run
```

---

## บทที่ 7: โครงสร้างไฟล์ `scenes.json` และ 15 สไตล์ภาพ (`fullscreen_cut` vs `evidence_board`)

### 7.1 เลือกโหมดเรนเดอร์ (`render_mode`)
- **`fullscreen_cut`**: แสดงภาพ/คลิปวิดีโอเต็มจอ 100% พร้อม Ken Burns Motion (สำหรับภาพนิ่ง), Crossfade `0.35s` ระหว่างซีน, ป้ายข้อความด้านบน, Lower Third, Chapter Card, Chat Pop-up และซับไตเติล — **เหมาะกับวิดีโอทุกแนว** (Vlog, รีวิว, โฆษณา, ข่าว, การศึกษา, ธุรกิจ, Shorts/Reels, ภาพยนตร์)
- **`evidence_board`**: บอร์ดหลักฐาน 2.5D เคลื่อนกล้องต่อเนื่องพร้อมการ์ดเอียง เส้นเชื่อมสีแดง เอกสารคาดดำ และแถบ Letterbox `2.39:1` — **เหมาะกับสารคดีสืบสวนสไตล์ Netflix**

### 7.2 ตาราง 15 สไตล์ภาพสำเร็จรูป (`theme`)

| กลุ่มสไตล์ | ค่า `theme` ที่ใช้ได้ | โทนพื้นหลัง / จุดเด่น |
| :--- | :--- | :--- |
| **สว่าง / มินิมอล / ธุรกิจ / การศึกษา / ไลฟ์สไตล์** | `minimal_light`, `corporate_clean`, `education_warm`, `lifestyle_vlog` | พื้นหลังสว่างสะอาด ตัวอักษรสีเข้มอ่านง่าย ป้าย Lower Third กระจกฝ้าสีขาว |
| **เทค / คลิปสั้น / เกม / อนิเมะ** | `tech_neon`, `viral_shorts`, `gaming_cyber`, `anime_vibrant` | สีสันคมจัด มีพลังสูง โดดเด่นบนฟีด Shorts / Reels / TikTok |
| **หรูหรา / โฆษณาสินค้า** | `product_luxury` | พื้นดำด้านตัดสีทองแชมเปญ (`#D4AF37`) สไตล์ Luxury Commercial |
| **สารคดี Netflix / ภาพยนตร์ / สยองขวัญ** | `crime`, `scandal`, `news`, `history`, `cinematic_noir`, `horror` | โทนมืดภาพยนตร์ คอนทราสต์สูง มีมิติและแสงสปอตไลต์ |

### 7.3 ฟิลด์สำคัญใน `scenes.json`

| ฟิลด์ (Root / Scene) | คำอธิบาย |
| :--- | :--- |
| `render_mode`, `theme`, `aspect_ratio`, `letterbox` | กำหนดรูปแบบเรนเดอร์, ธีมสี (15 แบบ), สัดส่วน (`16:9` / `9:16`) และแถบ Letterbox |
| `tts_provider`, `voice`, `gemini_voice`, `tts_style_prompt`, `tts_model` | กำหนดระบบพากย์เสียงและคำสั่งกำกับอารมณ์สำหรับ Gemini TTS |
| `media_provider`, `media_type`, `bgm_path` | กำหนดแหล่งภาพ/วิดีโอเริ่มต้นและไฟล์เพลง BGM |
| `continuity_bible` | คำอธิบายคุมโทนภาพ/ตัวละครให้คงที่ทุกซีน (ใช้โดย `prompt_studio.py`) |
| `scenes[].media_path` / `scenes[].media_provider` / `scenes[].media_type` | กำหนดไฟล์หรือ Provider เฉพาะรายซีนได้อิสระ (เช่น ซีน 1 เป็นคลิป Veo, ซีน 2 เป็นภาพ Pexels, ซีน 3 เป็นคลิปของผู้ใช้) |
| `scenes[].camera_move`, `scenes[].action`, `scenes[].ambient_audio` | รายละเอียดการกำกับกล้อง แอ็กชัน และเสียงบรรยากาศสำหรับสร้าง Master Prompt ระดับ `film-crew` |
| `scenes[].chapter_label`, `lower_third`, `chat_messages`, `doc_lines`, `circle_line` | องค์ประกอบกราฟิกซ้อนทับบนวิดีโอ |

---

## บทที่ 8: ระบบ Cache, FinOps Guardrails, Visual QC (`stills_grid.jpg`) และ Zero-Test Policy

- **Visual QC Contact Sheet (`--stills-only`):** ตรวจสระ/วรรณยุกต์ภาษาไทย (`ิ ี ึ ื ุ ู ่ ้ ๊ ๋ ์`), คอนทราสต์ข้อความบนธีมสว่าง/มืด และ Safe Zone ของ `9:16` ก่อนเรนเดอร์เต็มทุกครั้ง
- **Tier-0 Dual-Layer Cache (`cache/vdo_harness_cache.db`):** จดจำเสียงพากย์และภาพ/คลิปที่เคยสร้างไว้ เพื่อลดเวลารอและประหยัดค่า API หากต้องการบังคับสร้างใหม่ใช้ `--no-cache`
- **FinOps & Safety Guardrails (`harness/guardrails.py`):** ควบคุมงบประมาณสูงสุดต่อรัน (`--max-cost-usd`), จำนวนซีนสูงสุด (60 ซีน), ความยาวสูงสุด (20 นาที), บล็อกคำสั่งอันตรายและภาพความรุนแรงโจ่งแจ้ง
- **Iron Law Verification (`harness/verifier.py`):** ทุกไฟล์ `.mp4` ปลายทางถูกตรวจจริงด้วย `ffprobe` (ขนาดไฟล์, ความละเอียด, แทร็กเสียง, ความยาว) พร้อมส่งออกรายงาน `.md` สะอาดลง `output/` และ JSONL Log ลง `logs/`
- **Zero-Test Policy (`harness/test_guardian.py`):** ระบบทำงานในโหมด Implementation-Only เป็นค่าเริ่มต้นเพื่อประหยัด Token จะสร้างหรือรัน Unit Test เฉพาะเมื่อผู้ใช้ระบุคำสั่งชัดเจน (`"write test"`, `"run tests"`, `"เขียนเทส"`) โดยจำกัดการแก้ไขอัตโนมัติไม่เกิน 2 รอบ

---

## บทที่ 9: การแก้ไขปัญหาที่พบบ่อย (Troubleshooting Guide)

| อาการที่พบ | สาเหตุ | วิธีแก้ไข |
| :--- | :--- | :--- |
| **Gemini TTS / Gemini Image / Veo แจ้งไม่พบ `GEMINI_API_KEY`** | ยังไม่ได้สร้างไฟล์ `.env` หรือยังไม่ได้ใส่คีย์จาก Google AI Studio | คัดลอก `.env.example` เป็น `.env` แล้วใส่คีย์จาก `https://aistudio.google.com/apikey` หรือสลับไปใช้ `--tts-provider edge` / `--media-provider pexels` |
| **ชื่อโมเดล AI Studio แจ้ง 404 / Not Found** | บัญชี AI Studio ของคุณเปิดสิทธิ์โมเดลเวอร์ชันต่างจากค่าเริ่มต้น | ระบุรหัสโมเดลที่มีในบัญชีคุณผ่าน `--tts-model`, `--image-model`, `--video-model` หรือแก้ใน `.env` |
| **`stock_assembler.py` หาไฟล์ Stock ไม่เจอ** | ชื่อไฟล์ไม่ตรงรูปแบบ หรือวางผิดโฟลเดอร์ `slug` | ตรวจสอบโฟลเดอร์ `workspace/user_stocks/<slug>/` และตั้งชื่อตามตารางใน `workspace/user_stocks/README.md` (เช่น `scene_01.mp4`, `voiceover.wav`, `bgm.mp3`) |
| **คลิปวิดีโอ Stock สั้นกว่าความยาวบทพูดของซีน** | คลิปจาก Veo/Kling/Pexels มักยาว 4–8 วินาที | ไม่ต้องกังวล — `netflix_engine.py` ลูปคลิปวิดีโอให้เต็มความยาวซีนโดยอัตโนมัติอย่างนุ่มนวล |
| **ไม่พบ `ffmpeg` / `ffprobe` หรือ `cv2`** | ยังไม่ได้ติดตั้งเครื่องมือพื้นฐาน | รัน `winget install Gyan.FFmpeg` (Windows) และ `python scripts/setup_env.py` |
| **ภาษาไทยแสดงเป็นสี่เหลี่ยม (`□`)** | ฟอนต์ `Kanit-Bold.ttf` ใน `.agent/skills/netflix-doc/assets/fonts/` หายไป | รัน `python scripts/health_check.py` เพื่อตรวจสอบความสมบูรณ์ของฟอนต์และ Skills |
| **ติด `FinOps Circuit Breaker` เมื่อใช้ Veo หลายซีน** | ค่าประมาณการสร้างวิดีโอ Veo เกินเพดานเริ่มต้น `2.00 USD` | เพิ่มเพดานตามที่ตั้งใจด้วย `--max-cost-usd 5.00` หรือใช้ `--prompts-only` แล้วนำไปสร้างภายนอกแล้วประกอบกลับด้วย `stock_assembler.py` |
