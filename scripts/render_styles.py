"""
Distinct branded FB & IG renderers (1080x1080..1350 sRGB JPEG) for @aiwithaftab:
  - founder_portrait   : Deep navy/obsidian authority card with Aftab's large transparent
                         faded cutout (22% shoulder-side fade + cyan/gold rim glow + chest pill)
  - breaking_news_text : Clean editorial white-paper AI NEWS BRIEF card with clean circular
                         headshot on white background (paired with native FB text post)
  - dark_grid_tech     : Canonical STYLE_GUIDE.md obsidian #050507 grid + cyan/gold cards
  - split_editorial    : Warm cream paper-grid (#F7F6F2) + #D96B43 coral (NO photo)
  - modern_guide       : Clean white/navy/blue SaaS guide card (NO photo / NO mascot)

Layout & branding rules:
  - Width 1080px, height auto-expands content-snug inside [1080, 1350] (Instagram 4:5..1:1 safe!)
  - Tight balanced spacing: top 30px, sides 48px, bottom 24px, footer 66px, card gap 14px
  - Zero eyebrow pills, zero slot counters, zero boxed footer slogans, zero Contra refs
  - Official 1:1 circular logo avatar (#0A0E11 bg, #0E9EF8 ring) + "AI Agent, Automation & Consultant"
  - Pure Pillow (zero numpy/cv2 required on GitHub Actions)
"""

from __future__ import annotations

import pathlib
from typing import List, Tuple

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
LOGO_PATH = ASSETS_DIR / "ai_with_aftab_logo.png"
PORTRAIT_PATH = ASSETS_DIR / "aftab_portrait.jpg"
CUTOUT_PATH = ASSETS_DIR / "aftab_portrait_cutout.png"

WIDTH = 1080
MIN_HEIGHT = 1080
MAX_HEIGHT = 1350  # Strict Instagram Graph API 4:5 aspect-ratio ceiling (0.8)
PAD_TOP = 30
PAD_RIGHT = 48
PAD_BOTTOM = 24
PAD_LEFT = 48
CONTENT_W = WIDTH - PAD_LEFT - PAD_RIGHT
FOOTER_H = 66
CARD_GAP = 14

# Canonical STYLE_GUIDE.md tokens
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
TEXT_WHITE = (255, 255, 255)
TEXT_BODY = (203, 213, 225)
TEXT_BRIGHT = (226, 232, 240)
TEXT_MUTED = (148, 163, 184)
BORDER_CYAN = (41, 197, 230, 87)     # rgba(41,197,230,0.34)
BORDER_GOLD = (229, 184, 42, 255)    # #E5B82A
DIVIDER_DARK = (255, 255, 255, 26)   # rgba(255,255,255,0.10)

EXPERTISE_LABEL = "AI Agent, Automation & Consultant"
ROLE_PILL_TEXT = "AI AGENT | AUTOMATION | CONSULTANT"


def _font(name: str, size: int, variation: str | None = None) -> ImageFont.FreeTypeFont:
    p = FONTS_DIR / name
    if p.exists():
        f = ImageFont.truetype(str(p), size=size)
        if variation and hasattr(f, "set_variation_by_name"):
            try:
                f.set_variation_by_name(variation)
            except Exception:
                pass
        return f
    for alt in ("ArchivoBlack-Regular.ttf", "Poppins-Black.ttf", "Poppins-Bold.ttf", "JetBrainsMono-Bold.ttf"):
        ap = FONTS_DIR / alt
        if ap.exists():
            return ImageFont.truetype(str(ap), size=size)
    return ImageFont.load_default()  # type: ignore[return-value]


def _inter(size: int, weight: str = "Medium") -> ImageFont.FreeTypeFont:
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
    b = draw.textbbox((0, 0), text, font=font)
    return b[2] - b[0], b[3] - b[1]


def _fit(draw: ImageDraw.ImageDraw, text: str, font_name: str, start: int, minimum: int, max_w: int) -> ImageFont.FreeTypeFont:
    s = start
    while s >= minimum:
        f = _font(font_name, s)
        if _text_size(draw, text, f)[0] <= max_w:
            return f
        s -= 2
    return _font(font_name, minimum)


def _fit_factory(draw: ImageDraw.ImageDraw, text: str, factory, start: int, minimum: int, max_w: int) -> ImageFont.FreeTypeFont:
    s = start
    while s >= minimum:
        f = factory(s)
        if _text_size(draw, text, f)[0] <= max_w:
            return f
        s -= 2
    return factory(minimum)


def _wrap(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int) -> List[str]:
    words = text.split()
    if not words:
        return []
    out: List[str] = []
    cur = words[0]
    for w in words[1:]:
        cand = f"{cur} {w}"
        if _text_size(draw, cand, font)[0] <= max_w:
            cur = cand
        else:
            out.append(cur)
            cur = w
    out.append(cur)
    return out


def _normalize_items(post: dict) -> List[Tuple[str, str]]:
    out: List[Tuple[str, str]] = []
    for raw in post.get("items", []):
        if isinstance(raw, (list, tuple)) and len(raw) >= 2:
            out.append((str(raw[0]).strip(), str(raw[1]).strip()))
        else:
            s = str(raw).strip()
            if ":" in s and len(s.split(":", 1)[0]) <= 24:
                left, right = s.split(":", 1)
                out.append((left.strip(), right.strip()))
            else:
                out.append(("", s))
    return out


def _save_jpg(canvas: Image.Image, output_path: pathlib.Path) -> pathlib.Path:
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
    g1 = _radial_glow_layer(WIDTH, height, WIDTH * 0.16, height * 0.12, WIDTH * 0.42, (*ACCENT_BLUE, 46))
    g2 = _radial_glow_layer(WIDTH, height, WIDTH * 0.86, height * 0.88, WIDTH * 0.40, (*ACCENT_CYAN, 36))
    g3 = _radial_glow_layer(WIDTH, height, WIDTH * 0.84, height * 0.16, WIDTH * 0.32, (*ACCENT_GOLD, 22))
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
    shadow_rgba: Tuple[int, int, int, int] = (0, 0, 0, 96),
) -> None:
    x1, y1, x2, y2 = box
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((x1, y1 + 6, x2, y2 + 6), radius=radius, fill=shadow_rgba)
    sh = sh.filter(ImageFilter.GaussianBlur(radius=9))
    canvas.alpha_composite(sh)

    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle(
        (x1, y1, x2, y2), radius=radius, fill=(*fill_rgb, 252), outline=border_rgba, width=border_w
    )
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


def _circular_portrait(size: int, border_col: Tuple[int, int, int] = (18, 78, 184), border_w: int = 3) -> Image.Image:
    total = size + border_w * 2
    out = Image.new("RGBA", (total, total), (0, 0, 0, 0))
    od = ImageDraw.Draw(out)
    od.ellipse((0, 0, total - 1, total - 1), fill=(*border_col, 255))
    if PORTRAIT_PATH.exists():
        im = Image.open(PORTRAIT_PATH).convert("RGB")
        w, h = im.size
        side = min(w, h)
        left = (w - side) // 2
        top = max(0, (h - side) // 4)
        crop = im.crop((left, top, left + side, top + side)).resize((size, size), Image.Resampling.LANCZOS)
        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
        out.paste(crop.convert("RGBA"), (border_w, border_w), mask)
    return out


def _load_hero_cutout(target_h: int = 420, side_fade_ratio: float = 0.22, bottom_start_ratio: float = 0.65) -> Image.Image:
    """Load Aftab's transparent cutout with smooth 22% shoulder-side + lower fade (pure Pillow)."""
    if CUTOUT_PATH.exists():
        src = Image.open(CUTOUT_PATH).convert("RGBA")
    elif PORTRAIT_PATH.exists():
        base = Image.open(PORTRAIT_PATH).convert("RGB")
        w0, h0 = base.size
        oval = Image.new("L", (w0, h0), 0)
        ImageDraw.Draw(oval).ellipse((int(w0 * 0.06), int(h0 * 0.02), int(w0 * 0.94), int(h0 * 1.12)), fill=255)
        oval = oval.filter(ImageFilter.GaussianBlur(radius=38))
        src = base.convert("RGBA")
        src.putalpha(oval)
    else:
        return Image.new("RGBA", (1, 1), (0, 0, 0, 0))

    scale = target_h / max(src.height, 1)
    tw = max(1, int(src.width * scale))
    resized = src.resize((tw, target_h), Image.Resampling.LANCZOS)

    fade = Image.new("L", (tw, target_h), 255)
    fd = ImageDraw.Draw(fade)
    side_fade = max(1, int(tw * side_fade_ratio))
    for x in range(side_fade):
        t = (x / side_fade) ** 1.45
        val = int(255 * t)
        fd.line([(x, 0), (x, target_h)], fill=val)
        fd.line([(tw - 1 - x, 0), (tw - 1 - x, target_h)], fill=val)

    bottom_start = int(target_h * bottom_start_ratio)
    span = max(target_h - bottom_start, 1)
    bottom_ramp = Image.new("L", (tw, target_h), 255)
    bd = ImageDraw.Draw(bottom_ramp)
    for y in range(bottom_start, target_h):
        t = (y - bottom_start) / span
        val = int(255 * (1.0 - (t ** 1.3)))
        bd.line([(0, y), (tw, y)], fill=val)

    alpha = resized.getchannel("A")
    out = resized.copy()
    out.putalpha(ImageChops.multiply(alpha, ImageChops.multiply(fade, bottom_ramp)))
    return out


def _draw_footer_bar(
    canvas: Image.Image,
    div_y: int,
    handle: str = "@aiwithaftab",
    dark: bool = True,
    cta_text: str = "",
    avatar_override: Image.Image | None = None,
    right_accent: Tuple[int, int, int] | None = None,
) -> None:
    """Clean, unboxed footer with official 1:1 logo avatar (or circular headshot on white news card)."""
    div_layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    div_col = DIVIDER_DARK if dark else (15, 23, 42, 42)
    ImageDraw.Draw(div_layer).line([(PAD_LEFT, div_y), (WIDTH - PAD_RIGHT, div_y)], fill=div_col, width=1)
    canvas.alpha_composite(div_layer)

    av = avatar_override if avatar_override is not None else _circular_logo_avatar(44, ring_rgb=ACCENT_BLUE, ring_w=2)
    ay = div_y + (FOOTER_H - av.height) // 2 + 2
    canvas.alpha_composite(av, (PAD_LEFT, ay))

    d = ImageDraw.Draw(canvas)
    tx = PAD_LEFT + av.width + 14
    name_col = TEXT_WHITE if dark else (15, 23, 42)
    sub_col = TEXT_MUTED if dark else (71, 85, 105)
    d.text((tx, ay + 1), "Aftab Hussain", font=_archivo(21), fill=name_col)
    d.text((tx, ay + 25), EXPERTISE_LABEL, font=_mono(14, bold=False), fill=sub_col)

    raw_cta = str(cta_text).strip().upper()
    if raw_cta.startswith("DM "):
        right_txt = raw_cta.split("|", 1)[0].strip()[:32]
        r_col = right_accent or (ACCENT_YELLOW if dark else (18, 78, 184))
    else:
        right_txt = handle
        r_col = right_accent or (ACCENT_CYAN if dark else (18, 78, 184))
    f_r = _mono(16, bold=True)
    rw, rh = _text_size(d, right_txt, f_r)
    d.text((WIDTH - PAD_RIGHT - rw, ay + (av.height - rh) // 2 - 1), right_txt, font=f_r, fill=r_col)


def _measure_card_block(
    d: ImageDraw.ImageDraw,
    items: List[Tuple[str, str]],
    body_w: int,
    f_desc: ImageFont.FreeTypeFont,
    lh: int,
    lbl_gap: int = 28,
    pad_y: int = 20,
    min_h: int = 86,
    max_lines: int = 2,
) -> List[Tuple[str, List[str], int]]:
    measured: List[Tuple[str, List[str], int]] = []
    for label, desc in items:
        clean_lbl = label.upper()[:28] if label else ""
        lines = _wrap(d, desc, f_desc, body_w)[:max_lines]
        content_h = (lbl_gap if clean_lbl else 0) + len(lines) * lh
        ch = max(min_h, content_h + pad_y * 2)
        measured.append((clean_lbl, lines, ch))
    return measured


def _fit_cards_to_canvas(
    measured: List[Tuple[str, List[str], int]],
    area_top: int,
    gap: int,
) -> Tuple[int, List[Tuple[str, List[str], int]], int]:
    """Clamp canvas height strictly to [1080, 1350] with zero dead bands and zero clipping."""
    n = max(1, len(measured))
    stack_h = sum(m[2] for m in measured) + gap * max(0, n - 1)
    natural_h = area_top + stack_h + 18 + FOOTER_H + PAD_BOTTOM

    if natural_h <= MAX_HEIGHT:
        canvas_h = max(MIN_HEIGHT, natural_h)
        extra = (canvas_h - natural_h) // n
        if extra > 0:
            measured = [(lbl, lns, ch + extra) for lbl, lns, ch in measured]
    else:
        canvas_h = MAX_HEIGHT
        avail = canvas_h - PAD_BOTTOM - FOOTER_H - 18 - area_top - gap * max(0, n - 1)
        target_each = max(68, avail // n)
        measured = [(lbl, lns, min(ch, target_each)) for lbl, lns, ch in measured]

    # Recompute exact gap if we had minor slack after integer division
    used_h = sum(m[2] for m in measured)
    avail_total = (canvas_h - PAD_BOTTOM - FOOTER_H - 18) - area_top
    if n > 1 and avail_total > used_h:
        gap = min(22, (avail_total - used_h) // (n - 1))
    return canvas_h, measured, gap


# ==============================================================================
# STYLE 1: FOUNDER PORTRAIT (Large transparent cutout + rim glow + chest pill!)
# ==============================================================================
def render_founder_portrait(
    post: dict,
    output_path: pathlib.Path,
    slot_num: int = 1,
    total_slots: int = 15,
    handle: str = "@aiwithaftab",
) -> pathlib.Path:
    dm = _scratch_draw()
    t1 = str(post.get("title", "")).upper().strip()
    t2 = str(post.get("highlight", "")).upper().strip()
    sub = str(post.get("subtitle", "")).strip()
    items = _normalize_items(post)[:4]

    hero_h = 420
    hero_y = 12
    pill_y1, pill_h = 316, 52

    f_t1 = _fit_factory(dm, t1, _archivo, 58, 36, CONTENT_W)
    f_t2 = _fit_factory(dm, t2, _archivo, 48, 30, CONTENT_W)
    f_sub = _inter(23, weight="Medium")
    sub_lines = _wrap(dm, sub, f_sub, CONTENT_W - 16)[:2]

    hy_start = pill_y1 + pill_h + 14
    hy_end = hy_start + _text_size(dm, t1, f_t1)[1] + 10 + _text_size(dm, t2, f_t2)[1] + 12 + len(sub_lines) * 29

    chip_sz = 46
    body_w = (WIDTH - PAD_RIGHT - 24) - (PAD_LEFT + 22 + chip_sz + 18)
    f_lbl = _archivo(23)
    f_desc = _inter(24, weight="Medium")
    measured = _measure_card_block(dm, items, body_w, f_desc, lh=31, lbl_gap=29, pad_y=20, min_h=92)

    area_top = hy_end + 18
    canvas_h, measured, gap = _fit_cards_to_canvas(measured, area_top, CARD_GAP)
    div_y = canvas_h - PAD_BOTTOM - FOOTER_H

    # Deep royal-navy authority gradient (visually distinct from pure obsidian dark_grid_tech)
    canvas = Image.new("RGBA", (WIDTH, canvas_h), (8, 22, 54, 255))
    grad = Image.new("RGBA", (WIDTH, canvas_h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(canvas_h):
        t = y / max(1, canvas_h - 1)
        r = int(10 * (1 - t) + 5 * t)
        g = int(38 * (1 - t) + 10 * t)
        b = int(98 * (1 - t) + 24 * t)
        gd.line([(0, y), (WIDTH, y)], fill=(r, g, b, 255))
    canvas = Image.alpha_composite(canvas, grad)

    grid = Image.new("RGBA", (WIDTH, canvas_h), (0, 0, 0, 0))
    gld = ImageDraw.Draw(grid)
    for x in range(0, WIDTH, 64):
        gld.line([(x, 0), (x, canvas_h)], fill=(255, 255, 255, 10), width=1)
    for y in range(0, canvas_h, 64):
        gld.line([(0, y), (WIDTH, y)], fill=(255, 255, 255, 10), width=1)
    canvas = Image.alpha_composite(canvas, grid)

    ImageDraw.Draw(canvas).rectangle((0, 0, WIDTH, 6), fill=ACCENT_CYAN)

    # Large transparent cutout with 22% shoulder-side fade + cyan/gold rim glow
    hero = _load_hero_cutout(target_h=hero_h, side_fade_ratio=0.22, bottom_start_ratio=0.58)
    hero_x = (WIDTH - hero.width) // 2
    cx = hero_x + hero.width // 2

    canvas = Image.alpha_composite(canvas, _radial_glow_layer(WIDTH, canvas_h, cx - 84, hero_y + 146, 175, (*RIM_CYAN, 78)))
    canvas = Image.alpha_composite(canvas, _radial_glow_layer(WIDTH, canvas_h, cx + 88, hero_y + 154, 168, (*RIM_GOLD, 64)))
    canvas.alpha_composite(hero, (hero_x, hero_y))

    # Compact dark chest pill (never covers face)
    p_name = "AFTAB HUSSAIN"
    f_pname = _archivo(16)
    f_prole = _mono(11, bold=True)
    nw, _ = _text_size(dm, p_name, f_pname)
    rw, _ = _text_size(dm, ROLE_PILL_TEXT, f_prole)
    pill_w = max(nw, rw) + 46
    pill_x1 = (WIDTH - pill_w) // 2

    pill_layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    pd = ImageDraw.Draw(pill_layer)
    pd.rounded_rectangle((pill_x1, pill_y1 + 4, pill_x1 + pill_w, pill_y1 + pill_h + 4), radius=24, fill=(0, 0, 0, 140))
    pd.rounded_rectangle((pill_x1, pill_y1, pill_x1 + pill_w, pill_y1 + pill_h), radius=24, fill=(6, 9, 14, 238), outline=(56, 189, 248, 170), width=2)
    canvas.alpha_composite(pill_layer)

    d = ImageDraw.Draw(canvas)
    d.text(((WIDTH - nw) // 2, pill_y1 + 8), p_name, font=f_pname, fill=TEXT_WHITE)
    d.text(((WIDTH - rw) // 2, pill_y1 + 28), ROLE_PILL_TEXT, font=f_prole, fill=RIM_GOLD)

    hy = hy_start
    tw1, th1 = _text_size(d, t1, f_t1)
    d.text(((WIDTH - tw1) // 2, hy), t1, font=f_t1, fill=TEXT_WHITE)
    hy += th1 + 10

    tw2, th2 = _text_size(d, t2, f_t2)
    _draw_glow_text(canvas, ((WIDTH - tw2) // 2, hy), t2, f_t2, ACCENT_YELLOW, (249, 223, 80, 62))
    hy += th2 + 12

    d = ImageDraw.Draw(canvas)
    for ln in sub_lines:
        lw, _ = _text_size(d, ln, f_sub)
        d.text(((WIDTH - lw) // 2, hy), ln, font=f_sub, fill=TEXT_BODY)
        hy += 29

    cy = area_top
    for idx, (clean_lbl, lines, ch) in enumerate(measured, start=1):
        is_feat = idx == 1
        _make_card_with_shadow(
            canvas,
            (PAD_LEFT, cy, WIDTH - PAD_RIGHT, cy + ch),
            radius=16,
            fill_rgb=SURFACE_CARD,
            border_rgba=BORDER_GOLD if is_feat else BORDER_CYAN,
            border_w=2,
        )
        chip = _make_gradient_chip(chip_sz, radius=11, yellow=is_feat)
        chip_x = PAD_LEFT + 22
        chip_y = cy + (ch - chip_sz) // 2
        canvas.alpha_composite(chip, (chip_x, chip_y))

        d = ImageDraw.Draw(canvas)
        nt = f"0{idx}"
        f_nt = _mono(18, bold=True)
        nwc, nhc = _text_size(d, nt, f_nt)
        d.text((chip_x + (chip_sz - nwc) // 2, chip_y + (chip_sz - nhc) // 2 - 2), nt, font=f_nt, fill=BG_OBSIDIAN if is_feat else TEXT_WHITE)

        body_x = chip_x + chip_sz + 18
        block_h = (29 if clean_lbl else 0) + len(lines) * 31
        ty = cy + (ch - block_h) // 2 - 1
        if clean_lbl:
            d.text((body_x, ty), clean_lbl, font=f_lbl, fill=ACCENT_YELLOW if is_feat else ACCENT_CYAN)
            ty += 29
        for ln in lines:
            d.text((body_x, ty), ln, font=f_desc, fill=TEXT_BRIGHT)
            ty += 31
        cy += ch + gap

    _draw_footer_bar(canvas, div_y=div_y, handle=handle, dark=True, cta_text=str(post.get("cta", "")))
    return _save_jpg(canvas, output_path)


# ==============================================================================
# STYLE 2: BREAKING AI NEWS CARD (White paper + CLEAN circular headshot only!)
# ==============================================================================
def render_breaking_news_card(
    post: dict,
    output_path: pathlib.Path,
    slot_num: int = 1,
    total_slots: int = 15,
    handle: str = "@aiwithaftab",
) -> pathlib.Path:
    dm = _scratch_draw()
    red = (200, 24, 48)
    ink = (15, 23, 42)
    slate = (71, 85, 105)
    blue = (18, 78, 184)

    source = str(post.get("news_source", "AI NEWS")).upper()
    t1 = str(post.get("title", "")).upper().strip()
    hl = str(post.get("highlight", "")).upper().strip()
    sub = str(post.get("subtitle", "")).strip()
    items = _normalize_items(post)[:3]

    f_live = _mono(18, bold=True)
    f_t1 = _fit(dm, t1, "ArchivoBlack-Regular.ttf", 62, 36, CONTENT_W)
    t_lines = _wrap(dm, t1, f_t1, CONTENT_W)[:2]
    f_hl = _fit(dm, hl, "ArchivoBlack-Regular.ttf", 38, 24, CONTENT_W - 36)
    hb = dm.textbbox((0, 0), hl, font=f_hl)
    hl_h = (hb[3] - hb[1]) + 22
    f_sub = _inter(24, weight="SemiBold")
    sub_lines = _wrap(dm, sub, f_sub, CONTENT_W)[:3]

    y = PAD_TOP + 12 + 30 + 16  # masthead + rule
    y += len(t_lines) * (f_t1.size + 6) + 12
    y += hl_h + 18
    y += len(sub_lines) * 32 + 22
    area_top = y

    body_w = CONTENT_W - 122
    f_desc = _inter(28, weight="SemiBold")
    measured = _measure_card_block(dm, items, body_w, f_desc, lh=36, lbl_gap=28, pad_y=24, min_h=106, max_lines=3)
    canvas_h, measured, gap = _fit_cards_to_canvas(measured, area_top, CARD_GAP)
    div_y = canvas_h - PAD_BOTTOM - FOOTER_H

    canvas = Image.new("RGBA", (WIDTH, canvas_h), (248, 250, 252, 255))
    d = ImageDraw.Draw(canvas)
    d.rectangle((0, 0, WIDTH, 8), fill=red)

    # Editorial news masthead (not a prompt pill — real source attribution)
    d.ellipse((PAD_LEFT, PAD_TOP + 4, PAD_LEFT + 14, PAD_TOP + 18), fill=red)
    d.text((PAD_LEFT + 26, PAD_TOP + 1), f"AI NEWS BRIEF  ·  {source}", font=f_live, fill=red)
    d.line([(PAD_LEFT, PAD_TOP + 32), (WIDTH - PAD_RIGHT, PAD_TOP + 32)], fill=ink, width=3)

    hy = PAD_TOP + 48
    for ln in t_lines:
        d.text((PAD_LEFT, hy), ln, font=f_t1, fill=ink)
        hy += f_t1.size + 6
    hy += 10

    hw = min(CONTENT_W, (hb[2] - hb[0]) + 34)
    d.rounded_rectangle((PAD_LEFT, hy, PAD_LEFT + hw, hy + hl_h), radius=6, fill=red)
    d.text((PAD_LEFT + 17, hy + 10 - hb[1]), hl, font=f_hl, fill=TEXT_WHITE)
    hy += hl_h + 18

    for ln in sub_lines:
        d.text((PAD_LEFT, hy), ln, font=f_sub, fill=slate)
        hy += 32

    cy = area_top
    for idx, (clean_lbl, lines, ch) in enumerate(measured, start=1):
        _make_card_with_shadow(
            canvas,
            (PAD_LEFT, cy, WIDTH - PAD_RIGHT, cy + ch),
            radius=16,
            fill_rgb=(255, 255, 255),
            border_rgba=(203, 213, 225, 255),
            border_w=2,
            shadow_rgba=(15, 23, 42, 22),
        )
        d = ImageDraw.Draw(canvas)
        chip_sz = 44
        cx0 = PAD_LEFT + 22
        cy0 = cy + (ch - chip_sz) // 2
        d.rounded_rectangle((cx0, cy0, cx0 + chip_sz, cy0 + chip_sz), radius=10, fill=blue if idx == 1 else ink)
        f_n = _mono(19, bold=True)
        nwc, nhc = _text_size(d, f"0{idx}", f_n)
        d.text((cx0 + (chip_sz - nwc) // 2, cy0 + (chip_sz - nhc) // 2 - 2), f"0{idx}", font=f_n, fill=ACCENT_YELLOW if idx != 1 else TEXT_WHITE)

        body_x = cx0 + chip_sz + 20
        block_h = (28 if clean_lbl else 0) + len(lines) * 36
        ty = cy + (ch - block_h) // 2 - 1
        if clean_lbl:
            d.text((body_x, ty), clean_lbl, font=_archivo(20), fill=blue)
            ty += 28
        for ln in lines:
            d.text((body_x, ty), ln, font=f_desc, fill=ink)
            ty += 36
        cy += ch + gap

    # User's explicit rule: clean circular headshot on white background (zero rough cutout!)
    avatar = _circular_portrait(46, border_col=blue, border_w=3)
    _draw_footer_bar(
        canvas,
        div_y=div_y,
        handle=handle,
        dark=False,
        avatar_override=avatar,
        right_accent=blue,
    )
    return _save_jpg(canvas, output_path)


# ==============================================================================
# STYLE 3: DARK GRID TECH (Canonical STYLE_GUIDE.md #050507 obsidian blueprint)
# ==============================================================================
def render_dark_grid_tech(
    post: dict,
    output_path: pathlib.Path,
    slot_num: int = 1,
    total_slots: int = 15,
    handle: str = "@aiwithaftab",
) -> pathlib.Path:
    dm = _scratch_draw()
    t1 = str(post.get("title", "")).upper().strip()
    hl = str(post.get("highlight", "")).upper().strip()
    sub = str(post.get("subtitle", "")).strip()
    layout = post.get("layout", "checklist")
    items = _normalize_items(post)[:4]

    f_t1 = _fit_factory(dm, t1, _archivo, 60, 36, CONTENT_W)
    f_hl = _fit_factory(dm, hl, _archivo, 52, 32, CONTENT_W)
    t1_lines = _wrap(dm, t1, f_t1, CONTENT_W)[:2]
    hl_lines = _wrap(dm, hl, f_hl, CONTENT_W)[:2]
    f_sub = _inter(23, weight="Medium")
    sub_lines = _wrap(dm, sub, f_sub, CONTENT_W)[:2]

    hy = PAD_TOP + 10
    hy += len(t1_lines) * (f_t1.size + 6) + 4
    hy += len(hl_lines) * (f_hl.size + 6) + 14
    hy += 14 + len(sub_lines) * 30 + 20
    area_top = hy

    chip_sz = 44
    body_w = CONTENT_W - 118
    f_lbl = _archivo(23)
    f_desc = _mono(22, bold=False) if layout == "prompt_box" else _inter(25, weight="Medium")
    lh = 32 if layout == "prompt_box" else 33
    pad_y = 24 if layout == "prompt_box" else 22
    measured = _measure_card_block(dm, items, body_w, f_desc, lh=lh, lbl_gap=28, pad_y=pad_y, min_h=96, max_lines=3 if layout == "prompt_box" else 2)

    canvas_h, measured, gap = _fit_cards_to_canvas(measured, area_top, CARD_GAP)
    div_y = canvas_h - PAD_BOTTOM - FOOTER_H

    canvas = _build_obsidian_canvas(canvas_h)
    ImageDraw.Draw(canvas).rectangle((0, 0, WIDTH, 6), fill=ACCENT_YELLOW)

    d = ImageDraw.Draw(canvas)
    y = PAD_TOP + 10
    for ln in t1_lines:
        d.text((PAD_LEFT, y), ln, font=f_t1, fill=TEXT_WHITE)
        y += f_t1.size + 6
    y += 2
    for ln in hl_lines:
        _draw_glow_text(canvas, (PAD_LEFT, y), ln, f_hl, ACCENT_CYAN, (41, 197, 230, 75))
        y += f_hl.size + 6

    d = ImageDraw.Draw(canvas)
    y += 8
    d.rectangle((PAD_LEFT, y, PAD_LEFT + 116, y + 5), fill=ACCENT_CYAN)
    y += 14
    for ln in sub_lines:
        d.text((PAD_LEFT, y), ln, font=f_sub, fill=TEXT_BODY)
        y += 30

    cy = area_top
    for idx, (clean_lbl, lines, ch) in enumerate(measured, start=1):
        is_feat = idx == 1
        _make_card_with_shadow(
            canvas,
            (PAD_LEFT, cy, WIDTH - PAD_RIGHT, cy + ch),
            radius=18,
            fill_rgb=SURFACE_CARD,
            border_rgba=BORDER_GOLD if is_feat else BORDER_CYAN,
            border_w=2,
        )
        chip = _make_gradient_chip(chip_sz, radius=11, yellow=is_feat)
        chip_x = PAD_LEFT + 24
        chip_y = cy + (ch - chip_sz) // 2
        canvas.alpha_composite(chip, (chip_x, chip_y))

        d = ImageDraw.Draw(canvas)
        nt = f"{idx:02d}"
        f_nt = _mono(17, bold=True)
        nwc, nhc = _text_size(d, nt, f_nt)
        d.text((chip_x + (chip_sz - nwc) // 2, chip_y + (chip_sz - nhc) // 2 - 2), nt, font=f_nt, fill=BG_OBSIDIAN if is_feat else TEXT_WHITE)

        body_x = chip_x + chip_sz + 18
        if layout == "prompt_box":
            inner_x1 = body_x
            inner_x2 = WIDTH - PAD_RIGHT - 24
            inner_y1 = cy + 16
            inner_y2 = cy + ch - 16
            term = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
            ImageDraw.Draw(term).rounded_rectangle(
                (inner_x1, inner_y1, inner_x2, inner_y2),
                radius=12,
                fill=(*SURFACE_CODE, 255),
                outline=(*(ACCENT_YELLOW if is_feat else ACCENT_CYAN), 130),
                width=2,
            )
            canvas.alpha_composite(term)
            d = ImageDraw.Draw(canvas)
            block_h = len(lines) * lh
            ty = inner_y1 + ((inner_y2 - inner_y1) - block_h) // 2
            for ln in lines:
                d.text((inner_x1 + 18, ty), ln, font=f_desc, fill=TEXT_BRIGHT)
                ty += lh
        else:
            block_h = (28 if clean_lbl else 0) + len(lines) * lh
            ty = cy + (ch - block_h) // 2 - 1
            if clean_lbl:
                d.text((body_x, ty), clean_lbl, font=f_lbl, fill=ACCENT_GOLD if is_feat else TEXT_WHITE)
                ty += 28
            for ln in lines:
                d.text((body_x, ty), ln, font=f_desc, fill=TEXT_BODY if clean_lbl else TEXT_BRIGHT)
                ty += lh
        cy += ch + gap

    _draw_footer_bar(canvas, div_y=div_y, handle=handle, dark=True, cta_text=str(post.get("cta", "")))
    return _save_jpg(canvas, output_path)


# ==============================================================================
# STYLE 4: WARM EDITORIAL SPLIT (Cream #F7F6F2 paper-grid + coral — NO photo!)
# ==============================================================================
def render_split_editorial(
    post: dict,
    output_path: pathlib.Path,
    slot_num: int = 1,
    total_slots: int = 15,
    handle: str = "@aiwithaftab",
) -> pathlib.Path:
    dm = _scratch_draw()
    ink = (30, 30, 30)
    coral = (217, 107, 67)
    muted = (92, 92, 86)

    t1 = str(post.get("title", "")).upper().strip()
    hl_raw = str(post.get("highlight", "")).strip()
    hl = hl_raw if any(len(w) <= 3 and w.isupper() for w in hl_raw.split()) else hl_raw.title()
    sub = str(post.get("subtitle", "")).strip()
    items = _normalize_items(post)[:4]

    f_t1 = _fit(dm, t1, "ArchivoBlack-Regular.ttf", 64, 38, CONTENT_W)
    t1_lines = _wrap(dm, t1, f_t1, CONTENT_W)[:2]
    f_hl = _fit(dm, hl, "Caveat-Bold.ttf", 78, 46, CONTENT_W)
    f_sub = _inter(24, weight="SemiBold")
    sub_lines = _wrap(dm, sub, f_sub, CONTENT_W)[:2]

    y = PAD_TOP + 10
    y += len(t1_lines) * (f_t1.size + 6) + 6
    hb_hl = dm.textbbox((0, 0), hl, font=f_hl)
    y += (hb_hl[3] - min(0, hb_hl[1])) + 20
    y += 14 + len(sub_lines) * 31 + 20
    area_top = y

    body_w = CONTENT_W - 122
    f_lbl = _archivo(23)
    f_desc = _inter(26, weight="SemiBold")
    measured = _measure_card_block(dm, items, body_w, f_desc, lh=34, lbl_gap=29, pad_y=24, min_h=106, max_lines=3)
    canvas_h, measured, gap = _fit_cards_to_canvas(measured, area_top, CARD_GAP)
    div_y = canvas_h - PAD_BOTTOM - FOOTER_H

    canvas = Image.new("RGBA", (WIDTH, canvas_h), (247, 246, 242, 255))
    d = ImageDraw.Draw(canvas)
    for x in range(0, WIDTH, 48):
        d.line([(x, 0), (x, canvas_h)], fill=(229, 227, 220, 220), width=1)
    for gy in range(0, canvas_h, 48):
        d.line([(0, gy), (WIDTH, gy)], fill=(229, 227, 220, 220), width=1)
    d.rectangle((0, 0, WIDTH, 6), fill=coral)

    hy = PAD_TOP + 10
    for ln in t1_lines:
        d.text((PAD_LEFT, hy), ln, font=f_t1, fill=ink)
        hy += f_t1.size + 6
    d.text((PAD_LEFT, hy), hl, font=f_hl, fill=coral)
    hl_box = d.textbbox((PAD_LEFT, hy), hl, font=f_hl)
    hy = hl_box[3] + 18
    d.rectangle((PAD_LEFT, hy, PAD_LEFT + 116, hy + 5), fill=coral)
    hy += 14
    for ln in sub_lines:
        d.text((PAD_LEFT, hy), ln, font=f_sub, fill=muted)
        hy += 31

    cy = area_top
    for idx, (clean_lbl, lines, ch) in enumerate(measured, start=1):
        _make_card_with_shadow(
            canvas,
            (PAD_LEFT, cy, WIDTH - PAD_RIGHT, cy + ch),
            radius=16,
            fill_rgb=(255, 255, 255),
            border_rgba=(224, 220, 210, 255),
            border_w=2,
            shadow_rgba=(30, 30, 30, 22),
        )
        d = ImageDraw.Draw(canvas)
        chip_sz = 46
        cx0 = PAD_LEFT + 22
        cy0 = cy + (ch - chip_sz) // 2
        d.rounded_rectangle((cx0, cy0, cx0 + chip_sz, cy0 + chip_sz), radius=12, fill=coral if idx == 1 else ink)
        f_n = _mono(19, bold=True)
        nwc, nhc = _text_size(d, f"0{idx}", f_n)
        d.text((cx0 + (chip_sz - nwc) // 2, cy0 + (chip_sz - nhc) // 2 - 2), f"0{idx}", font=f_n, fill=TEXT_WHITE)

        body_x = cx0 + chip_sz + 18
        block_h = (29 if clean_lbl else 0) + len(lines) * 34
        ty = cy + (ch - block_h) // 2 - 1
        if clean_lbl:
            d.text((body_x, ty), clean_lbl, font=f_lbl, fill=coral if idx == 1 else ink)
            ty += 29
        for ln in lines:
            d.text((body_x, ty), ln, font=f_desc, fill=ink)
            ty += 34
        cy += ch + gap

    _draw_footer_bar(canvas, div_y=div_y, handle=handle, dark=False, right_accent=coral)
    return _save_jpg(canvas, output_path)


# ==============================================================================
# STYLE 5: MODERN SAAS GUIDE (Clean white/navy/blue — NO photo, NO mascot!)
# ==============================================================================
def render_modern_guide(
    post: dict,
    output_path: pathlib.Path,
    slot_num: int = 1,
    total_slots: int = 15,
    handle: str = "@aiwithaftab",
) -> pathlib.Path:
    dm = _scratch_draw()
    navy = (15, 23, 42)
    royal = (29, 78, 216)
    sky = (219, 234, 254)
    slate = (71, 85, 105)

    t1 = str(post.get("title", "")).upper().strip()
    t2 = str(post.get("highlight", "")).upper().strip()
    sub = str(post.get("subtitle", "")).strip()
    items = _normalize_items(post)[:4]

    f_t1 = _fit(dm, t1, "ArchivoBlack-Regular.ttf", 64, 38, CONTENT_W)
    t1_lines = _wrap(dm, t1, f_t1, CONTENT_W)[:2]
    f_t2 = _fit(dm, t2, "ArchivoBlack-Regular.ttf", 52, 32, CONTENT_W)
    t2_lines = _wrap(dm, t2, f_t2, CONTENT_W)[:2]
    f_sub = _inter(24, weight="SemiBold")
    sub_lines = _wrap(dm, sub, f_sub, CONTENT_W)[:2]

    y = PAD_TOP + 12
    y += len(t1_lines) * (f_t1.size + 6) + 4
    y += len(t2_lines) * (f_t2.size + 6) + 14
    y += 14 + len(sub_lines) * 31 + 20
    area_top = y

    body_w = CONTENT_W - 128
    f_lbl = _archivo(23)
    f_desc = _inter(26, weight="SemiBold")
    measured = _measure_card_block(dm, items, body_w, f_desc, lh=34, lbl_gap=29, pad_y=24, min_h=106, max_lines=3)
    canvas_h, measured, gap = _fit_cards_to_canvas(measured, area_top, CARD_GAP)
    div_y = canvas_h - PAD_BOTTOM - FOOTER_H

    canvas = Image.new("RGBA", (WIDTH, canvas_h), (244, 247, 252, 255))
    d = ImageDraw.Draw(canvas)
    for x in range(48, WIDTH, 48):
        for gy in range(48, canvas_h, 48):
            d.ellipse((x - 1, gy - 1, x + 1, gy + 1), fill=(203, 213, 225, 190))
    d.rectangle((0, 0, WIDTH, 8), fill=royal)

    hy = PAD_TOP + 12
    for ln in t1_lines:
        d.text((PAD_LEFT, hy), ln, font=f_t1, fill=navy)
        hy += f_t1.size + 6
    hy += 2
    for ln in t2_lines:
        d.text((PAD_LEFT, hy), ln, font=f_t2, fill=royal)
        hy += f_t2.size + 6
    hy += 8
    d.rectangle((PAD_LEFT, hy, PAD_LEFT + 116, hy + 5), fill=royal)
    hy += 14
    for ln in sub_lines:
        d.text((PAD_LEFT, hy), ln, font=f_sub, fill=slate)
        hy += 31

    cy = area_top
    for idx, (clean_lbl, lines, ch) in enumerate(measured, start=1):
        _make_card_with_shadow(
            canvas,
            (PAD_LEFT, cy, WIDTH - PAD_RIGHT, cy + ch),
            radius=16,
            fill_rgb=(255, 255, 255),
            border_rgba=(203, 213, 225, 255),
            border_w=2,
            shadow_rgba=(15, 23, 42, 22),
        )
        d = ImageDraw.Draw(canvas)
        d.rectangle((PAD_LEFT, cy + 18, PAD_LEFT + 7, cy + ch - 18), fill=royal if idx % 2 == 1 else navy)
        chip_sz = 44
        cx0 = PAD_LEFT + 26
        cy0 = cy + (ch - chip_sz) // 2
        d.ellipse((cx0, cy0, cx0 + chip_sz, cy0 + chip_sz), fill=sky)
        f_n = _mono(18, bold=True)
        nwc, nhc = _text_size(d, f"0{idx}", f_n)
        d.text((cx0 + (chip_sz - nwc) // 2, cy0 + (chip_sz - nhc) // 2 - 2), f"0{idx}", font=f_n, fill=royal)

        body_x = cx0 + chip_sz + 18
        block_h = (29 if clean_lbl else 0) + len(lines) * 34
        ty = cy + (ch - block_h) // 2 - 1
        if clean_lbl:
            d.text((body_x, ty), clean_lbl, font=f_lbl, fill=royal if idx == 1 else navy)
            ty += 29
        for ln in lines:
            d.text((body_x, ty), ln, font=f_desc, fill=navy)
            ty += 34
        cy += ch + gap

    _draw_footer_bar(canvas, div_y=div_y, handle=handle, dark=False, right_accent=royal)
    return _save_jpg(canvas, output_path)
