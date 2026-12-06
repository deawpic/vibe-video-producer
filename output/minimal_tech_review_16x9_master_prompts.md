# Master Prompt Pack: 5 เคล็ดลับจัดโต๊ะทำงานสายครีเอเตอร์


## 1. ภาพรวมเวิร์กโฟลว์แบบ Hybrid (สร้างวัตถุดิบภายนอก → ประกอบงานจบที่ Agent)

```mermaid
flowchart LR
    P1["1. ใช้ Master Prompt Pack<br/>สร้างภาพ เสียง วิดีโอ จากแพลตฟอร์มใดก็ได้"] --> P2["2. วางไฟล์ลงโฟลเดอร์<br/>workspace/user_stocks/minimal_tech_review_16x9/"]
    P2 --> P3["3. รัน stock_assembler.py<br/>ตรวจไฟล์และเชื่อมต่อ scenes.json"]
    P3 --> P4["4. เรนเดอร์ 1080p + -14 LUFS<br/>ส่งมอบ output/minimal_tech_review_16x9.mp4"]
```

## 2. Production & Continuity Bible (คุมโทนให้ตรงกันทุกซีน)

| รายการ | ค่าที่ล็อกไว้สำหรับโปรเจกต์นี้ |
| :--- | :--- |
| **ชื่อโปรเจกต์** | `5 เคล็ดลับจัดโต๊ะทำงานสายครีเอเตอร์` (`slug: minimal_tech_review_16x9`) |
| **สัดส่วน / โหมดเรนเดอร์** | `16:9` / `fullscreen_cut` |
| **สไตล์ / ธีมสี** | `minimal_light` |
| **Continuity Bible** | Bright minimalist sunlit wooden desk studio, soft morning daylight, clean off-white walls, matte silver laptop, warm oak wood textures, natural shallow depth of field. |
| **Negative Prompt มาตรฐาน** | `blurry, distorted hands, extra fingers, warped face, flicker, morphing artifacts, text overlay, watermark, logo, low resolution, jpeg compression, oversaturated` |

---

## 3. Master Prompt สำหรับเสียงพากย์ (Voiceover / TTS)

### 3.1 Google AI Studio (`https://aistudio.google.com` — Generate Speech / Gemini TTS)
- **โมเดลแนะนำ:** `gemini-2.5-flash-preview-tts` หรือ `gemini-2.5-pro-preview-tts`
- **เสียงแนะนำ:** `Zephyr` (สามารถเปลี่ยนเป็น `Kore`, `Puck`, `Zephyr`, `Charon`, `Fenrir`, `Aoede`, `Sulafat` ได้ตามชอบ)
- **ช่อง Style Instructions (วางในกล่องกำกับน้ำเสียงของ AI Studio):**
```text
พูดด้วยน้ำเสียงสดใส สบายๆ เป็นกันเอง ชัดถ้อยชัดคำเหมือนครีเอเตอร์รีวิวไลฟ์สไตล์มืออาชีพ
```
- **ช่อง Text / Clean Script (วางบทพากย์คลีน ไม่มี Timestamp):**
```text
เคยสงสัยไหมครับว่าทำไมการจัดโต๊ะทำงานให้โล่งสบายตา ถึงช่วยให้เราโฟกัสและคิดงานออกได้เร็วขึ้นเกือบสองเท่า

เคล็ดลับแรกคือการวางโต๊ะข้างหน้าต่างเพื่อให้รับแสงธรรมชาติ และเสริมด้วยไฟโคมสีวอร์มไวท์ช่วยลดอาการล้าสายตา

เพียงจัดระเบียบสายไฟ เลือกอุปกรณ์ที่จำเป็นจริง และคุมโทนสีไม่เกินสามสี โต๊ะทำงานของคุณก็พร้อมสร้างสรรค์ผลงานได้ทุกวัน
```
- **หรือสั่งให้ Agent เรียก Gemini TTS API โดยตรง:**
```bash
python scripts/auto_tts.py --provider gemini --from-scenes workspace/sample_lifestyle_vlog.json --voice Zephyr --style-prompt "พูดด้วยน้ำเสียงสดใส สบายๆ เป็นกันเอง ชัดถ้อยชัดคำเหมือนครีเอเตอร์รีวิวไลฟ์สไตล์มืออาชีพ" --out workspace/user_stocks/minimal_tech_review_16x9/voiceover.mp3
```

### 3.2 ElevenLabs / Botnoi Voice / OpenAI TTS / Edge-TTS
- นำข้อความจากกล่อง **Clean Script** ด้านบนไปวางได้ทันที (แนะนำ Stability `0.45–0.55`, Similarity `0.75` สำหรับ ElevenLabs)
- หรือใช้ Edge-TTS ฟรีผ่านเครื่องของคุณ:
```bash
python scripts/auto_tts.py --provider edge --from-scenes workspace/sample_lifestyle_vlog.json --voice th-TH-PremwadeeNeural --out workspace/user_stocks/minimal_tech_review_16x9/voiceover.mp3
```

---

## 4. Master Prompt สำหรับดนตรีประกอบ (BGM — Suno AI / Udio)

- บันทึกไฟล์เพลงที่ได้ไว้ที่ `workspace/user_stocks/minimal_tech_review_16x9/bgm.mp3` (ระบบจะลูปและกดเสียงอัตโนมัติใต้เสียงพูดที่ `-14 LUFS`)
```text
minimalist modern ambient lo-fi corporate, warm electric piano, gentle soft beat, 98 BPM, instrumental only
```

---

## 5. Master Prompt สำหรับภาพพื้นหลังหลัก (`bg.jpg` หรือ `bg.mp4`)

```text
5 เคล็ดลับจัดโต๊ะทำงานสายครีเอเตอร์ atmospheric backdrop, ultra-clean modern Apple-style editorial studio, soft off-white canvas, natural daylight, minimal composition, refined cobalt blue accent. soft diffused natural window daylight, clean gentle shadows, high-key studio. Wide atmospheric establishing backdrop for 16:9, subtle depth of field, clean space for overlays, no text, no watermark.
```

---

## 6. Master Prompts รายซีน (Image & Video ทุกแพลตฟอร์ม)

### Scene 01: โต๊ะโล่ง = โฟกัสไวขึ้น

- **บทพากย์ (Narration):** เคยสงสัยไหมครับว่าทำไมการจัดโต๊ะทำงานให้โล่งสบายตา ถึงช่วยให้เราโฟกัสและคิดงานออกได้เร็วขึ้นเกือบสองเท่า
- **ชื่อไฟล์สำหรับนำกลับมาประกอบ:** `workspace/user_stocks/minimal_tech_review_16x9/scene_01.mp4` (หรือ `scene_01.jpg` / `.png`)
- **คำค้นหา Stock ฟรี (Pexels / Pixabay):** `minimalist sunlit wooden desk`

#### A. Image Prompt — Google AI Studio (Imagen 3/4 & Gemini Nano Banana) / Flux / GPT Image
```text
minimalist sunlit wooden desk setup with sleek laptop, warm morning window light, clean white studio background, editorial photography. ultra-clean modern Apple-style editorial studio, soft off-white canvas, natural daylight, minimal composition, refined cobalt blue accent. soft diffused natural window daylight, clean gentle shadows, high-key studio. Composition framed for 16:9 aspect ratio, sharp focus, zero embedded text, no watermark.
```

#### B. Image Prompt — Midjourney v6 / v7
```text
minimalist sunlit wooden desk setup with sleek laptop, warm morning window light, clean white studio background, editorial photography, ultra-clean modern Apple-style editorial studio, soft off-white canvas, natural daylight, minimal composition, refined cobalt blue accent, soft diffused natural window daylight, clean gentle shadows, high-key studio, ultra-detailed, no text, no watermark --ar 16:9 --style raw --stylize 250
```

#### C. Video Prompt — Google Veo 2 / Veo 3 (AI Studio / Flow)
```text
slow smooth dolly push-in, 35mm cinema lens of minimalist sunlit wooden desk setup with sleek laptop, warm morning window light, clean white studio background, editorial photography, gentle morning sunlight shifting across clean wooden desk surface. soft diffused natural window daylight, clean gentle shadows, high-key studio. ultra-clean modern Apple-style editorial studio, soft off-white canvas, natural daylight, minimal composition, refined cobalt blue accent. No on-screen text or logos. Ambient: soft quiet morning room tone
```

#### D. Video Prompt — Kling AI / Runway Gen-3 & Gen-4 / Sora / Hailuo / Wan / LTX
```text
minimalist sunlit wooden desk setup with sleek laptop, warm morning window light, clean white studio background, editorial photography, gentle morning sunlight shifting across clean wooden desk surface, slow smooth dolly push-in, 35mm cinema lens, soft diffused natural window daylight, clean gentle shadows, high-key studio, ultra-clean modern Apple-style editorial studio, soft off-white canvas, natural daylight, minimal composition, refined cobalt blue accent, smooth continuous motion, single action, no text
```
- **Negative Prompt (สำหรับ Kling / Wan / LTX / SD):** `blurry, distorted hands, extra fingers, warped face, flicker, morphing artifacts, text overlay, watermark, logo, low resolution, jpeg compression, oversaturated`

---

### Scene 02: แสงธรรมชาติ + ไฟโทนอุ่น 3000K

- **บทพากย์ (Narration):** เคล็ดลับแรกคือการวางโต๊ะข้างหน้าต่างเพื่อให้รับแสงธรรมชาติ และเสริมด้วยไฟโคมสีวอร์มไวท์ช่วยลดอาการล้าสายตา
- **ชื่อไฟล์สำหรับนำกลับมาประกอบ:** `workspace/user_stocks/minimal_tech_review_16x9/scene_02.mp4` (หรือ `scene_02.jpg` / `.png`)
- **คำค้นหา Stock ฟรี (Pexels / Pixabay):** `modern minimalist workspace beside`

#### A. Image Prompt — Google AI Studio (Imagen 3/4 & Gemini Nano Banana) / Flux / GPT Image
```text
modern minimalist workspace beside bright window with warm minimalist desk lamp glowing softly, clean architectural interior. ultra-clean modern Apple-style editorial studio, soft off-white canvas, natural daylight, minimal composition, refined cobalt blue accent. soft diffused natural window daylight, clean gentle shadows, high-key studio. Composition framed for 16:9 aspect ratio, sharp focus, zero embedded text, no watermark.
```

#### B. Image Prompt — Midjourney v6 / v7
```text
modern minimalist workspace beside bright window with warm minimalist desk lamp glowing softly, clean architectural interior, ultra-clean modern Apple-style editorial studio, soft off-white canvas, natural daylight, minimal composition, refined cobalt blue accent, soft diffused natural window daylight, clean gentle shadows, high-key studio, ultra-detailed, no text, no watermark --ar 16:9 --style raw --stylize 250
```

#### C. Video Prompt — Google Veo 2 / Veo 3 (AI Studio / Flow)
```text
gentle lateral tracking pan, 50mm lens of modern minimalist workspace beside bright window with warm minimalist desk lamp glowing softly, clean architectural interior, warm desk lamp switches on gently illuminating clean notebook. soft diffused natural window daylight, clean gentle shadows, high-key studio. ultra-clean modern Apple-style editorial studio, soft off-white canvas, natural daylight, minimal composition, refined cobalt blue accent. No on-screen text or logos. Ambient: Subtle natural room tone matching the visual scene.
```

#### D. Video Prompt — Kling AI / Runway Gen-3 & Gen-4 / Sora / Hailuo / Wan / LTX
```text
modern minimalist workspace beside bright window with warm minimalist desk lamp glowing softly, clean architectural interior, warm desk lamp switches on gently illuminating clean notebook, gentle lateral tracking pan, 50mm lens, soft diffused natural window daylight, clean gentle shadows, high-key studio, ultra-clean modern Apple-style editorial studio, soft off-white canvas, natural daylight, minimal composition, refined cobalt blue accent, smooth continuous motion, single action, no text
```
- **Negative Prompt (สำหรับ Kling / Wan / LTX / SD):** `blurry, distorted hands, extra fingers, warped face, flicker, morphing artifacts, text overlay, watermark, logo, low resolution, jpeg compression, oversaturated`

---

### Scene 03: 3 กฎจัดโต๊ะมินิมอล

- **บทพากย์ (Narration):** เพียงจัดระเบียบสายไฟ เลือกอุปกรณ์ที่จำเป็นจริง และคุมโทนสีไม่เกินสามสี โต๊ะทำงานของคุณก็พร้อมสร้างสรรค์ผลงานได้ทุกวัน
- **ชื่อไฟล์สำหรับนำกลับมาประกอบ:** `workspace/user_stocks/minimal_tech_review_16x9/scene_03.mp4` (หรือ `scene_03.jpg` / `.png`)
- **คำค้นหา Stock ฟรี (Pexels / Pixabay):** `cinematic background`

#### A. Image Prompt — Google AI Studio (Imagen 3/4 & Gemini Nano Banana) / Flux / GPT Image
```text
3 กฎจัดโต๊ะมินิมอล. ultra-clean modern Apple-style editorial studio, soft off-white canvas, natural daylight, minimal composition, refined cobalt blue accent. soft diffused natural window daylight, clean gentle shadows, high-key studio. Composition framed for 16:9 aspect ratio, sharp focus, zero embedded text, no watermark.
```

#### B. Image Prompt — Midjourney v6 / v7
```text
3 กฎจัดโต๊ะมินิมอล, ultra-clean modern Apple-style editorial studio, soft off-white canvas, natural daylight, minimal composition, refined cobalt blue accent, soft diffused natural window daylight, clean gentle shadows, high-key studio, ultra-detailed, no text, no watermark --ar 16:9 --style raw --stylize 250
```

#### C. Video Prompt — Google Veo 2 / Veo 3 (AI Studio / Flow)
```text
smooth slow glide, 50mm macro/standard lens, rock-steady tripod of 3 กฎจัดโต๊ะมินิมอล, subtle natural atmospheric motion, crisp cinematic framing. soft diffused natural window daylight, clean gentle shadows, high-key studio. ultra-clean modern Apple-style editorial studio, soft off-white canvas, natural daylight, minimal composition, refined cobalt blue accent. No on-screen text or logos. Ambient: Subtle natural room tone matching the visual scene.
```

#### D. Video Prompt — Kling AI / Runway Gen-3 & Gen-4 / Sora / Hailuo / Wan / LTX
```text
3 กฎจัดโต๊ะมินิมอล, subtle natural atmospheric motion, crisp cinematic framing, smooth slow glide, 50mm macro/standard lens, rock-steady tripod, soft diffused natural window daylight, clean gentle shadows, high-key studio, ultra-clean modern Apple-style editorial studio, soft off-white canvas, natural daylight, minimal composition, refined cobalt blue accent, smooth continuous motion, single action, no text
```
- **Negative Prompt (สำหรับ Kling / Wan / LTX / SD):** `blurry, distorted hands, extra fingers, warped face, flicker, morphing artifacts, text overlay, watermark, logo, low resolution, jpeg compression, oversaturated`


---

## 7. เช็กลิสต์การนำไฟล์ Stock กลับมาประกอบที่ตัว Agent (Final Production Assembly)

นำไฟล์ภาพ เสียง วิดีโอ และเพลงที่คุณสร้างหรือคัดเลือกเองทั้งหมด มาวางในโฟลเดอร์:
`workspace/user_stocks/minimal_tech_review_16x9/`

| ชื่อไฟล์เป้าหมาย | บทบาทในงานตัดต่อ | หมายเหตุ |
| :--- | :--- | :--- |
| `voiceover.mp3` (หรือ `.wav`) | เสียงพากย์เต็มเรื่อง (จาก AI Studio TTS / ElevenLabs / อัดเอง) | บังคับ (หรือให้ Edge/Gemini สร้างให้) |
| `bgm.mp3` (หรือ `.wav`) | เพลงประกอบ (จาก Suno / Udio / Stock) | ไม่บังคับ (หากไม่มีจะใช้ `sound_bed.py`) |
| `bg.jpg` (หรือ `bg.mp4`) | ภาพหรือวิดีโอพื้นหลังหลักของเรื่อง | ไม่บังคับ (สำคัญในโหมด `evidence_board`) |
| `scene_01.mp4` หรือ `scene_01.jpg` | ซีนที่ 1: โต๊ะโล่ง = โฟกัสไวขึ้น | รองรับทั้งภาพนิ่งและคลิปวิดีโอ |
| `scene_02.mp4` หรือ `scene_02.jpg` | ซีนที่ 2: แสงธรรมชาติ + ไฟโทนอุ่น 3000K | รองรับทั้งภาพนิ่งและคลิปวิดีโอ |
| `scene_03.mp4` หรือ `scene_03.jpg` | ซีนที่ 3: 3 กฎจัดโต๊ะมินิมอล | การ์ดเอกสาร (ใส่ภาพแทนได้) |

### คำสั่งประกอบงาน Production ขั้นสุดท้าย (1 บรรทัดจบ)

1. **ตรวจงานภาพก่อนเรนเดอร์จริง (Visual QC Contact Sheet):**
```bash
python scripts/stock_assembler.py --scenes workspace/sample_lifestyle_vlog.json --stocks-dir workspace/user_stocks/minimal_tech_review_16x9 --run --stills-only
```
2. **เรนเดอร์วิดีโอฉบับสมบูรณ์ 1080p พร้อมซับไตเติล + มิกซ์เสียง `-14 LUFS`:**
```bash
python scripts/stock_assembler.py --scenes workspace/sample_lifestyle_vlog.json --stocks-dir workspace/user_stocks/minimal_tech_review_16x9 --run
```
> หากไฟล์ซีนใดคุณยังไม่ได้สร้างเอง ระบบจะเติมช่องว่างให้โดยอัตโนมัติตาม `--media-provider` ที่เลือก (หรือเติม `--strict-stocks` หากต้องการให้แจ้งเตือนเมื่อไฟล์ไม่ครบโดยไม่สร้างอัตโนมัติ)
