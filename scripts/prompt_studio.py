# -*- coding: utf-8 -*-
"""Universal Cross-Platform Master Prompt Pack Generator (Prompt Studio).

Reads any scenes.json and exports a clean UTF-8 Markdown Master Production Prompt Pack
into ./output/<slug>_master_prompts.md (100% compliant with Visual & Clean Export Protocols).

Covers ALL major external creation platforms using Film-Crew prompting architecture:
- Voiceover / TTS : Google AI Studio (aistudio.google.com Gemini Speech/TTS), ElevenLabs, Botnoi, Edge-TTS
- Image Gen       : Google AI Studio (Imagen 3/4 & Nano Banana), Midjourney v6/v7, Flux / Ideogram / GPT Image
- Video Gen       : Google Veo 2/3 (AI Studio / Flow), Kling AI, Runway Gen-3/4, Sora, Hailuo (MiniMax), Wan / LTX
- Music / BGM     : Suno AI, Udio, plus local sound_bed.py
- Final Assembly  : Exact drop-in filenames for workspace/user_stocks/<slug>/ + stock_assembler.py command
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from harness.document import export_markdown_document
from harness.mermaid_guardian import MermaidUnicodeGuardian

STYLE_DIRECTION: Dict[str, Dict[str, str]] = {
    "crime": {
        "look": "dark investigative Netflix documentary, moody obsidian shadows, subtle crimson & cyan practical accents, 35mm cinema lens, shallow depth of field",
        "lighting": "low-key rim lighting, volumetric mist, cool moonlight key with subtle red accent",
        "camera": "slow deliberate dolly push-in, 35mm anamorphic lens, eye-level",
        "music": "dark ambient documentary tension, deep sub-bass pulse, sparse minimalist piano, 82 BPM, instrumental only, no vocals",
        "tts_tone": "พูดด้วยน้ำเสียงทุ้มนุ่ม น่าติดตาม จังหวะช้ากระชับ มีการเว้นวรรคสร้างความลุ้นระทึกสไตล์สารคดีสืบสวน",
        "gemini_voice": "Charon",
    },
    "scandal": {
        "look": "prestige financial thriller documentary, sleek dark charcoal glass offices, warm amber & crimson accents, crisp 50mm cinema photography",
        "lighting": "high-contrast architectural night lighting, warm tungsten desk lamp against cold city skyline",
        "camera": "smooth lateral tracking shot, 50mm prime lens, steady gimbal",
        "music": "modern corporate thriller underscore, subtle analog synth arpeggio, muted tension percussion, 96 BPM, instrumental only",
        "tts_tone": "พูดด้วยน้ำเสียงคมชัด น่าเชื่อถือ จังหวะมั่นคงแบบผู้ประกาศข่าวสืบสวนธุรกิจ",
        "gemini_voice": "Orus",
    },
    "news": {
        "look": "modern broadcast investigative news documentary, dark slate glass aesthetics, clean cyan & crimson highlights, razor-sharp editorial photography",
        "lighting": "balanced soft studio key light with cool cyan rim accents",
        "camera": "gentle slow push-in, 35mm lens, crisp focus",
        "music": "modern editorial tech news underscore, clean pulsing synth bed, subtle marimba rhythm, 105 BPM, instrumental only",
        "tts_tone": "พูดด้วยน้ำเสียงชัดเจน กระฉับกระเฉง เป็นกลาง น่าเชื่อถือสไตล์สารคดีข่าวเทคโนโลยี",
        "gemini_voice": "Kore",
    },
    "history": {
        "look": "archival prestige historical documentary, warm sepia-gold & obsidian tones, textured 35mm film grain, museum-grade cinematic lighting",
        "lighting": "warm directional golden-hour window light with atmospheric dust motes",
        "camera": "slow sweeping pan across subject, 40mm vintage cinema lens",
        "music": "cinematic orchestral historical underscore, warm cello strings, gentle timpani swell, 76 BPM, instrumental only",
        "tts_tone": "พูดด้วยน้ำเสียงอบอุ่น สุขุม ทรงพลัง แบบนักเล่าเรื่องสารคดีประวัติศาสตร์",
        "gemini_voice": "Enceladus",
    },
    "minimal_light": {
        "look": "ultra-clean modern Apple-style editorial studio, soft off-white canvas, natural daylight, minimal composition, refined cobalt blue accent",
        "lighting": "soft diffused natural window daylight, clean gentle shadows, high-key studio",
        "camera": "smooth slow glide, 50mm macro/standard lens, rock-steady tripod",
        "music": "minimalist modern ambient lo-fi corporate, warm electric piano, gentle soft beat, 98 BPM, instrumental only",
        "tts_tone": "พูดด้วยน้ำเสียงสบายๆ ชัดเจน ทันสมัย เป็นกันเองแต่ดูมืออาชีพ",
        "gemini_voice": "Zephyr",
    },
    "corporate_clean": {
        "look": "modern enterprise keynote & business showcase, bright architectural glass interior, clean navy and sky-blue tones, commercial photography",
        "lighting": "bright even commercial softbox lighting, crisp clean highlights",
        "camera": "smooth gimbal push-in, 35mm commercial lens",
        "music": "inspiring modern corporate background track, uplifting acoustic guitar and muted synth pads, 112 BPM, instrumental only",
        "tts_tone": "พูดด้วยน้ำเสียงมั่นใจ สุภาพ กระชับ ชัดถ้อยชัดคำ สไตล์พรีเซนเทชันผู้บริหาร",
        "gemini_voice": "Kore",
    },
    "education_warm": {
        "look": "warm approachable educational explainer, cozy sunlit studio desk, clean warm cream and amber palette, crisp visual clarity",
        "lighting": "warm morning daylight with soft fill light, inviting atmosphere",
        "camera": "steady medium shot with gentle zoom-in, 35mm lens",
        "music": "friendly uplifting acoustic educational lo-fi, gentle marimba and soft Rhodes chords, 100 BPM, instrumental only",
        "tts_tone": "พูดด้วยน้ำเสียงอบอุ่น ใจเย็น อธิบายเข้าใจง่ายเหมือนครูหรือพี่เลี้ยงที่เล่าเรื่องสนุก",
        "gemini_voice": "Aoede",
    },
    "lifestyle_vlog": {
        "look": "cinematic travel & lifestyle vlog film, warm golden-hour color grade, natural organic textures, candid 28mm handheld film aesthetic",
        "lighting": "warm late-afternoon golden sunlight with soft lens flare",
        "camera": "gentle organic floating gimbal motion, 28mm wide cinema lens",
        "music": "chill sunny indie lo-fi travel vibe, warm guitar strums, laid-back groove, 95 BPM, instrumental only",
        "tts_tone": "พูดด้วยน้ำเสียงสดใส เป็นธรรมชาติ เหมือนคุยเล่าประสบการณ์ให้เพื่อนฟังอย่างสนุกสนาน",
        "gemini_voice": "Puck",
    },
    "tech_neon": {
        "look": "futuristic cyberpunk & hardware review aesthetic, sleek matte black surfaces, vivid electric cyan & violet rim lights, glossy reflections",
        "lighting": "dramatic dual-tone neon cyan and magenta rim lighting, specular highlights",
        "camera": "dynamic slow orbit around subject, 35mm macro-capable cinema lens",
        "music": "sleek modern electronic synthwave tech review beat, crisp punchy bass, 118 BPM, instrumental only",
        "tts_tone": "พูดด้วยน้ำเสียงทันสมัย กระชับ มีพลัง น่าตื่นเต้นแบบครีเอเตอร์รีวิวเทคโนโลยี",
        "gemini_voice": "Fenrir",
    },
    "viral_shorts": {
        "look": "high-energy viral short-form video aesthetic, bold contrast, vibrant magenta & gold accents, sharp foreground subject separation",
        "lighting": "punchy vibrant studio key light with colorful background rim glow",
        "camera": "snappy push-in movement, 24mm dynamic wide lens",
        "music": "energetic modern hip-hop/electronic short-form groove, catchy rhythm, 124 BPM, instrumental only",
        "tts_tone": "พูดด้วยน้ำเสียงกระฉับกระเฉง มีพลัง ดึงความสนใจตั้งแต่ประโยคแรก จังหวะไวพอดีสำหรับคลิปสั้น",
        "gemini_voice": "Puck",
    },
    "product_luxury": {
        "look": "ultra-luxury commercial ad film, obsidian velvet & brushed gold surfaces, dramatic specular highlights, high-speed macro cinematography",
        "lighting": "precision softbox strip lighting sculpting reflective edges, moody dark studio",
        "camera": "silky slow-motion macro dolly reveal, 85mm cinema prime lens",
        "music": "sophisticated luxury brand commercial score, deep minimal cello and shimmering ambient synth, 88 BPM, instrumental only",
        "tts_tone": "พูดด้วยน้ำเสียงนุ่มลึก หรูหรา สง่างาม จังหวะเนิบชัดมีเสน่ห์",
        "gemini_voice": "Sulafat",
    },
    "anime_vibrant": {
        "look": "high-budget Japanese anime feature film aesthetic (Makoto Shinkai inspired), luminous skies, vivid sunset orange & cobalt blue lighting, cel-shaded crisp detail",
        "lighting": "dramatic backlit golden sunset rays with floating light particles",
        "camera": "sweeping cinematic pan, 35mm anime storyboard framing",
        "music": "emotional modern anime piano and sweeping strings soundtrack, uplifting crescendo, 110 BPM, instrumental only",
        "tts_tone": "พูดด้วยน้ำเสียงมีอารมณ์ร่วม สดใส ชวนจินตนาการแบบอนิเมะเล่าเรื่อง",
        "gemini_voice": "Aoede",
    },
    "cinematic_noir": {
        "look": "classic modern neo-noir cinema, moody monochrome-tinted slate, rain-slicked reflections, anamorphic bokeh, film grain",
        "lighting": "chiaroscuro venetian-blind shadows and moody streetlamp glow",
        "camera": "slow atmospheric tracking shot, 50mm anamorphic lens",
        "music": "moody neo-noir atmospheric jazz-ambient underscore, slow muted brass and subtle rain texture, 74 BPM, instrumental only",
        "tts_tone": "พูดด้วยน้ำเสียงนิ่งลึก น่าค้นหา มีเสน่ห์แบบภาพยนตร์นัวร์",
        "gemini_voice": "Charon",
    },
    "horror": {
        "look": "atmospheric psychological thriller cinema (non-graphic), misty shadowed corridors, desaturated cold teal & blood-crimson accents, eerie tension",
        "lighting": "flickering distant practical light, heavy shadow falloff, foggy ambiance",
        "camera": "unsettling slow creep push-in, 24mm wide lens",
        "music": "eerie atmospheric horror drone, subtle bowed metal textures, slow heartbeat sub-bass, 68 BPM, instrumental only",
        "tts_tone": "พูดด้วยน้ำเสียงเบา นุ่ม ช้า ชวนขนลุก เน้นจังหวะหยุดสร้างความระทึก",
        "gemini_voice": "Charon",
    },
    "gaming_cyber": {
        "look": "AAA esports & sci-fi gaming showcase, glowing HUD reflections, hyper-detailed neon cyan & crimson lighting, cinematic Unreal Engine 5 look",
        "lighting": "high-contrast volumetric neon beams and metallic reflections",
        "camera": "smooth kinetic tracking shot, 28mm wide lens",
        "music": "high-octane cyberpunk electronic gaming soundtrack, punchy synth bass and crisp drums, 128 BPM, instrumental only",
        "tts_tone": "พูดด้วยน้ำเสียงเร้าใจ สนุก มีพลัง แบบครีเอเตอร์สายเกมและอีสปอร์ต",
        "gemini_voice": "Fenrir",
    },
}

DEFAULT_NEGATIVE = (
    "blurry, distorted hands, extra fingers, warped face, flicker, morphing artifacts, "
    "text overlay, watermark, logo, low resolution, jpeg compression, oversaturated"
)


def _slugify(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_\-]+", "_", name).strip("_")
    return cleaned or "vibe_project"


def _keywords_for_pexels(prompt: str) -> str:
    stop = {"the", "a", "an", "of", "in", "on", "with", "and", "to", "for", "cinematic", "dark", "moody", "photography"}
    words = [w for w in re.findall(r"[A-Za-z0-9]+", prompt.lower()) if w not in stop and len(w) > 2]
    return " ".join(words[:4]) or "cinematic background"


def _portable_rel_path(path: Path) -> str:
    """Return a clean repo-relative POSIX path so generated Markdown never contains absolute host paths."""
    try:
        return path.resolve().relative_to(ROOT_DIR.resolve()).as_posix()
    except ValueError:
        return path.name


def build_master_prompt_markdown(scene_data: Dict[str, Any], scenes_path: Path) -> str:
    scenes_rel = _portable_rel_path(scenes_path)
    slug = _slugify(str(scene_data.get("slug") or scenes_path.stem))
    title = str(scene_data.get("title", "Untitled Video Project"))
    aspect = str(scene_data.get("aspect_ratio", "16:9"))
    theme = str(scene_data.get("theme", "news"))
    render_mode = str(scene_data.get("render_mode", "fullscreen_cut"))
    style = STYLE_DIRECTION.get(theme, STYLE_DIRECTION["news"])
    scenes = scene_data.get("scenes", [])

    full_narration = "\n\n".join(str(s.get("narration", "")).strip() for s in scenes if s.get("narration"))
    tts_tone = str(scene_data.get("tts_style_prompt") or style["tts_tone"])
    gemini_voice = str(scene_data.get("gemini_voice") or style["gemini_voice"])
    edge_voice = str(scene_data.get("voice") or "th-TH-NiwatNeural")
    bg_prompt = str(scene_data.get("bg_prompt") or f"{title} atmospheric backdrop, {style['look']}")
    continuity = str(scene_data.get("continuity_bible") or f"Consistent visual identity: {style['look']}. Lighting: {style['lighting']}.")

    # Build scene prompt sections
    scene_blocks: List[str] = []
    stock_rows: List[str] = [
        f"| `voiceover.mp3` (หรือ `.wav`) | เสียงพากย์เต็มเรื่อง (จาก AI Studio TTS / ElevenLabs / อัดเอง) | บังคับ (หรือให้ Edge/Gemini สร้างให้) |",
        f"| `bgm.mp3` (หรือ `.wav`) | เพลงประกอบ (จาก Suno / Udio / Stock) | ไม่บังคับ (หากไม่มีจะใช้ `sound_bed.py`) |",
        f"| `bg.jpg` (หรือ `bg.mp4`) | ภาพหรือวิดีโอพื้นหลังหลักของเรื่อง | ไม่บังคับ (สำคัญในโหมด `evidence_board`) |",
    ]

    for idx, sc in enumerate(scenes, start=1):
        sid = f"{idx:02d}"
        nar = str(sc.get("narration", "")).strip()
        vis = str(sc.get("visual_prompt") or sc.get("on_screen_text") or title).strip()
        cam = str(sc.get("camera_move") or style["camera"])
        action = str(sc.get("action") or "subtle natural atmospheric motion, crisp cinematic framing")
        sfx_hint = str(sc.get("ambient_audio") or "Subtle natural room tone matching the visual scene.")
        is_doc = bool(sc.get("doc_lines"))

        img_prompt_ai_studio = (
            f"{vis}. {style['look']}. {style['lighting']}. "
            f"Composition framed for {aspect} aspect ratio, sharp focus, zero embedded text, no watermark."
        )
        img_prompt_mj = f"{vis}, {style['look']}, {style['lighting']}, ultra-detailed, no text, no watermark --ar {aspect} --style raw --stylize 250"
        vid_prompt_veo = (
            f"{cam} of {vis}, {action}. {style['lighting']}. {style['look']}. "
            f"No on-screen text or logos. Ambient: {sfx_hint}"
        )
        vid_prompt_kling_runway = (
            f"{vis}, {action}, {cam}, {style['lighting']}, {style['look']}, smooth continuous motion, single action, no text"
        )
        pexels_kw = _keywords_for_pexels(vis)

        stock_rows.append(
            f"| `scene_{sid}.mp4` หรือ `scene_{sid}.jpg` | ซีนที่ {idx}: {str(sc.get('on_screen_text', '-')).replace('|', '/')} | {'การ์ดเอกสาร (ใส่ภาพแทนได้)' if is_doc else 'รองรับทั้งภาพนิ่งและคลิปวิดีโอ'} |"
        )

        scene_blocks.append(
            f"""### Scene {sid}: {sc.get('on_screen_text') or f'ซีนที่ {idx}'}

- **บทพากย์ (Narration):** {nar}
- **ชื่อไฟล์สำหรับนำกลับมาประกอบ:** `workspace/user_stocks/{slug}/scene_{sid}.mp4` (หรือ `scene_{sid}.jpg` / `.png`)
- **คำค้นหา Stock ฟรี (Pexels / Pixabay):** `{pexels_kw}`

#### A. Image Prompt — Google AI Studio (Imagen 3/4 & Gemini Nano Banana) / Flux / GPT Image
```text
{img_prompt_ai_studio}
```

#### B. Image Prompt — Midjourney v6 / v7
```text
{img_prompt_mj}
```

#### C. Video Prompt — Google Veo 2 / Veo 3 (AI Studio / Flow)
```text
{vid_prompt_veo}
```

#### D. Video Prompt — Kling AI / Runway Gen-3 & Gen-4 / Sora / Hailuo / Wan / LTX
```text
{vid_prompt_kling_runway}
```
- **Negative Prompt (สำหรับ Kling / Wan / LTX / SD):** `{DEFAULT_NEGATIVE}`
"""
        )

    all_scenes_md = "\n---\n\n".join(scene_blocks)
    stock_table = "\n".join(stock_rows)

    return f"""## 1. ภาพรวมเวิร์กโฟลว์แบบ Hybrid (สร้างวัตถุดิบภายนอก → ประกอบงานจบที่ Agent)

```mermaid
flowchart LR
    P1["1. ใช้ Master Prompt Pack<br/>สร้างภาพ เสียง วิดีโอ จากแพลตฟอร์มใดก็ได้"] --> P2["2. วางไฟล์ลงโฟลเดอร์<br/>workspace/user_stocks/{slug}/"]
    P2 --> P3["3. รัน stock_assembler.py<br/>ตรวจไฟล์และเชื่อมต่อ scenes.json"]
    P3 --> P4["4. เรนเดอร์ 1080p + -14 LUFS<br/>ส่งมอบ output/{slug}.mp4"]
```

## 2. Production & Continuity Bible (คุมโทนให้ตรงกันทุกซีน)

| รายการ | ค่าที่ล็อกไว้สำหรับโปรเจกต์นี้ |
| :--- | :--- |
| **ชื่อโปรเจกต์** | `{title}` (`slug: {slug}`) |
| **สัดส่วน / โหมดเรนเดอร์** | `{aspect}` / `{render_mode}` |
| **สไตล์ / ธีมสี** | `{theme}` |
| **Continuity Bible** | {continuity} |
| **Negative Prompt มาตรฐาน** | `{DEFAULT_NEGATIVE}` |

---

## 3. Master Prompt สำหรับเสียงพากย์ (Voiceover / TTS)

### 3.1 Google AI Studio (`https://aistudio.google.com` — Generate Speech / Gemini TTS)
- **โมเดลแนะนำ:** `gemini-2.5-flash-preview-tts` หรือ `gemini-2.5-pro-preview-tts`
- **เสียงแนะนำ:** `{gemini_voice}` (สามารถเปลี่ยนเป็น `Kore`, `Puck`, `Zephyr`, `Charon`, `Fenrir`, `Aoede`, `Sulafat` ได้ตามชอบ)
- **ช่อง Style Instructions (วางในกล่องกำกับน้ำเสียงของ AI Studio):**
```text
{tts_tone}
```
- **ช่อง Text / Clean Script (วางบทพากย์คลีน ไม่มี Timestamp):**
```text
{full_narration}
```
- **หรือสั่งให้ Agent เรียก Gemini TTS API โดยตรง:**
```bash
python scripts/auto_tts.py --provider gemini --from-scenes {scenes_rel} --voice {gemini_voice} --style-prompt "{tts_tone}" --out workspace/user_stocks/{slug}/voiceover.mp3
```

### 3.2 ElevenLabs / Botnoi Voice / OpenAI TTS / Edge-TTS
- นำข้อความจากกล่อง **Clean Script** ด้านบนไปวางได้ทันที (แนะนำ Stability `0.45–0.55`, Similarity `0.75` สำหรับ ElevenLabs)
- หรือใช้ Edge-TTS ฟรีผ่านเครื่องของคุณ:
```bash
python scripts/auto_tts.py --provider edge --from-scenes {scenes_rel} --voice {edge_voice} --out workspace/user_stocks/{slug}/voiceover.mp3
```

---

## 4. Master Prompt สำหรับดนตรีประกอบ (BGM — Suno AI / Udio)

- บันทึกไฟล์เพลงที่ได้ไว้ที่ `workspace/user_stocks/{slug}/bgm.mp3` (ระบบจะลูปและกดเสียงอัตโนมัติใต้เสียงพูดที่ `-14 LUFS`)
```text
{style['music']}
```

---

## 5. Master Prompt สำหรับภาพพื้นหลังหลัก (`bg.jpg` หรือ `bg.mp4`)

```text
{bg_prompt}. {style['lighting']}. Wide atmospheric establishing backdrop for {aspect}, subtle depth of field, clean space for overlays, no text, no watermark.
```

---

## 6. Master Prompts รายซีน (Image & Video ทุกแพลตฟอร์ม)

{all_scenes_md}

---

## 7. เช็กลิสต์การนำไฟล์ Stock กลับมาประกอบที่ตัว Agent (Final Production Assembly)

นำไฟล์ภาพ เสียง วิดีโอ และเพลงที่คุณสร้างหรือคัดเลือกเองทั้งหมด มาวางในโฟลเดอร์:
`workspace/user_stocks/{slug}/`

| ชื่อไฟล์เป้าหมาย | บทบาทในงานตัดต่อ | หมายเหตุ |
| :--- | :--- | :--- |
{stock_table}

### คำสั่งประกอบงาน Production ขั้นสุดท้าย (1 บรรทัดจบ)

1. **ตรวจงานภาพก่อนเรนเดอร์จริง (Visual QC Contact Sheet):**
```bash
python scripts/stock_assembler.py --scenes {scenes_rel} --stocks-dir workspace/user_stocks/{slug} --run --stills-only
```
2. **เรนเดอร์วิดีโอฉบับสมบูรณ์ 1080p พร้อมซับไตเติล + มิกซ์เสียง `-14 LUFS`:**
```bash
python scripts/stock_assembler.py --scenes {scenes_rel} --stocks-dir workspace/user_stocks/{slug} --run
```
> หากไฟล์ซีนใดคุณยังไม่ได้สร้างเอง ระบบจะเติมช่องว่างให้โดยอัตโนมัติตาม `--media-provider` ที่เลือก (หรือเติม `--strict-stocks` หากต้องการให้แจ้งเตือนเมื่อไฟล์ไม่ครบโดยไม่สร้างอัตโนมัติ)
"""


def generate_master_prompts(scenes_path: Path, out_dir: Path) -> Path:
    data = json.loads(scenes_path.read_text(encoding="utf-8"))
    slug = _slugify(str(data.get("slug") or scenes_path.stem))
    title = str(data.get("title", slug))

    # Also prepare user_stocks directory so user knows exactly where to drop files
    stock_dir = ROOT_DIR / "workspace" / "user_stocks" / slug
    stock_dir.mkdir(parents=True, exist_ok=True)

    md_body = build_master_prompt_markdown(data, scenes_path)
    audit = MermaidUnicodeGuardian.audit_markdown_text(md_body)
    clean_body = audit["sanitized_markdown"]

    target = export_markdown_document(
        title=f"Master Prompt Pack: {title}",
        markdown_content=clean_body,
        filename=f"{slug}_master_prompts.md",
        output_dir=out_dir,
        include_pdf_guidance=False,
    )
    print(f"[OK] Exported Master Prompt Pack: {_portable_rel_path(target)}")
    print(f"[INFO] User Stock Drop-In Folder ready: {_portable_rel_path(stock_dir)}")
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description="Universal Cross-Platform Master Prompt Pack Generator")
    parser.add_argument("--scenes", required=True, help="Path to scenes.json")
    parser.add_argument("--out-dir", default="output", help="Output directory for Markdown prompt pack")
    args = parser.parse_args()

    scenes_path = Path(args.scenes)
    if not scenes_path.exists():
        print(f"[ERROR] Scenes file not found: {scenes_path}", file=sys.stderr)
        sys.exit(1)

    generate_master_prompts(scenes_path, Path(args.out_dir))


if __name__ == "__main__":
    main()
