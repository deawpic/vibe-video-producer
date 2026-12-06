# User Stock Drop-In Folder (`workspace/user_stocks/`)

วางไฟล์ภาพ วิดีโอ เสียงพากย์ หรือเพลงประกอบที่คุณสร้างจากแพลตฟอร์มภายนอก (Google AI Studio, Midjourney, Veo, Kling, Runway, Sora, Hailuo, Suno, Udio, ElevenLabs, Pexels หรือถ่ายเอง) ลงในโฟลเดอร์ย่อยตามชื่อ `slug` ของโปรเจกต์ เช่น `workspace/user_stocks/my_project/`

## ตารางชื่อไฟล์ที่ระบบตรวจจับให้อัตโนมัติ

| ชื่อไฟล์ (ตั้งชื่อใดชื่อหนึ่ง) | นามสกุลที่รองรับ | บทบาทในงาน Production |
| :--- | :--- | :--- |
| `voiceover`, `vo`, `narration`, `audio` | `.mp3`, `.wav`, `.m4a`, `.flac` | เสียงพากย์หลักของวิดีโอ |
| `bgm`, `music`, `soundtrack`, `bed` | `.mp3`, `.wav`, `.m4a`, `.flac` | เพลงประกอบ (ลูปและ Duck ใต้เสียงพูดที่ `-14 LUFS` อัตโนมัติ) |
| `bg`, `background`, `story_bg` | `.jpg`, `.png`, `.webp`, `.mp4`, `.mov` | ภาพหรือวิดีโอพื้นหลังหลัก |
| `scene_01`, `scene_1`, `shot_01`, `clip_01`, `01` | `.mp4`, `.mov`, `.webm`, `.mkv`, `.jpg`, `.png`, `.webp` | ภาพหรือคลิปวิดีโอของซีนที่ 1 (ไล่ลำดับ `scene_02`, `scene_03`, ... ไปเรื่อยๆ) |

## คำสั่งประกอบงาน Production ขั้นสุดท้าย

```bash
python scripts/stock_assembler.py --scenes workspace/<your_scenes>.json --stocks-dir workspace/user_stocks/<slug> --run
```
