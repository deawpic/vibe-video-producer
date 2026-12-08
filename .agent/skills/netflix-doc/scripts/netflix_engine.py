# -*- coding: utf-8 -*-
"""Universal Multi-Style & Netflix-Style 1080p Video Engine (30 fps).
Built on Paul Kimmy's Netflix Documentary Engine and expanded for vibe-video-producer:
- Supports ANY video genre/style across 15 curated light, vibrant, editorial & dark themes
- Dual Render Modes:
  1. "fullscreen_cut" : Full-bleed video clips (.mp4/.mov/.webm) & Ken Burns animated images
     with smooth crossfades — ideal for Vlogs, Tech Reviews, Ads, Reels, Education, Corporate, Film
  2. "evidence_board" : Signature 2.5D Netflix documentary canvas with angled cards,
     connecting lines, redacted tracked docs, and 2.39:1 cinema letterbox
- Cross-platform Thai/English typography (Bundled Kanit + Windows/macOS/Linux fallbacks)
- Glassmorphic lower thirds, chapter cards, animated chat pop-ups, and auto-wrapped bilingual subtitles
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ASPECT = "16:9"  # "16:9" (1920x1080) or "9:16" (1080x1920)
W, H = (1920, 1080) if ASPECT == "16:9" else (1080, 1920)
FPS = 30
WW, WH = 5000, 4100
R = 2.0  # card pixels per world unit

_THAI_RE = re.compile(r"[\u0E00-\u0E7F]")
VIDEO_EXTS = {".mp4", ".mov", ".webm", ".mkv", ".avi", ".m4v"}


def set_aspect(aspect: str) -> None:
    global ASPECT, W, H
    ASPECT = aspect if aspect in ("16:9", "9:16") else "16:9"
    W, H = (1920, 1080) if ASPECT == "16:9" else (1080, 1920)


# bg is BGR tuple for OpenCV base; accent & sec are RGB tuples for PIL overlays
THEMES: Dict[str, Dict[str, Any]] = {
    # Dark Documentary / Cinema / Horror
    "crime":           {"bg": (18, 15, 13),    "accent": (229, 9, 20),    "sec": (56, 189, 248),  "light": False},
    "scandal":         {"bg": (20, 18, 16),    "accent": (245, 158, 11),  "sec": (229, 9, 20),    "light": False},
    "news":            {"bg": (22, 18, 15),    "accent": (229, 9, 20),    "sec": (56, 189, 248),  "light": False},
    "history":         {"bg": (20, 22, 26),    "accent": (212, 175, 55),  "sec": (229, 9, 20),    "light": False},
    "cinematic_noir":  {"bg": (16, 15, 14),    "accent": (230, 235, 242), "sec": (148, 163, 184), "light": False},
    "horror":          {"bg": (12, 10, 14),    "accent": (220, 38, 38),   "sec": (148, 163, 184), "light": False},
    # Modern Tech / Shorts / Gaming / Anime
    "tech_neon":       {"bg": (28, 14, 10),    "accent": (0, 229, 255),   "sec": (168, 85, 247),  "light": False},
    "viral_shorts":    {"bg": (30, 14, 18),    "accent": (255, 64, 129),  "sec": (250, 204, 21),  "light": False},
    "gaming_cyber":    {"bg": (24, 10, 12),    "accent": (34, 211, 238),  "sec": (244, 63, 94),   "light": False},
    "anime_vibrant":   {"bg": (58, 32, 24),    "accent": (251, 146, 60),  "sec": (56, 189, 248),  "light": False},
    # Clean / Light / Business / Lifestyle / Education / Luxury
    "minimal_light":   {"bg": (248, 246, 244), "accent": (37, 99, 235),   "sec": (15, 23, 42),    "light": True},
    "corporate_clean": {"bg": (247, 242, 238), "accent": (29, 78, 216),   "sec": (14, 165, 233),  "light": True},
    "education_warm":  {"bg": (238, 246, 250), "accent": (217, 119, 6),   "sec": (37, 99, 235),   "light": True},
    "lifestyle_vlog":  {"bg": (232, 240, 248), "accent": (234, 88, 12),   "sec": (245, 158, 11),  "light": True},
    "product_luxury":  {"bg": (15, 17, 18),    "accent": (212, 175, 55),  "sec": (245, 235, 210), "light": False},
}

# ---------- Cross-Platform Font Resolver (TH + EN, Windows/macOS/Linux) ----------
_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
_ASSETS_FONTS = os.path.join(os.path.dirname(_SCRIPT_DIR), "assets", "fonts")

_FONT_CANDIDATES = {
    "sans_bold": [
        os.path.join(_ASSETS_FONTS, "SansBold.ttf"),
        os.path.join(_ASSETS_FONTS, "Kanit-Bold.ttf"),
        "C:/Windows/Fonts/LeelaUIb.ttf",
        "C:/Windows/Fonts/tahomabd.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
        "/System/Library/Fonts/Thonburi.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansThai-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ],
    "sans_reg": [
        os.path.join(_ASSETS_FONTS, "SansRegular.ttf"),
        os.path.join(_ASSETS_FONTS, "Kanit-Regular.ttf"),
        "C:/Windows/Fonts/LeelawUI.ttf",
        "C:/Windows/Fonts/tahoma.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
        "/System/Library/Fonts/Thonburi.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansThai-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ],
    "mono_bold": [
        os.path.join(_ASSETS_FONTS, "MonoBold.ttf"),
        "C:/Windows/Fonts/consolab.ttf",
        "C:/Windows/Fonts/courbd.ttf",
        "/System/Library/Fonts/Supplemental/Ayuthaya.ttf",
        "/usr/share/fonts/truetype/freefont/FreeMonoBold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        os.path.join(_ASSETS_FONTS, "Kanit-Bold.ttf"),
    ],
    "serif_bold": [
        os.path.join(_ASSETS_FONTS, "SerifBold.ttf"),
        "C:/Windows/Fonts/georgiab.ttf",
        "C:/Windows/Fonts/timesbd.ttf",
        "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSerifThai-Bold.ttf",
        os.path.join(_ASSETS_FONTS, "Kanit-Bold.ttf"),
    ],
}
_FONT_PATH_CACHE: Dict[str, Optional[str]] = {}


def resolve_font(role: str = "sans_bold") -> Optional[str]:
    if role in _FONT_PATH_CACHE:
        return _FONT_PATH_CACHE[role]
    for path in _FONT_CANDIDATES.get(role, []):
        if os.path.exists(path):
            _FONT_PATH_CACHE[role] = path
            return path
    _FONT_PATH_CACHE[role] = None
    return None


def font(role_or_path: str, size: float, text: str = ""):
    role = role_or_path
    if text and _THAI_RE.search(text) and role in ("mono_bold", "serif_bold"):
        role = "sans_bold"
    p = role if os.path.exists(str(role)) else resolve_font(role)
    if p:
        return ImageFont.truetype(p, max(8, int(size)))
    return ImageFont.load_default()


def wrap_text(text: str, fnt, max_width: int) -> List[str]:
    if not text:
        return []
    words = text.split(" ")
    lines: List[str] = []
    cur = ""

    def text_w(s: str) -> int:
        bb = fnt.getbbox(s)
        return bb[2] - bb[0] if bb else len(s) * 12

    for word in words:
        candidate = f"{cur} {word}".strip() if cur else word
        if text_w(candidate) <= max_width:
            cur = candidate
        else:
            if cur:
                lines.append(cur)
                cur = ""
            if text_w(word) > max_width:
                chunk = ""
                for ch in word:
                    if text_w(chunk + ch) <= max_width:
                        chunk += ch
                    else:
                        if chunk:
                            lines.append(chunk)
                        chunk = ch
                cur = chunk
            else:
                cur = word
    if cur:
        lines.append(cur)
    return lines


# ---------- Math & Easing ----------
def clamp(x: float, a: float = 0.0, b: float = 1.0) -> float:
    return max(a, min(b, x))


def ss(x: float) -> float:
    x = clamp(x)
    return x * x * (3.0 - 2.0 * x)


def ease(x: float) -> float:
    x = clamp(x)
    return 4 * x * x * x if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def backout(x: float, s: float = 1.5) -> float:
    x = clamp(x) - 1.0
    return 1.0 + (s + 1.0) * x ** 3 + s * x ** 2


# ---------- Video Clip & Cover-Crop Helpers ----------
class VideoClipReader:
    """Lazy, looping OpenCV video reader for compositing user stock / Pexels / Veo clips."""

    def __init__(self, path: str):
        self.path = path
        self.cap = cv2.VideoCapture(path)
        self.fps = float(self.cap.get(cv2.CAP_PROP_FPS) or 30.0)
        if self.fps <= 1.0 or self.fps > 120.0:
            self.fps = 30.0
        self.frame_count = max(1, int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT) or 1))
        self._last_idx = -1
        self._last_frame: Optional[np.ndarray] = None

    def read_at(self, local_t: float) -> Optional[np.ndarray]:
        if not self.cap.isOpened():
            return None
        target_idx = int(max(0.0, local_t) * self.fps) % self.frame_count
        if target_idx == self._last_idx and self._last_frame is not None:
            return self._last_frame
        if target_idx != self._last_idx + 1:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, target_idx)
        ok, frame = self.cap.read()
        if not ok or frame is None:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, frame = self.cap.read()
        if ok and frame is not None:
            self._last_idx = target_idx
            self._last_frame = frame
            return frame
        return self._last_frame

    def close(self) -> None:
        if self.cap is not None:
            self.cap.release()


def cover_crop_resize(img_bgr: np.ndarray, target_w: int, target_h: int, zoom: float = 1.0, pan_x: float = 0.0) -> np.ndarray:
    """Resize and center-crop image/frame to fill target_w x target_h with optional Ken Burns zoom/pan."""
    h, w = img_bgr.shape[:2]
    scale = max(target_w / max(1, w), target_h / max(1, h)) * max(1.0, zoom)
    nw, nh = max(target_w, int(round(w * scale))), max(target_h, int(round(h * scale)))
    resized = cv2.resize(img_bgr, (nw, nh), interpolation=cv2.INTER_LINEAR)
    max_ox = max(0, nw - target_w)
    ox = int(clamp(0.5 + pan_x, 0.0, 1.0) * max_ox)
    oy = max(0, (nh - target_h) // 2)
    return resized[oy:oy + target_h, ox:ox + target_w]


def is_video_file(path: Optional[str]) -> bool:
    return bool(path and os.path.exists(path) and Path(path).suffix.lower() in VIDEO_EXTS)


# ---------- Precision Geometry Helpers ----------
def card_anchor(cd: dict, u: float, v: float) -> tuple[float, float]:
    dx = u * cd["ww"]
    dy = v * cd["wh"]
    a = math.radians(cd["rot"])
    ca, sa = math.cos(a), math.sin(a)
    return (cd["cx"] + dx * ca - dy * sa, cd["cy"] + dx * sa + dy * ca)


def _local_to_world(cd: dict, px: float, py: float) -> tuple[float, float]:
    dx = (px - cd["pad"] - cd["bw"] * 0.5) / R
    dy = (py - cd["pad"] - cd["bh"] * 0.5) / R
    a = math.radians(cd["rot"])
    ca, sa = math.cos(a), math.sin(a)
    return (cd["cx"] + dx * ca - dy * sa, cd["cy"] + dx * sa + dy * ca)


def text_highlight_world(cd: dict, meta: dict, line_idx: int, y_pad: float = 4):
    x0, y0, x1, y1 = meta["lines"][line_idx]
    ym = (y0 + y1) * 0.5 + y_pad * R * 0.2
    return _local_to_world(cd, x0, ym), _local_to_world(cd, x1, ym)


def text_circle_world(cd: dict, meta: dict, line_idx: int, pad_x: float = 26, pad_y: float = 18):
    x0, y0, x1, y1 = meta["lines"][line_idx]
    cx, cy = _local_to_world(cd, (x0 + x1) * 0.5, (y0 + y1) * 0.5)
    rx = (x1 - x0) * 0.5 / R + pad_x
    ry = (y1 - y0) * 0.5 / R + pad_y
    return cx, cy, rx, ry


# ---------- Card & Document Builders ----------
def _wrap_card(pil_img: Image.Image, ww: float) -> dict:
    pad = 40
    bw, bh = pil_img.size
    out = Image.new("RGBA", (bw + 2 * pad, bh + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("RGBA", (bw + 2 * pad, bh + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle([pad + 8, pad + 14, pad + bw + 8, pad + bh + 14], fill=(0, 0, 0, 155))
    sh = sh.filter(ImageFilter.GaussianBlur(14))
    out.alpha_composite(sh)
    out.alpha_composite(pil_img, (pad, pad))
    return {
        "img": cv2.cvtColor(np.array(out), cv2.COLOR_RGBA2BGRA),
        "bw": bw,
        "bh": bh,
        "pad": pad,
        "ww": ww,
        "wh": ww * (bh / max(1, bw)),
    }


def make_photo_card(path: Optional[str], ww: float, caption: Optional[str] = None, light: bool = False) -> dict:
    if path and is_video_file(path):
        cap = cv2.VideoCapture(path)
        ok, fr = cap.read()
        cap.release()
        if ok and fr is not None:
            im = Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB))
        else:
            im = Image.new("RGB", (960, 640), (28, 32, 40))
    elif path and os.path.exists(path):
        im = Image.open(path).convert("RGB")
    else:
        im = Image.new("RGB", (960, 640), (235, 238, 244) if light else (28, 32, 40))
        d = ImageDraw.Draw(im)
        d.rectangle([20, 20, 940, 620], outline=(180, 190, 205) if light else (60, 68, 82), width=3)
        d.text((60, 290), "MEDIA ASSET", font=font("mono_bold", 38), fill=(70, 80, 95) if light else (150, 160, 175))
    tw = int(ww * R)
    th = int(tw * im.height / max(1, im.width))
    im = im.resize((tw, th), Image.Resampling.LANCZOS)
    b = 14
    cap_h = 64 if caption else 0
    bg_card = (252, 252, 254, 255) if light else (24, 27, 34, 255)
    border_col = (203, 213, 225, 255) if light else (58, 65, 78, 255)
    txt_col = (15, 23, 42, 255) if light else (225, 230, 240, 255)
    card = Image.new("RGBA", (tw + 2 * b, th + 2 * b + cap_h), bg_card)
    card.paste(im, (b, b))
    d = ImageDraw.Draw(card)
    d.rectangle([0, 0, card.width - 1, card.height - 1], outline=border_col, width=3)
    if caption:
        d.text((b + 10, th + b + 12), caption, font=font("sans_bold", 26, caption), fill=txt_col)
    wrapped = _wrap_card(card, ww)
    if path and is_video_file(path):
        wrapped["video_reader"] = VideoClipReader(path)
        wrapped["media_box"] = (wrapped["pad"] + b, wrapped["pad"] + b, tw, th)
    return wrapped


def make_doc_tracked(lines: list, ww: float, header: str = "CONFIDENTIAL FILE", dark: bool = True):
    tw = int(ww * R)
    pad_x = int(42 * R)
    y = int(42 * R)
    bg_col = (22, 25, 32, 255) if dark else (248, 246, 242, 255)
    fg_col = (232, 236, 244, 255) if dark else (24, 28, 36, 255)
    hdr_col = (229, 9, 20, 255) if dark else (37, 99, 235, 255)

    boxes = []
    cur_y = y + int(46 * R)
    for item in lines:
        txt, role, sz = str(item[0]), str(item[1]), float(item[2])
        f = font(role, sz * R, txt)
        bb = f.getbbox(txt)
        lh = max(int(sz * R * 1.45), (bb[3] - bb[1]) + int(14 * R))
        boxes.append((pad_x, cur_y, pad_x + (bb[2] - bb[0]), cur_y + (bb[3] - bb[1]) + int(6 * R)))
        cur_y += lh
    th = cur_y + int(36 * R)

    card = Image.new("RGBA", (tw, th), bg_col)
    d = ImageDraw.Draw(card)
    d.rectangle([0, 0, tw - 1, th - 1], outline=(58, 66, 80, 255) if dark else (200, 206, 216, 255), width=3)
    d.text((pad_x, int(20 * R)), header, font=font("sans_bold", 16 * R, header), fill=hdr_col)
    d.line([(pad_x, int(48 * R)), (tw - pad_x, int(48 * R))], fill=(58, 66, 80, 255) if dark else (200, 206, 216, 255), width=2)

    for idx, item in enumerate(lines):
        txt, role, sz = str(item[0]), str(item[1]), float(item[2])
        redacted = bool(item[3]) if len(item) > 3 else False
        f = font(role, sz * R, txt)
        x0, y0, x1, y1 = boxes[idx]
        d.text((x0, y0), txt, font=f, fill=fg_col)
        if redacted:
            d.rectangle([x0 - 4, y0 - 2, x1 + 6, y1 + 2], fill=(8, 8, 10, 245))
    wrapped = _wrap_card(card, ww)
    p = wrapped["pad"]
    meta = {"lines": [(x0 + p, y0 + p, x1 + p, y1 + p) for (x0, y0, x1, y1) in boxes]}
    return wrapped, meta


# ---------- World, Fullscreen & Camera State ----------
RENDER_MODE = "evidence_board"  # "evidence_board" or "fullscreen_cut"
THEME_NAME = "crime"
BG_STYLE = "scene"
BG_MAP_PATH: Optional[str] = None
DUR = 12.0
K = [
    (0.0, 2350, 2050, 0.95, 0.0),
    (4.0, 2350, 2050, 1.05, -0.5),
    (5.5, 3050, 1960, 1.25, 1.0),
    (12.0, 3120, 1970, 1.32, 0.6),
]
LETTERBOX: List[tuple[float, float]] = [(0.0, 4.2)]
CHAPTERS: List[tuple[float, float, str, str]] = [(4.2, 1.8, "CHAPTER 01", "THE DIGITAL TRAIL")]
LOWER_THIRDS: List[tuple[float, float, str, str]] = [(1.0, 3.0, "VIBE PRODUCER", "CINEMATIC VIDEO HARNESS")]
CHATS: List[tuple[float, float, str, str, bool]] = []
SUBTITLES: List[tuple[float, float, str]] = []
CARD_SPECS: List[Dict[str, Any]] = []
FULLSCREEN_CLIPS: List[Dict[str, Any]] = []
LINES: List[Any] = []
ELLS: List[Any] = []


def apply_config(cfg: dict) -> None:
    global RENDER_MODE, THEME_NAME, BG_STYLE, BG_MAP_PATH, DUR, K, LETTERBOX
    global CHAPTERS, LOWER_THIRDS, CHATS, SUBTITLES, CARD_SPECS, FULLSCREEN_CLIPS, LINES, ELLS

    if "aspect" in cfg:
        set_aspect(cfg["aspect"])
    RENDER_MODE = str(cfg.get("render_mode", "evidence_board"))
    THEME_NAME = str(cfg.get("theme", THEME_NAME))
    if THEME_NAME not in THEMES:
        THEME_NAME = "news"
    BG_STYLE = str(cfg.get("bg_style", BG_STYLE))
    BG_MAP_PATH = cfg.get("bg_map_path", BG_MAP_PATH)
    DUR = max(1.0, float(cfg.get("duration", DUR)))
    if cfg.get("keyframes"):
        K = [tuple(float(v) for v in kf) for kf in cfg["keyframes"]]
    LETTERBOX = [tuple(float(v) for v in item) for item in cfg.get("letterbox", [])]
    CHAPTERS = [(float(c[0]), float(c[1]), str(c[2]), str(c[3])) for c in cfg.get("chapters", [])]
    LOWER_THIRDS = [(float(lt[0]), float(lt[1]), str(lt[2]), str(lt[3])) for lt in cfg.get("lower_thirds", [])]
    CHATS = [
        (float(cm[0]), float(cm[1]), str(cm[2]), str(cm[3]), bool(cm[4]) if len(cm) > 4 else False)
        for cm in cfg.get("chats", [])
    ]
    SUBTITLES = [(float(sb[0]), float(sb[1]), str(sb[2])) for sb in cfg.get("subtitles", [])]
    CARD_SPECS = list(cfg.get("cards", []))
    FULLSCREEN_CLIPS = list(cfg.get("fullscreen_clips", []))
    LINES = []
    ELLS = []


def cam_at(t: float):
    if t <= K[0][0]:
        return K[0][1:]
    if t >= K[-1][0]:
        return K[-1][1:]
    for i in range(len(K) - 1):
        t0, x0, y0, z0, r0 = K[i]
        t1, x1, y1, z1, r1 = K[i + 1]
        if t0 <= t <= t1:
            u = ease((t - t0) / max(1e-6, t1 - t0))
            z = math.exp(math.log(max(0.1, z0)) * (1 - u) + math.log(max(0.1, z1)) * u)
            return x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, z, r0 + (r1 - r0) * u
    return K[-1][1:]


def world_M(cx: float, cy: float, zoom: float, rot: float) -> np.ndarray:
    a = math.radians(-rot)
    ca, sa = math.cos(a) * zoom, math.sin(a) * zoom
    tx = W * 0.5 - (ca * cx - sa * cy)
    ty = H * 0.5 - (sa * cx + ca * cy)
    return np.array([[ca, -sa, tx], [sa, ca, ty]], dtype=np.float32)


def w2s(M: np.ndarray, x: float, y: float) -> tuple[float, float]:
    return (float(M[0, 0] * x + M[0, 1] * y + M[0, 2]), float(M[1, 0] * x + M[1, 1] * y + M[1, 2]))


def build_bg(theme: dict, style: Optional[str] = None, map_path: Optional[str] = None) -> np.ndarray:
    style = style or BG_STYLE
    map_path = map_path or BG_MAP_PATH
    is_light = bool(theme.get("light", False))
    rng = np.random.default_rng(7)
    base = np.array(theme["bg"], np.float32)
    bg = np.zeros((WH, WW, 3), np.float32) + base

    cloud = cv2.resize(rng.random((WH // 45, WW // 45)).astype(np.float32), (WW, WH), interpolation=cv2.INTER_CUBIC)
    bg += (cloud[..., None] - 0.5) * (10.0 if is_light else 22.0)

    yy, xx = np.mgrid[0:WH, 0:WW].astype(np.float32)
    dist = ((xx - WW * 0.5) / (WW * 0.45)) ** 2 + ((yy - WH * 0.5) / (WH * 0.45)) ** 2
    if not is_light:
        bg += (np.exp(-dist * 1.2) * 24.0)[:, :, None]

    if style == "scene" and map_path and os.path.exists(map_path) and not is_video_file(map_path):
        raw_img = cv2.imread(map_path)
        if raw_img is not None:
            sc = raw_img.astype(np.float32)
            sc = cv2.resize(sc, (WW, WH), interpolation=cv2.INTER_CUBIC)
            sc = cv2.GaussianBlur(sc, (0, 0), 6.0)
            if is_light:
                sc = sc * 0.30 + base * 0.70
                return np.clip(sc, 0, 255).astype(np.uint8)
            sc = sc * 0.42 + base * 0.25
            dist_bg = np.clip(1.0 - dist * 0.75, 0.25, 1.0)[..., None]
            return np.clip(sc * dist_bg, 0, 255).astype(np.uint8)

    return np.clip(bg, 0, 255).astype(np.uint8)


def build_scene(theme: dict) -> List[dict]:
    cards: List[dict] = []
    is_light = bool(theme.get("light", False))

    def add(cd: dict, cx: float, cy: float, rot: float = 0.0, appear_t: float = 0.0) -> dict:
        cd.update({"cx": cx, "cy": cy, "rot": rot, "appear_t": appear_t})
        cards.append(cd)
        return cd

    if CARD_SPECS:
        prev_card = None
        for spec in CARD_SPECS:
            ctype = spec.get("type", "photo")
            ww = float(spec.get("ww", 760 if ASPECT == "16:9" else 680))
            cx = float(spec.get("cx", 2500))
            cy = float(spec.get("cy", 2050))
            rot = float(spec.get("rot", 0.0))
            appear_t = float(spec.get("appear_t", 0.0))

            if ctype == "doc":
                raw_lines = spec.get("lines", [("CONFIDENTIAL DATA", "mono_bold", 22, False)])
                doc, meta = make_doc_tracked(
                    raw_lines,
                    ww,
                    header=str(spec.get("header", "KEY TAKEAWAYS")),
                    dark=bool(spec.get("dark", not is_light)),
                )
                cd = add(doc, cx, cy, rot, appear_t)
                hl_idx = spec.get("circle_line")
                if hl_idx is not None and 0 <= int(hl_idx) < len(meta["lines"]):
                    ELLS.append((*text_circle_world(cd, meta, int(hl_idx)), appear_t + 0.6, 0.5))
            else:
                cd = add(
                    make_photo_card(spec.get("path"), ww, spec.get("caption"), light=is_light),
                    cx,
                    cy,
                    rot,
                    appear_t,
                )

            if prev_card is not None and spec.get("connect_prev", True):
                LINES.append((card_anchor(prev_card, 0.45, 0.0), card_anchor(cd, -0.45, 0.0), max(0.2, appear_t), 0.55))
            prev_card = cd
        return cards

    c1 = add(make_photo_card(None, 760, "CASE FILE #001", light=is_light), 2300, 2050, -2.5, 0.0)
    doc, meta = make_doc_tracked(
        [
            ("SUBJECT: UNIVERSAL STUDIO", "mono_bold", 22, False),
            ("FORMAT: 1080P @ 30 FPS", "mono_bold", 20, False),
            ("STATUS: PRODUCTION READY", "sans_bold", 24, False),
        ],
        680,
        header="PRODUCTION BRIEF",
        dark=not is_light,
    )
    c2 = add(doc, 3220, 1960, 2.2, 4.5)
    LINES.append((card_anchor(c1, 0.46, 0.0), card_anchor(c2, -0.46, 0.0), 5.6, 0.5))
    ELLS.append((*text_circle_world(c2, meta, 2), 6.4, 0.45))
    return cards


def prepare_fullscreen_clips(theme: dict) -> List[Dict[str, Any]]:
    """Pre-load video readers, images, or doc cards for fullscreen_cut mode."""
    prepared: List[Dict[str, Any]] = []
    is_light = bool(theme.get("light", False))

    for idx, item in enumerate(FULLSCREEN_CLIPS):
        entry = dict(item)
        path = item.get("path")
        if item.get("type") == "doc" and item.get("lines"):
            doc, _ = make_doc_tracked(
                item["lines"],
                ww=760 if ASPECT == "16:9" else 480,
                header=str(item.get("header", "KEY POINTS")),
                dark=not is_light,
            )
            entry["_doc_bgra"] = doc["img"]
        elif path and is_video_file(path):
            entry["_video"] = VideoClipReader(path)
        elif path and os.path.exists(path):
            img = cv2.imread(path)
            entry["_image"] = img
        else:
            entry["_image"] = np.full((H, W, 3), theme["bg"], dtype=np.uint8)
        entry["_pan_dir"] = 1.0 if idx % 2 == 0 else -1.0
        prepared.append(entry)
    return prepared


def render_fullscreen_clip_frame(entry: Dict[str, Any], t: float, theme: dict) -> np.ndarray:
    t_start = float(entry.get("start", 0.0))
    t_end = float(entry.get("end", max(t_start + 1.0, DUR)))
    local_t = max(0.0, t - t_start)
    prog = clamp(local_t / max(0.5, t_end - t_start))

    if "_video" in entry:
        vframe = entry["_video"].read_at(local_t)
        if vframe is not None:
            return cover_crop_resize(vframe, W, H, zoom=1.02)
        return np.full((H, W, 3), theme["bg"], dtype=np.uint8)

    if "_doc_bgra" in entry:
        base = np.full((H, W, 3), theme["bg"], dtype=np.uint8)
        bgra = entry["_doc_bgra"]
        dh, dw = bgra.shape[:2]
        scale = min((W * 0.84) / max(1, dw), (H * 0.68) / max(1, dh)) * (0.98 + 0.04 * prog)
        nw, nh = max(1, int(dw * scale)), max(1, int(dh * scale))
        rs = cv2.resize(bgra, (nw, nh), interpolation=cv2.INTER_AREA)
        x0, y0 = (W - nw) // 2, (H - nh) // 2
        roi = base[y0:y0 + nh, x0:x0 + nw]
        alpha = rs[:, :, 3:4].astype(np.float32) / 255.0
        base[y0:y0 + nh, x0:x0 + nw] = np.clip(roi * (1.0 - alpha) + rs[:, :, :3] * alpha, 0, 255).astype(np.uint8)
        return base

    img = entry.get("_image")
    if img is None:
        return np.full((H, W, 3), theme["bg"], dtype=np.uint8)
    # Smooth Ken Burns zoom + gentle pan
    zoom = 1.0 + 0.09 * prog
    pan = 0.06 * (prog - 0.5) * float(entry.get("_pan_dir", 1.0))
    frame = cover_crop_resize(img, W, H, zoom=zoom, pan_x=pan)
    # Optional clean top badge caption for photo scenes
    cap = str(entry.get("caption") or "").strip()
    if cap:
        pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)).convert("RGBA")
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        f_cap = font("sans_bold", 26 if ASPECT == "16:9" else 24, cap)
        bb = f_cap.getbbox(cap)
        tw = bb[2] - bb[0]
        top_y = 162 if (ASPECT == "16:9" and LETTERBOX) else (200 if ASPECT == "9:16" else 56)
        bx = 76 if ASPECT == "16:9" else 56
        bg_pill = (255, 255, 255, 215) if theme.get("light") else (12, 15, 22, 195)
        fg_pill = (15, 23, 42, 255) if theme.get("light") else (244, 246, 250, 255)
        d.rounded_rectangle([bx, top_y, bx + tw + 44, top_y + 48], radius=10, fill=bg_pill)
        d.rectangle([bx, top_y + 8, bx + 6, top_y + 40], fill=(*theme["accent"], 255))
        d.text((bx + 20, top_y + 8), cap, font=f_cap, fill=fg_pill)
        pil.alpha_composite(ov)
        frame = cv2.cvtColor(np.array(pil.convert("RGB")), cv2.COLOR_RGB2BGR)
    return frame


def composite_card(frame: np.ndarray, cd: dict, M: np.ndarray, t: float) -> None:
    if t < cd["appear_t"]:
        return
    al = ss((t - cd["appear_t"]) / 0.25)
    img = cd["img"]
    # If card wraps a live video clip, refresh its pixels dynamically
    if "video_reader" in cd and "media_box" in cd:
        vfr = cd["video_reader"].read_at(t - cd["appear_t"])
        if vfr is not None:
            img = img.copy()
            mx, my, mw, mh = cd["media_box"]
            vfit = cover_crop_resize(vfr, mw, mh)
            img[my:my + mh, mx:mx + mw, :3] = vfit
            img[my:my + mh, mx:mx + mw, 3] = 255

    h, w = img.shape[:2]
    sx = (cd["ww"] + 2 * cd["pad"] / R) / w
    sy = (cd["wh"] + 2 * cd["pad"] / R) / h
    a = math.radians(cd["rot"])
    ca, sa = math.cos(a), math.sin(a)
    Mc = np.array(
        [
            [ca * sx, -sa * sy, cd["cx"] - (ca * sx * w * 0.5 - sa * sy * h * 0.5)],
            [sa * sx,  ca * sy, cd["cy"] - (sa * sx * w * 0.5 + ca * sy * h * 0.5)],
        ],
        dtype=np.float32,
    )
    Mtot = M @ np.vstack([Mc, [0, 0, 1]])
    warped = cv2.warpAffine(img, Mtot[:2], (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    alpha = (warped[:, :, 3:4].astype(np.float32) / 255.0) * al
    frame[:] = np.clip(frame * (1.0 - alpha) + warped[:, :, :3] * alpha, 0, 255).astype(np.uint8)


def draw_overlays(frame: np.ndarray, M: Optional[np.ndarray], t: float, theme: dict) -> np.ndarray:
    is_light = bool(theme.get("light", False))
    acc_bgr = (theme["accent"][2], theme["accent"][1], theme["accent"][0])

    if M is not None:
        for (p0, p1, t0, dur) in LINES:
            if t < t0:
                continue
            u = ss((t - t0) / max(1e-4, dur))
            a = w2s(M, *p0)
            b = w2s(M, *p1)
            cur = (int(a[0] + (b[0] - a[0]) * u), int(a[1] + (b[1] - a[1]) * u))
            cv2.line(frame, (int(a[0]), int(a[1])), cur, acc_bgr, 3, cv2.LINE_AA)

        for (cx, cy, rx, ry, t0, dur) in ELLS:
            if t < t0:
                continue
            u = ss((t - t0) / max(1e-4, dur))
            sc = w2s(M, cx, cy)
            z = math.hypot(M[0, 0], M[0, 1])
            cv2.ellipse(
                frame,
                (int(sc[0]), int(sc[1])),
                (max(4, int(rx * z)), max(4, int(ry * z))),
                0,
                0,
                int(360 * u),
                acc_bgr,
                4,
                cv2.LINE_AA,
            )

    pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)).convert("RGBA")
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Animated Chat Pop-ups
    active_chats = [cm for cm in CHATS if cm[0] <= t <= cm[0] + cm[1]]
    chat_y = 220 if ASPECT == "16:9" else 280
    for (t0, dur, sender, text, is_right) in active_chats[-3:]:
        k = min(ss((t - t0) / 0.22), ss((t0 + dur - t) / 0.25))
        f_snd = font("sans_bold", 20 if ASPECT == "16:9" else 18, sender)
        f_msg = font("sans_reg", 24 if ASPECT == "16:9" else 22, text)
        max_bw = 540 if ASPECT == "16:9" else 680
        wrapped = wrap_text(text, f_msg, max_bw - 44)
        bh = 44 + len(wrapped) * 32 + 16
        bw = max(280, min(max_bw, max((f_msg.getbbox(ln)[2] for ln in wrapped), default=240) + 52))
        bx = (W - bw - 84) if is_right else 84
        by = chat_y + int(18 * (1.0 - k))
        if is_light:
            bg_fill = (37, 99, 235, int(235 * k)) if is_right else (255, 255, 255, int(238 * k))
            txt_fill = (255, 255, 255, int(255 * k)) if is_right else (15, 23, 42, int(255 * k))
            snd_fill = (219, 234, 254, int(245 * k)) if is_right else (*theme["accent"], int(245 * k))
            border_col = (37, 99, 235, int(210 * k)) if is_right else (203, 213, 225, int(210 * k))
        else:
            bg_fill = (24, 56, 98, int(225 * k)) if is_right else (22, 26, 36, int(228 * k))
            txt_fill = (244, 246, 250, int(255 * k))
            snd_fill = (*theme["sec"], int(245 * k))
            border_col = (*theme["sec"], int(200 * k)) if is_right else (80, 90, 110, int(190 * k))
        d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=16, fill=bg_fill, outline=border_col, width=2)
        d.text((bx + 22, by + 12), sender, font=f_snd, fill=snd_fill)
        cy_txt = by + 40
        for ln in wrapped:
            d.text((bx + 22, cy_txt), ln, font=f_msg, fill=txt_fill)
            cy_txt += 32
        chat_y += bh + 18

    # Glassmorphic Lower Thirds (Adaptive Light/Dark)
    for (t0, dur, name, sub) in LOWER_THIRDS:
        if t0 <= t <= t0 + dur:
            k = min(ss((t - t0) / 0.35), ss((t0 + dur - t) / 0.35))
            x_off = int(-420 * (1.0 - k))
            margin_x = 56 if ASPECT == "9:16" else 84
            bw = min(640, W - margin_x * 2)
            by = H - (430 if ASPECT == "9:16" else 280)
            bx, bh = margin_x + x_off, 102
            panel_bg = (255, 255, 255, int(230 * k)) if is_light else (15, 18, 24, int(220 * k))
            title_col = (15, 23, 42, int(255 * k)) if is_light else (244, 246, 250, int(255 * k))
            sub_col = (71, 85, 105, int(240 * k)) if is_light else (*theme["sec"], int(235 * k))
            d.rectangle([bx, by, bx + bw, by + bh], fill=panel_bg)
            d.rectangle([bx, by, bx + 6, by + bh], fill=(*theme["accent"], int(255 * k)))
            d.text((bx + 24, by + 14), name, font=font("sans_bold", 32 if ASPECT == "16:9" else 28, name), fill=title_col)
            d.text((bx + 24, by + 56), sub, font=font("sans_reg", 20 if ASPECT == "16:9" else 18, sub), fill=sub_col)

    # Clean Cinematic Subtitles
    for (t0, t1, text) in SUBTITLES:
        if t0 <= t <= t1 and text.strip():
            k = min(ss((t - t0) / 0.18), ss((t1 - t) / 0.18))
            f_sub = font("sans_bold", 34 if ASPECT == "16:9" else 36, text)
            max_w = int(W * (0.78 if ASPECT == "16:9" else 0.86))
            lines = wrap_text(text, f_sub, max_w)[:2]
            if lines:
                line_h = 46 if ASPECT == "16:9" else 50
                box_h = len(lines) * line_h + 24
                max_lw = max(f_sub.getbbox(ln)[2] - f_sub.getbbox(ln)[0] for ln in lines)
                box_w = min(W - 60, max_lw + 56)
                bx = (W - box_w) // 2
                by = H - (310 if ASPECT == "9:16" else 160) - box_h // 2
                d.rounded_rectangle([bx, by, bx + box_w, by + box_h], radius=12, fill=(10, 12, 16, int(200 * k)))
                cy_s = by + 12
                for ln in lines:
                    lw = f_sub.getbbox(ln)[2] - f_sub.getbbox(ln)[0]
                    d.text(((W - lw) // 2, cy_s), ln, font=f_sub, fill=(248, 250, 252, int(255 * k)))
                    cy_s += line_h

    # Full-Screen Chapter Title Cards
    for (t0, dur, lbl, title) in CHAPTERS:
        if t0 <= t <= t0 + dur:
            k = min(ss((t - t0) / 0.35), ss((t0 + dur - t) / 0.35))
            ch_bg = (248, 250, 252, int(245 * k)) if is_light else (8, 10, 13, int(242 * k))
            ch_fg = (15, 23, 42, int(255 * k)) if is_light else (245, 247, 250, int(255 * k))
            d.rectangle([0, 0, W, H], fill=ch_bg)
            f_lbl = font("sans_bold", 28 if ASPECT == "16:9" else 24, lbl)
            f_ttl = font("sans_bold", 62 if ASPECT == "16:9" else 44, title)
            lw = f_lbl.getbbox(lbl)[2]
            wrapped_title = wrap_text(title, f_ttl, int(W * 0.84))[:2]
            d.text(((W - lw) // 2, H // 2 - 90), lbl, font=f_lbl, fill=(*theme["accent"], int(255 * k)))
            ty = H // 2 - 30
            for ln in wrapped_title:
                tw = f_ttl.getbbox(ln)[2] - f_ttl.getbbox(ln)[0]
                d.text(((W - tw) // 2, ty), ln, font=f_ttl, fill=ch_fg)
                ty += 74 if ASPECT == "16:9" else 56
            rw = int((280 if ASPECT == "16:9" else 200) * k)
            line_col = (100, 116, 139, int(180 * k)) if is_light else (200, 205, 215, int(180 * k))
            d.line([(W // 2 - rw, ty + 14), (W // 2 + rw, ty + 14)], fill=line_col, width=2)

    # Optional Letterbox 2.39:1 (landscape 16:9 only)
    if ASPECT == "16:9":
        lb_k = 0.0
        for (a, b) in LETTERBOX:
            if a <= t <= b:
                lb_k = max(lb_k, min(ss((t - a) / 0.3), ss((b - t) / 0.3)))
        if lb_k > 0.01:
            bar_h = int(138 * lb_k)
            d.rectangle([0, 0, W, bar_h], fill=(0, 0, 0, 255))
            d.rectangle([0, H - bar_h, W, H], fill=(0, 0, 0, 255))

    pil.alpha_composite(ov)
    return cv2.cvtColor(np.array(pil.convert("RGB")), cv2.COLOR_RGB2BGR)


def render_frame_fullscreen(fi: int, clips: List[Dict[str, Any]], theme: dict) -> np.ndarray:
    t = fi / FPS
    if not clips:
        frame = np.full((H, W, 3), theme["bg"], dtype=np.uint8)
        return draw_overlays(frame, None, t, theme)

    active_idx = len(clips) - 1
    for i, cl in enumerate(clips):
        if float(cl["start"]) <= t <= float(cl["end"]):
            active_idx = i
            break
        if t < float(cl["start"]):
            active_idx = max(0, i - 1)
            break

    cur_clip = clips[active_idx]
    frame = render_fullscreen_clip_frame(cur_clip, t, theme)

    # Smooth 0.35s crossfade at scene boundaries
    fade_dur = 0.35
    dt_in = t - float(cur_clip["start"])
    if active_idx > 0 and 0.0 <= dt_in < fade_dur:
        alpha = ss(dt_in / fade_dur)
        prev_frame = render_fullscreen_clip_frame(clips[active_idx - 1], t, theme)
        frame = cv2.addWeighted(prev_frame, 1.0 - alpha, frame, alpha, 0.0)

    return draw_overlays(frame, None, t, theme)


def render_frame(fi: int, bg: np.ndarray, cards: list[dict], theme: dict) -> np.ndarray:
    t = fi / FPS
    cx, cy, zoom, rot = cam_at(t)
    M = world_M(cx, cy, zoom, rot)
    frame = cv2.warpAffine(bg, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    for cd in cards:
        composite_card(frame, cd, M, t)
    return draw_overlays(frame, M, t, theme)


def _select_ffmpeg_encoder(hwaccel: str = "auto") -> tuple[list[str], str]:
    """Use NVIDIA h264_nvenc when available and requested; safely fall back to libx264."""
    if hwaccel in ("auto", "nvenc"):
        try:
            probe = subprocess.run(
                [
                    "ffmpeg", "-hide_banner", "-loglevel", "error",
                    "-f", "lavfi", "-i", "color=c=black:s=256x256:d=0.1",
                    "-frames:v", "1", "-c:v", "h264_nvenc", "-f", "null", "-",
                ],
                capture_output=True,
                text=True,
                timeout=8,
            )
            if probe.returncode == 0:
                return ["-c:v", "h264_nvenc", "-preset", "p4", "-rc", "vbr", "-cq", "18", "-pix_fmt", "yuv420p"], "h264_nvenc"
        except Exception:
            pass
    return ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p"], "libx264"


def main() -> None:
    parser = argparse.ArgumentParser(description="Universal Multi-Style & Netflix-Style 1080p Engine")
    parser.add_argument("--config", help="Path to render_config.json")
    parser.add_argument("--out", help="Output path override")
    parser.add_argument("--hwaccel", default="auto", choices=["auto", "nvenc", "cpu"], help="Video encoder acceleration")
    parser.add_argument("mode", nargs="?", default="stills", choices=["stills", "full"])
    parser.add_argument("rest", nargs="*")
    args = parser.parse_args()

    hwaccel = args.hwaccel
    if args.config:
        cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
        apply_config(cfg)
        if hwaccel == "auto" and cfg.get("hwaccel"):
            hwaccel = str(cfg["hwaccel"])

    theme = THEMES.get(THEME_NAME, THEMES["news"])
    use_fullscreen = (RENDER_MODE == "fullscreen_cut" and bool(FULLSCREEN_CLIPS))

    bg = None
    cards: List[dict] = []
    fs_clips: List[Dict[str, Any]] = []
    if use_fullscreen:
        fs_clips = prepare_fullscreen_clips(theme)
    else:
        bg = build_bg(theme)
        cards = build_scene(theme)

    def _frame(fi: int) -> np.ndarray:
        if use_fullscreen:
            return render_frame_fullscreen(fi, fs_clips, theme)
        assert bg is not None
        return render_frame(fi, bg, cards, theme)

    try:
        if args.mode == "stills":
            ts_arg = args.rest[0] if args.rest else f"0.5,{DUR * 0.33:.2f},{DUR * 0.66:.2f},{max(0.5, DUR - 0.5):.2f}"
            ts = [float(x) for x in ts_arg.split(",") if x.strip()]
            frames = [_frame(int(round(t * FPS))) for t in ts]
            cols = min(4 if ASPECT == "9:16" else 2, max(1, len(frames)))
            rows = math.ceil(len(frames) / cols)
            tw, th = (360, 640) if ASPECT == "9:16" else (640, 360)
            grid = np.zeros((rows * th, cols * tw, 3), np.uint8)
            for idx, fr in enumerate(frames):
                r, c = divmod(idx, cols)
                sm = cv2.resize(fr, (tw, th))
                cv2.putText(sm, f"t={ts[idx]:.2f}s", (16, 36), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2)
                grid[r * th:(r + 1) * th, c * tw:(c + 1) * tw] = sm
            out_path = args.out or "stills_grid.jpg"
            Path(out_path).parent.mkdir(parents=True, exist_ok=True)
            cv2.imwrite(out_path, grid)
            print(f"[OK] Wrote visual QC contact sheet ({RENDER_MODE}/{THEME_NAME}): {out_path} ({len(frames)} frames)")
        elif args.mode == "full":
            s_fi = int(args.rest[0]) if len(args.rest) > 0 else 0
            e_fi = int(args.rest[1]) if len(args.rest) > 1 else int(math.ceil(DUR * FPS))
            out = args.out or (args.rest[2] if len(args.rest) > 2 else "board.mp4")
            Path(out).parent.mkdir(parents=True, exist_ok=True)
            vcodec_args, enc_name = _select_ffmpeg_encoder(hwaccel)
            cmd = [
                "ffmpeg", "-y", "-loglevel", "error",
                "-f", "rawvideo", "-pix_fmt", "bgr24",
                "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                *vcodec_args,
                out,
            ]
            p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
            assert p.stdin is not None
            for fi in range(s_fi, e_fi):
                p.stdin.write(_frame(fi).tobytes())
            p.stdin.close()
            ret = p.wait()
            if ret != 0:
                raise RuntimeError(f"FFmpeg render failed with exit code {ret}")
            print(f"[OK] Rendered 1080p video ({RENDER_MODE}/{THEME_NAME}/{enc_name}): {out} ({e_fi - s_fi} frames @ {W}x{H})")
    finally:
        for cd in cards:
            if "video_reader" in cd:
                cd["video_reader"].close()
        for cl in fs_clips:
            if "_video" in cl:
                cl["_video"].close()


if __name__ == "__main__":
    main()
