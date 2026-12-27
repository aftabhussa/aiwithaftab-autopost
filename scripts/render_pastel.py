"""
Bright Pastel Graph-Grid Viral Infographic Post Renderer (1080x1350 sRGB JPEG) for @aiwithaftab.
Styled after the user's uploaded reference design:
  - Crisp light ice-blue graph-grid canvas with painted corner brush strokes
  - Outlined white centered brand pill (`AI with Aftab` + 1:1 logo)
  - Ultra-bold stacked Poppins-Black headline with pillar-accent color & sunburst rays
  - Outlined white subtitle pill
  - Rounded pastel hero showcase featuring our adorable 3D plush AI mascot (1 per pillar, $0 runtime!)
  - Outlined white section counter pill (e.g. `4 KEY TAKEAWAYS`)
  - Tactile glossy 3D-beveled rounded app tiles (Blue, Green, Purple, Deep Navy) with crisp white vector icons
  - Subtle centered `@aiwithaftab` footer watermark
  - Outputs RGB JPEG (required by Instagram Content Publishing Graph API!)
"""

from __future__ import annotations

import math
import pathlib
import random
from typing import Dict, List, Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
MASCOTS_DIR = ASSETS_DIR / "mascots"
LOGO_PATH = ASSETS_DIR / "ai_with_aftab_logo.png"

WIDTH, HEIGHT = 1080, 1350
MARGIN_X = 48

INK = (11, 15, 25)           # #0B0F19 crisp deep black
WHITE = (255, 255, 255)
MUTED = (107, 114, 128)      # subtle footer handle

# 4 glossy 3D tile colors matching the exact reference vibe
TILE_PALETTE = [
    ((22, 108, 240), (10, 62, 168), (88, 164, 255)),   # Royal Blue
    ((18, 168, 86), (8, 112, 54), (92, 224, 146)),     # Emerald Green
    ((132, 58, 228), (82, 26, 162), (186, 132, 255)),  # Vivid Violet
    ((18, 48, 118), (8, 24, 72), (76, 118, 198)),      # Deep Navy
]
MYTH_TILE = ((208, 34, 62), (138, 14, 34), (255, 112, 132))
FACT_TILE = ((14, 164, 84), (6, 108, 52), (96, 232, 156))

PILLAR_THEME: Dict[str, dict] = {
    "AI_CAREER_INCOME": {
        "bg": (255, 250, 235),
        "grid": (244, 226, 182),
        "accent": (180, 120, 12),
        "brush": (229, 184, 42),
        "mascot_bg": (252, 238, 198),
        "mascot_file": "AI_BUSINESS.jpg",
    },
    "AI_GUARDRAILS": {
        "bg": (232, 248, 252),
        "grid": (196, 228, 240),
        "accent": (14, 116, 144),
        "brush": (41, 197, 230),
        "mascot_bg": (200, 234, 246),
        "mascot_file": "AI_AUTOMATION.jpg",
    },
    "AI_TOOLS": {
        "bg": (236, 246, 255),
        "grid": (205, 228, 252),
        "accent": (10, 72, 255),
        "brush": (46, 134, 252),
        "mascot_bg": (196, 226, 252),
        "mascot_file": "AI_TOOLS.jpg",
    },
    "AI_LEARNING": {
        "bg": (241, 244, 255),
        "grid": (214, 212, 250),
        "accent": (109, 40, 217),
        "brush": (132, 82, 238),
        "mascot_bg": (222, 214, 252),
        "mascot_file": "AI_LEARNING.jpg",
    },
    "AI_BUSINESS": {
        "bg": (234, 250, 243),
        "grid": (196, 234, 216),
        "accent": (4, 138, 72),
        "brush": (22, 174, 96),
        "mascot_bg": (202, 240, 222),
        "mascot_file": "AI_BUSINESS.jpg",
    },
    "AI_AUTOMATION": {
        "bg": (238, 246, 255),
        "grid": (206, 226, 248),
        "accent": (10, 72, 255),
        "brush": (52, 138, 250),
        "mascot_bg": (214, 232, 250),
        "mascot_file": "AI_AUTOMATION.jpg",
    },
}


def _load_font(filename: str, size: int) -> ImageFont.FreeTypeFont:
    path = FONTS_DIR / filename
    if path.exists():
        return ImageFont.truetype(str(path), size=size)
    # Fallback chain
    for alt in ("Poppins-Black.ttf", "Poppins-Bold.ttf", "BebasNeue-Regular.ttf"):
        ap = FONTS_DIR / alt
        if ap.exists():
            return ImageFont.truetype(str(ap), size=size)
    return ImageFont.load_default()  # type: ignore[return-value]


def _fit_font(
    draw: ImageDraw.ImageDraw,
    text: str,
    font_file: str,
    start_size: int,
    min_size: int,
    max_width: int,
) -> ImageFont.FreeTypeFont:
    size = start_size
    while size >= min_size:
        f = _load_font(font_file, size)
        b = draw.textbbox((0, 0), text, font=f)
        if (b[2] - b[0]) <= max_width:
            return f
        size -= 3
    return _load_font(font_file, min_size)


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> List[str]:
    words = text.split()
    if not words:
        return []
    lines: List[str] = []
    cur = words[0]
    for w in words[1:]:
        cand = f"{cur} {w}"
        if draw.textbbox((0, 0), cand, font=font)[2] <= max_width:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def _draw_brush_strokes(canvas: Image.Image, brush_rgb: Tuple[int, int, int], seed: str) -> Image.Image:
    overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    rng = random.Random(seed)

    # Top-left & bottom-right textured diagonal paint strokes (matching reference corners!)
    def stroke_cluster(x0: int, y0: int, angle_deg: float, count: int) -> None:
        rad = math.radians(angle_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        for i in range(count):
            offset = (i - count // 2) * rng.randint(14, 24)
            length = rng.randint(120, 260)
            thick = rng.randint(10, 24)
            px = x0 - sa * offset
            py = y0 + ca * offset
            x1 = px + ca * length
            y1 = py + sa * length
            alpha = rng.randint(95, 165)
            d.line([(px, py), (x1, y1)], fill=(*brush_rgb, alpha), width=thick)
            # Dry-brush speckles
            for _ in range(4):
                t = rng.random()
                sx = px + (x1 - px) * t + rng.randint(-12, 12)
                sy = py + (y1 - py) * t + rng.randint(-12, 12)
                r = rng.randint(2, 6)
                d.ellipse((sx - r, sy - r, sx + r, sy + r), fill=(*brush_rgb, alpha))

    stroke_cluster(10, 30, -32, 6)
    stroke_cluster(WIDTH - 140, HEIGHT - 40, -32, 6)
    stroke_cluster(WIDTH - 40, 120, 36, 3)
    stroke_cluster(-20, HEIGHT - 160, 36, 3)

    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=0.8))
    return Image.alpha_composite(canvas, overlay)


def _draw_background(theme: dict, seed: str) -> Image.Image:
    base = Image.new("RGBA", (WIDTH, HEIGHT), (*theme["bg"], 255))
    grid = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    step = 48
    for x in range(0, WIDTH, step):
        gd.line([(x, 0), (x, HEIGHT)], fill=(*theme["grid"], 210), width=2)
    for y in range(0, HEIGHT, step):
        gd.line([(0, y), (WIDTH, y)], fill=(*theme["grid"], 210), width=2)
    base = Image.alpha_composite(base, grid)
    base = _draw_brush_strokes(base, theme["brush"], seed)
    return base


def _draw_shadow_pill(
    canvas: Image.Image,
    box: Tuple[int, int, int, int],
    radius: int,
    fill: Tuple[int, int, int] = WHITE,
    outline: Tuple[int, int, int] = INK,
    border_w: int = 3,
    shadow_offset: int = 6,
) -> Image.Image:
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle(
        (box[0], box[1] + shadow_offset, box[2], box[3] + shadow_offset),
        radius=radius,
        fill=(15, 23, 42, 42),
    )
    sh = sh.filter(ImageFilter.GaussianBlur(radius=6))
    out = Image.alpha_composite(canvas, sh)
    d = ImageDraw.Draw(out)
    d.rounded_rectangle(box, radius=radius, fill=(*fill, 255), outline=(*outline, 255), width=border_w)
    return out


def _draw_rays(draw: ImageDraw.ImageDraw, cx: int, cy: int, side: int, color: Tuple[int, int, int], scale: float = 1.0) -> None:
    """Draw 3 playful outward-fanning sunburst accent rays on left (side=-1) or right (side=1)."""
    angles = (-38, 0, 38)
    for ang in angles:
        rad = math.radians(ang)
        # Inner start points spaced slightly vertically so rays FAN out (never form an arrow!)
        r_inner = 18 * scale
        r_outer = (56 if ang == 0 else 50) * scale
        x0 = cx + side * int(math.cos(rad) * r_inner)
        y0 = cy + int(math.sin(rad) * (r_inner + 14 * scale))
        x1 = cx + side * int(math.cos(rad) * r_outer)
        y1 = cy + int(math.sin(rad) * (r_outer + 14 * scale))
        lw = max(6, int(10 * scale))
        draw.line([(x0, y0), (x1, y1)], fill=(*color, 255), width=lw)
        rr = lw / 2.0
        draw.ellipse((x0 - rr, y0 - rr, x0 + rr, y0 + rr), fill=(*color, 255))
        draw.ellipse((x1 - rr, y1 - rr, x1 + rr, y1 + rr), fill=(*color, 255))


def _draw_vector_icon(draw: ImageDraw.ImageDraw, kind: str, cx: int, cy: int, size: int = 58) -> None:
    """Crisp white flat icons inside each glossy 3D bottom tile."""
    r = size // 2
    col = (255, 255, 255, 255)
    w = 5
    if kind == "calendar":
        draw.rounded_rectangle((cx - r, cy - r + 6, cx + r, cy + r), radius=8, outline=col, width=w)
        draw.line([(cx - r, cy - r + 20), (cx + r, cy - r + 20)], fill=col, width=w)
        draw.line([(cx - 12, cy - r), (cx - 12, cy - r + 12)], fill=col, width=w)
        draw.line([(cx + 12, cy - r), (cx + 12, cy - r + 12)], fill=col, width=w)
        for gx in (-12, 0, 12):
            for gy in (4, 16):
                draw.ellipse((cx + gx - 3, cy + gy - 3, cx + gx + 3, cy + gy + 3), fill=col)
    elif kind == "image":
        draw.rounded_rectangle((cx - r, cy - r + 5, cx + r, cy + r - 3), radius=8, outline=col, width=w)
        draw.ellipse((cx - 16, cy - 12, cx - 4, cy), fill=col)
        draw.polygon([(cx - r + 7, cy + r - 9), (cx - 4, cy + 2), (cx + 8, cy + 14), (cx + 16, cy + 4), (cx + r - 7, cy + r - 9)], fill=col)
    elif kind == "chat":
        # Clean outlined speech bubble + small overlapping white bubble with tail
        draw.rounded_rectangle((cx - r, cy - r + 6, cx + 12, cy + 12), radius=14, outline=col, width=w)
        draw.polygon([(cx - 12, cy + 10), (cx - 18, cy + 20), (cx - 2, cy + 12)], fill=col)
        draw.rounded_rectangle((cx - 8, cy - 8, cx + r, cy + r - 4), radius=13, fill=col)
        draw.polygon([(cx + 10, cy + r - 7), (cx + 18, cy + r + 3), (cx + 2, cy + r - 5)], fill=col)
        for dx in (-14, -4):
            draw.ellipse((cx + dx - 3, cy - 8, cx + dx + 3, cy - 2), fill=col)
    elif kind == "chart":
        bars = [(-20, 10), (-6, 0), (8, -10)]
        for bx, top_off in bars:
            draw.rectangle((cx + bx, cy + top_off, cx + bx + 10, cy + r - 2), fill=col)
        draw.line([(cx - 24, cy + 4), (cx - 2, cy - 8), (cx + 22, cy - 22)], fill=col, width=w)
        draw.polygon([(cx + 24, cy - 24), (cx + 10, cy - 22), (cx + 22, cy - 10)], fill=col)
    elif kind == "check":
        draw.rounded_rectangle((cx - r + 2, cy - r + 2, cx + r - 2, cy + r - 2), radius=10, outline=col, width=w)
        draw.line([(cx - 13, cy + 2), (cx - 3, cy + 12), (cx + 15, cy - 10)], fill=col, width=6)
    elif kind == "cross":
        draw.ellipse((cx - r + 2, cy - r + 2, cx + r - 2, cy + r - 2), outline=col, width=w)
        draw.line([(cx - 12, cy - 12), (cx + 12, cy + 12)], fill=col, width=6)
        draw.line([(cx + 12, cy - 12), (cx - 12, cy + 12)], fill=col, width=6)
    elif kind == "code":
        draw.line([(cx - 10, cy - 14), (cx - 24, cy), (cx - 10, cy + 14)], fill=col, width=w)
        draw.line([(cx + 10, cy - 14), (cx + 24, cy), (cx + 10, cy + 14)], fill=col, width=w)
        draw.line([(cx + 5, cy - 18), (cx - 5, cy + 18)], fill=col, width=w)
    elif kind == "sparkle":
        pts = [
            (cx, cy - r), (cx + 8, cy - 8), (cx + r, cy), (cx + 8, cy + 8),
            (cx, cy + r), (cx - 8, cy + 8), (cx - r, cy), (cx - 8, cy - 8),
        ]
        draw.polygon(pts, fill=col)
    else:
        draw.ellipse((cx - r + 4, cy - r + 4, cx + r - 4, cy + r - 4), outline=col, width=w)
        draw.ellipse((cx - 8, cy - 8, cx + 8, cy + 8), fill=col)


def _draw_glossy_tile(
    canvas: Image.Image,
    box: Tuple[int, int, int, int],
    colors: Tuple[Tuple[int, int, int], Tuple[int, int, int], Tuple[int, int, int]],
    icon_kind: str,
    label: str,
    sublabel: str = "",
    compact: bool = False,
) -> Image.Image:
    """Render a tactile glossy 3D rounded app tile matching the reference bottom row."""
    main_col, dark_col, hi_col = colors
    x0, y0, x1, y1 = box
    rad = 32

    # Soft drop shadow
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle((x0 + 2, y0 + 10, x1 + 2, y1 + 12), radius=rad, fill=(10, 20, 45, 78))
    sh = sh.filter(ImageFilter.GaussianBlur(radius=9))
    canvas = Image.alpha_composite(canvas, sh)

    # 3D dark bottom bevel + main tile body
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((x0, y0 + 5, x1, y1 + 6), radius=rad, fill=(*dark_col, 255))
    d.rounded_rectangle((x0, y0, x1, y1), radius=rad, fill=(*main_col, 255), outline=(*dark_col, 255), width=3)

    # Subtle glossy inner top highlight rim
    gloss = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(gloss)
    gd.rounded_rectangle((x0 + 5, y0 + 4, x1 - 5, y0 + (y1 - y0) // 2), radius=rad - 4, fill=(*hi_col, 55))
    gd.rounded_rectangle((x0 + 3, y0 + 3, x1 - 3, y1 - 3), radius=rad - 2, outline=(255, 255, 255, 95), width=2)
    canvas = Image.alpha_composite(canvas, gloss)

    d = ImageDraw.Draw(canvas)
    tw = x1 - x0
    th = y1 - y0
    cx = (x0 + x1) // 2

    if compact:
        # 4-across vertical tile (icon on top, wrapped centered bold label below)
        icon_y = y0 + 58
        _draw_vector_icon(d, icon_kind, cx, icon_y, size=50)
        f_lbl = _load_font("Poppins-Bold.ttf", 21)
        lines = _wrap_text(d, label, f_lbl, tw - 24)[:4]
        line_h = 25
        ty = y0 + 104 + max(0, (th - 118 - len(lines) * line_h) // 2)
        for line in lines:
            lb = d.textbbox((0, 0), line, font=f_lbl)
            d.text((cx - (lb[2] - lb[0]) // 2, ty), line, font=f_lbl, fill=WHITE)
            ty += line_h
    else:
        # Wider 2- or 3-across tile (crisp icon + optional yellow tag + larger readable text)
        _draw_vector_icon(d, icon_kind, cx, y0 + 48, size=48)
        cur_y = y0 + 88
        if sublabel:
            f_sub = _fit_font(d, sublabel, "Poppins-Black.ttf", 19, 14, tw - 28)
            sb = d.textbbox((0, 0), sublabel, font=f_sub)
            d.text((cx - (sb[2] - sb[0]) // 2, cur_y), sublabel, font=f_sub, fill=(254, 240, 138))
            cur_y += 28
        f_size = 22 if tw > 380 else 19
        f_lbl = _load_font("Poppins-Bold.ttf", f_size)
        max_lines = 4 if tw > 380 else 5
        lines = _wrap_text(d, label, f_lbl, tw - 32)[:max_lines]
        line_h = f_size + 6
        ty = cur_y + max(0, (y1 - 16 - cur_y - len(lines) * line_h) // 2)
        for line in lines:
            lb = d.textbbox((0, 0), line, font=f_lbl)
            d.text((cx - (lb[2] - lb[0]) // 2, ty), line, font=f_lbl, fill=WHITE)
            ty += line_h

    return canvas


def _shorten_for_compact_tile(text: str, max_words: int = 11) -> str:
    """Keep 4-column tiles punchy & avoid awkward trailing conjunctions."""
    clean = str(text).strip().replace("—", "-")
    if " - " in clean:
        head, tail = clean.split(" - ", 1)
        if len(head) <= 18:
            clean = f"{head}: {tail}"
    words = clean.split()
    if len(words) <= max_words:
        return clean
    trimmed = words[:max_words]
    while trimmed and trimmed[-1].lower().strip(".,;:") in ("&", "and", "or", "to", "of", "in", "for", "with", "the", "a"):
        trimmed.pop()
    return " ".join(trimmed).rstrip(".,;:") + "..."


def _draw_mascot_stage(canvas: Image.Image, theme: dict, post: dict) -> Image.Image:
    stage_x0, stage_y0 = 132, 470
    stage_x1, stage_y1 = WIDTH - 132, 875
    sw, sh = stage_x1 - stage_x0, stage_y1 - stage_y0
    rad = 42

    # Soft shadow under mascot card
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle((stage_x0, stage_y0 + 10, stage_x1, stage_y1 + 12), radius=rad, fill=(24, 58, 128, 38))
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=14))
    canvas = Image.alpha_composite(canvas, shadow)

    # Rounded mask
    mask = Image.new("L", (sw, sh), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle((0, 0, sw, sh), radius=rad, fill=255)

    mascot_path = MASCOTS_DIR / theme["mascot_file"]
    if mascot_path.exists():
        im = Image.open(mascot_path).convert("RGB")
        # Sample left-top edge color to build a seamless matching pastel backdrop
        edge_col = im.getpixel((6, 6))
        panel = Image.new("RGBA", (sw, sh), (*edge_col, 255))
        # Fit FULL mascot height cleanly inside the card (zero cropped ears or feet!)
        scale = min((sw - 60) / im.width, (sh - 20) / im.height)
        nw, nh = int(im.width * scale), int(im.height * scale)
        im_fit = im.resize((nw, nh), Image.Resampling.LANCZOS).convert("RGBA")
        # Soft feather mask on left/right edges so mascot blends seamlessly into panel
        fmask = Image.new("L", (nw, nh), 255)
        fd = ImageDraw.Draw(fmask)
        feather = 36
        for i in range(feather):
            a = int(255 * (i / feather))
            fd.line([(i, 0), (i, nh)], fill=a)
            fd.line([(nw - 1 - i, 0), (nw - 1 - i, nh)], fill=a)
        panel.paste(im_fit, ((sw - nw) // 2, (sh - nh) // 2), fmask)
    else:
        panel = Image.new("RGBA", (sw, sh), (*theme["mascot_bg"], 255))

    # Draw playful corner rays inside the mascot showcase (just like the reference!)
    pd = ImageDraw.Draw(panel)
    _draw_rays(pd, 165, 118, -1, theme["accent"], scale=0.80)
    _draw_rays(pd, sw - 165, 118, 1, theme["accent"], scale=0.80)

    canvas.paste(panel, (stage_x0, stage_y0), mask)
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((stage_x0, stage_y0, stage_x1, stage_y1), radius=rad, outline=(255, 255, 255, 220), width=5)
    return canvas


def render_pastel_mascot(
    post: dict,
    output_path: pathlib.Path,
    slot_num: int = 1,
    total_slots: int = 15,
    handle: str = "@aiwithaftab",
) -> pathlib.Path:
    """Render a bright pastel graph-grid viral infographic JPEG (1080x1350 sRGB)."""
    pillar = post.get("pillar", "AI_TOOLS")
    theme = PILLAR_THEME.get(pillar, PILLAR_THEME["AI_TOOLS"])
    accent = theme["accent"]

    canvas = _draw_background(theme, seed=post["id"])
    draw = ImageDraw.Draw(canvas)

    # 1) Top centered outlined brand pill (`AI with Aftab` + logo)
    pill_w, pill_h = 330, 68
    px0 = (WIDTH - pill_w) // 2
    py0 = 42
    canvas = _draw_shadow_pill(canvas, (px0, py0, px0 + pill_w, py0 + pill_h), radius=34, border_w=3, shadow_offset=4)
    draw = ImageDraw.Draw(canvas)
    brand_txt = "AI with Aftab"
    f_brand = _load_font("Poppins-Black.ttf", 30)
    bb = draw.textbbox((0, 0), brand_txt, font=f_brand)
    bw = bb[2] - bb[0]
    logo_sz = 46
    total_bw = logo_sz + 12 + bw
    bx = (WIDTH - total_bw) // 2
    if LOGO_PATH.exists():
        logo = Image.open(LOGO_PATH).convert("RGBA").resize((logo_sz, logo_sz), Image.Resampling.LANCZOS)
        # Put logo inside a tiny dark circle so the neon lightbulb pops on white!
        ld = ImageDraw.Draw(canvas)
        ld.ellipse((bx, py0 + 11, bx + logo_sz, py0 + 11 + logo_sz), fill=(10, 14, 22, 255))
        canvas.alpha_composite(logo, (bx, py0 + 11))
    draw = ImageDraw.Draw(canvas)
    draw.text((bx + logo_sz + 12, py0 + 14), brand_txt, font=f_brand, fill=INK)

    # 2) Stacked Ultra-Bold Hero Headline (`title` black + `highlight` electric accent) + rays!
    max_head_w = WIDTH - 200
    title_txt = str(post["title"]).upper().strip()
    hl_txt = str(post["highlight"]).upper().strip()
    f_t1 = _fit_font(draw, title_txt, "Poppins-Black.ttf", 96, 54, max_head_w)
    f_t2 = _fit_font(draw, hl_txt, "Poppins-Black.ttf", 92, 46, max_head_w)

    tb1 = draw.textbbox((0, 0), title_txt, font=f_t1)
    w1, h1 = tb1[2] - tb1[0], tb1[3] - tb1[1]
    y1 = 132
    draw.text(((WIDTH - w1) // 2, y1 - tb1[1]), title_txt, font=f_t1, fill=INK)

    tb2 = draw.textbbox((0, 0), hl_txt, font=f_t2)
    w2, h2 = tb2[2] - tb2[0], tb2[3] - tb2[1]
    y2 = y1 + h1 + 16
    draw.text(((WIDTH - w2) // 2, y2 - tb2[1]), hl_txt, font=f_t2, fill=accent)

    # Playful flanking rays beside the stacked title!
    ray_y = (y1 + y2 + h2) // 2
    ray_left_x = max(72, (WIDTH - max(w1, w2)) // 2 - 22)
    ray_right_x = min(WIDTH - 72, (WIDTH + max(w1, w2)) // 2 + 22)
    _draw_rays(draw, ray_left_x, ray_y, -1, accent, scale=0.95)
    _draw_rays(draw, ray_right_x, ray_y, 1, accent, scale=0.95)

    # 3) Outlined White Subtitle Pill
    sub_txt = str(post["subtitle"]).strip()
    sub_max_w = WIDTH - 140
    f_sub = _fit_font(draw, sub_txt, "Poppins-Bold.ttf", 25, 19, sub_max_w - 54)
    sub_lines = _wrap_text(draw, sub_txt, f_sub, sub_max_w - 54)
    sub_display = " ".join(sub_lines[:2])
    sb = draw.textbbox((0, 0), sub_display, font=f_sub)
    if (sb[2] - sb[0]) > sub_max_w - 48:
        sub_display = sub_lines[0]
        sb = draw.textbbox((0, 0), sub_display, font=f_sub)
    sw = min(WIDTH - 96, max(440, (sb[2] - sb[0]) + 64))
    sh = 64
    sx0 = (WIDTH - sw) // 2
    sy0 = max(368, y2 + h2 + 30)
    canvas = _draw_shadow_pill(canvas, (sx0, sy0, sx0 + sw, sy0 + sh), radius=32, border_w=3, shadow_offset=4)
    draw = ImageDraw.Draw(canvas)
    draw.text((sx0 + (sw - (sb[2] - sb[0])) // 2, sy0 + (sh - (sb[3] - sb[1])) // 2 - sb[1]), sub_display, font=f_sub, fill=INK)

    # 4) Center Rounded Hero Mascot Stage (pastel backdrop + adorable 3D mascot!)
    canvas = _draw_mascot_stage(canvas, theme, post)

    # 5) Middle Outlined White Section Counter Pill (`4 KEY TAKEAWAYS`, etc.)
    layout = post.get("layout", "checklist")
    items = post.get("items", [])
    n_items = len(items)
    section_word = {
        "checklist": "KEY TAKEAWAYS",
        "tool_card": "QUICK HIGHLIGHTS",
        "myth_fact": "SIDES COMPARED",
        "prompt_box": "PROMPT STEPS",
        "stat_tip": "PRO STEPS",
    }.get(layout, "KEY POINTS")

    sec_w, sec_h = 560, 74
    mx0 = (WIDTH - sec_w) // 2
    my0 = 908
    canvas = _draw_shadow_pill(canvas, (mx0, my0, mx0 + sec_w, my0 + sec_h), radius=37, border_w=3, shadow_offset=5)
    draw = ImageDraw.Draw(canvas)
    f_num = _load_font("Poppins-Black.ttf", 48)
    f_sec = _load_font("Poppins-Black.ttf", 34)
    num_s = str(n_items)
    nb = draw.textbbox((0, 0), num_s, font=f_num)
    kb = draw.textbbox((0, 0), section_word, font=f_sec)
    tot_s = (nb[2] - nb[0]) + 18 + (kb[2] - kb[0])
    tx = (WIDTH - tot_s) // 2
    draw.text((tx, my0 + (sec_h - (nb[3] - nb[1])) // 2 - nb[1]), num_s, font=f_num, fill=accent)
    draw.text((tx + (nb[2] - nb[0]) + 18, my0 + (sec_h - (kb[3] - kb[1])) // 2 - kb[1]), section_word, font=f_sec, fill=INK)

    # 6) Bottom Tactile Glossy 3D App Tiles!
    tile_top = 1012
    tile_bot = 1282
    gap = 18
    usable_w = WIDTH - 2 * MARGIN_X

    if layout == "myth_fact" and n_items >= 2:
        tw = (usable_w - gap) // 2
        m_lbl, m_txt = items[0][0], items[0][1]
        f_lbl, f_txt = items[1][0], items[1][1]
        canvas = _draw_glossy_tile(canvas, (MARGIN_X, tile_top, MARGIN_X + tw, tile_bot), MYTH_TILE, "cross", str(m_txt), str(m_lbl).upper(), compact=False)
        canvas = _draw_glossy_tile(canvas, (MARGIN_X + tw + gap, tile_top, MARGIN_X + 2 * tw + gap, tile_bot), FACT_TILE, "check", str(f_txt), str(f_lbl).upper(), compact=False)
    elif layout == "tool_card" and n_items >= 3:
        tw = (usable_w - 2 * gap) // 3
        icons = ("sparkle", "calendar", "chart")
        for i in range(3):
            lbl, desc = items[i][0], items[i][1]
            tx0 = MARGIN_X + i * (tw + gap)
            canvas = _draw_glossy_tile(canvas, (tx0, tile_top, tx0 + tw, tile_bot), TILE_PALETTE[i], icons[i], str(desc), str(lbl).upper(), compact=False)
    elif n_items == 3:
        tw = (usable_w - 2 * gap) // 3
        icons = ("calendar", "code", "chart")
        for i in range(3):
            tx0 = MARGIN_X + i * (tw + gap)
            canvas = _draw_glossy_tile(canvas, (tx0, tile_top, tx0 + tw, tile_bot), TILE_PALETTE[i], icons[i], str(items[i]), f"STEP 0{i+1}", compact=False)
    else:
        # 4 glossy tiles across (signature reference layout!)
        count = min(4, n_items)
        tw = (usable_w - (count - 1) * gap) // max(count, 1)
        icons = ("calendar", "image", "chat", "chart") if layout != "prompt_box" else ("code", "sparkle", "check", "chart")
        for i in range(count):
            raw = items[i]
            txt = f"{raw[0]}: {raw[1]}" if isinstance(raw, (list, tuple)) else str(raw)
            short = _shorten_for_compact_tile(txt, max_words=11 if layout != "prompt_box" else 10)
            tx0 = MARGIN_X + i * (tw + gap)
            canvas = _draw_glossy_tile(canvas, (tx0, tile_top, tx0 + tw, tile_bot), TILE_PALETTE[i % 4], icons[i % 4], short, compact=True)

    # 7) Clean centered bottom watermark handle (`@aiwithaftab`)
    draw = ImageDraw.Draw(canvas)
    f_foot = _load_font("Poppins-Bold.ttf", 24)
    fb = draw.textbbox((0, 0), handle, font=f_foot)
    draw.text(((WIDTH - (fb[2] - fb[0])) // 2, 1300), handle, font=f_foot, fill=(*MUTED, 255))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(output_path, format="JPEG", quality=92, optimize=True, progressive=True)
    return output_path
