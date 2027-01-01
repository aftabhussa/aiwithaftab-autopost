"""
Viral Yellow-Ribbon Thumbnail Builder for AI With Aftab (@aiwithaftab).

Matches the approved `5_instagram_settings` thumbnail look across EVERY video:
  - Facebook Reels (1080x1920)
  - Instagram Reels (1080x1920 cover_url)
  - YouTube Shorts (1080x1920 thumbnails.set)
  - YouTube Landscape Videos (1280x720 thumbnails.set)

Visual DNA:
  - Dark obsidian #04070B with emerald/cyan/blue/gold radial glow (crimson tint for news)
  - Subtle 64px blueprint grid, concentric aura rings, soft bokeh orbs
  - Slanted bold white Bebas Neue top headline with yellow/cyan spark bursts
  - Tilted yellow ribbon banner (gradient fill, black border, hard offset shadow, vector icon)
  - Center tilted glowing card (4 rows with realistic ON/OFF toggles) linked by dashed
    Bezier connectors to 4 rotated neon callout pills (vector ✓, ✓, ✕, ★ icons)
  - Aftab Hussain's real navy-kurta cutout (assets/avatars/aftab_navy_kurta_gold.png)
    with emerald/cyan backlight glow and clean bottom fade
  - Bottom-right brand pill (AI With Aftab · @aiwithaftab)

Pure Pillow ($0/month, fast on GitHub Actions Ubuntu with zero browser overhead).
"""

from __future__ import annotations

import math
import pathlib
import re
from typing import List, Optional, Tuple

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
CUTOUT_CANDIDATES = [
    ASSETS_DIR / "avatars" / "aftab_navy_kurta_gold.png",
    ASSETS_DIR / "aftab_portrait_cutout.png",
]
LOGO_PATH = ASSETS_DIR / "ai_with_aftab_logo.png"

# Palette — exact match to _ig5_thumb_hf/index.html
BG = (4, 7, 11)
CARD_BG = (10, 16, 24)
ROW_BG = (17, 27, 38)
PILL_BG = (7, 16, 22)
EMERALD = (0, 230, 118)
CYAN = (41, 197, 230)
BLUE = (14, 158, 248)
YELLOW = (249, 223, 80)
YELLOW_TOP = (255, 232, 90)
YELLOW_BOT = (229, 184, 42)
RED = (255, 92, 108)
RED_SOFT = (255, 142, 153)
MUTED = (148, 163, 184)
SLATE = (51, 65, 85)
WHITE = (255, 255, 255)
INK = (5, 5, 7)

_STOP = {
    "THE", "A", "AN", "TO", "OF", "FOR", "AND", "IN", "ON", "WITH", "YOUR",
    "IS", "ARE", "THIS", "THAT", "IT", "BE", "BY", "AT", "FROM", "OR", "HOW",
}


# ==============================================================================
# FONT & TEXT HELPERS
# ==============================================================================
def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    p = FONTS_DIR / name
    if p.exists():
        return ImageFont.truetype(str(p), size=max(8, size))
    for fb in ("BebasNeue-Regular.ttf", "ArchivoBlack-Regular.ttf", "Inter.ttf", "JetBrainsMono-Bold.ttf"):
        fp = FONTS_DIR / fb
        if fp.exists():
            return ImageFont.truetype(str(fp), size=max(8, size))
    return ImageFont.load_default()  # type: ignore[return-value]


def _tsize(font: ImageFont.FreeTypeFont, text: str) -> Tuple[int, int, int, int]:
    d = ImageDraw.Draw(Image.new("L", (4, 4)))
    return d.textbbox((0, 0), text, font=font)


def _clean_ascii(text: str) -> str:
    text = re.sub(r"[^A-Za-z0-9 &%$+\-!?:'/.#]", " ", str(text or ""))
    return " ".join(text.split()).strip()


def _trim_words(text: str, max_chars: int) -> str:
    text = _clean_ascii(text)
    if len(text) <= max_chars:
        return text
    words = text.split()
    out = ""
    for w in words:
        cand = f"{out} {w}".strip()
        if len(cand) <= max_chars:
            out = cand
        else:
            break
    result = out or text[: max_chars - 1].rstrip()
    # Never leave a dangling connector word or punctuation at the end
    trailing = {"&", "AND", "OR", "IN", "OF", "TO", "THE", "A", "AN", "WITH", "FOR", "EVERY", "FROM", "YOUR", "INTO", "BY", "ON", "AT", "IS", "ARE"}
    parts = result.split()
    while len(parts) > 1 and parts[-1].upper().rstrip(".,;:") in trailing:
        parts.pop()
    return " ".join(parts).rstrip(".,;:-/")


_BRAND_CASE = {
    "AI": "AI",
    "API": "API",
    "APIS": "APIs",
    "JSON": "JSON",
    "HTML": "HTML",
    "GITHUB": "GitHub",
    "OMNIVOICE": "OmniVoice",
    "WHISPER": "Whisper",
    "FFMPEG": "FFmpeg",
    "SAAS": "SaaS",
    "OPENAI": "OpenAI",
    "CHATGPT": "ChatGPT",
    "ANTIGRAVITY": "Antigravity",
    "YOUTUBE": "YouTube",
    "INSTAGRAM": "Instagram",
    "FACEBOOK": "Facebook",
    "WHATSAPP": "WhatsApp",
    "HD": "HD",
    "PDF": "PDF",
    "RAG": "RAG",
    "URL": "URL",
    "SEO": "SEO",
    "ROI": "ROI",
    "EIM1": "EIM1",
    "SME": "SME",
    "SMES": "SMEs",
    "DM": "DM",
}


def _smart_title(s: str) -> str:
    out = []
    for w in _clean_ascii(s).split():
        up = w.upper()
        if up in _BRAND_CASE:
            out.append(_BRAND_CASE[up])
        elif w.isupper() and len(w) >= 3:
            out.append(w.title())
        elif w.islower():
            out.append(w.title())
        else:
            out.append(w)
    return " ".join(out)


def _fit_font(font_name: str, text: str, max_w: int, start_size: int, min_size: int = 14) -> ImageFont.FreeTypeFont:
    size = start_size
    while size > min_size:
        f = _font(font_name, size)
        bb = _tsize(f, text)
        if (bb[2] - bb[0]) <= max_w:
            return f
        size -= 2
    return _font(font_name, min_size)


def _skew_and_rotate(img: Image.Image, angle_deg: float, skew_x: float = 0.0) -> Image.Image:
    """Apply smooth horizontal shear + slight rotation (CSS rotate(-2deg) skewX(-6deg))."""
    out = img
    if abs(skew_x) > 1e-4:
        w, h = out.size
        shift = abs(skew_x) * h
        new_w = int(w + shift)
        # Positive skew_x tilts top to the right (matching CSS negative skewX)
        data = (1, skew_x, -shift if skew_x > 0 else 0, 0, 1, 0)
        out = out.transform((new_w, h), Image.Transform.AFFINE, data, resample=Image.Resampling.BICUBIC)
    if abs(angle_deg) > 1e-4:
        out = out.rotate(angle_deg, resample=Image.Resampling.BICUBIC, expand=True)
    return out


# ==============================================================================
# TOPIC ICON & COPY EXTRACTION
# ==============================================================================
def _pick_icon_kind(script: dict, headline: str) -> str:
    low = (
        str(script.get("topic", "")) + " " + str(script.get("title", "")) + " "
        + str(script.get("pillar", "")) + " " + headline
    ).lower()
    if script.get("is_news") or any(k in low for k in ("hack", "rogue", "alert", "inject", "incident", "scam", "danger", "ban")):
        return "alert"
    if any(k in low for k in ("video", "edit", "reel", "ffmpeg", "capcut", "caption", "audio")):
        return "play"
    if any(k in low for k in ("github", "repo", "code", "open source", "api", "json", "link", "html")):
        return "link"
    if any(k in low for k in ("guardrail", "safety", "security", "protect", "privacy")):
        return "shield"
    if any(k in low for k in ("agent", "automat", "workflow", "swarm", "tool", "bot")):
        return "bolt"
    if any(k in low for k in ("habit", "routine", "checklist", "study", "roadmap", "student", "kid")):
        return "check"
    return "toggle"


def _split_two_lines(title: str, highlight: str) -> Tuple[str, str]:
    t = _clean_ascii(title).upper()
    h = _clean_ascii(highlight).upper()
    words = t.split()
    if len(words) == 3 and len(words[0]) + len(words[1]) + 1 <= 13:
        return f"{words[0]} {words[1]}", _trim_words(words[2], 16)
    if len(words) >= 3 and len(t) >= 12:
        mid = max(1, min(len(words) - 1, (len(words) + 1) // 2))
        l1 = " ".join(words[:mid])
        l2 = " ".join(words[mid:])
        return _trim_words(l1, 15), _trim_words(l2, 16)
    if h and h != t:
        return _trim_words(t, 15), _trim_words(h, 16)
    if len(words) == 2:
        return words[0], words[1]
    return _trim_words(t, 14) or "AI UPDATE", "QUICK GUIDE"


def _build_card_and_pills(script: dict) -> Tuple[str, str, List[Tuple[str, str, str, str]], List[Tuple[str, str, str, str]]]:
    """Extract real video-specific (card_title, card_sub, 4 rows, 4 pills) from script JSON."""
    topic = _clean_ascii(script.get("topic", "AI GUIDE")).upper() or "AI GUIDE"
    card_title = _trim_words(_smart_title(topic), 21)
    card_sub = _trim_words(_clean_ascii(script.get("highlight", "PRACTICAL GUIDE")).upper(), 28) or "PRACTICAL GUIDE"

    scenes = script.get("scenes") if isinstance(script.get("scenes"), list) else []
    flow_items: List[Tuple[str, str]] = []
    comp_left: Optional[Tuple[str, str]] = None
    comp_right: Optional[Tuple[str, str]] = None
    extra_bullets: List[Tuple[str, str]] = []

    for sc in scenes:
        if not isinstance(sc, dict):
            continue
        cd = sc.get("chart_data")
        if isinstance(cd, list):
            for it in cd:
                if isinstance(it, dict) and it.get("label"):
                    flow_items.append((str(it.get("label", "")), str(it.get("detail", ""))))
        elif isinstance(cd, dict):
            lt = str(cd.get("left_title", "")).strip()
            lp = cd.get("left_points") or []
            rt = str(cd.get("right_title", "")).strip()
            rp = cd.get("right_points") or []
            if lt:
                comp_left = (lt, str(lp[0]) if lp else "AVOID MISTAKE")
            if rt:
                comp_right = (rt, str(rp[0]) if rp else "BETTER WAY")
        for b in sc.get("bullets") or []:
            bs = _clean_ascii(str(b))
            if bs and "follow" not in bs.lower() and "@" not in bs:
                extra_bullets.append((bs, str(sc.get("label", topic))))

    # Assemble 4 structured rows: (color_key, title, subtitle, toggle_state)
    # color_key: 'g' (emerald), 'c' (cyan/blue), 'r' (red), 'y' (yellow)
    r_g = flow_items[0] if len(flow_items) >= 1 else (extra_bullets[0] if len(extra_bullets) >= 1 else ("STEP 1", "CORE SETUP"))
    r_c = flow_items[1] if len(flow_items) >= 2 else (extra_bullets[1] if len(extra_bullets) >= 2 else ("STEP 2", "SMART WORKFLOW"))
    if comp_left:
        r_r = comp_left
    elif len(extra_bullets) >= 3:
        r_r = ("SKIP OLD WAY", extra_bullets[2][0])
    else:
        r_r = ("MANUAL WORK", "SLOW & ERROR PRONE")
    if comp_right:
        r_y = comp_right
    elif len(flow_items) >= 3:
        r_y = flow_items[2]
    else:
        r_y = ("FASTER RESULT", "READY TO USE")

    def _fmt_title(s: str, max_c: int = 18) -> str:
        return _trim_words(_smart_title(s), max_c) or "Key Point"

    def _fmt_sub(s: str, max_c: int = 32) -> str:
        return _trim_words(_clean_ascii(s).upper(), max_c) or "PRACTICAL TIP"

    rows = [
        ("g", _fmt_title(r_g[0], 18), _fmt_sub(r_g[1], 32), "on-g"),
        ("c", _fmt_title(r_c[0], 18), _fmt_sub(r_c[1], 32), "on-b"),
        ("r", _fmt_title(r_r[0], 18), _fmt_sub(r_r[1], 32), "off"),
        ("y", _fmt_title(r_y[0], 18), _fmt_sub(r_y[1], 32), "on-y"),
    ]

    # Assemble 4 neon callout pills: (color_key, icon_type, title, subtitle)
    p3_src = flow_items[2] if (len(flow_items) >= 3 and comp_right) else None
    pills = [
        ("g", "check", _fmt_title(r_g[0], 19), _fmt_sub(r_g[1], 32)),
        ("c", "check", _fmt_title(r_c[0], 19), _fmt_sub(r_c[1], 32)),
        ("r", "cross", _fmt_title(r_r[0], 19), _fmt_sub(r_r[1], 32)),
        ("y", "star", _fmt_title(p3_src[0] if p3_src else r_y[0], 19), _fmt_sub(p3_src[1] if p3_src else r_y[1], 32)),
    ]
    return card_title, card_sub, rows, pills


def generate_thumbnail_copy(script: dict, use_ai: bool = True) -> Tuple[str, str]:
    """Return (line1, line2) short punchy ALL-CAPS English hook lines."""
    if use_ai:
        try:
            from ai_generator import _call_gemini, _extract_json  # noqa: WPS433

            prompt = (
                "You write high-CTR Reel/Shorts thumbnail headlines for 'AI With Aftab' (@aiwithaftab).\n"
                f"Video title: {script.get('title', '')}\n"
                f"Subtitle: {script.get('highlight', '')}\n"
                f"Topic: {script.get('topic', '')}\n"
                "Return ONLY raw JSON: {\"line1\": \"...\", \"line2\": \"...\"}\n"
                "- line1: 2 short ALL CAPS words (max 12 chars, e.g. 'FREE AI', '5 INSTAGRAM', 'FIX BLANK').\n"
                "- line2: 2 to 3 short ALL CAPS words (max 15 chars, e.g. 'VIDEO EDITOR', 'REACH SETTINGS').\n"
                "ASCII only, zero emojis, zero fake numbers, curiosity + benefit driven."
            )
            raw = _call_gemini(prompt)
            data = _extract_json(raw) if raw else None
            if data:
                l1 = _clean_ascii(data.get("line1", "")).upper()
                l2 = _clean_ascii(data.get("line2", "")).upper()
                if 2 <= len(l1) <= 15 and 2 <= len(l2) <= 18:
                    return l1, l2
        except Exception as exc:  # pragma: no cover
            print(f"[thumbnail] AI copy skipped ({exc}); using script fallback.")
    return _split_two_lines(str(script.get("title", "AI UPDATE")), str(script.get("highlight", "")))


# ==============================================================================
# VECTOR ICONS (zero missing-glyph tofu boxes on Linux!)
# ==============================================================================
def _draw_ribbon_icon(kind: str, size: int = 96) -> Image.Image:
    ss = 2
    S = size * ss
    tile = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    d.rounded_rectangle((0, 0, S - 1, S - 1), radius=22 * ss, fill=(*INK, 255))
    c = S // 2
    if kind == "play":
        d.rounded_rectangle((18 * ss, 30 * ss, 78 * ss, 74 * ss), radius=8 * ss, fill=(*YELLOW, 255))
        d.polygon([(18 * ss, 30 * ss), (76 * ss, 18 * ss), (80 * ss, 32 * ss), (22 * ss, 44 * ss)], fill=(*EMERALD, 255))
        d.polygon([(42 * ss, 42 * ss), (62 * ss, 52 * ss), (42 * ss, 62 * ss)], fill=(*INK, 255))
    elif kind == "alert":
        d.polygon([(c, 16 * ss), (16 * ss, 78 * ss), (80 * ss, 78 * ss)], fill=(*RED, 255))
        d.rounded_rectangle((c - 5 * ss, 36 * ss, c + 5 * ss, 58 * ss), radius=4 * ss, fill=(*INK, 255))
        d.ellipse((c - 5 * ss, 63 * ss, c + 5 * ss, 73 * ss), fill=(*INK, 255))
    elif kind == "bolt":
        d.polygon([
            (54 * ss, 14 * ss), (22 * ss, 52 * ss), (44 * ss, 52 * ss),
            (38 * ss, 82 * ss), (74 * ss, 42 * ss), (52 * ss, 42 * ss),
        ], fill=(*YELLOW, 255))
    elif kind == "link":
        d.line([(36 * ss, 60 * ss), (60 * ss, 36 * ss)], fill=(*EMERALD, 255), width=8 * ss)
        d.arc((18 * ss, 40 * ss, 52 * ss, 74 * ss), 45, 270, fill=(*YELLOW, 255), width=8 * ss)
        d.arc((44 * ss, 22 * ss, 78 * ss, 56 * ss), 225, 90, fill=(*YELLOW, 255), width=8 * ss)
    elif kind == "shield":
        d.polygon([(c, 16 * ss), (76 * ss, 28 * ss), (72 * ss, 56 * ss), (c, 80 * ss), (24 * ss, 56 * ss), (20 * ss, 28 * ss)], fill=(*EMERALD, 255))
        d.line([(34 * ss, 49 * ss), (45 * ss, 60 * ss), (63 * ss, 38 * ss)], fill=(*INK, 255), width=8 * ss, joint="curve")
    elif kind == "check":
        d.ellipse((16 * ss, 16 * ss, 80 * ss, 80 * ss), fill=(*EMERALD, 255))
        d.line([(32 * ss, 49 * ss), (44 * ss, 61 * ss), (66 * ss, 37 * ss)], fill=(*INK, 255), width=9 * ss, joint="curve")
    else:  # toggle (matches 5_instagram_settings!)
        d.rounded_rectangle((14 * ss, 26 * ss, 82 * ss, 70 * ss), radius=22 * ss, fill=(*YELLOW, 255))
        d.ellipse((42 * ss, 32 * ss, 74 * ss, 64 * ss), fill=(*INK, 255))
        d.line([(49 * ss, 48 * ss), (56 * ss, 55 * ss), (67 * ss, 41 * ss)], fill=(*EMERALD, 255), width=6 * ss, joint="curve")
    return tile.resize((size, size), Image.Resampling.LANCZOS)


def _draw_pill_icon(ico_type: str, bg_color: Tuple[int, int, int], fg_color: Tuple[int, int, int], size: int = 58) -> Image.Image:
    ss = 2
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, S - 1, S - 1), radius=16 * ss, fill=(*bg_color, 255))
    c = S / 2.0
    if ico_type == "check":
        d.line([(c - 13 * ss, c + 1 * ss), (c - 4 * ss, c + 10 * ss), (c + 14 * ss, c - 10 * ss)], fill=(*fg_color, 255), width=7 * ss, joint="curve")
    elif ico_type == "cross":
        r = 11 * ss
        d.line([(c - r, c - r), (c + r, c + r)], fill=(*fg_color, 255), width=7 * ss)
        d.line([(c + r, c - r), (c - r, c + r)], fill=(*fg_color, 255), width=7 * ss)
    else:  # star
        pts = []
        for i in range(10):
            ang = math.radians(-90 + i * 36)
            rad = (15 if i % 2 == 0 else 6.8) * ss
            pts.append((c + math.cos(ang) * rad, c + math.sin(ang) * rad))
        d.polygon(pts, fill=(*fg_color, 255))
    return img.resize((size, size), Image.Resampling.LANCZOS)


# ==============================================================================
# BACKGROUND, GLOWS & PORTRAIT
# ==============================================================================
def _radial_glow(size: Tuple[int, int], center: Tuple[int, int], radius: int, color: Tuple[int, int, int], alpha: int) -> Image.Image:
    w, h = size
    sw, sh = max(8, w // 8), max(8, h // 8)
    small = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    d = ImageDraw.Draw(small)
    cx, cy, r = center[0] // 8, center[1] // 8, max(2, radius // 8)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(*color, alpha))
    small = small.filter(ImageFilter.GaussianBlur(radius=max(2, int(r * 0.52))))
    return small.resize((w, h), Image.Resampling.BILINEAR)


THEME_PALETTES = [
    (EMERALD, CYAN),           # Theme 0: Emerald Teal (signature)
    ((41, 121, 255), (0, 229, 255)),  # Theme 1: Electric Royal Blue
    (RED, (255, 145, 0)),      # Theme 2: Editorial Crimson / Amber
]


def _pick_theme(script: dict, is_news: bool, line1: str, line2: str) -> Tuple[Tuple[int, int, int], Tuple[int, int, int]]:
    if is_news:
        return THEME_PALETTES[2]
    key = f"{script.get('topic', '')} {line1} {line2}".strip().upper()
    idx = sum(ord(c) for c in key) % len(THEME_PALETTES)
    return THEME_PALETTES[idx]


def _build_background(
    w: int,
    h: int,
    accent: Tuple[int, int, int],
    secondary: Optional[Tuple[int, int, int]] = None,
) -> Image.Image:
    sec = secondary or CYAN
    img = Image.new("RGBA", (w, h), (*BG, 255))
    img.alpha_composite(_radial_glow((w, h), (int(w * 0.26), int(h * 0.42)), int(max(w, h) * 0.42), accent, 72))
    img.alpha_composite(_radial_glow((w, h), (int(w * 0.76), int(h * 0.36)), int(max(w, h) * 0.36), sec, 60))
    img.alpha_composite(_radial_glow((w, h), (int(w * 0.50), int(h * 0.66)), int(max(w, h) * 0.40), BLUE, 58))
    img.alpha_composite(_radial_glow((w, h), (int(w * 0.50), int(h * 0.14)), int(max(w, h) * 0.26), YELLOW, 36))

    # Subtle 64px blueprint grid with smooth vertical fade
    grid = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    step = 64
    for x in range(0, w, step):
        gd.line([(x, 0), (x, h)], fill=(255, 255, 255, 13), width=1)
    for y in range(0, h, step):
        gd.line([(0, y), (w, y)], fill=(255, 255, 255, 13), width=1)
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    for y in range(h):
        t = y / max(1, h - 1)
        a = int(220 * (1.0 - 0.85 * t))
        md.line([(0, y), (w, y)], fill=a)
    grid.putalpha(ImageChops.multiply(grid.getchannel("A"), mask))
    img.alpha_composite(grid)

    # Concentric aura rings behind portrait
    rings = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rings)
    if h > w:
        rd.ellipse((130, 820, 950, 1640), outline=(*accent, 65), width=3)
        rd.ellipse((30, 720, 1050, 1740), outline=(*BLUE, 42), width=3)
    else:
        rd.ellipse((w - 580, 120, w + 40, 740), outline=(*accent, 60), width=3)
        rd.ellipse((w - 670, 30, w + 130, 830), outline=(*BLUE, 38), width=3)
    img.alpha_composite(rings.filter(ImageFilter.GaussianBlur(1)))

    # Soft bokeh orbs
    img.alpha_composite(_radial_glow((w, h), (40, int(h * 0.44)), 140, accent, 80))
    img.alpha_composite(_radial_glow((w, h), (w - 30, int(h * 0.36)), 170, CYAN, 75))
    img.alpha_composite(_radial_glow((w, h), (w - 130, int(h * 0.10)), 110, YELLOW, 55))
    return img


def _load_portrait(target_h: int, accent: Tuple[int, int, int]) -> Optional[Image.Image]:
    cutout_path = next((p for p in CUTOUT_CANDIDATES if p.exists()), None)
    if cutout_path is None:
        return None
    src = Image.open(cutout_path).convert("RGBA")
    bbox = src.getchannel("A").getbbox()
    if bbox:
        src = src.crop(bbox)
    scale = target_h / max(1, src.height)
    person = src.resize((int(src.width * scale), target_h), Image.Resampling.LANCZOS)

    rgb = person.convert("RGB")
    rgb = ImageEnhance.Contrast(rgb).enhance(1.06)
    rgb = ImageEnhance.Brightness(rgb).enhance(1.03)
    person = Image.merge("RGBA", (*rgb.split(), person.getchannel("A")))

    pad = 44
    canvas = Image.new("RGBA", (person.width + pad * 2, person.height + pad * 2), (0, 0, 0, 0))
    alpha = Image.new("L", canvas.size, 0)
    alpha.paste(person.getchannel("A"), (pad, pad))

    # Crisp emerald + cyan rim halo glow
    g1_a = alpha.filter(ImageFilter.GaussianBlur(24)).point(lambda v: min(255, int(v * 0.65)))
    g1 = Image.new("RGBA", canvas.size, (*accent, 0))
    g1.putalpha(g1_a)
    canvas.alpha_composite(g1)

    g2_a = alpha.filter(ImageFilter.GaussianBlur(14)).point(lambda v: min(255, int(v * 0.55)))
    g2 = Image.new("RGBA", canvas.size, (*CYAN, 0))
    g2.putalpha(g2_a)
    canvas.alpha_composite(g2)

    canvas.alpha_composite(person, (pad, pad))
    return canvas


# ==============================================================================
# HEADLINE & YELLOW RIBBON
# ==============================================================================
def _render_top_headline(line1: str, line2: str, icon_kind: str, max_w: int) -> Image.Image:
    W, H = max_w + 80, 420
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    # Line 1: massive slanted white Bebas Neue + hard shadow + spark rays
    f1 = _fit_font("BebasNeue-Regular.ttf", line1, max_w - 130, 178, 96)
    bb1 = _tsize(f1, line1)
    tw1, th1 = bb1[2] - bb1[0], bb1[3] - bb1[1]
    t1_layer = Image.new("RGBA", (tw1 + 120, th1 + 90), (0, 0, 0, 0))
    d1 = ImageDraw.Draw(t1_layer)
    tx, ty = 30 - bb1[0], 34 - bb1[1]
    # Soft cyan glow
    gl1 = Image.new("RGBA", t1_layer.size, (0, 0, 0, 0))
    ImageDraw.Draw(gl1).text((tx, ty), line1, font=f1, fill=(*CYAN, 110))
    t1_layer.alpha_composite(gl1.filter(ImageFilter.GaussianBlur(14)))
    # Hard dark shadow
    d1.text((tx, ty + 8), line1, font=f1, fill=(*INK, 255))
    d1.text((tx, ty), line1, font=f1, fill=(*WHITE, 255))
    # Yellow/cyan burst sparks on right side
    sx, sy = 30 + tw1 + 12, 16
    d1.line([(sx, sy + 20), (sx + 18, sy + 2)], fill=(*YELLOW, 255), width=8)
    d1.line([(sx + 12, sy + 36), (sx + 44, sy + 20)], fill=(*YELLOW, 255), width=8)
    d1.line([(sx + 14, sy + 52), (sx + 40, sy + 54)], fill=(*CYAN, 255), width=7)
    t1_slanted = _skew_and_rotate(t1_layer, angle_deg=2.0, skew_x=0.10)

    # Line 2: tilted yellow ribbon banner with dark icon square + bold dark text
    f2 = _fit_font("BebasNeue-Regular.ttf", line2, max_w - 230, 142, 76)
    bb2 = _tsize(f2, line2)
    tw2, th2 = bb2[2] - bb2[0], bb2[3] - bb2[1]
    ico = _draw_ribbon_icon(icon_kind, size=92)
    pad_l, pad_r, gap = 24, 38, 20
    rib_w = pad_l + ico.width + gap + tw2 + pad_r
    rib_h = max(124, th2 + 34)
    rib_pad = 38
    rib_canvas = Image.new("RGBA", (rib_w + rib_pad * 2, rib_h + rib_pad * 2), (0, 0, 0, 0))
    rx, ry = rib_pad, rib_pad

    # Yellow glow behind ribbon
    rg = Image.new("RGBA", rib_canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(rg).rounded_rectangle((rx, ry, rx + rib_w, ry + rib_h), radius=26, fill=(*YELLOW, 120))
    rib_canvas.alpha_composite(rg.filter(ImageFilter.GaussianBlur(18)))

    rd = ImageDraw.Draw(rib_canvas)
    # Hard black offset shadow
    rd.rounded_rectangle((rx, ry + 13, rx + rib_w, ry + rib_h + 13), radius=26, fill=(*INK, 255))

    # Gradient fill clipped to rounded rect
    grad = Image.new("RGBA", (rib_w, rib_h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(rib_h):
        t = y / max(1, rib_h - 1)
        if t < 0.58:
            u = t / 0.58
            col = tuple(int(YELLOW_TOP[i] + (YELLOW[i] - YELLOW_TOP[i]) * u) for i in range(3))
        else:
            u = (t - 0.58) / 0.42
            col = tuple(int(YELLOW[i] + (YELLOW_BOT[i] - YELLOW[i]) * u) for i in range(3))
        gd.line([(0, y), (rib_w, y)], fill=(*col, 255))
    rmask = Image.new("L", (rib_w, rib_h), 0)
    ImageDraw.Draw(rmask).rounded_rectangle((0, 0, rib_w - 1, rib_h - 1), radius=26, fill=255)
    grad.putalpha(rmask)
    rib_canvas.alpha_composite(grad, (rx, ry))
    rd.rounded_rectangle((rx, ry, rx + rib_w, ry + rib_h), radius=26, outline=(*INK, 255), width=6)

    rib_canvas.alpha_composite(ico, (rx + pad_l, ry + (rib_h - ico.height) // 2))
    rd.text((rx + pad_l + ico.width + gap - bb2[0], ry + (rib_h - th2) // 2 - bb2[1] + 2), line2, font=f2, fill=(*INK, 255))
    rib_slanted = _skew_and_rotate(rib_canvas, angle_deg=2.4, skew_x=0.085)

    canvas.alpha_composite(t1_slanted, ((W - t1_slanted.width) // 2 + 12, 0))
    canvas.alpha_composite(rib_slanted, ((W - rib_slanted.width) // 2, 148))
    return canvas


# ==============================================================================
# LEFT GLOWING CARD, CONNECTORS & RIGHT NEON PILLS
# ==============================================================================
def _color_for_key(key: str) -> Tuple[Tuple[int, int, int], Tuple[int, int, int], Tuple[int, int, int]]:
    """Return (border/accent, subtext_color, icon_fg)."""
    if key == "g":
        return EMERALD, EMERALD, INK
    if key == "c":
        return CYAN, CYAN, INK
    if key == "r":
        return RED, RED_SOFT, WHITE
    return YELLOW, YELLOW, INK


def _render_phone_card(
    card_title: str,
    card_sub: str,
    rows: List[Tuple[str, str, str, str]],
    accent: Tuple[int, int, int],
) -> Image.Image:
    CW, CH = 452, 540
    PAD = 36
    canvas = Image.new("RGBA", (CW + PAD * 2, CH + PAD * 2), (0, 0, 0, 0))
    ox, oy = PAD, PAD

    # Outer neon glow
    gl = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(gl).rounded_rectangle((ox, oy, ox + CW, oy + CH), radius=50, fill=(*accent, 115))
    canvas.alpha_composite(gl.filter(ImageFilter.GaussianBlur(22)))

    d = ImageDraw.Draw(canvas)
    # Dark outer rim + main body + neon border
    d.rounded_rectangle((ox - 7, oy - 7, ox + CW + 7, oy + CH + 7), radius=56, fill=(5, 10, 14, 255))
    d.rounded_rectangle((ox, oy, ox + CW, oy + CH), radius=50, fill=(*CARD_BG, 255), outline=(*accent, 255), width=6)
    # Notch
    d.rounded_rectangle((ox + CW // 2 - 54, oy + 12, ox + CW // 2 + 54, oy + 32), radius=10, fill=(3, 5, 8, 255))

    # Header
    bx, by, bs = ox + 26, oy + 46, 52
    d.rounded_rectangle((bx, by, bx + bs, by + bs), radius=15, fill=(*accent, 255))
    d.polygon([(bx + 19, by + 14), (bx + 37, by + 26), (bx + 19, by + 38)], fill=(*INK, 255))

    ft = _fit_font("ArchivoBlack-Regular.ttf", card_title, CW - 126, 26, 18)
    fs = _fit_font("JetBrainsMono-Bold.ttf", f"* {card_sub}", CW - 126, 13, 10)
    d.text((bx + bs + 14, by + 4), card_title, font=ft, fill=(*WHITE, 255))
    d.ellipse((bx + bs + 14, by + 36, bx + bs + 22, by + 44), fill=(*accent, 255))
    d.text((bx + bs + 28, by + 32), card_sub, font=fs, fill=(*accent, 255))
    d.line([(ox + 26, by + bs + 16), (ox + CW - 26, by + bs + 16)], fill=(255, 255, 255, 34), width=2)

    # 4 toggle rows
    ry = by + bs + 30
    row_h = 84
    gap = 15
    for key, rtitle, rsub, state in rows[:4]:
        col, _, _ = _color_for_key(key)
        bg_rgba = (*col, 28) if key in ("g", "r", "y") else (*ROW_BG, 245)
        bdr_rgba = (*col, 175) if key in ("g", "r", "y") else (*CYAN, 110)
        d.rounded_rectangle((ox + 24, ry, ox + CW - 24, ry + row_h), radius=18, fill=bg_rgba, outline=bdr_rgba, width=2)

        frt = _fit_font("Poppins-ExtraBold.ttf", rtitle, 265, 20, 14)
        frs = _fit_font("JetBrainsMono-Bold.ttf", rsub, 265, 11, 9)
        d.text((ox + 42, ry + 17), rtitle, font=frt, fill=(*WHITE, 255))
        d.text((ox + 42, ry + 50), rsub, font=frs, fill=(*MUTED, 255))

        # Toggle switch
        tw, th = 68, 36
        tx, ty = ox + CW - 42 - tw, ry + (row_h - th) // 2
        if state == "off":
            d.rounded_rectangle((tx, ty, tx + tw, ty + th), radius=18, fill=(*SLATE, 255))
            d.ellipse((tx + 4, ty + 4, tx + 32, ty + 32), fill=(*WHITE, 255))
        else:
            tcol = EMERALD if state == "on-g" else (BLUE if state == "on-b" else YELLOW)
            d.rounded_rectangle((tx, ty, tx + tw, ty + th), radius=18, fill=(*tcol, 255))
            d.ellipse((tx + 36, ty + 4, tx + 64, ty + 32), fill=(*WHITE, 255))
        ry += row_h + gap

    return canvas.rotate(4.0, resample=Image.Resampling.BICUBIC, expand=True)


def _render_neon_pill(key: str, ico_type: str, title: str, subtitle: str, angle: float, width: int = 478) -> Image.Image:
    col, sub_col, ico_fg = _color_for_key(key)
    H = 92
    PAD = 22
    canvas = Image.new("RGBA", (width + PAD * 2, H + PAD * 2), (0, 0, 0, 0))
    ox, oy = PAD, PAD

    gl = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(gl).rounded_rectangle((ox, oy, ox + width, oy + H), radius=24, fill=(*col, 90))
    canvas.alpha_composite(gl.filter(ImageFilter.GaussianBlur(14)))

    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((ox, oy, ox + width, oy + H), radius=24, fill=(*PILL_BG, 244), outline=(*col, 255), width=3)

    ico = _draw_pill_icon(ico_type, col, ico_fg, size=56)
    canvas.alpha_composite(ico, (ox + 18, oy + (H - ico.height) // 2))

    tx = ox + 90
    ft = _fit_font("ArchivoBlack-Regular.ttf", title, width - 110, 27, 18)
    fs = _fit_font("JetBrainsMono-Bold.ttf", subtitle, width - 110, 14, 10)
    d.text((tx, oy + 19), title, font=ft, fill=(*WHITE, 255))
    d.text((tx, oy + 55), subtitle, font=fs, fill=(*sub_col, 255))

    return canvas.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)


def _draw_dashed_bezier(draw: ImageDraw.ImageDraw, p0, p1, p2, color, width=4) -> None:
    # Draw crisp rounded dash segments spaced cleanly along a quadratic Bezier
    samples = 80
    pts = []
    for i in range(samples + 1):
        t = i / samples
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]
        pts.append((x, y))
    i = 0
    while i < samples:
        j = min(i + 5, samples)
        draw.line(pts[i : j + 1], fill=(*color, 255), width=width)
        i += 10


def _draw_brand_badge(img: Image.Image, right_x: int, bottom_y: int, handle: str = "@aiwithaftab") -> None:
    bw, bh = 276, 74
    x0, y0 = right_x - bw, bottom_y - bh
    gl = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(gl).rounded_rectangle((x0, y0, x0 + bw, y0 + bh), radius=37, fill=(*CYAN, 85))
    img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(12)))

    d = ImageDraw.Draw(img)
    d.rounded_rectangle((x0, y0, x0 + bw, y0 + bh), radius=37, fill=(5, 10, 16, 232), outline=(*CYAN, 255), width=3)

    # Logo circle
    ls = 52
    lx, ly = x0 + 12, y0 + (bh - ls) // 2
    d.ellipse((lx, ly, lx + ls, ly + ls), fill=(10, 14, 17, 255), outline=(*YELLOW, 255), width=3)
    if LOGO_PATH.exists():
        lg = Image.open(LOGO_PATH).convert("RGBA")
        lg.thumbnail((ls - 10, ls - 10), Image.Resampling.LANCZOS)
        img.alpha_composite(lg, (lx + (ls - lg.width) // 2, ly + (ls - lg.height) // 2))

    fn = _font("ArchivoBlack-Regular.ttf", 21)
    fh = _font("JetBrainsMono-Bold.ttf", 14)
    d.text((lx + ls + 14, y0 + 16), "AI With Aftab", font=fn, fill=(*WHITE, 255))
    d.text((lx + ls + 14, y0 + 42), handle, font=fh, fill=(*YELLOW, 255))


# ==============================================================================
# PUBLIC ENTRYPOINT
# ==============================================================================
def render_thumbnail(
    script: dict,
    out_path: pathlib.Path,
    orientation: str = "vertical",
    headline: Optional[str] = None,
    highlight: Optional[str] = None,
    use_ai: bool = True,
    is_news: Optional[bool] = None,
    handle: str = "@aiwithaftab",
) -> pathlib.Path:
    """Render a viral yellow-ribbon thumbnail JPEG (< 1.95 MB) for FB, IG, and YouTube."""
    if headline is None:
        line1, line2 = generate_thumbnail_copy(script, use_ai=use_ai)
    elif highlight and _clean_ascii(highlight).upper() != _clean_ascii(headline).upper():
        line1 = _trim_words(_clean_ascii(headline).upper(), 15)
        line2 = _trim_words(_clean_ascii(highlight).upper(), 16)
    else:
        line1, line2 = _split_two_lines(headline, "")

    if is_news is None:
        is_news = bool(script.get("is_news")) or any(
            k in str(script.get("title", "")).lower() for k in ("hack", "incident", "rogue", "inject", "alert")
        )
    accent, secondary = _pick_theme(script, is_news, line1, line2)
    icon_kind = _pick_icon_kind(script, f"{line1} {line2}")
    card_title, card_sub, rows, pills = _build_card_and_pills(script)

    if orientation == "landscape":
        W, H = 1280, 720
        img = _build_background(W, H, accent, secondary)
        portrait = _load_portrait(int(H * 0.96), accent)
        if portrait is not None:
            img.alpha_composite(portrait, (W - portrait.width + 60, H - portrait.height + 44))
        head = _render_top_headline(line1, line2, icon_kind, max_w=760)
        head_sm = head.resize((int(head.width * 0.90), int(head.height * 0.90)), Image.Resampling.LANCZOS)
        img.alpha_composite(head_sm, (14, 34))
        # Compact 3 stacked pills under headline on left
        py = 365
        for idx, (key, itype, pt, ps) in enumerate(pills[:3]):
            pimg = _render_neon_pill(key, itype, pt, ps, angle=(-1.2 if idx % 2 else 1.2), width=430)
            p_sm = pimg.resize((int(pimg.width * 0.86), int(pimg.height * 0.86)), Image.Resampling.LANCZOS)
            img.alpha_composite(p_sm, (36 + (16 if idx == 1 else 0), py))
            py += 92
        _draw_brand_badge(img, W - 28, H - 24, handle=handle)
    else:
        W, H = 1080, 1920
        img = _build_background(W, H, accent, secondary)

        # Dashed connectors linking card rows cleanly to the 4 right pills
        conn = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        cd = ImageDraw.Draw(conn)
        _draw_dashed_bezier(cd, (462, 622), (522, 592), (584, 558), EMERALD, 5)
        _draw_dashed_bezier(cd, (470, 722), (534, 694), (598, 666), CYAN, 5)
        _draw_dashed_bezier(cd, (478, 818), (530, 800), (584, 782), RED, 5)
        _draw_dashed_bezier(cd, (468, 920), (528, 906), (590, 892), YELLOW, 5)
        img.alpha_composite(conn)

        # Tilted left card + 4 stacked neon right pills (shifted safely below top headline!)
        card = _render_phone_card(card_title, card_sub, rows, accent)
        img.alpha_composite(card, (-6, 448))

        pill_specs = [
            (562, 478, -1.5, 464),
            (576, 590, 1.2, 464),
            (562, 702, -1.0, 464),
            (570, 814, 1.5, 464),
        ]
        for (px, py, ang, pw), (key, itype, pt, ps) in zip(pill_specs, pills[:4]):
            pimg = _render_neon_pill(key, itype, pt, ps, angle=ang, width=pw)
            img.alpha_composite(pimg, (px, py))

        # Top slanted headline + yellow ribbon banner (safe top margin for Shorts grid!)
        head = _render_top_headline(line1, line2, icon_kind, max_w=920)
        img.alpha_composite(head, ((W - head.width) // 2, 118))

        # Foreground Aftab navy-kurta cutout + subtle bottom fade
        portrait = _load_portrait(int(H * 0.48), accent)
        if portrait is not None:
            px = (W - portrait.width) // 2
            py = H - portrait.height + 52
            img.alpha_composite(portrait, (px, py))

        fade = Image.new("RGBA", (W, 150), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fade)
        for y in range(150):
            fd.line([(0, y), (W, y)], fill=(*BG, int(210 * (y / 149.0))))
        img.alpha_composite(fade, (0, H - 150))

        # Clean bottom-right brand pill (leaves bottom-left view counter clear!)
        _draw_brand_badge(img, W - 44, H - 48, handle=handle)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    rgb = img.convert("RGB")
    quality = 92
    rgb.save(out_path, "JPEG", quality=quality, optimize=True, progressive=True)
    while out_path.stat().st_size > 1_950_000 and quality > 60:
        quality -= 8
        rgb.save(out_path, "JPEG", quality=quality, optimize=True, progressive=True)
    print(f"[thumbnail] {orientation} -> {out_path.name} ({out_path.stat().st_size // 1024} KB) l1='{line1}' l2='{line2}' icon={icon_kind}")
    return out_path


if __name__ == "__main__":
    import argparse
    import json

    ap = argparse.ArgumentParser(description="Render AI With Aftab yellow-ribbon thumbnail")
    ap.add_argument("--script-file", type=str, default="")
    ap.add_argument("--text", type=str, default="")
    ap.add_argument("--highlight", type=str, default="")
    ap.add_argument("--topic", type=str, default="AI AGENTS")
    ap.add_argument("--news", action="store_true")
    ap.add_argument("--orientation", choices=["vertical", "landscape"], default="vertical")
    ap.add_argument("--out", type=str, default=str(ROOT / "docs" / "youtube" / "thumb_preview.jpg"))
    ap.add_argument("--no-ai", action="store_true")
    a = ap.parse_args()
    scr = (
        json.loads(pathlib.Path(a.script_file).read_text(encoding="utf-8"))
        if a.script_file
        else {"title": a.text or "AI Agents Explained", "highlight": a.highlight or "WORKFLOW GUIDE", "topic": a.topic}
    )
    if a.news:
        scr["is_news"] = True
    render_thumbnail(
        scr, pathlib.Path(a.out), orientation=a.orientation,
        headline=a.text or None, highlight=a.highlight or None, use_ai=not a.no_ai,
    )
