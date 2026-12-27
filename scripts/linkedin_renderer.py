"""
Ultra-Compact Content-Snug Executive Renderer for LinkedIn (@aiwithaftab).

Locked official visual style (STYLE_GUIDE.md obsidian tokens + Aftab's personal brand rules):
  - Width:      1080 px; HEIGHT min 1080 px (auto-expands if content needs more!) with minimal
                balanced spacing between lines and boxes — zero cramped edges, zero big voids.
  - Padding:    top 24px, sides 46px, bottom 20px
  - Background: #050507 obsidian + 64x64px blueprint grid (1px rgba(255,255,255,0.04))
                + 3 ambient radial glows (blue 0.18, cyan 0.14, gold 0.08)
  - Surfaces:   card #0D141D (radius 18px, 2px cyan / #E5B82A featured border), header #06090E
  - Portrait:   Prominent transparent-edge hero cutout (`assets/aftab_portrait_cutout.png`)
                on EVERY image post with smooth shoulder-side (22%) + bottom fade
                and subtle cyan (#38BDF8) + warm gold (#FACC15) rim glow.
                On portrait_brief, hero stays ~39-44% of final snug canvas height!
  - Branding:   "AI Agent, Automation & Consultant" | direct DM CTAs | zero Contra refs,
                zero eyebrow pills, zero slot counters.
  - Deps:       Pure Pillow (zero numpy/cv2 required on GitHub Actions).
"""

from __future__ import annotations

import pathlib
from typing import List, Tuple

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from linkedin_content_bank import to_ascii_clean

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
LOGO_PATH = ASSETS_DIR / "ai_with_aftab_logo.png"
PORTRAIT_PATH = ASSETS_DIR / "aftab_portrait.jpg"
PORTRAIT_CUTOUT_PATH = ASSETS_DIR / "aftab_portrait_cutout.png"
AVATARS_DIR = ASSETS_DIR / "avatars"

# Approved 5-pose avatar rotation: (path, crop_bottom_ratio, brightness)
AVATAR_ROTATION = [
    (AVATARS_DIR / "aftab_avatar_01_kurta_standing.png", 0.58, 0.96),
    (AVATARS_DIR / "aftab_avatar_02_laptop_notes.png", 0.94, 0.90),
    (AVATARS_DIR / "aftab_avatar_03_polo_thinking.png", 0.70, 0.93),
    (AVATARS_DIR / "aftab_avatar_04_kurta_confident.png", 0.96, 0.96),
    (PORTRAIT_CUTOUT_PATH, 1.00, 0.96),
]

WIDTH = 1080
MIN_HEIGHT = 1080
PAD_TOP = 30
PAD_RIGHT = 48
PAD_BOTTOM = 24
PAD_LEFT = 48
CONTENT_W = WIDTH - PAD_LEFT - PAD_RIGHT
FOOTER_H = 66

# Official STYLE_GUIDE.md color tokens
BG_OBSIDIAN = (5, 5, 7)              # #050507
SURFACE_CARD = (13, 20, 29)          # #0D141D
SURFACE_CODE = (6, 9, 14)            # #06090E
SURFACE_LOGO = (10, 14, 17)          # #0A0E11
ACCENT_CYAN = (41, 197, 230)         # #29C5E6
ACCENT_BLUE = (14, 158, 248)         # #0E9EF8
ACCENT_COBALT = (27, 110, 194)       # #1B6EC2
ACCENT_YELLOW = (249, 223, 80)       # #F9DF50
ACCENT_GOLD = (229, 184, 42)         # #E5B82A
RIM_CYAN = (56, 189, 248)            # #38BDF8
RIM_GOLD = (250, 204, 21)            # #FACC15
TEXT_WHITE = (255, 255, 255)         # #FFFFFF
TEXT_BODY = (203, 213, 225)          # #CBD5E1
TEXT_BRIGHT = (226, 232, 240)        # #E2E8F0
TEXT_MUTED = (148, 163, 184)         # #94A3B8
BORDER_CYAN = (41, 197, 230, 87)     # rgba(41,197,230,0.34)
BORDER_GOLD = (229, 184, 42, 255)    # #E5B82A
DIVIDER_SUBTLE = (255, 255, 255, 26) # rgba(255,255,255,0.10)


def _font(name: str, size: int, variation: str | None = None) -> ImageFont.FreeTypeFont:
    path = FONTS_DIR / name
    if path.exists():
        f = ImageFont.truetype(str(path), size=size)
        if variation:
            try:
                f.set_variation_by_name(variation)
            except Exception:
                pass
        return f
    for fallback in ("ArchivoBlack-Regular.ttf", "Poppins-Black.ttf", "Poppins-Bold.ttf", "JetBrainsMono-Bold.ttf"):
        fp = FONTS_DIR / fallback
        if fp.exists():
            return ImageFont.truetype(str(fp), size=size)
    return ImageFont.load_default()  # type: ignore[return-value]


def _inter(size: int, weight: str = "Bold") -> ImageFont.FreeTypeFont:
    if (FONTS_DIR / "Inter.ttf").exists():
        return _font("Inter.ttf", size, variation=weight)
    return _font("Poppins-Bold.ttf", size)


def _archivo(size: int) -> ImageFont.FreeTypeFont:
    return _font("ArchivoBlack-Regular.ttf", size)


def _mono(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    return _font("JetBrainsMono-Bold.ttf" if bold else "JetBrainsMono-Regular.ttf", size)


def _scratch_draw() -> ImageDraw.ImageDraw:
    return ImageDraw.Draw(Image.new("RGBA", (16, 16)))


def _text_size(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont) -> Tuple[int, int]:
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]


def _fit(draw: ImageDraw.ImageDraw, text: str, factory, start: int, minimum: int, max_w: int) -> ImageFont.FreeTypeFont:
    size = start
    while size >= minimum:
        f = factory(size)
        w, _ = _text_size(draw, text, f)
        if w <= max_w:
            return f
        size -= 2
    return factory(minimum)


def _wrap(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int) -> List[str]:
    words = text.split()
    if not words:
        return []
    lines: List[str] = []
    cur = words[0]
    for w in words[1:]:
        cand = f"{cur} {w}"
        cw, _ = _text_size(draw, cand, font)
        if cw <= max_w:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def _normalize_items(post: dict) -> List[Tuple[str, str, str]]:
    out: List[Tuple[str, str, str]] = []
    for raw in post.get("items", []):
        if isinstance(raw, (list, tuple)):
            c1 = to_ascii_clean(raw[0]) if len(raw) >= 1 else ""
            c2 = to_ascii_clean(raw[1]) if len(raw) >= 2 else ""
            c3 = to_ascii_clean(raw[2]) if len(raw) >= 3 else ""
            out.append((c1, c2, c3))
        else:
            s = to_ascii_clean(str(raw))
            if ":" in s:
                left, right = s.split(":", 1)
                out.append((left.strip()[:26], right.strip(), ""))
            else:
                out.append(("", s, ""))
    return out


def _save_jpeg(canvas: Image.Image, output_path: pathlib.Path) -> pathlib.Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(output_path, format="JPEG", quality=93, optimize=True, progressive=True)
    return output_path


def _radial_glow_layer(w: int, h: int, cx: float, cy: float, radius: float, rgba: Tuple[int, int, int, int]) -> Image.Image:
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    r_inner = radius * 0.56
    d.ellipse((cx - r_inner, cy - r_inner, cx + r_inner, cy + r_inner), fill=rgba)
    return layer.filter(ImageFilter.GaussianBlur(radius=radius * 0.44))


def _build_obsidian_canvas(height: int) -> Image.Image:
    canvas = Image.new("RGBA", (WIDTH, height), (*BG_OBSIDIAN, 255))
    g1 = _radial_glow_layer(WIDTH, height, WIDTH * 0.16, height * 0.12, WIDTH * 0.42, (14, 158, 248, 46))
    g2 = _radial_glow_layer(WIDTH, height, WIDTH * 0.86, height * 0.88, WIDTH * 0.40, (41, 197, 230, 36))
    g3 = _radial_glow_layer(WIDTH, height, WIDTH * 0.84, height * 0.16, WIDTH * 0.32, (229, 184, 42, 22))
    canvas = Image.alpha_composite(canvas, g1)
    canvas = Image.alpha_composite(canvas, g2)
    canvas = Image.alpha_composite(canvas, g3)

    grid = Image.new("RGBA", (WIDTH, height), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    line_col = (255, 255, 255, 11)
    for x in range(0, WIDTH, 64):
        gd.line([(x, 0), (x, height)], fill=line_col, width=1)
    for y in range(0, height, 64):
        gd.line([(0, y), (WIDTH, y)], fill=line_col, width=1)
    return Image.alpha_composite(canvas, grid)


def _draw_glow_text(
    canvas: Image.Image,
    xy: Tuple[int, int],
    text: str,
    font: ImageFont.FreeTypeFont,
    color: Tuple[int, int, int],
    glow_rgba: Tuple[int, int, int, int] = (41, 197, 230, 72),
) -> None:
    glow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).text(xy, text, font=font, fill=glow_rgba)
    glow = glow.filter(ImageFilter.GaussianBlur(radius=12))
    canvas.alpha_composite(glow)
    ImageDraw.Draw(canvas).text(xy, text, font=font, fill=(*color, 255))


def _make_card_with_shadow(
    canvas: Image.Image,
    box: Tuple[int, int, int, int],
    radius: int = 16,
    fill_rgb: Tuple[int, int, int] = SURFACE_CARD,
    border_rgba: Tuple[int, int, int, int] = BORDER_CYAN,
    border_w: int = 2,
) -> None:
    x1, y1, x2, y2 = box
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((x1, y1 + 6, x2, y2 + 6), radius=radius, fill=(0, 0, 0, 96))
    sh = sh.filter(ImageFilter.GaussianBlur(radius=10))
    canvas.alpha_composite(sh)

    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle((x1, y1, x2, y2), radius=radius, fill=(*fill_rgb, 250), outline=border_rgba, width=border_w)
    canvas.alpha_composite(layer)


def _make_gradient_chip(size: int, radius: int = 11, yellow: bool = False) -> Image.Image:
    c1 = ACCENT_YELLOW if yellow else ACCENT_BLUE
    c2 = ACCENT_GOLD if yellow else ACCENT_COBALT
    grad = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(size):
        t = y / max(size - 1, 1)
        r = int(c1[0] * (1 - t) + c2[0] * t)
        g = int(c1[1] * (1 - t) + c2[1] * t)
        b = int(c1[2] * (1 - t) + c2[2] * t)
        gd.line([(0, y), (size, y)], fill=(r, g, b, 255))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size - 1, size - 1), radius=radius, fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(grad, (0, 0), mask)
    return out


def _circular_logo_avatar(size: int = 44, ring_rgb: Tuple[int, int, int] = ACCENT_BLUE, ring_w: int = 2) -> Image.Image:
    total = size + ring_w * 2
    out = Image.new("RGBA", (total, total), (0, 0, 0, 0))
    od = ImageDraw.Draw(out)
    od.ellipse((0, 0, total - 1, total - 1), fill=(*ring_rgb, 255))
    od.ellipse((ring_w, ring_w, total - ring_w - 1, total - ring_w - 1), fill=(*SURFACE_LOGO, 255))
    if LOGO_PATH.exists():
        lg = Image.open(LOGO_PATH).convert("RGBA")
        inner = size - 6
        w, h = lg.size
        scale = min(inner / max(w, 1), inner / max(h, 1))
        nw, nh = int(w * scale), int(h * scale)
        resized = lg.resize((nw, nh), Image.Resampling.LANCZOS)
        out.alpha_composite(resized, ((total - nw) // 2, (total - nh) // 2))
    return out


def _pick_avatar_spec(post: dict, slot_num: int = 1) -> Tuple[pathlib.Path, float, float]:
    """Deterministically rotate across all 5 approved real avatars (4 new + formal suit)."""
    import hashlib
    available = [spec for spec in AVATAR_ROTATION if spec[0].exists()]
    if not available:
        return (PORTRAIT_PATH, 1.0, 0.96)
    key = f"{post.get('id', '')}_{slot_num}"
    idx = int(hashlib.md5(key.encode("utf-8")).hexdigest(), 16) % len(available)
    return available[idx]


def _load_hero_cutout(
    target_h: int = 420,
    side_fade_ratio: float = 0.20,
    bottom_start_ratio: float = 0.60,
    avatar_spec: Tuple[pathlib.Path, float, float] | None = None,
) -> Image.Image:
    """
    Load an approved RGBA avatar (rotating across all 5 poses), harmonize slightly
    with #050507 obsidian, add a soft lower obsidian mist gradient, and apply smooth
    side/shoulder + bottom fades so every avatar merges seamlessly into the design.
    """
    av_path, crop_bottom, brightness = avatar_spec or (PORTRAIT_CUTOUT_PATH, 1.0, 0.96)
    if av_path.exists() and av_path.suffix.lower() == ".png":
        src = Image.open(av_path).convert("RGBA")
        if crop_bottom < 1.0:
            src = src.crop((0, 0, src.width, int(src.height * crop_bottom)))
    elif PORTRAIT_CUTOUT_PATH.exists():
        src = Image.open(PORTRAIT_CUTOUT_PATH).convert("RGBA")
    else:
        base = Image.open(PORTRAIT_PATH).convert("RGB")
        w0, h0 = base.size
        oval = Image.new("L", (w0, h0), 0)
        ImageDraw.Draw(oval).ellipse((int(w0 * 0.06), int(h0 * 0.02), int(w0 * 0.94), int(h0 * 1.12)), fill=255)
        oval = oval.filter(ImageFilter.GaussianBlur(radius=38))
        src = base.convert("RGBA")
        src.putalpha(oval)

    scale = target_h / max(src.height, 1)
    tw = int(src.width * scale)
    resized = src.resize((tw, target_h), Image.Resampling.LANCZOS)

    # Gentle obsidian harmonization so garments/skin blend naturally with #050507
    alpha = resized.getchannel("A")
    rgb = resized.convert("RGB")
    rgb = ImageEnhance.Brightness(rgb).enhance(brightness)
    rgb = ImageEnhance.Contrast(rgb).enhance(1.06)
    rgb = ImageEnhance.Color(rgb).enhance(0.94)
    harmonized = rgb.convert("RGBA")

    # Soft bottom obsidian mist wash so lower garment fades smoothly into background
    mist = Image.new("RGBA", (tw, target_h), (0, 0, 0, 0))
    md = ImageDraw.Draw(mist)
    mist_start = int(target_h * max(0.35, bottom_start_ratio - 0.14))
    for y in range(mist_start, target_h):
        t = (y - mist_start) / max(target_h - mist_start, 1)
        md.line([(0, y), (tw, y)], fill=(5, 5, 7, int(155 * (t ** 1.6))))
    harmonized = Image.alpha_composite(harmonized, mist)

    fade = Image.new("L", (tw, target_h), 255)
    fd = ImageDraw.Draw(fade)
    side_fade = int(tw * side_fade_ratio)
    for x in range(side_fade):
        t = (x / max(side_fade, 1)) ** 1.5
        val = int(255 * t)
        fd.line([(x, 0), (x, target_h)], fill=val)
        fd.line([(tw - 1 - x, 0), (tw - 1 - x, target_h)], fill=val)

    bottom_start = int(target_h * bottom_start_ratio)
    span = max(target_h - bottom_start, 1)
    bottom_ramp = Image.new("L", (tw, target_h), 255)
    bd = ImageDraw.Draw(bottom_ramp)
    for y in range(bottom_start, target_h):
        t = (y - bottom_start) / span
        val = int(255 * (1.0 - (t ** 1.25)))
        bd.line([(0, y), (tw, y)], fill=val)

    harmonized.putalpha(ImageChops.multiply(alpha, ImageChops.multiply(fade, bottom_ramp)))
    return harmonized


def _composite_header_portrait(
    canvas: Image.Image,
    target_h: int = 286,
    right_margin: int = 12,
    top_y: int = 8,
    avatar_spec: Tuple[pathlib.Path, float, float] | None = None,
) -> Image.Image:
    w, h = canvas.size
    hero = _load_hero_cutout(target_h=target_h, side_fade_ratio=0.18, bottom_start_ratio=0.58, avatar_spec=avatar_spec)
    hero_x = w - right_margin - hero.width
    cx = hero_x + hero.width // 2

    rim_cyan = _radial_glow_layer(w, h, cx - int(hero.width * 0.20), top_y + int(target_h * 0.42), int(target_h * 0.52), (*RIM_CYAN, 74))
    rim_gold = _radial_glow_layer(w, h, cx + int(hero.width * 0.24), top_y + int(target_h * 0.46), int(target_h * 0.48), (*RIM_GOLD, 62))
    canvas = Image.alpha_composite(canvas, rim_cyan)
    canvas = Image.alpha_composite(canvas, rim_gold)
    canvas.alpha_composite(hero, (hero_x, top_y))
    return canvas


def _draw_footer_bar(canvas: Image.Image, div_y: int, cta_text: str, handle: str = "@aiwithaftab") -> None:
    div_layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(div_layer).line([(PAD_LEFT, div_y), (WIDTH - PAD_RIGHT, div_y)], fill=DIVIDER_SUBTLE, width=1)
    canvas.alpha_composite(div_layer)

    av = _circular_logo_avatar(44, ring_rgb=ACCENT_BLUE, ring_w=2)
    ay = div_y + 11
    canvas.alpha_composite(av, (PAD_LEFT, ay))

    d = ImageDraw.Draw(canvas)
    tx = PAD_LEFT + av.width + 14
    d.text((tx, ay + 1), "Aftab Hussain", font=_archivo(21), fill=TEXT_WHITE)
    d.text((tx, ay + 25), "AI Agent, Automation & Consultant", font=_mono(14, bold=False), fill=TEXT_MUTED)

    raw_cta = to_ascii_clean(cta_text).upper()
    if raw_cta.startswith("DM "):
        right_txt = raw_cta.split("|", 1)[0].strip()[:34]
        right_col = ACCENT_YELLOW
    else:
        right_txt = handle
        right_col = ACCENT_CYAN
    f_r = _mono(16, bold=True)
    rw, rh = _text_size(d, right_txt, f_r)
    d.text((WIDTH - PAD_RIGHT - rw, ay + (av.height - rh) // 2 - 1), right_txt, font=f_r, fill=right_col)


def _measure_card_block(
    d: ImageDraw.ImageDraw,
    items: List[Tuple[str, str, str]],
    body_w: int,
    f_lbl: ImageFont.FreeTypeFont,
    f_desc: ImageFont.FreeTypeFont,
    lh: int,
    lbl_gap: int = 28,
    pad_y: int = 18,
    min_h: int = 76,
) -> List[Tuple[str, List[str], int]]:
    """Measure exact snug height per card from its real wrapped text lines."""
    measured: List[Tuple[str, List[str], int]] = []
    for label, desc, extra in items:
        clean_lbl = (label.split("|", 1)[-1].strip() if "|" in label else label).upper()[:28]
        body_txt = f"{desc} {extra}".strip() if extra else desc
        lines = _wrap(d, body_txt, f_desc, body_w)[:2]
        content_h = (lbl_gap if clean_lbl else 0) + len(lines) * lh
        ch = max(min_h, content_h + pad_y * 2)
        measured.append((clean_lbl, lines, ch))
    return measured


# ==============================================================================
# ARCHETYPE 1: AUTO-HEIGHT SNUG PORTRAIT BRIEF (Zero Dead Space!)
# ==============================================================================
def render_portrait_brief(
    post: dict,
    output_path: pathlib.Path,
    slot_num: int = 1,
    total_slots: int = 3,
    handle: str = "@aiwithaftab",
) -> pathlib.Path:
    dm = _scratch_draw()
    t1 = to_ascii_clean(post.get("title", "")).upper()
    t2 = to_ascii_clean(post.get("highlight", "")).upper()
    sub = to_ascii_clean(post.get("subtitle", ""))
    items = _normalize_items(post)[:4]

    # Hero cutout: 420px (38.9% of min 1080px canvas height — satisfies 38-45% rule!)
    hero_h = 420
    hero_y = 12
    pill_y1, pill_h = 316, 52

    f_t1 = _fit(dm, t1, _archivo, 58, 36, CONTENT_W)
    f_t2 = _fit(dm, t2, _archivo, 48, 30, CONTENT_W)
    f_sub = _inter(23, weight="Medium")
    sub_lines = _wrap(dm, sub, f_sub, CONTENT_W - 16)[:2]

    hy_start = pill_y1 + pill_h + 14
    hy_end = hy_start + _text_size(dm, t1, f_t1)[1] + 10 + _text_size(dm, t2, f_t2)[1] + 14 + len(sub_lines) * 30

    chip_sz = 46
    body_w = (WIDTH - PAD_RIGHT - 24) - (PAD_LEFT + 24 + chip_sz + 18)
    f_lbl = _archivo(24)
    f_desc = _inter(25, weight="Medium")
    measured = _measure_card_block(dm, items, body_w, f_lbl, f_desc, lh=32, lbl_gap=30, pad_y=20, min_h=96)

    gap = 14
    area_top = hy_end + 18
    stack_h = sum(m[2] for m in measured) + gap * max(0, len(measured) - 1)
    natural_h = area_top + stack_h + 18 + FOOTER_H + PAD_BOTTOM
    canvas_h = max(MIN_HEIGHT, natural_h)
    extra_per_card = (canvas_h - natural_h) // max(len(measured), 1)
    if extra_per_card > 0:
        measured = [(lbl, lns, ch + extra_per_card) for lbl, lns, ch in measured]
        stack_h = sum(m[2] for m in measured) + gap * max(0, len(measured) - 1)
    div_y = canvas_h - PAD_BOTTOM - FOOTER_H

    canvas = _build_obsidian_canvas(canvas_h)
    ImageDraw.Draw(canvas).rectangle((0, 0, WIDTH, 6), fill=ACCENT_CYAN)

    # Large rotating cutout/transparent-edge hero: 420px (38.9% of min 1080px height)
    avatar_spec = _pick_avatar_spec(post, slot_num=slot_num)
    hero = _load_hero_cutout(target_h=hero_h, side_fade_ratio=0.16, bottom_start_ratio=0.60, avatar_spec=avatar_spec)
    hero_x = (WIDTH - hero.width) // 2
    cx = hero_x + hero.width // 2

    canvas = Image.alpha_composite(canvas, _radial_glow_layer(WIDTH, canvas_h, cx - 84, hero_y + 146, 175, (*RIM_CYAN, 74)))
    canvas = Image.alpha_composite(canvas, _radial_glow_layer(WIDTH, canvas_h, cx + 88, hero_y + 154, 168, (*RIM_GOLD, 62)))
    canvas.alpha_composite(hero, (hero_x, hero_y))

    # Compact chest pill (never covers face)
    p_name = "AFTAB HUSSAIN"
    p_role = "AI AGENT | AUTOMATION | CONSULTANT"
    f_pname = _archivo(16)
    f_prole = _mono(11, bold=True)
    nw, _ = _text_size(dm, p_name, f_pname)
    rw, _ = _text_size(dm, p_role, f_prole)
    pill_w = max(nw, rw) + 46
    pill_x1 = (WIDTH - pill_w) // 2

    pill_layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    pd = ImageDraw.Draw(pill_layer)
    pd.rounded_rectangle((pill_x1, pill_y1 + 4, pill_x1 + pill_w, pill_y1 + pill_h + 4), radius=24, fill=(0, 0, 0, 140))
    pd.rounded_rectangle((pill_x1, pill_y1, pill_x1 + pill_w, pill_y1 + pill_h), radius=24, fill=(6, 9, 14, 236), outline=(56, 189, 248, 165), width=2)
    canvas.alpha_composite(pill_layer)

    d = ImageDraw.Draw(canvas)
    d.text(((WIDTH - nw) // 2, pill_y1 + 8), p_name, font=f_pname, fill=TEXT_WHITE)
    d.text(((WIDTH - rw) // 2, pill_y1 + 28), p_role, font=f_prole, fill=RIM_GOLD)

    hy = hy_start
    tw1, _ = _text_size(d, t1, f_t1)
    d.text(((WIDTH - tw1) // 2, hy), t1, font=f_t1, fill=TEXT_WHITE)
    hy += _text_size(d, t1, f_t1)[1] + 10

    tw2, _ = _text_size(d, t2, f_t2)
    _draw_glow_text(canvas, ((WIDTH - tw2) // 2, hy), t2, f_t2, ACCENT_CYAN, (41, 197, 230, 72))
    hy += _text_size(d, t2, f_t2)[1] + 14

    d = ImageDraw.Draw(canvas)
    for ln in sub_lines:
        lw, _ = _text_size(d, ln, f_sub)
        d.text(((WIDTH - lw) // 2, hy), ln, font=f_sub, fill=TEXT_BODY)
        hy += 28

    # Snug cards (exact height wrapped around text — zero dead air!)
    cy = area_top
    for idx, (clean_lbl, lines, ch) in enumerate(measured, start=1):
        is_featured = idx == 1
        _make_card_with_shadow(canvas, (PAD_LEFT, cy, WIDTH - PAD_RIGHT, cy + ch), radius=16, fill_rgb=SURFACE_CARD, border_rgba=BORDER_GOLD if is_featured else BORDER_CYAN, border_w=2)

        chip = _make_gradient_chip(chip_sz, radius=11, yellow=is_featured)
        chip_x = PAD_LEFT + 22
        chip_y = cy + (ch - chip_sz) // 2
        canvas.alpha_composite(chip, (chip_x, chip_y))

        d = ImageDraw.Draw(canvas)
        nt = f"0{idx}"
        f_nt = _mono(18, bold=True)
        nwc, nhc = _text_size(d, nt, f_nt)
        d.text((chip_x + (chip_sz - nwc) // 2, chip_y + (chip_sz - nhc) // 2 - 2), nt, font=f_nt, fill=BG_OBSIDIAN if is_featured else TEXT_WHITE)

        body_x = chip_x + chip_sz + 18
        block_h = (30 if clean_lbl else 0) + len(lines) * 32
        ty = cy + (ch - block_h) // 2 - 1
        if clean_lbl:
            d.text((body_x, ty), clean_lbl, font=f_lbl, fill=ACCENT_YELLOW if is_featured else ACCENT_CYAN)
            ty += 30
        for ln in lines:
            d.text((body_x, ty), ln, font=f_desc, fill=TEXT_BRIGHT)
            ty += 32
        cy += ch + gap

    _draw_footer_bar(canvas, div_y=div_y, cta_text=post.get("cta", "DM 'AUDIT' TO DISCUSS"), handle=handle)
    return _save_jpeg(canvas, output_path)


# ==============================================================================
# ARCHETYPE 2: AUTO-HEIGHT SNUG SAAS FRAMEWORK (Zero Dead Space!)
# ==============================================================================
def render_saas_framework(
    post: dict,
    output_path: pathlib.Path,
    slot_num: int = 1,
    total_slots: int = 3,
    handle: str = "@aiwithaftab",
) -> pathlib.Path:
    dm = _scratch_draw()
    left_max_w = 656
    t1 = to_ascii_clean(post.get("title", "")).upper()
    t2 = to_ascii_clean(post.get("highlight", "")).upper()
    sub = to_ascii_clean(post.get("subtitle", ""))
    items = _normalize_items(post)[:5]

    f_t1 = _fit(dm, t1, _archivo, 56, 34, left_max_w)
    f_t2 = _fit(dm, t2, _archivo, 46, 30, left_max_w)
    f_sub = _inter(22, weight="SemiBold")
    t1_lines = _wrap(dm, t1, f_t1, left_max_w)[:2]
    t2_lines = _wrap(dm, t2, f_t2, left_max_w)[:2]
    sub_lines = _wrap(dm, sub, f_sub, left_max_w)[:2]

    hy = PAD_TOP + 8 + len(t1_lines) * (f_t1.size + 6) + 4 + len(t2_lines) * (f_t2.size + 6) + 14 + 14 + len(sub_lines) * 30
    portrait_h = 264
    area_top = max(hy + 18, portrait_h + 8)

    chip_sz = 48
    cx1 = PAD_LEFT + 66
    cx2 = WIDTH - PAD_RIGHT
    body_w = (cx2 - 24) - (cx1 + 26)
    f_lbl = _archivo(26)
    f_desc = _inter(26, weight="Medium")
    measured = _measure_card_block(dm, items, body_w, f_lbl, f_desc, lh=34, lbl_gap=32, pad_y=24, min_h=106)

    gap = 14
    stack_h = sum(m[2] for m in measured) + gap * max(0, len(measured) - 1)
    natural_h = area_top + stack_h + 18 + FOOTER_H + PAD_BOTTOM
    canvas_h = max(MIN_HEIGHT, natural_h)
    extra_per_card = (canvas_h - natural_h) // max(len(measured), 1)
    if extra_per_card > 0:
        measured = [(lbl, lns, ch + extra_per_card) for lbl, lns, ch in measured]
        stack_h = sum(m[2] for m in measured) + gap * max(0, len(measured) - 1)
    div_y = canvas_h - PAD_BOTTOM - FOOTER_H

    canvas = _build_obsidian_canvas(canvas_h)
    ImageDraw.Draw(canvas).rectangle((0, 0, WIDTH, 6), fill=ACCENT_CYAN)

    # Prominent rotating portrait cutout on right — flush above Card 01!
    avatar_spec = _pick_avatar_spec(post, slot_num=slot_num)
    canvas = _composite_header_portrait(canvas, target_h=portrait_h, right_margin=12, top_y=8, avatar_spec=avatar_spec)

    d = ImageDraw.Draw(canvas)
    y = PAD_TOP + 6
    for ln in t1_lines:
        d.text((PAD_LEFT, y), ln, font=f_t1, fill=TEXT_WHITE)
        y += f_t1.size + 4
    y += 2
    for ln in t2_lines:
        _draw_glow_text(canvas, (PAD_LEFT, y), ln, f_t2, ACCENT_CYAN, (41, 197, 230, 72))
        y += f_t2.size + 4

    d = ImageDraw.Draw(canvas)
    y += 10
    d.rectangle((PAD_LEFT, y, PAD_LEFT + 112, y + 5), fill=ACCENT_CYAN)
    y += 14
    for ln in sub_lines:
        d.text((PAD_LEFT, y), ln, font=f_sub, fill=TEXT_BODY)
        y += 28

    # Connector rail strictly spanning first to last card centers
    rail_x = PAD_LEFT + 23
    first_cy = area_top + measured[0][2] // 2
    last_cy = area_top + stack_h - measured[-1][2] // 2
    if len(measured) > 1:
        rail_layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        ImageDraw.Draw(rail_layer).line([(rail_x, first_cy), (rail_x, last_cy)], fill=(41, 197, 230, 128), width=4)
        canvas.alpha_composite(rail_layer)

    cy = area_top
    for idx, (clean_lbl, lines, ch) in enumerate(measured, start=1):
        is_featured = idx == 1
        chip = _make_gradient_chip(chip_sz, radius=11, yellow=is_featured)
        canvas.alpha_composite(chip, (rail_x - chip_sz // 2, cy + (ch - chip_sz) // 2))

        d = ImageDraw.Draw(canvas)
        nt = f"{idx:02d}"
        f_nt = _mono(18, bold=True)
        nwc, nhc = _text_size(d, nt, f_nt)
        d.text((rail_x - nwc // 2, cy + (ch - nhc) // 2 - 2), nt, font=f_nt, fill=BG_OBSIDIAN if is_featured else TEXT_WHITE)

        _make_card_with_shadow(canvas, (cx1, cy, cx2, cy + ch), radius=16, fill_rgb=SURFACE_CARD, border_rgba=BORDER_GOLD if is_featured else BORDER_CYAN, border_w=2)

        d = ImageDraw.Draw(canvas)
        body_x = cx1 + 24
        block_h = (32 if clean_lbl else 0) + len(lines) * 34
        ty = cy + (ch - block_h) // 2 - 1
        if clean_lbl:
            d.text((body_x, ty), clean_lbl, font=f_lbl, fill=ACCENT_YELLOW if is_featured else TEXT_WHITE)
            ty += 32
        for ln in lines:
            d.text((body_x, ty), ln, font=f_desc, fill=TEXT_BODY)
            ty += 34
        cy += ch + gap

    _draw_footer_bar(canvas, div_y=div_y, cta_text=post.get("cta", ""), handle=handle)
    return _save_jpeg(canvas, output_path)


# ==============================================================================
# ARCHETYPE 3: AUTO-HEIGHT SNUG MODEL COMPARISON (Zero Dead Space!)
# ==============================================================================
def render_model_comparison(
    post: dict,
    output_path: pathlib.Path,
    slot_num: int = 1,
    total_slots: int = 3,
    handle: str = "@aiwithaftab",
) -> pathlib.Path:
    dm = _scratch_draw()
    left_max_w = 656
    t1 = to_ascii_clean(post.get("title", "")).upper()
    t2 = to_ascii_clean(post.get("highlight", "")).upper()
    sub = to_ascii_clean(post.get("subtitle", ""))
    items = _normalize_items(post)[:5]

    headers_raw = post.get("table_headers") or ("OPTION", "BEST FOR", "WATCHOUT")
    h1 = to_ascii_clean(headers_raw[0]).upper()[:16] if len(headers_raw) >= 1 else "OPTION"
    h2 = to_ascii_clean(headers_raw[1]).upper()[:20] if len(headers_raw) >= 2 else "BEST FOR"
    h3 = to_ascii_clean(headers_raw[2]).upper()[:20] if len(headers_raw) >= 3 else "WATCHOUT"

    f_t1 = _fit(dm, t1, _archivo, 56, 34, left_max_w)
    f_t2 = _fit(dm, t2, _archivo, 46, 30, left_max_w)
    f_sub = _inter(22, weight="SemiBold")
    t1_lines = _wrap(dm, t1, f_t1, left_max_w)[:2]
    t2_lines = _wrap(dm, t2, f_t2, left_max_w)[:2]
    sub_lines = _wrap(dm, sub, f_sub, left_max_w)[:2]

    hy = PAD_TOP + 8 + len(t1_lines) * (f_t1.size + 6) + 4 + len(t2_lines) * (f_t2.size + 6) + 14 + 14 + len(sub_lines) * 30
    portrait_h = 264
    tbl_y1 = max(hy + 18, portrait_h + 8)
    tbl_x1, tbl_x2 = PAD_LEFT, WIDTH - PAD_RIGHT
    hdr_h = 54

    col1_x = tbl_x1 + 22
    col1_w = 216
    col2_x = col1_x + col1_w + 18
    col2_w = 344
    col3_x = col2_x + col2_w + 18
    col3_w = tbl_x2 - col3_x - 20

    f_c2 = _inter(22, weight="Bold")
    f_c3 = _inter(21, weight="Medium")
    lh2, lh3 = 28, 27

    row_specs = []
    for c1, c2, c3 in items:
        raw_c1 = c1.split("|", 1)[-1].strip() if "|" in c1 else c1
        c1_disp = (raw_c1 or "ITEM").upper()[:18]
        l2 = _wrap(dm, c2, f_c2, col2_w)[:2]
        l3 = _wrap(dm, c3 or "Test on real work", f_c3, col3_w)[:2]
        rh_needed = max(46, len(l2) * lh2, len(l3) * lh3) + 38
        row_specs.append((c1_disp, l2, l3, rh_needed))

    tbl_h = hdr_h + sum(r[3] for r in row_specs)
    natural_h = tbl_y1 + tbl_h + 18 + FOOTER_H + PAD_BOTTOM
    canvas_h = max(MIN_HEIGHT, natural_h)
    extra_per_row = (canvas_h - natural_h) // max(len(row_specs), 1)
    if extra_per_row > 0:
        row_specs = [(c1, l2, l3, rh + extra_per_row) for c1, l2, l3, rh in row_specs]
        tbl_h = hdr_h + sum(r[3] for r in row_specs)
    div_y = canvas_h - PAD_BOTTOM - FOOTER_H
    tbl_y2 = tbl_y1 + tbl_h

    canvas = _build_obsidian_canvas(canvas_h)
    ImageDraw.Draw(canvas).rectangle((0, 0, WIDTH, 6), fill=ACCENT_YELLOW)

    # Prominent rotating portrait cutout on right — flush above table!
    avatar_spec = _pick_avatar_spec(post, slot_num=slot_num)
    canvas = _composite_header_portrait(canvas, target_h=portrait_h, right_margin=12, top_y=8, avatar_spec=avatar_spec)

    d = ImageDraw.Draw(canvas)
    y = PAD_TOP + 6
    for ln in t1_lines:
        d.text((PAD_LEFT, y), ln, font=f_t1, fill=TEXT_WHITE)
        y += f_t1.size + 4
    y += 2
    for ln in t2_lines:
        _draw_glow_text(canvas, (PAD_LEFT, y), ln, f_t2, ACCENT_YELLOW, (249, 223, 80, 62))
        y += f_t2.size + 4

    d = ImageDraw.Draw(canvas)
    y += 10
    d.rectangle((PAD_LEFT, y, PAD_LEFT + 112, y + 5), fill=ACCENT_YELLOW)
    y += 14
    for ln in sub_lines:
        d.text((PAD_LEFT, y), ln, font=f_sub, fill=TEXT_BODY)
        y += 28

    _make_card_with_shadow(canvas, (tbl_x1, tbl_y1, tbl_x2, tbl_y2), radius=16, fill_rgb=SURFACE_CARD, border_rgba=BORDER_CYAN, border_w=2)

    hdr_layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    hd = ImageDraw.Draw(hdr_layer)
    hd.rounded_rectangle((tbl_x1 + 2, tbl_y1 + 2, tbl_x2 - 2, tbl_y1 + hdr_h), radius=14, fill=(*SURFACE_CODE, 255))
    hd.rectangle((tbl_x1 + 2, tbl_y1 + hdr_h - 14, tbl_x2 - 2, tbl_y1 + hdr_h), fill=(*SURFACE_CODE, 255))
    hd.line([(tbl_x1 + 2, tbl_y1 + hdr_h), (tbl_x2 - 2, tbl_y1 + hdr_h)], fill=BORDER_CYAN, width=2)
    canvas.alpha_composite(hdr_layer)

    d = ImageDraw.Draw(canvas)
    f_hdr = _mono(16, bold=True)
    d.text((col1_x, tbl_y1 + 16), h1, font=f_hdr, fill=ACCENT_YELLOW)
    d.text((col2_x, tbl_y1 + 16), h2, font=f_hdr, fill=ACCENT_CYAN)
    d.text((col3_x, tbl_y1 + 16), h3, font=f_hdr, fill=TEXT_WHITE)

    ry = tbl_y1 + hdr_h
    for idx, (c1_disp, l2, l3, rh) in enumerate(row_specs):
        if idx > 0:
            row_div = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
            ImageDraw.Draw(row_div).line([(tbl_x1 + 18, ry), (tbl_x2 - 18, ry)], fill=DIVIDER_SUBTLE, width=1)
            canvas.alpha_composite(row_div)

        d = ImageDraw.Draw(canvas)
        f_c1 = _fit(d, c1_disp, _archivo, 19, 13, col1_w - 24)
        c1w, c1h = _text_size(d, c1_disp, f_c1)
        pill_h = 42
        py = ry + (rh - pill_h) // 2

        pill_layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        pd = ImageDraw.Draw(pill_layer)
        if idx == 0:
            pd.rounded_rectangle((col1_x, py, col1_x + min(col1_w, c1w + 26), py + pill_h), radius=9, fill=(*ACCENT_YELLOW, 255))
            txt_c1 = BG_OBSIDIAN
        else:
            pd.rounded_rectangle(
                (col1_x, py, col1_x + min(col1_w, c1w + 26), py + pill_h),
                radius=9,
                fill=(14, 158, 248, 42),
                outline=(41, 197, 230, 180),
                width=2,
            )
            txt_c1 = TEXT_WHITE
        canvas.alpha_composite(pill_layer)
        d = ImageDraw.Draw(canvas)
        d.text((col1_x + 13, py + (pill_h - c1h) // 2 - 2), c1_disp, font=f_c1, fill=txt_c1)

        y2 = ry + (rh - len(l2) * lh2) // 2 - 1
        for ln in l2:
            d.text((col2_x, y2), ln, font=f_c2, fill=TEXT_WHITE)
            y2 += lh2

        y3 = ry + (rh - len(l3) * lh3) // 2 - 1
        for ln in l3:
            d.text((col3_x, y3), ln, font=f_c3, fill=TEXT_BODY)
            y3 += lh3
        ry += rh

    _draw_footer_bar(canvas, div_y=div_y, cta_text=post.get("cta", ""), handle=handle)
    return _save_jpeg(canvas, output_path)


def render_linkedin_card(
    post: dict,
    output_path: pathlib.Path,
    slot_num: int = 1,
    total_slots: int = 3,
    handle: str = "@aiwithaftab",
) -> pathlib.Path:
    """Dispatch executive LinkedIn post to the matching auto-height snug card."""
    style = post.get("card_style", "portrait_brief")
    if style == "saas_framework":
        return render_saas_framework(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    if style == "model_comparison":
        return render_model_comparison(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    return render_portrait_brief(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
