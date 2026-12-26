"""
Compact Executive 1080x1080 (1:1 sRGB JPEG) Renderer for LinkedIn (@aiwithaftab).

Locked official visual style (STYLE_GUIDE.md obsidian tokens + Aftab's personal brand rules):
  - Canvas:     1080x1080 px (compact 1:1 — zero wasted vertical space, tight line spacing!)
  - Padding:    top 34px, sides 52px, bottom 28px
  - Background: #050507 obsidian + 64x64px blueprint grid (1px rgba(255,255,255,0.04))
                + 3 ambient radial glows (blue 0.18, cyan 0.14, gold 0.08)
  - Surfaces:   card #0D141D (radius 18px, 2px cyan / #E5B82A featured border), header #06090E
  - Portrait:   Prominent transparent-edge hero cutout (`assets/aftab_portrait_cutout.png`)
                on EVERY image post with smooth shoulder-side (22%) + bottom fade
                and subtle cyan (#38BDF8) + warm gold (#FACC15) rim glow.
  - Branding:   "AI Agent, Automation & Consultant" | direct DM CTAs | zero Contra refs,
                zero eyebrow pills, zero slot counters.
  - Deps:       Pure Pillow (zero numpy/cv2 required on GitHub Actions).
"""

from __future__ import annotations

import pathlib
from typing import List, Tuple

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from linkedin_content_bank import to_ascii_clean

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
LOGO_PATH = ASSETS_DIR / "ai_with_aftab_logo.png"
PORTRAIT_PATH = ASSETS_DIR / "aftab_portrait.jpg"
PORTRAIT_CUTOUT_PATH = ASSETS_DIR / "aftab_portrait_cutout.png"

# Compact 1:1 canvas (eliminates tall vertical dead space on LinkedIn feed)
WIDTH, HEIGHT = 1080, 1080

PAD_TOP = 34
PAD_RIGHT = 52
PAD_BOTTOM = 28
PAD_LEFT = 52
CONTENT_W = WIDTH - PAD_LEFT - PAD_RIGHT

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

FOOTER_H = 68
FOOTER_DIV_Y = HEIGHT - PAD_BOTTOM - FOOTER_H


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


def _radial_glow_layer(cx: float, cy: float, radius: float, rgba: Tuple[int, int, int, int]) -> Image.Image:
    layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    r_inner = radius * 0.56
    d.ellipse((cx - r_inner, cy - r_inner, cx + r_inner, cy + r_inner), fill=rgba)
    return layer.filter(ImageFilter.GaussianBlur(radius=radius * 0.44))


def _build_obsidian_canvas() -> Image.Image:
    canvas = Image.new("RGBA", (WIDTH, HEIGHT), (*BG_OBSIDIAN, 255))
    g1 = _radial_glow_layer(WIDTH * 0.16, HEIGHT * 0.12, WIDTH * 0.42, (14, 158, 248, 46))
    g2 = _radial_glow_layer(WIDTH * 0.86, HEIGHT * 0.88, WIDTH * 0.40, (41, 197, 230, 36))
    g3 = _radial_glow_layer(WIDTH * 0.84, HEIGHT * 0.16, WIDTH * 0.32, (229, 184, 42, 22))
    canvas = Image.alpha_composite(canvas, g1)
    canvas = Image.alpha_composite(canvas, g2)
    canvas = Image.alpha_composite(canvas, g3)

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
    glow = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    ImageDraw.Draw(glow).text(xy, text, font=font, fill=glow_rgba)
    glow = glow.filter(ImageFilter.GaussianBlur(radius=12))
    canvas.alpha_composite(glow)
    ImageDraw.Draw(canvas).text(xy, text, font=font, fill=(*color, 255))


def _make_card_with_shadow(
    canvas: Image.Image,
    box: Tuple[int, int, int, int],
    radius: int = 18,
    fill_rgb: Tuple[int, int, int] = SURFACE_CARD,
    border_rgba: Tuple[int, int, int, int] = BORDER_CYAN,
    border_w: int = 2,
) -> None:
    x1, y1, x2, y2 = box
    sh = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((x1, y1 + 8, x2, y2 + 8), radius=radius, fill=(0, 0, 0, 102))
    sh = sh.filter(ImageFilter.GaussianBlur(radius=12))
    canvas.alpha_composite(sh)

    layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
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


def _circular_logo_avatar(size: int = 48, ring_rgb: Tuple[int, int, int] = ACCENT_BLUE, ring_w: int = 2) -> Image.Image:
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


def _load_hero_cutout(target_h: int = 415, side_fade_ratio: float = 0.22, bottom_start_ratio: float = 0.65) -> Image.Image:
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

    fade = Image.new("L", (tw, target_h), 255)
    fd = ImageDraw.Draw(fade)
    side_fade = int(tw * side_fade_ratio)
    for x in range(side_fade):
        t = (x / max(side_fade, 1)) ** 1.45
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


def _composite_header_portrait(canvas: Image.Image, target_h: int = 312, right_margin: int = 16, top_y: int = 12) -> Image.Image:
    hero = _load_hero_cutout(target_h=target_h, side_fade_ratio=0.22, bottom_start_ratio=0.63)
    hero_x = WIDTH - right_margin - hero.width
    cx = hero_x + hero.width // 2

    rim_cyan = _radial_glow_layer(cx - int(hero.width * 0.22), top_y + int(target_h * 0.44), int(target_h * 0.48), (*RIM_CYAN, 68))
    rim_gold = _radial_glow_layer(cx + int(hero.width * 0.24), top_y + int(target_h * 0.48), int(target_h * 0.46), (*RIM_GOLD, 56))
    canvas = Image.alpha_composite(canvas, rim_cyan)
    canvas = Image.alpha_composite(canvas, rim_gold)
    canvas.alpha_composite(hero, (hero_x, top_y))
    return canvas


def _draw_footer_bar(canvas: Image.Image, cta_text: str, handle: str = "@aiwithaftab") -> None:
    div_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    ImageDraw.Draw(div_layer).line([(PAD_LEFT, FOOTER_DIV_Y), (WIDTH - PAD_RIGHT, FOOTER_DIV_Y)], fill=DIVIDER_SUBTLE, width=1)
    canvas.alpha_composite(div_layer)

    av = _circular_logo_avatar(48, ring_rgb=ACCENT_BLUE, ring_w=2)
    ay = FOOTER_DIV_Y + 14
    canvas.alpha_composite(av, (PAD_LEFT, ay))

    d = ImageDraw.Draw(canvas)
    tx = PAD_LEFT + av.width + 14
    d.text((tx, ay + 2), "Aftab Hussain", font=_archivo(22), fill=TEXT_WHITE)
    d.text((tx, ay + 28), "AI Agent, Automation & Consultant", font=_mono(14, bold=False), fill=TEXT_MUTED)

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


# ==============================================================================
# ARCHETYPE 1: COMPACT PORTRAIT BRIEF (1080x1080, 415px Hero = 38.4% Height)
# ==============================================================================
def render_portrait_brief(
    post: dict,
    output_path: pathlib.Path,
    slot_num: int = 1,
    total_slots: int = 3,
    handle: str = "@aiwithaftab",
) -> pathlib.Path:
    canvas = _build_obsidian_canvas()
    ImageDraw.Draw(canvas).rectangle((0, 0, WIDTH, 6), fill=ACCENT_CYAN)

    # Large cutout/transparent-edge hero: 415px = 38.4% of 1080px height (fits 38-45% rule!)
    hero = _load_hero_cutout(target_h=415, side_fade_ratio=0.22, bottom_start_ratio=0.65)
    hero_x = (WIDTH - hero.width) // 2
    hero_y = 14
    cx = hero_x + hero.width // 2

    rim_cyan = _radial_glow_layer(cx - 95, hero_y + 178, 200, (*RIM_CYAN, 74))
    rim_gold = _radial_glow_layer(cx + 100, hero_y + 188, 192, (*RIM_GOLD, 62))
    canvas = Image.alpha_composite(canvas, rim_cyan)
    canvas = Image.alpha_composite(canvas, rim_gold)
    canvas.alpha_composite(hero, (hero_x, hero_y))

    # Compact name/role pill over lower chest/collar (far below chin!)
    d_m = ImageDraw.Draw(canvas)
    p_name = "AFTAB HUSSAIN"
    p_role = "AI AGENT | AUTOMATION | CONSULTANT"
    f_pname = _archivo(17)
    f_prole = _mono(11, bold=True)
    nw, _ = _text_size(d_m, p_name, f_pname)
    rw, _ = _text_size(d_m, p_role, f_prole)
    pill_w = max(nw, rw) + 48
    pill_h = 52
    pill_x1 = (WIDTH - pill_w) // 2
    pill_y1 = 314

    pill_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pill_layer)
    pd.rounded_rectangle((pill_x1, pill_y1 + 4, pill_x1 + pill_w, pill_y1 + pill_h + 4), radius=26, fill=(0, 0, 0, 140))
    pd.rounded_rectangle((pill_x1, pill_y1, pill_x1 + pill_w, pill_y1 + pill_h), radius=26, fill=(6, 9, 14, 236), outline=(56, 189, 248, 165), width=2)
    canvas.alpha_composite(pill_layer)

    d = ImageDraw.Draw(canvas)
    d.text(((WIDTH - nw) // 2, pill_y1 + 9), p_name, font=f_pname, fill=TEXT_WHITE)
    d.text(((WIDTH - rw) // 2, pill_y1 + 31), p_role, font=f_prole, fill=RIM_GOLD)

    # Tight centered headline & subtitle
    t1 = to_ascii_clean(post.get("title", "")).upper()
    t2 = to_ascii_clean(post.get("highlight", "")).upper()
    f_t1 = _fit(d, t1, _archivo, 54, 34, CONTENT_W)
    f_t2 = _fit(d, t2, _archivo, 44, 28, CONTENT_W)

    hy = 382
    tw1, _ = _text_size(d, t1, f_t1)
    d.text(((WIDTH - tw1) // 2, hy), t1, font=f_t1, fill=TEXT_WHITE)
    hy = d.textbbox(((WIDTH - tw1) // 2, hy), t1, font=f_t1)[3] + 4

    tw2, _ = _text_size(d, t2, f_t2)
    _draw_glow_text(canvas, ((WIDTH - tw2) // 2, hy), t2, f_t2, ACCENT_CYAN, (41, 197, 230, 72))
    hy = ImageDraw.Draw(canvas).textbbox(((WIDTH - tw2) // 2, hy), t2, font=f_t2)[3] + 10

    d = ImageDraw.Draw(canvas)
    sub = to_ascii_clean(post.get("subtitle", ""))
    f_sub = _inter(21, weight="Medium")
    for ln in _wrap(d, sub, f_sub, CONTENT_W - 20)[:2]:
        lw, _ = _text_size(d, ln, f_sub)
        d.text(((WIDTH - lw) // 2, hy), ln, font=f_sub, fill=TEXT_BODY)
        hy += 27

    # Snug stacked cards (zero wasted empty padding!)
    items = _normalize_items(post)[:4]
    n = max(len(items), 1)
    area_top = hy + 16
    area_bot = FOOTER_DIV_Y - 16
    gap = 12 if n <= 3 else 9
    card_h = min(124 if n <= 3 else 96, (area_bot - area_top - gap * (n - 1)) // n)
    total_h = n * card_h + (n - 1) * gap
    cy = area_top + max(0, (area_bot - area_top - total_h) // 2)

    for idx, (label, desc, extra) in enumerate(items, start=1):
        is_featured = idx == 1
        _make_card_with_shadow(
            canvas,
            (PAD_LEFT, cy, WIDTH - PAD_RIGHT, cy + card_h),
            radius=18,
            fill_rgb=SURFACE_CARD,
            border_rgba=BORDER_GOLD if is_featured else BORDER_CYAN,
            border_w=2,
        )
        chip_sz = 42 if n <= 3 else 36
        chip = _make_gradient_chip(chip_sz, radius=10, yellow=is_featured)
        chip_x = PAD_LEFT + 20
        chip_y = cy + (card_h - chip_sz) // 2
        canvas.alpha_composite(chip, (chip_x, chip_y))

        d = ImageDraw.Draw(canvas)
        nt = f"0{idx}"
        f_nt = _mono(18 if n <= 3 else 16, bold=True)
        nwc, nhc = _text_size(d, nt, f_nt)
        d.text((chip_x + (chip_sz - nwc) // 2, chip_y + (chip_sz - nhc) // 2 - 2), nt, font=f_nt, fill=BG_OBSIDIAN if is_featured else TEXT_WHITE)

        body_x = chip_x + chip_sz + 18
        body_w = (WIDTH - PAD_RIGHT - 20) - body_x
        body_txt = f"{desc} {extra}".strip() if extra else desc

        if label:
            clean_lbl = label.split("|", 1)[-1].strip() if "|" in label else label
            f_lbl = _archivo(20 if n <= 3 else 18)
            f_desc = _inter(21 if n <= 3 else 18, weight="Medium")
            lines = _wrap(d, body_txt, f_desc, body_w)[:2]
            lh = 25 if n <= 3 else 22
            block_h = 24 + len(lines) * lh
            ty = cy + (card_h - block_h) // 2
            d.text((body_x, ty), clean_lbl.upper()[:28], font=f_lbl, fill=ACCENT_YELLOW if is_featured else ACCENT_CYAN)
            ty += 24 if n <= 3 else 21
            for ln in lines:
                d.text((body_x, ty), ln, font=f_desc, fill=TEXT_BRIGHT)
                ty += lh
        else:
            f_desc = _inter(22 if n <= 3 else 19, weight="SemiBold")
            lines = _wrap(d, body_txt, f_desc, body_w)[:2]
            lh = 27 if n <= 3 else 23
            ty = cy + (card_h - len(lines) * lh) // 2
            for ln in lines:
                d.text((body_x, ty), ln, font=f_desc, fill=TEXT_WHITE)
                ty += lh

        cy += card_h + gap

    _draw_footer_bar(canvas, cta_text=post.get("cta", "DM 'AUDIT' TO DISCUSS"), handle=handle)
    return _save_jpeg(canvas, output_path)


# ==============================================================================
# ARCHETYPE 2: COMPACT SAAS FRAMEWORK (1080x1080, Prominent Portrait + Rail)
# ==============================================================================
def render_saas_framework(
    post: dict,
    output_path: pathlib.Path,
    slot_num: int = 1,
    total_slots: int = 3,
    handle: str = "@aiwithaftab",
) -> pathlib.Path:
    canvas = _build_obsidian_canvas()
    ImageDraw.Draw(canvas).rectangle((0, 0, WIDTH, 6), fill=ACCENT_CYAN)

    # Prominent portrait cutout on right with soft shoulder-side fade
    canvas = _composite_header_portrait(canvas, target_h=316, right_margin=16, top_y=12)

    d = ImageDraw.Draw(canvas)
    left_max_w = 602
    t1 = to_ascii_clean(post.get("title", "")).upper()
    t2 = to_ascii_clean(post.get("highlight", "")).upper()
    f_t1 = _fit(d, t1, _archivo, 58, 34, left_max_w)
    f_t2 = _fit(d, t2, _archivo, 50, 30, left_max_w)

    y = PAD_TOP + 12
    for ln in _wrap(d, t1, f_t1, left_max_w)[:2]:
        d.text((PAD_LEFT, y), ln, font=f_t1, fill=TEXT_WHITE)
        y += f_t1.size + 4
    y += 4
    for ln in _wrap(d, t2, f_t2, left_max_w)[:2]:
        _draw_glow_text(canvas, (PAD_LEFT, y), ln, f_t2, ACCENT_CYAN, (41, 197, 230, 72))
        y += f_t2.size + 4

    d = ImageDraw.Draw(canvas)
    y += 10
    d.rectangle((PAD_LEFT, y, PAD_LEFT + 116, y + 5), fill=ACCENT_CYAN)
    y += 16

    sub = to_ascii_clean(post.get("subtitle", ""))
    f_sub = _inter(22, weight="SemiBold")
    for ln in _wrap(d, sub, f_sub, left_max_w)[:3]:
        d.text((PAD_LEFT, y), ln, font=f_sub, fill=TEXT_BODY)
        y += 28

    # Tight connector rail + snug #0D141D cards
    items = _normalize_items(post)[:5]
    n = max(len(items), 1)
    area_top = max(y + 18, 324)
    area_bot = FOOTER_DIV_Y - 16
    gap = 12 if n <= 4 else 9
    card_h = min(142 if n <= 3 else 128 if n == 4 else 108, (area_bot - area_top - gap * (n - 1)) // n)
    total_h = n * card_h + (n - 1) * gap
    start_y = area_top + max(0, (area_bot - area_top - total_h) // 2)

    rail_x = PAD_LEFT + 24
    first_cy = start_y + card_h // 2
    last_cy = start_y + (n - 1) * (card_h + gap) + card_h // 2
    if n > 1:
        rail_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
        ImageDraw.Draw(rail_layer).line([(rail_x, first_cy), (rail_x, last_cy)], fill=(41, 197, 230, 128), width=4)
        canvas.alpha_composite(rail_layer)

    cy = start_y
    for idx, (label, desc, extra) in enumerate(items, start=1):
        is_featured = idx == 1
        chip_sz = 48 if n <= 4 else 42
        chip = _make_gradient_chip(chip_sz, radius=12, yellow=is_featured)
        canvas.alpha_composite(chip, (rail_x - chip_sz // 2, cy + (card_h - chip_sz) // 2))

        d = ImageDraw.Draw(canvas)
        nt = f"{idx:02d}"
        f_nt = _mono(19 if n <= 4 else 17, bold=True)
        nw, nh = _text_size(d, nt, f_nt)
        d.text((rail_x - nw // 2, cy + (card_h - nh) // 2 - 2), nt, font=f_nt, fill=BG_OBSIDIAN if is_featured else TEXT_WHITE)

        cx1 = PAD_LEFT + 66
        cx2 = WIDTH - PAD_RIGHT
        _make_card_with_shadow(
            canvas,
            (cx1, cy, cx2, cy + card_h),
            radius=18,
            fill_rgb=SURFACE_CARD,
            border_rgba=BORDER_GOLD if is_featured else BORDER_CYAN,
            border_w=2,
        )

        d = ImageDraw.Draw(canvas)
        clean_lbl = label.split("|", 1)[-1].strip() if "|" in label else label
        body_x = cx1 + 24
        body_w = cx2 - body_x - 22
        body_txt = f"{desc} {extra}".strip() if extra else desc

        if clean_lbl:
            f_lbl = _archivo(22 if n <= 4 else 19)
            f_desc = _inter(23 if n <= 3 else 21 if n == 4 else 18, weight="Medium")
            lines = _wrap(d, body_txt, f_desc, body_w)[:2]
            lh = 28 if n <= 3 else 26 if n == 4 else 23
            block_h = 27 + len(lines) * lh
            ty = cy + (card_h - block_h) // 2
            d.text((body_x, ty), clean_lbl.upper()[:28], font=f_lbl, fill=ACCENT_YELLOW if is_featured else TEXT_WHITE)
            ty += 28 if n <= 4 else 24
            for ln in lines:
                d.text((body_x, ty), ln, font=f_desc, fill=TEXT_BODY)
                ty += lh
        else:
            f_desc = _inter(23 if n <= 3 else 21, weight="SemiBold")
            lines = _wrap(d, body_txt, f_desc, body_w)[:2]
            lh = 29 if n <= 3 else 26
            ty = cy + (card_h - len(lines) * lh) // 2
            for ln in lines:
                d.text((body_x, ty), ln, font=f_desc, fill=TEXT_BRIGHT)
                ty += lh

        cy += card_h + gap

    _draw_footer_bar(canvas, cta_text=post.get("cta", ""), handle=handle)
    return _save_jpeg(canvas, output_path)


# ==============================================================================
# ARCHETYPE 3: COMPACT MODEL COMPARISON (1080x1080, Prominent Portrait + Table)
# ==============================================================================
def render_model_comparison(
    post: dict,
    output_path: pathlib.Path,
    slot_num: int = 1,
    total_slots: int = 3,
    handle: str = "@aiwithaftab",
) -> pathlib.Path:
    canvas = _build_obsidian_canvas()
    ImageDraw.Draw(canvas).rectangle((0, 0, WIDTH, 6), fill=ACCENT_YELLOW)

    # Prominent portrait cutout on right with soft shoulder-side fade
    canvas = _composite_header_portrait(canvas, target_h=308, right_margin=16, top_y=12)

    d = ImageDraw.Draw(canvas)
    left_max_w = 608
    t1 = to_ascii_clean(post.get("title", "")).upper()
    t2 = to_ascii_clean(post.get("highlight", "")).upper()
    f_t1 = _fit(d, t1, _archivo, 58, 34, left_max_w)
    f_t2 = _fit(d, t2, _archivo, 48, 30, left_max_w)

    y = PAD_TOP + 16
    for ln in _wrap(d, t1, f_t1, left_max_w)[:2]:
        d.text((PAD_LEFT, y), ln, font=f_t1, fill=TEXT_WHITE)
        y += f_t1.size + 4
    y += 4
    for ln in _wrap(d, t2, f_t2, left_max_w)[:2]:
        _draw_glow_text(canvas, (PAD_LEFT, y), ln, f_t2, ACCENT_YELLOW, (249, 223, 80, 62))
        y += f_t2.size + 4

    d = ImageDraw.Draw(canvas)
    y += 10
    d.rectangle((PAD_LEFT, y, PAD_LEFT + 116, y + 5), fill=ACCENT_YELLOW)
    y += 16

    sub = to_ascii_clean(post.get("subtitle", ""))
    f_sub = _inter(22, weight="SemiBold")
    for ln in _wrap(d, sub, f_sub, left_max_w)[:3]:
        d.text((PAD_LEFT, y), ln, font=f_sub, fill=TEXT_BODY)
        y += 28

    # Snug dark matrix table (tight row height — zero dead black voids!)
    items = _normalize_items(post)[:5]
    headers_raw = post.get("table_headers") or ("OPTION", "BEST FOR", "WATCHOUT")
    h1 = to_ascii_clean(headers_raw[0]).upper()[:16] if len(headers_raw) >= 1 else "OPTION"
    h2 = to_ascii_clean(headers_raw[1]).upper()[:20] if len(headers_raw) >= 2 else "BEST FOR"
    h3 = to_ascii_clean(headers_raw[2]).upper()[:20] if len(headers_raw) >= 3 else "WATCHOUT"

    n = max(len(items), 1)
    hdr_h = 54
    max_row_h = 132 if n <= 3 else 112 if n == 4 else 98
    tbl_x1, tbl_x2 = PAD_LEFT, WIDTH - PAD_RIGHT
    avail_top = max(y + 18, 316)
    avail_bot = FOOTER_DIV_Y - 18
    row_h = min(max_row_h, (avail_bot - avail_top - hdr_h) // n)
    tbl_h = hdr_h + row_h * n
    tbl_y1 = avail_top + max(0, (avail_bot - avail_top - tbl_h) // 2)
    tbl_y2 = tbl_y1 + tbl_h

    _make_card_with_shadow(canvas, (tbl_x1, tbl_y1, tbl_x2, tbl_y2), radius=18, fill_rgb=SURFACE_CARD, border_rgba=BORDER_CYAN, border_w=2)

    hdr_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hdr_layer)
    hd.rounded_rectangle((tbl_x1 + 2, tbl_y1 + 2, tbl_x2 - 2, tbl_y1 + hdr_h), radius=16, fill=(*SURFACE_CODE, 255))
    hd.rectangle((tbl_x1 + 2, tbl_y1 + hdr_h - 16, tbl_x2 - 2, tbl_y1 + hdr_h), fill=(*SURFACE_CODE, 255))
    hd.line([(tbl_x1 + 2, tbl_y1 + hdr_h), (tbl_x2 - 2, tbl_y1 + hdr_h)], fill=BORDER_CYAN, width=2)
    canvas.alpha_composite(hdr_layer)

    d = ImageDraw.Draw(canvas)
    col1_x = tbl_x1 + 22
    col1_w = 216
    col2_x = col1_x + col1_w + 18
    col2_w = 342
    col3_x = col2_x + col2_w + 18
    col3_w = tbl_x2 - col3_x - 20

    f_hdr = _mono(16, bold=True)
    d.text((col1_x, tbl_y1 + 18), h1, font=f_hdr, fill=ACCENT_YELLOW)
    d.text((col2_x, tbl_y1 + 18), h2, font=f_hdr, fill=ACCENT_CYAN)
    d.text((col3_x, tbl_y1 + 18), h3, font=f_hdr, fill=TEXT_WHITE)

    body_top = tbl_y1 + hdr_h
    for idx, (c1, c2, c3) in enumerate(items):
        ry = body_top + idx * row_h
        ry_end = ry + row_h
        if idx > 0:
            row_div = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
            ImageDraw.Draw(row_div).line([(tbl_x1 + 18, ry), (tbl_x2 - 18, ry)], fill=DIVIDER_SUBTLE, width=1)
            canvas.alpha_composite(row_div)

        raw_c1 = c1.split("|", 1)[-1].strip() if "|" in c1 else c1
        c1_disp = (raw_c1 or f"ITEM {idx + 1}").upper()[:18]
        d = ImageDraw.Draw(canvas)
        f_c1 = _fit(d, c1_disp, _archivo, 19, 13, col1_w - 24)
        c1w, c1h = _text_size(d, c1_disp, f_c1)
        pill_h = 44 if n <= 4 else 40
        py = ry + (row_h - pill_h) // 2

        pill_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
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

        f_c2 = _inter(22 if n <= 3 else 20 if n == 4 else 18, weight="Bold")
        l2 = _wrap(d, c2, f_c2, col2_w)[:2 if n >= 4 else 3]
        lh2 = 26 if n <= 3 else 24 if n == 4 else 22
        y2 = ry + (row_h - len(l2) * lh2) // 2
        for ln in l2:
            d.text((col2_x, y2), ln, font=f_c2, fill=TEXT_WHITE)
            y2 += lh2

        w3_txt = c3 if c3 else "Test on real work"
        f_c3 = _inter(20 if n <= 3 else 19 if n == 4 else 17, weight="Medium")
        l3 = _wrap(d, w3_txt, f_c3, col3_w)[:2 if n >= 4 else 3]
        lh3 = 25 if n <= 3 else 23 if n == 4 else 21
        y3 = ry + (row_h - len(l3) * lh3) // 2
        for ln in l3:
            d.text((col3_x, y3), ln, font=f_c3, fill=TEXT_BODY)
            y3 += lh3

    _draw_footer_bar(canvas, cta_text=post.get("cta", ""), handle=handle)
    return _save_jpeg(canvas, output_path)


def render_linkedin_card(
    post: dict,
    output_path: pathlib.Path,
    slot_num: int = 1,
    total_slots: int = 3,
    handle: str = "@aiwithaftab",
) -> pathlib.Path:
    """Dispatch executive LinkedIn post to the matching compact 1080x1080 card."""
    style = post.get("card_style", "portrait_brief")
    if style == "saas_framework":
        return render_saas_framework(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    if style == "model_comparison":
        return render_model_comparison(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    return render_portrait_brief(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
