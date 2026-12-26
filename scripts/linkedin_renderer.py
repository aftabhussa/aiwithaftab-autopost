"""
Official STYLE_GUIDE.md Executive 1080x1350 (4:5 sRGB JPEG) Renderer for LinkedIn (@aiwithaftab).

Applies the exact design tokens from `STYLE_GUIDE.md` (`ai_with_aftab_antigravity_5features_guide.pdf`):
  - Canvas:     1080x1350 px (padding 58px 66px 52px 66px)
  - Background: #050507 obsidian + 64x64px blueprint grid (1px rgba(255,255,255,0.04))
                + 3 ambient radial glows (16%/12% blue 0.18, 86%/88% cyan 0.14, 84%/16% gold 0.08)
  - Surfaces:   card #0D141D (radius 22px, 2px rgba(41,197,230,0.34), featured #E5B82A),
                code/header #06090E, logo avatar #0A0E11 (1.5px #0E9EF8 ring, exact 1:1 logo)
  - Accents:    cyan #29C5E6, blue #0E9EF8 -> cobalt #1B6EC2, yellow #F9DF50 / gold #E5B82A
  - Fonts:      ArchivoBlack-Regular.ttf, Inter.ttf (variable weights), JetBrainsMono-{Regular,Bold}.ttf
  - Minimal UX: Zero prompt-like badges, zero slot counters, zero boxed footer slogans, zero Contra refs.

Three distinct executive archetypes:
  1. portrait_brief    — Headline + Aftab's real headshot (gold ring) + dark tech brief cards
  2. saas_framework    — Headline + blue->cyan vertical rail connecting 01->04 dark tech cards
  3. model_comparison  — Headline + dark matrix table (OPTION | BEST FOR | WATCHOUT)

Zero extra dependencies (Pillow only — no numpy required for GitHub Actions).
"""

from __future__ import annotations

import pathlib
from typing import List, Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from linkedin_content_bank import to_ascii_clean

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
LOGO_PATH = ASSETS_DIR / "ai_with_aftab_logo.png"
PORTRAIT_PATH = ASSETS_DIR / "aftab_portrait.jpg"
PORTRAIT_CUTOUT_PATH = ASSETS_DIR / "aftab_portrait_cutout.png"

WIDTH, HEIGHT = 1080, 1350

# Exact outer padding from STYLE_GUIDE.md
PAD_TOP = 58
PAD_RIGHT = 66
PAD_BOTTOM = 52
PAD_LEFT = 66
CONTENT_W = WIDTH - PAD_LEFT - PAD_RIGHT

# Exact color tokens from STYLE_GUIDE.md
BG_OBSIDIAN = (5, 5, 7)          # #050507
SURFACE_CARD = (13, 20, 29)      # #0D141D
SURFACE_CODE = (6, 9, 14)        # #06090E
SURFACE_LOGO = (10, 14, 17)      # #0A0E11
ACCENT_CYAN = (41, 197, 230)     # #29C5E6
ACCENT_BLUE = (14, 158, 248)     # #0E9EF8
ACCENT_COBALT = (27, 110, 194)   # #1B6EC2
ACCENT_YELLOW = (249, 223, 80)   # #F9DF50
ACCENT_GOLD = (229, 184, 42)     # #E5B82A
ACCENT_SUCCESS = (0, 200, 83)    # #00C853
TEXT_WHITE = (255, 255, 255)     # #FFFFFF
TEXT_BODY = (203, 213, 225)      # #CBD5E1
TEXT_BRIGHT = (226, 232, 240)    # #E2E8F0
TEXT_MUTED = (148, 163, 184)     # #94A3B8
RIM_CYAN = (56, 189, 248)        # #38BDF8
RIM_GOLD = (250, 204, 21)        # #FACC15
BORDER_CYAN = (41, 197, 230, 87) # rgba(41,197,230,0.34)
BORDER_GOLD = (229, 184, 42, 255)# #E5B82A
DIVIDER_SUBTLE = (255, 255, 255, 26)  # rgba(255,255,255,0.10)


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


def _text_size(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont) -> Tuple[int, int]:
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]


def _fit(
    draw: ImageDraw.ImageDraw,
    text: str,
    factory,
    start: int,
    minimum: int,
    max_w: int,
) -> ImageFont.FreeTypeFont:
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


def _radial_glow_layer(cx: float, cy: float, radius: float, rgba: Tuple[int, int, int, int]) -> Image.Image:
    """Create a smooth radial glow centered at (cx, cy) using GaussianBlur."""
    layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    r_inner = radius * 0.56
    d.ellipse((cx - r_inner, cy - r_inner, cx + r_inner, cy + r_inner), fill=rgba)
    return layer.filter(ImageFilter.GaussianBlur(radius=radius * 0.44))


def _build_obsidian_canvas() -> Image.Image:
    """
    Build the canonical STYLE_GUIDE.md background:
      #050507 + 3 ambient radial glows + 64x64px blueprint grid (rgba(255,255,255,0.04)).
    """
    canvas = Image.new("RGBA", (WIDTH, HEIGHT), (*BG_OBSIDIAN, 255))

    # 3 exact ambient radial glows from STYLE_GUIDE.md
    max_dim = max(WIDTH, HEIGHT)
    g1 = _radial_glow_layer(WIDTH * 0.16, HEIGHT * 0.12, max_dim * 0.42, (14, 158, 248, 46))   # 0.18
    g2 = _radial_glow_layer(WIDTH * 0.86, HEIGHT * 0.88, max_dim * 0.40, (41, 197, 230, 36))   # 0.14
    g3 = _radial_glow_layer(WIDTH * 0.84, HEIGHT * 0.16, max_dim * 0.32, (229, 184, 42, 22))   # 0.08
    canvas = Image.alpha_composite(canvas, g1)
    canvas = Image.alpha_composite(canvas, g2)
    canvas = Image.alpha_composite(canvas, g3)

    # 64x64px blueprint grid (1px rgba(255,255,255,0.04))
    grid = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    line_col = (255, 255, 255, 11)
    for x in range(0, WIDTH, 64):
        gd.line([(x, 0), (x, HEIGHT)], fill=line_col, width=1)
    for y in range(0, HEIGHT, 64):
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
    """Draw solid accent text with soft cyan/gold glow (avoids hairline artifacts)."""
    glow = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    ImageDraw.Draw(glow).text(xy, text, font=font, fill=glow_rgba)
    glow = glow.filter(ImageFilter.GaussianBlur(radius=14))
    canvas.alpha_composite(glow)
    ImageDraw.Draw(canvas).text(xy, text, font=font, fill=(*color, 255))


def _make_card_with_shadow(
    canvas: Image.Image,
    box: Tuple[int, int, int, int],
    radius: int = 22,
    fill_rgb: Tuple[int, int, int] = SURFACE_CARD,
    border_rgba: Tuple[int, int, int, int] = BORDER_CYAN,
    border_w: int = 2,
) -> None:
    """Composite a STYLE_GUIDE.md dark card with soft drop shadow and translucent border."""
    x1, y1, x2, y2 = box
    # Soft drop shadow
    sh = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((x1, y1 + 12, x2, y2 + 12), radius=radius, fill=(0, 0, 0, 108))
    sh = sh.filter(ImageFilter.GaussianBlur(radius=16))
    canvas.alpha_composite(sh)

    # Card fill + alpha-composited border
    layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.rounded_rectangle((x1, y1, x2, y2), radius=radius, fill=(*fill_rgb, 250), outline=border_rgba, width=border_w)
    canvas.alpha_composite(layer)


def _make_gradient_chip(size: int, radius: int = 12, yellow: bool = False) -> Image.Image:
    """Render rounded gradient chip: #0E9EF8 -> #1B6EC2 (or #F9DF50 -> #E5B82A)."""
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


def _circular_portrait(size: int, border_rgb: Tuple[int, int, int] = ACCENT_GOLD, border_w: int = 5) -> Image.Image:
    total = size + border_w * 2
    out = Image.new("RGBA", (total, total), (0, 0, 0, 0))
    ImageDraw.Draw(out).ellipse((0, 0, total - 1, total - 1), fill=(*border_rgb, 255))
    if PORTRAIT_PATH.exists():
        src = Image.open(PORTRAIT_PATH).convert("RGB")
        w, h = src.size
        side = min(w, h)
        left = (w - side) // 2
        top = max(0, (h - side) // 5)
        cropped = src.crop((left, top, left + side, top + side)).resize((size, size), Image.Resampling.LANCZOS)
        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
        out.paste(cropped.convert("RGBA"), (border_w, border_w), mask)
    return out


def _circular_logo_avatar(size: int = 54, ring_rgb: Tuple[int, int, int] = ACCENT_BLUE, ring_w: int = 2) -> Image.Image:
    """STYLE_GUIDE.md exact 1:1 logo avatar (object-fit: contain, #0A0E11 bg, #0E9EF8 ring)."""
    total = size + ring_w * 2
    out = Image.new("RGBA", (total, total), (0, 0, 0, 0))
    od = ImageDraw.Draw(out)
    od.ellipse((0, 0, total - 1, total - 1), fill=(*ring_rgb, 255))
    od.ellipse((ring_w, ring_w, total - ring_w - 1, total - ring_w - 1), fill=(*SURFACE_LOGO, 255))
    if LOGO_PATH.exists():
        lg = Image.open(LOGO_PATH).convert("RGBA")
        inner = size - 8
        # Preserve exact 1:1 / original aspect ratio (contain)
        w, h = lg.size
        scale = min(inner / max(w, 1), inner / max(h, 1))
        nw, nh = int(w * scale), int(h * scale)
        resized = lg.resize((nw, nh), Image.Resampling.LANCZOS)
        out.alpha_composite(resized, ((total - nw) // 2, (total - nh) // 2))
    return out


def _draw_footer_bar(
    canvas: Image.Image,
    cta_text: str,
    handle: str = "@aiwithaftab",
    show_portrait_avatar: bool = True,
) -> None:
    """Minimal STYLE_GUIDE.md bottom footer bar (1px rgba(255,255,255,0.10) divider)."""
    y_div = HEIGHT - PAD_BOTTOM - 86
    div_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    ImageDraw.Draw(div_layer).line([(PAD_LEFT, y_div), (WIDTH - PAD_RIGHT, y_div)], fill=DIVIDER_SUBTLE, width=1)
    canvas.alpha_composite(div_layer)

    ay = y_div + 20
    if show_portrait_avatar:
        av = _circular_portrait(58, border_rgb=ACCENT_BLUE, border_w=2)
    else:
        av = _circular_logo_avatar(58, ring_rgb=ACCENT_BLUE, ring_w=2)
    canvas.alpha_composite(av, (PAD_LEFT, ay))

    d = ImageDraw.Draw(canvas)
    tx = PAD_LEFT + av.width + 16
    d.text((tx, ay + 4), "Aftab Hussain", font=_archivo(24), fill=TEXT_WHITE)
    d.text((tx, ay + 34), "AI Agent, Automation & Consultant", font=_mono(15, bold=False), fill=TEXT_MUTED)

    # Clean right side: only show direct DM keyword on consulting posts, else crisp cyan handle
    raw_cta = to_ascii_clean(cta_text).upper()
    if raw_cta.startswith("DM "):
        right_txt = raw_cta.split("|", 1)[0].strip()[:24]
        right_col = ACCENT_YELLOW
        f_r = _mono(17, bold=True)
    else:
        right_txt = handle
        right_col = ACCENT_CYAN
        f_r = _mono(17, bold=True)
    rw, rh = _text_size(d, right_txt, f_r)
    d.text((WIDTH - PAD_RIGHT - rw, ay + (av.height - rh) // 2 - 1), right_txt, font=f_r, fill=right_col)


def _load_hero_cutout(target_h: int = 555, side_fade_ratio: float = 0.22, bottom_start_ratio: float = 0.66) -> Image.Image:
    """
    Load the pre-cut transparent-edge portrait (`assets/aftab_portrait_cutout.png`)
    and apply a pure-Pillow soft shoulder-side + lower-edge fade so the blazer melts
    smoothly into #050507 obsidian with ZERO hard frame/border and ZERO numpy dep.
    """
    if PORTRAIT_CUTOUT_PATH.exists():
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

    # Smooth shoulder-side fade (starts softer & wider across shoulders, stays full strength on face!)
    fade = Image.new("L", (tw, target_h), 255)
    fd = ImageDraw.Draw(fade)
    side_fade = int(tw * side_fade_ratio)
    for x in range(side_fade):
        t = (x / max(side_fade, 1)) ** 1.45
        val = int(255 * t)
        fd.line([(x, 0), (x, target_h)], fill=val)
        fd.line([(tw - 1 - x, 0), (tw - 1 - x, target_h)], fill=val)

    # Smooth lower fade from bottom_start_ratio down to transparent at bottom edge
    bottom_start = int(target_h * bottom_start_ratio)
    span = max(target_h - bottom_start, 1)
    bottom_ramp = Image.new("L", (tw, target_h), 255)
    bd = ImageDraw.Draw(bottom_ramp)
    for y in range(bottom_start, target_h):
        t = (y - bottom_start) / span
        val = int(255 * (1.0 - (t ** 1.3)))
        bd.line([(0, y), (tw, y)], fill=val)

    from PIL import ImageChops
    alpha = resized.getchannel("A")
    combined_mask = ImageChops.multiply(alpha, ImageChops.multiply(fade, bottom_ramp))
    out = resized.copy()
    out.putalpha(combined_mask)
    return out


def _composite_header_portrait(canvas: Image.Image, target_h: int = 386, right_margin: int = 24, top_y: int = 22) -> Image.Image:
    """
    Composite Aftab's prominent transparent-edge cutout portrait on the right side
    of any card header with soft shoulder-side fade + subtle cyan/gold rim glow.
    Returns the updated canvas.
    """
    hero = _load_hero_cutout(target_h=target_h, side_fade_ratio=0.22, bottom_start_ratio=0.64)
    hero_x = WIDTH - right_margin - hero.width
    cx = hero_x + hero.width // 2

    rim_cyan = _radial_glow_layer(cx - int(hero.width * 0.22), top_y + int(target_h * 0.44), int(target_h * 0.48), (*RIM_CYAN, 68))
    rim_gold = _radial_glow_layer(cx + int(hero.width * 0.24), top_y + int(target_h * 0.48), int(target_h * 0.46), (*RIM_GOLD, 56))
    canvas = Image.alpha_composite(canvas, rim_cyan)
    canvas = Image.alpha_composite(canvas, rim_gold)
    canvas.alpha_composite(hero, (hero_x, top_y))
    return canvas


# ==============================================================================
# ARCHETYPE 1: PORTRAIT BRIEF (Large Cutout Hero + Rim Glow + Chest Name Pill)
# ==============================================================================
def render_portrait_brief(
    post: dict,
    output_path: pathlib.Path,
    slot_num: int = 1,
    total_slots: int = 3,
    handle: str = "@aiwithaftab",
) -> pathlib.Path:
    canvas = _build_obsidian_canvas()

    # Subtle top accent bar
    ImageDraw.Draw(canvas).rectangle((0, 0, WIDTH, 6), fill=ACCENT_CYAN)

    # Large cutout/transparent-edge hero portrait: ~41% of 1350px height (555px), upper-middle
    hero = _load_hero_cutout(target_h=555, side_fade_ratio=0.22, bottom_start_ratio=0.66)
    hero_x = (WIDTH - hero.width) // 2
    hero_y = 20
    cx = hero_x + hero.width // 2

    # Subtle cyan (#38BDF8) + warm gold (#FACC15) rim glow behind hero shoulders/head
    rim_cyan = _radial_glow_layer(cx - 115, hero_y + 235, 250, (*RIM_CYAN, 74))
    rim_gold = _radial_glow_layer(cx + 125, hero_y + 250, 240, (*RIM_GOLD, 62))
    rim_soft = _radial_glow_layer(cx, hero_y + 165, 280, (*RIM_CYAN, 36))
    canvas = Image.alpha_composite(canvas, rim_cyan)
    canvas = Image.alpha_composite(canvas, rim_gold)
    canvas = Image.alpha_composite(canvas, rim_soft)

    # Composite transparent-edge hero directly (ZERO hard frame/box border!)
    canvas.alpha_composite(hero, (hero_x, hero_y))

    # Compact name/role pill over lower chest/collar area (far below chin — never covers face!)
    d_measure = ImageDraw.Draw(canvas)
    p_name = "AFTAB HUSSAIN"
    p_role = "AI AGENT | AUTOMATION | CONSULTANT"
    f_pname = _archivo(19)
    f_prole = _mono(12, bold=True)
    nw, nh = _text_size(d_measure, p_name, f_pname)
    rw, rh = _text_size(d_measure, p_role, f_prole)
    pill_w = max(nw, rw) + 56
    pill_h = 62
    pill_x1 = (WIDTH - pill_w) // 2
    pill_y1 = 426
    pill_x2 = pill_x1 + pill_w
    pill_y2 = pill_y1 + pill_h

    pill_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pill_layer)
    # Soft drop shadow under pill
    pd.rounded_rectangle((pill_x1, pill_y1 + 5, pill_x2, pill_y2 + 5), radius=31, fill=(0, 0, 0, 140))
    pd.rounded_rectangle(
        (pill_x1, pill_y1, pill_x2, pill_y2),
        radius=31,
        fill=(6, 9, 14, 234),
        outline=(56, 189, 248, 165),
        width=2,
    )
    canvas.alpha_composite(pill_layer)
    d = ImageDraw.Draw(canvas)
    d.text(((WIDTH - nw) // 2, pill_y1 + 11), p_name, font=f_pname, fill=TEXT_WHITE)
    d.text(((WIDTH - rw) // 2, pill_y1 + 36), p_role, font=f_prole, fill=RIM_GOLD)

    # Bold centered headline directly below the smoothly faded lower blazer edge
    t1 = to_ascii_clean(post.get("title", "")).upper()
    t2 = to_ascii_clean(post.get("highlight", "")).upper()
    f_t1 = _fit(d, t1, _archivo, 62, 38, CONTENT_W)
    f_t2 = _fit(d, t2, _archivo, 52, 32, CONTENT_W)

    hy = 514
    tw1, _ = _text_size(d, t1, f_t1)
    d.text(((WIDTH - tw1) // 2, hy), t1, font=f_t1, fill=TEXT_WHITE)
    hy = d.textbbox(((WIDTH - tw1) // 2, hy), t1, font=f_t1)[3] + 8

    tw2, _ = _text_size(d, t2, f_t2)
    _draw_glow_text(canvas, ((WIDTH - tw2) // 2, hy), t2, f_t2, ACCENT_CYAN, (41, 197, 230, 74))
    hy = ImageDraw.Draw(canvas).textbbox(((WIDTH - tw2) // 2, hy), t2, font=f_t2)[3] + 18

    d = ImageDraw.Draw(canvas)
    sub = to_ascii_clean(post.get("subtitle", ""))
    f_sub = _inter(24, weight="Medium")
    for ln in _wrap(d, sub, f_sub, CONTENT_W - 40)[:2]:
        lw, _ = _text_size(d, ln, f_sub)
        d.text(((WIDTH - lw) // 2, hy), ln, font=f_sub, fill=TEXT_BODY)
        hy += 32

    # Balanced STYLE_GUIDE.md dark cards below
    items = _normalize_items(post)[:4]
    area_top = max(hy + 22, 712)
    area_bot = HEIGHT - PAD_BOTTOM - 104
    gap = 15 if len(items) <= 3 else 12
    n = max(len(items), 1)
    card_h = min(144 if n <= 3 else 112, (area_bot - area_top - gap * (n - 1)) // n)
    total_h = n * card_h + (n - 1) * gap
    cy = area_top + max(0, (area_bot - area_top - total_h) // 2)

    for idx, (label, desc, extra) in enumerate(items, start=1):
        is_featured = idx == 1
        b_col = BORDER_GOLD if is_featured else BORDER_CYAN
        _make_card_with_shadow(canvas, (PAD_LEFT, cy, WIDTH - PAD_RIGHT, cy + card_h), radius=20, fill_rgb=SURFACE_CARD, border_rgba=b_col, border_w=2)

        chip_sz = 44 if n <= 3 else 40
        chip = _make_gradient_chip(chip_sz, radius=11, yellow=is_featured)
        chip_x = PAD_LEFT + 24
        chip_y = cy + (card_h - chip_sz) // 2
        canvas.alpha_composite(chip, (chip_x, chip_y))

        d = ImageDraw.Draw(canvas)
        nt = f"0{idx}"
        f_nt = _mono(19 if n <= 3 else 17, bold=True)
        nw_c, nh_c = _text_size(d, nt, f_nt)
        d.text((chip_x + (chip_sz - nw_c) // 2, chip_y + (chip_sz - nh_c) // 2 - 2), nt, font=f_nt, fill=BG_OBSIDIAN if is_featured else TEXT_WHITE)

        body_x = chip_x + chip_sz + 20
        body_w = (WIDTH - PAD_RIGHT - 24) - body_x
        body_txt = f"{desc} {extra}".strip() if extra else desc

        if label:
            clean_lbl = label.split("|", 1)[-1].strip() if "|" in label else label
            f_lbl = _archivo(22 if n <= 3 else 19)
            f_desc = _inter(22 if n <= 3 else 19, weight="Medium")
            lines = _wrap(d, body_txt, f_desc, body_w)[:2]
            lh = 28 if n <= 3 else 24
            block_h = 28 + len(lines) * lh
            ty = cy + (card_h - block_h) // 2
            d.text((body_x, ty), clean_lbl.upper()[:26], font=f_lbl, fill=ACCENT_YELLOW if is_featured else ACCENT_CYAN)
            ty += 29 if n <= 3 else 24
            for ln in lines:
                d.text((body_x, ty), ln, font=f_desc, fill=TEXT_BRIGHT)
                ty += lh
        else:
            f_desc = _inter(23 if n <= 3 else 20, weight="SemiBold")
            lines = _wrap(d, body_txt, f_desc, body_w)[:2]
            lh = 30 if n <= 3 else 26
            ty = cy + (card_h - len(lines) * lh) // 2
            for ln in lines:
                d.text((body_x, ty), ln, font=f_desc, fill=TEXT_WHITE)
                ty += lh

        cy += card_h + gap

    _draw_footer_bar(canvas, cta_text=post.get("cta", "DM 'AUDIT' TO DISCUSS"), handle=handle, show_portrait_avatar=False)
    return _save_jpeg(canvas, output_path)


# ==============================================================================
# ARCHETYPE 2: SAAS FRAMEWORK (Obsidian Blueprint + Blue->Cyan Step Rail)
# ==============================================================================
def render_saas_framework(
    post: dict,
    output_path: pathlib.Path,
    slot_num: int = 1,
    total_slots: int = 3,
    handle: str = "@aiwithaftab",
) -> pathlib.Path:
    canvas = _build_obsidian_canvas()
    d = ImageDraw.Draw(canvas)
    d.rectangle((0, 0, WIDTH, 6), fill=ACCENT_CYAN)

    # Prominent transparent-edge portrait hero on right side of header (soft shoulder-side fade!)
    canvas = _composite_header_portrait(canvas, target_h=396, right_margin=16, top_y=18)

    d = ImageDraw.Draw(canvas)
    # Bold direct Archivo Black headline on left side clear of portrait face
    left_max_w = 578
    t1 = to_ascii_clean(post.get("title", "")).upper()
    t2 = to_ascii_clean(post.get("highlight", "")).upper()
    f_t1 = _fit(d, t1, _archivo, 62, 36, left_max_w)
    f_t2 = _fit(d, t2, _archivo, 54, 32, left_max_w)

    y = PAD_TOP + 18
    for ln in _wrap(d, t1, f_t1, left_max_w)[:2]:
        d.text((PAD_LEFT, y), ln, font=f_t1, fill=TEXT_WHITE)
        y += f_t1.size + 6
    y += 6
    for ln in _wrap(d, t2, f_t2, left_max_w)[:2]:
        _draw_glow_text(canvas, (PAD_LEFT, y), ln, f_t2, ACCENT_CYAN, (41, 197, 230, 74))
        y += f_t2.size + 6

    d = ImageDraw.Draw(canvas)
    y += 14
    d.rectangle((PAD_LEFT, y, PAD_LEFT + 130, y + 5), fill=ACCENT_CYAN)
    y += 22

    sub = to_ascii_clean(post.get("subtitle", ""))
    f_sub = _inter(24, weight="SemiBold")
    for ln in _wrap(d, sub, f_sub, left_max_w)[:3]:
        d.text((PAD_LEFT, y), ln, font=f_sub, fill=TEXT_BODY)
        y += 32

    # Vertical connector rail (#0E9EF8 -> #29C5E6) + dark #0D141D cards
    items = _normalize_items(post)[:5]
    n = max(len(items), 1)
    area_top = max(y + 24, 412)
    area_bot = HEIGHT - PAD_BOTTOM - 108
    gap = 18 if n <= 4 else 14
    card_h = min(186 if n <= 3 else 154, (area_bot - area_top - gap * (n - 1)) // n)
    total_h = n * card_h + (n - 1) * gap
    start_y = area_top + max(0, (area_bot - area_top - total_h) // 2)

    rail_x = PAD_LEFT + 28
    first_cy = start_y + card_h // 2
    last_cy = start_y + (n - 1) * (card_h + gap) + card_h // 2
    if n > 1:
        rail_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
        ImageDraw.Draw(rail_layer).line([(rail_x, first_cy), (rail_x, last_cy)], fill=(41, 197, 230, 128), width=4)
        canvas.alpha_composite(rail_layer)

    cy = start_y
    for idx, (label, desc, extra) in enumerate(items, start=1):
        is_featured = idx == 1
        chip = _make_gradient_chip(56, radius=14, yellow=is_featured)
        canvas.alpha_composite(chip, (rail_x - 28, cy + (card_h - 56) // 2))
        d = ImageDraw.Draw(canvas)
        nt = f"{idx:02d}"
        f_nt = _mono(21, bold=True)
        nw, nh = _text_size(d, nt, f_nt)
        d.text((rail_x - nw // 2, cy + (card_h - nh) // 2 - 2), nt, font=f_nt, fill=BG_OBSIDIAN if is_featured else TEXT_WHITE)

        cx1 = PAD_LEFT + 78
        cx2 = WIDTH - PAD_RIGHT
        _make_card_with_shadow(
            canvas,
            (cx1, cy, cx2, cy + card_h),
            radius=22,
            fill_rgb=SURFACE_CARD,
            border_rgba=BORDER_GOLD if is_featured else BORDER_CYAN,
            border_w=2,
        )

        d = ImageDraw.Draw(canvas)
        clean_lbl = label.split("|", 1)[-1].strip() if "|" in label else label
        body_x = cx1 + 28
        body_w = cx2 - body_x - 26
        body_txt = f"{desc} {extra}".strip() if extra else desc

        if clean_lbl:
            f_lbl = _archivo(24 if n <= 4 else 21)
            f_desc = _inter(26 if n <= 3 else 23 if n == 4 else 20, weight="Medium")
            lines = _wrap(d, body_txt, f_desc, body_w)[:2]
            lh = 33 if n <= 3 else 30
            block_h = 34 + len(lines) * lh
            ty = cy + (card_h - block_h) // 2
            d.text((body_x, ty), clean_lbl.upper()[:26], font=f_lbl, fill=ACCENT_YELLOW if is_featured else TEXT_WHITE)
            ty += 34
            for ln in lines:
                d.text((body_x, ty), ln, font=f_desc, fill=TEXT_BODY)
                ty += lh
        else:
            f_desc = _inter(26 if n <= 3 else 23, weight="SemiBold")
            lines = _wrap(d, body_txt, f_desc, body_w)[:3]
            lh = 34 if n <= 3 else 30
            ty = cy + (card_h - len(lines) * lh) // 2
            for ln in lines:
                d.text((body_x, ty), ln, font=f_desc, fill=TEXT_BRIGHT)
                ty += lh

        cy += card_h + gap

    _draw_footer_bar(canvas, cta_text=post.get("cta", ""), handle=handle, show_portrait_avatar=False)
    return _save_jpeg(canvas, output_path)


# ==============================================================================
# ARCHETYPE 3: MODEL COMPARISON (Obsidian Matrix Table — Built for Saves)
# ==============================================================================
def render_model_comparison(
    post: dict,
    output_path: pathlib.Path,
    slot_num: int = 1,
    total_slots: int = 3,
    handle: str = "@aiwithaftab",
) -> pathlib.Path:
    canvas = _build_obsidian_canvas()
    d = ImageDraw.Draw(canvas)
    d.rectangle((0, 0, WIDTH, 6), fill=ACCENT_YELLOW)

    # Prominent transparent-edge portrait hero on right side of header (soft shoulder-side fade!)
    canvas = _composite_header_portrait(canvas, target_h=382, right_margin=16, top_y=16)

    d = ImageDraw.Draw(canvas)
    left_max_w = 590
    t1 = to_ascii_clean(post.get("title", "")).upper()
    t2 = to_ascii_clean(post.get("highlight", "")).upper()
    f_t1 = _fit(d, t1, _archivo, 62, 36, left_max_w)
    f_t2 = _fit(d, t2, _archivo, 52, 32, left_max_w)

    y = PAD_TOP + 22
    for ln in _wrap(d, t1, f_t1, left_max_w)[:2]:
        d.text((PAD_LEFT, y), ln, font=f_t1, fill=TEXT_WHITE)
        y += f_t1.size + 6
    y += 4
    for ln in _wrap(d, t2, f_t2, left_max_w)[:2]:
        _draw_glow_text(canvas, (PAD_LEFT, y), ln, f_t2, ACCENT_YELLOW, (249, 223, 80, 62))
        y += f_t2.size + 6

    d = ImageDraw.Draw(canvas)
    y += 14
    d.rectangle((PAD_LEFT, y, PAD_LEFT + 130, y + 5), fill=ACCENT_YELLOW)
    y += 20

    sub = to_ascii_clean(post.get("subtitle", ""))
    f_sub = _inter(23, weight="SemiBold")
    for ln in _wrap(d, sub, f_sub, left_max_w)[:3]:
        d.text((PAD_LEFT, y), ln, font=f_sub, fill=TEXT_BODY)
        y += 30

    # Dark obsidian comparison matrix card (#0D141D, 22px radius, 2px cyan border)
    items = _normalize_items(post)[:5]
    headers_raw = post.get("table_headers") or ("OPTION", "BEST FOR", "WATCHOUT")
    h1 = to_ascii_clean(headers_raw[0]).upper()[:16] if len(headers_raw) >= 1 else "OPTION"
    h2 = to_ascii_clean(headers_raw[1]).upper()[:20] if len(headers_raw) >= 2 else "BEST FOR"
    h3 = to_ascii_clean(headers_raw[2]).upper()[:20] if len(headers_raw) >= 3 else "WATCHOUT"

    tbl_x1, tbl_x2 = PAD_LEFT, WIDTH - PAD_RIGHT
    tbl_y1 = max(y + 24, 398)
    tbl_y2 = HEIGHT - PAD_BOTTOM - 108

    _make_card_with_shadow(canvas, (tbl_x1, tbl_y1, tbl_x2, tbl_y2), radius=22, fill_rgb=SURFACE_CARD, border_rgba=BORDER_CYAN, border_w=2)

    # Header bar in #06090E
    hdr_h = 66
    hdr_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hdr_layer)
    hd.rounded_rectangle((tbl_x1 + 2, tbl_y1 + 2, tbl_x2 - 2, tbl_y1 + hdr_h), radius=20, fill=(*SURFACE_CODE, 255))
    hd.rectangle((tbl_x1 + 2, tbl_y1 + hdr_h - 20, tbl_x2 - 2, tbl_y1 + hdr_h), fill=(*SURFACE_CODE, 255))
    hd.line([(tbl_x1 + 2, tbl_y1 + hdr_h), (tbl_x2 - 2, tbl_y1 + hdr_h)], fill=BORDER_CYAN, width=2)
    canvas.alpha_composite(hdr_layer)

    d = ImageDraw.Draw(canvas)
    col1_x = tbl_x1 + 24
    col1_w = 218
    col2_x = col1_x + col1_w + 18
    col2_w = 328
    col3_x = col2_x + col2_w + 18
    col3_w = tbl_x2 - col3_x - 22

    f_hdr = _mono(17, bold=True)
    d.text((col1_x, tbl_y1 + 23), h1, font=f_hdr, fill=ACCENT_YELLOW)
    d.text((col2_x, tbl_y1 + 23), h2, font=f_hdr, fill=ACCENT_CYAN)
    d.text((col3_x, tbl_y1 + 23), h3, font=f_hdr, fill=TEXT_WHITE)

    n = max(len(items), 1)
    body_top = tbl_y1 + hdr_h
    body_h = tbl_y2 - body_top
    row_h = body_h // n

    for idx, (c1, c2, c3) in enumerate(items):
        ry = body_top + idx * row_h
        ry_end = body_top + (idx + 1) * row_h if idx < n - 1 else tbl_y2 - 2

        if idx > 0:
            row_div = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
            ImageDraw.Draw(row_div).line([(tbl_x1 + 20, ry), (tbl_x2 - 20, ry)], fill=DIVIDER_SUBTLE, width=1)
            canvas.alpha_composite(row_div)

        # Column 1: solid yellow pill on row 1, cyan-tinted outline pill on others
        raw_c1 = c1.split("|", 1)[-1].strip() if "|" in c1 else c1
        c1_disp = (raw_c1 or f"ITEM {idx + 1}").upper()[:18]
        d = ImageDraw.Draw(canvas)
        f_c1 = _fit(d, c1_disp, _archivo, 20, 14, col1_w - 28)
        c1w, c1h = _text_size(d, c1_disp, f_c1)
        pill_h = 48
        py = ry + (ry_end - ry - pill_h) // 2

        pill_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
        pd = ImageDraw.Draw(pill_layer)
        if idx == 0:
            pd.rounded_rectangle((col1_x, py, col1_x + min(col1_w, c1w + 28), py + pill_h), radius=10, fill=(*ACCENT_YELLOW, 255))
            txt_c1 = BG_OBSIDIAN
        else:
            pd.rounded_rectangle(
                (col1_x, py, col1_x + min(col1_w, c1w + 28), py + pill_h),
                radius=10,
                fill=(14, 158, 248, 42),
                outline=(41, 197, 230, 180),
                width=2,
            )
            txt_c1 = TEXT_WHITE
        canvas.alpha_composite(pill_layer)
        d = ImageDraw.Draw(canvas)
        d.text((col1_x + 14, py + (pill_h - c1h) // 2 - 2), c1_disp, font=f_c1, fill=txt_c1)

        # Column 2: Best for (bold white Inter)
        f_c2 = _inter(24 if n <= 3 else 21 if n == 4 else 19, weight="Bold")
        l2 = _wrap(d, c2, f_c2, col2_w)[:3]
        lh2 = 31 if n <= 3 else 27 if n == 4 else 25
        y2 = ry + (ry_end - ry - len(l2) * lh2) // 2
        for ln in l2:
            d.text((col2_x, y2), ln, font=f_c2, fill=TEXT_WHITE)
            y2 += lh2

        # Column 3: Watchout (readable #CBD5E1 Inter)
        w3_txt = c3 if c3 else "Test on real work"
        f_c3 = _inter(22 if n <= 3 else 20 if n == 4 else 18, weight="Medium")
        l3 = _wrap(d, w3_txt, f_c3, col3_w)[:3]
        lh3 = 29 if n <= 3 else 26 if n == 4 else 24
        y3 = ry + (ry_end - ry - len(l3) * lh3) // 2
        for ln in l3:
            d.text((col3_x, y3), ln, font=f_c3, fill=TEXT_BODY)
            y3 += lh3

    _draw_footer_bar(canvas, cta_text=post.get("cta", ""), handle=handle, show_portrait_avatar=False)
    return _save_jpeg(canvas, output_path)


def render_linkedin_card(
    post: dict,
    output_path: pathlib.Path,
    slot_num: int = 1,
    total_slots: int = 3,
    handle: str = "@aiwithaftab",
) -> pathlib.Path:
    """Dispatch executive LinkedIn post to the matching STYLE_GUIDE.md 1080x1350 card."""
    style = post.get("card_style", "portrait_brief")
    if style == "saas_framework":
        return render_saas_framework(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    if style == "model_comparison":
        return render_model_comparison(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    return render_portrait_brief(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
