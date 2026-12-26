"""
Additional 4 distinct branded styles (1080x1350 sRGB JPEG) for @aiwithaftab:
  - founder_portrait   : Royal-Blue & White authority card featuring Aftab's REAL headshot
  - breaking_news_text : Clean editorial white-paper AI NEWS BRIEF card (paired with native FB text post)
  - dark_grid_tech     : Obsidian #050507 grid + #F9DF50 highlighter-yellow + glowing terminal card
  - split_editorial    : Warm cream paper-grid (#F7F6F2) + #D96B43 coral accent editorial card
"""

from __future__ import annotations

import pathlib
import random
from typing import List, Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
LOGO_PATH = ASSETS_DIR / "ai_with_aftab_logo.png"
PORTRAIT_PATH = ASSETS_DIR / "aftab_portrait.jpg"
CUTOUT_PATH = ASSETS_DIR / "aftab_portrait_cutout.png"

WIDTH, HEIGHT = 1080, 1350


def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    p = FONTS_DIR / name
    if p.exists():
        return ImageFont.truetype(str(p), size=size)
    for alt in ("Poppins-Bold.ttf", "BebasNeue-Regular.ttf", "JetBrainsMono-Bold.ttf"):
        ap = FONTS_DIR / alt
        if ap.exists():
            return ImageFont.truetype(str(ap), size=size)
    return ImageFont.load_default()  # type: ignore[return-value]


def _fit(draw: ImageDraw.ImageDraw, text: str, font_name: str, start: int, minimum: int, max_w: int) -> ImageFont.FreeTypeFont:
    s = start
    while s >= minimum:
        f = _font(font_name, s)
        b = draw.textbbox((0, 0), text, font=f)
        if b[2] - b[0] <= max_w:
            return f
        s -= 3
    return _font(font_name, minimum)


def _wrap(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int) -> List[str]:
    words = text.split()
    if not words:
        return []
    out: List[str] = []
    cur = words[0]
    for w in words[1:]:
        cand = f"{cur} {w}"
        if draw.textbbox((0, 0), cand, font=font)[2] <= max_w:
            cur = cand
        else:
            out.append(cur)
            cur = w
    out.append(cur)
    return out


def _flatten_items(post: dict) -> List[str]:
    out: List[str] = []
    for raw in post.get("items", []):
        if isinstance(raw, (list, tuple)) and len(raw) >= 2:
            out.append(f"{raw[0]}: {raw[1]}")
        else:
            out.append(str(raw))
    return out


def _circular_portrait(size: int, border_col: Tuple[int, int, int] = (249, 223, 80), border_w: int = 8) -> Image.Image:
    out = Image.new("RGBA", (size + border_w * 2, size + border_w * 2), (0, 0, 0, 0))
    od = ImageDraw.Draw(out)
    od.ellipse((0, 0, size + border_w * 2 - 1, size + border_w * 2 - 1), fill=(*border_col, 255))
    if PORTRAIT_PATH.exists():
        im = Image.open(PORTRAIT_PATH).convert("RGB")
        # Slight upward crop bias to keep face centered nicely
        w, h = im.size
        side = min(w, h)
        left = (w - side) // 2
        top = max(0, (h - side) // 4)
        crop = im.crop((left, top, left + side, top + side)).resize((size, size), Image.Resampling.LANCZOS)
        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
        out.paste(crop.convert("RGBA"), (border_w, border_w), mask)
    return out


def _save_jpg(canvas: Image.Image, output_path: pathlib.Path) -> pathlib.Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(output_path, format="JPEG", quality=92, optimize=True, progressive=True)
    return output_path


def _faded_cutout(target_h: int, fade_bottom_pct: float = 0.28, opacity: float = 1.0) -> Image.Image:
    """Load Aftab's transparent RGBA cutout and apply a silky smooth bottom edge fade (no circle!)."""
    if CUTOUT_PATH.exists():
        im = Image.open(CUTOUT_PATH).convert("RGBA")
    elif PORTRAIT_PATH.exists():
        im = Image.open(PORTRAIT_PATH).convert("RGBA")
    else:
        return Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    scale = target_h / max(1, im.height)
    nw = max(1, int(round(im.width * scale)))
    nh = max(1, int(round(target_h)))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)

    # Apply smooth bottom alpha fade + optional overall opacity
    r, g, b, a = im.split()
    fade_start = int(nh * (1.0 - max(0.05, min(0.85, fade_bottom_pct))))
    fade_len = max(1, nh - fade_start)
    lut_y = [1.0 if y < fade_start else max(0.0, 1.0 - ((y - fade_start) / fade_len) ** 1.4) for y in range(nh)]
    alpha_px = a.load()
    for y in range(nh):
        mult = lut_y[y] * opacity
        if mult >= 0.999:
            continue
        for x in range(nw):
            alpha_px[x, y] = int(alpha_px[x, y] * mult)
    return Image.merge("RGBA", (r, g, b, a))


# ==============================================================================
# STYLE 2: FOUNDER PORTRAIT (Large transparent faded cutout — authority poster!)
# ==============================================================================
def render_founder_portrait(post: dict, output_path: pathlib.Path, slot_num: int = 1, total_slots: int = 15, handle: str = "@aiwithaftab") -> pathlib.Path:
    # Deep obsidian-navy blueprint gradient matching STYLE_GUIDE.md identity
    canvas = Image.new("RGBA", (WIDTH, HEIGHT), (8, 28, 72, 255))
    grad = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(HEIGHT):
        t = y / HEIGHT
        r = int(12 * (1 - t) + 5 * t)
        g = int(52 * (1 - t) + 12 * t)
        b = int(134 * (1 - t) + 28 * t)
        gd.line([(0, y), (WIDTH, y)], fill=(r, g, b, 255))
    canvas = Image.alpha_composite(canvas, grad)

    # Soft cyan backlight glow right behind Aftab's shoulders
    sheen = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sheen)
    sd.ellipse((460, 40, 1180, 740), fill=(41, 197, 230, 92))
    sd.ellipse((-180, 620, 480, 1280), fill=(14, 158, 248, 52))
    sheen = sheen.filter(ImageFilter.GaussianBlur(radius=95))
    canvas = Image.alpha_composite(canvas, sheen)

    # Subtle 64x64 architectural grid lines
    gl = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    gld = ImageDraw.Draw(gl)
    for x in range(0, WIDTH, 64):
        gld.line([(x, 0), (x, HEIGHT)], fill=(255, 255, 255, 11), width=1)
    for y in range(0, HEIGHT, 64):
        gld.line([(0, y), (WIDTH, y)], fill=(255, 255, 255, 11), width=1)
    canvas = Image.alpha_composite(canvas, gl)

    yellow = (249, 223, 80)
    cyan = (41, 197, 230)
    white = (255, 255, 255)
    soft_blue = (191, 219, 254)

    # LARGE transparent bottom-faded cutout of Aftab bleeding cleanly off upper right (NO circle!)
    cutout = _faded_cutout(target_h=575, fade_bottom_pct=0.34, opacity=0.98)
    cx = WIDTH - cutout.width + 18
    cy_port = 84
    canvas.alpha_composite(cutout, (cx, cy_port))

    d = ImageDraw.Draw(canvas)
    # Top accent bar + kicker pill
    d.rectangle((0, 0, WIDTH, 10), fill=(*yellow, 255))
    f_badge = _font("JetBrainsMono-Bold.ttf", 18)
    b_txt = str(post.get("badge", "FOUNDER NOTE")).upper()[:22]
    bb = d.textbbox((0, 0), b_txt, font=f_badge)
    d.rounded_rectangle((66, 56, 66 + (bb[2] - bb[0]) + 40, 100), radius=8, fill=yellow)
    d.text((86, 68), b_txt, font=f_badge, fill=(5, 5, 7))

    # Left-column bold stacked title (clear of portrait!)
    left_w = 505
    t1 = str(post["title"]).upper()
    t2 = str(post["highlight"]).upper()
    f_t1 = _fit(d, t1, "ArchivoBlack-Regular.ttf", 66, 40, left_w)
    t1_lines = _wrap(d, t1, f_t1, left_w)[:2]
    y = 148
    for ln in t1_lines:
        d.text((66, y), ln, font=f_t1, fill=white)
        y += f_t1.size + 10
    y += 10
    f_t2 = _fit(d, t2, "ArchivoBlack-Regular.ttf", 58, 36, left_w)
    t2_lines = _wrap(d, t2, f_t2, left_w)[:2]
    for ln in t2_lines:
        d.text((66, y), ln, font=f_t2, fill=yellow)
        y += f_t2.size + 10

    # Founder signature line on left under headline
    y += 18
    d.rectangle((66, y, 162, y + 6), fill=cyan)
    y += 20
    d.text((66, y), "AFTAB HUSSAIN", font=_font("ArchivoBlack-Regular.ttf", 23), fill=white)
    d.text((66, y + 32), f"AI Consultant  ·  {handle}", font=_font("JetBrainsMono-Bold.ttf", 17), fill=cyan)

    # Slot counter pill top-right
    f_slot = _font("JetBrainsMono-Bold.ttf", 17)
    st = f"{slot_num:02d} / {total_slots:02d}"
    sb = d.textbbox((0, 0), st, font=f_slot)
    sp_w = (sb[2] - sb[0]) + 32
    sl = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    ImageDraw.Draw(sl).rounded_rectangle((WIDTH - 66 - sp_w, 56, WIDTH - 66, 98), radius=21, fill=(5, 10, 22, 165), outline=(*yellow, 150), width=2)
    canvas = Image.alpha_composite(canvas, sl)
    d = ImageDraw.Draw(canvas)
    d.text((WIDTH - 66 - sp_w + 16, 68), st, font=f_slot, fill=yellow)

    # Crisp white takeaway card overlapping the smoothly faded lower torso
    card_top = max(610, y + 84)
    card_bot = 1205
    d.rounded_rectangle((66, card_top, WIDTH - 66, card_bot), radius=26, fill=(255, 255, 255, 252), outline=(*cyan, 110), width=2)

    f_sub = _inter(24, "Bold")
    sub_lines = _wrap(d, str(post["subtitle"]), f_sub, WIDTH - 208)[:2]
    cy = card_top + 38
    for ln in sub_lines:
        d.text((104, cy), ln, font=f_sub, fill=(12, 42, 108))
        cy += 34
    d.line([(104, cy + 12), (WIDTH - 104, cy + 12)], fill=(219, 234, 254), width=3)
    cy += 32

    items = _flatten_items(post)[:4]
    f_item = _inter(22, "SemiBold")
    row_gap = max(66, (card_bot - 30 - cy) // max(len(items), 1))
    for i, txt in enumerate(items, start=1):
        d.rounded_rectangle((104, cy + 2, 148, cy + 46), radius=12, fill=(14, 102, 214))
        f_idx = _font("ArchivoBlack-Regular.ttf", 21)
        d.text((119, cy + 11), str(i), font=f_idx, fill=white)
        lines = _wrap(d, txt, f_item, WIDTH - 280)[:2]
        ly = cy + (0 if len(lines) == 2 else 9)
        for ln in lines:
            d.text((168, ly), ln, font=f_item, fill=(15, 23, 42))
            ly += 30
        cy += row_gap

    # Bottom footer
    f_foot = _font("JetBrainsMono-Bold.ttf", 20)
    d.text((66, 1254), f"FOLLOW {handle}", font=f_foot, fill=yellow)
    rt = "AI TOOLS  ·  BUSINESS  ·  AUTOMATION"
    f_r = _font("JetBrainsMono-Regular.ttf", 17)
    rb = d.textbbox((0, 0), rt, font=f_r)
    d.text((WIDTH - 66 - (rb[2] - rb[0]), 1257), rt, font=f_r, fill=soft_blue)
    return _save_jpg(canvas, output_path)


# ==============================================================================
# STYLE 3: BREAKING AI NEWS CARD (for IG while Facebook gets a native text post!)
# ==============================================================================
def render_breaking_news_card(post: dict, output_path: pathlib.Path, slot_num: int = 1, total_slots: int = 15, handle: str = "@aiwithaftab") -> pathlib.Path:
    canvas = Image.new("RGBA", (WIDTH, HEIGHT), (248, 250, 252, 255))
    d = ImageDraw.Draw(canvas)

    red = (200, 24, 48)
    ink = (15, 23, 42)
    slate = (71, 85, 105)
    blue = (18, 78, 184)

    # Top breaking news crimson stripe
    d.rectangle((0, 0, WIDTH, 18), fill=(*red, 255))

    # Masthead bar
    d.ellipse((68, 66, 92, 90), fill=(*red, 255))
    f_live = _font("Poppins-Black.ttf", 24)
    source = str(post.get("news_source", "AI NEWS")).upper()
    d.text((108, 61), f"LATEST AI NEWS  ·  {source}", font=f_live, fill=red)
    d.line([(68, 118), (WIDTH - 68, 118)], fill=ink, width=4)
    d.line([(68, 126), (WIDTH - 68, 126)], fill=(203, 213, 225), width=2)

    # Crisp headline + highlight
    max_w = WIDTH - 136
    t1 = str(post["title"]).upper()
    f_t1 = _fit(d, t1, "Poppins-Black.ttf", 78, 42, max_w)
    t_lines = _wrap(d, t1, f_t1, max_w)[:2]
    y = 166
    for ln in t_lines:
        d.text((68, y), ln, font=f_t1, fill=ink)
        y += f_t1.size + 8

    # Red highlighter bar for takeaway
    hl = str(post["highlight"]).upper()
    f_hl = _fit(d, hl, "Poppins-Black.ttf", 44, 28, max_w - 40)
    hb = d.textbbox((0, 0), hl, font=f_hl)
    hw = (hb[2] - hb[0]) + 36
    hh = (hb[3] - hb[1]) + 26
    y += 14
    d.rectangle((68, y, 68 + hw, y + hh), fill=red)
    d.text((86, y + 10 - hb[1]), hl, font=f_hl, fill=(255, 255, 255))
    y += hh + 30

    # Lead summary paragraph
    f_sub = _font("Poppins-Bold.ttf", 28)
    for ln in _wrap(d, str(post["subtitle"]), f_sub, max_w)[:3]:
        d.text((68, y), ln, font=f_sub, fill=slate)
        y += 40
    y += 28

    # Editorial white "Why It Matters" box
    box_top = max(y, 560)
    box_bot = 1090
    d.rounded_rectangle((68, box_top, WIDTH - 68, box_bot), radius=24, fill=(255, 255, 255), outline=(203, 213, 225), width=3)
    d.rectangle((68, box_top + 28, 82, box_top + 74), fill=blue)
    f_sec = _font("Poppins-Black.ttf", 28)
    d.text((104, box_top + 32), "WHY THIS MATTERS FOR YOU", font=f_sec, fill=blue)
    d.line([(104, box_top + 88), (WIDTH - 104, box_top + 88)], fill=(226, 232, 240), width=2)

    bullets = _flatten_items(post)[:3]
    f_b = _font("Poppins-Bold.ttf", 26)
    by = box_top + 124
    step = (box_bot - 40 - by) // max(len(bullets), 1)
    for i, item in enumerate(bullets, start=1):
        d.rounded_rectangle((104, by + 4, 152, by + 52), radius=10, fill=ink)
        f_num = _font("Poppins-Black.ttf", 24)
        d.text((120, by + 10), str(i), font=f_num, fill=(249, 223, 80))
        for ln in _wrap(d, item, f_b, WIDTH - 290)[:3]:
            d.text((174, by + 4), ln, font=f_b, fill=ink)
            by += 35
        by += max(26, step - 70)

    # Bottom reporter strip with clean circular headshot on white background (zero rough cutout edges!)
    strip_y = 1140
    d.line([(68, strip_y), (WIDTH - 68, strip_y)], fill=ink, width=3)
    avatar = _circular_portrait(92, border_col=blue, border_w=4)
    canvas.alpha_composite(avatar, (68, strip_y + 38))
    d = ImageDraw.Draw(canvas)
    f_rep = _font("ArchivoBlack-Regular.ttf", 27)
    f_subrep = _inter(21, "Medium")
    d.text((186, strip_y + 48), f"Curated by Aftab Hussain  ({handle})", font=f_rep, fill=ink)
    d.text((186, strip_y + 88), "Daily AI News Brief  ·  Read the full story in caption", font=f_subrep, fill=slate)
    return _save_jpg(canvas, output_path)


def _inter(size: int, weight: str = "Medium") -> ImageFont.FreeTypeFont:
    """Load Inter.ttf variable font cleanly with requested weight when supported."""
    f = _font("Inter.ttf", size)
    if hasattr(f, "set_variation_by_name"):
        try:
            f.set_variation_by_name(weight)
        except Exception:
            pass
    return f


def _radial_glow(size: Tuple[int, int], center_pct: Tuple[float, float], radius_pct: float, color: Tuple[int, int, int], max_alpha: int) -> Image.Image:
    """Create a smooth CSS-like radial gradient glow layer."""
    w, h = size
    cx = int(w * center_pct[0])
    cy = int(h * center_pct[1])
    rad = int(max(w, h) * radius_pct)
    # Render at 1/4 res and upscale smoothly for instant speed & silky falloff
    sw, sh = max(1, w // 4), max(1, h // 4)
    scx, scy, srad = cx // 4, cy // 4, max(1, rad // 4)
    layer = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    px = layer.load()
    inv_r2 = 1.0 / float(srad * srad)
    r, g, b = color
    for y in range(sh):
        dy = y - scy
        dy2 = dy * dy
        for x in range(sw):
            dx = x - scx
            d2 = (dx * dx + dy2) * inv_r2
            if d2 < 1.0:
                t = 1.0 - (d2 ** 0.5)
                a = int(max_alpha * (t * t))
                if a > 0:
                    px[x, y] = (r, g, b, a)
    return layer.resize((w, h), Image.Resampling.BILINEAR)


def _linear_grad_rect(size: Tuple[int, int], c1: Tuple[int, int, int], c2: Tuple[int, int, int], radius: int) -> Image.Image:
    """Rounded horizontal/diagonal gradient pill or chip."""
    w, h = size
    grad = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for x in range(w):
        t = x / max(1, w - 1)
        col = (
            int(c1[0] * (1 - t) + c2[0] * t),
            int(c1[1] * (1 - t) + c2[1] * t),
            int(c1[2] * (1 - t) + c2[2] * t),
            255,
        )
        gd.line([(x, 0), (x, h)], fill=col)
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius=radius, fill=255)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste(grad, (0, 0), mask)
    return out


# ==============================================================================
# STYLE 4: DARK GRID TECH (Canonical STYLE_GUIDE.md — #050507 obsidian blueprint)
# ==============================================================================
def render_dark_grid_tech(post: dict, output_path: pathlib.Path, slot_num: int = 1, total_slots: int = 15, handle: str = "@aiwithaftab") -> pathlib.Path:
    # Exact STYLE_GUIDE.md tokens
    bg_obsidian = (5, 5, 7)          # #050507
    surface_card = (13, 20, 29)      # #0D141D
    surface_code = (6, 9, 14)        # #06090E
    surface_logo = (10, 14, 17)      # #0A0E11
    cyan = (41, 197, 230)            # #29C5E6
    blue = (14, 158, 248)            # #0E9EF8
    cobalt = (27, 110, 194)          # #1B6EC2
    yellow = (249, 223, 80)          # #F9DF50
    gold = (229, 184, 42)            # #E5B82A
    white = (255, 255, 255)          # #FFFFFF
    body_col = (203, 213, 225)       # #CBD5E1
    body_bright = (226, 232, 240)    # #E2E8F0
    muted = (148, 163, 184)          # #94A3B8

    # Base + 3 canonical radial glows + 64x64 blueprint grid (rgba(255,255,255,0.04))
    canvas = Image.new("RGBA", (WIDTH, HEIGHT), (*bg_obsidian, 255))
    canvas = Image.alpha_composite(canvas, _radial_glow((WIDTH, HEIGHT), (0.16, 0.12), 0.42, blue, int(255 * 0.18)))
    canvas = Image.alpha_composite(canvas, _radial_glow((WIDTH, HEIGHT), (0.86, 0.88), 0.40, cyan, int(255 * 0.14)))
    canvas = Image.alpha_composite(canvas, _radial_glow((WIDTH, HEIGHT), (0.84, 0.16), 0.32, gold, int(255 * 0.08)))

    grid_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid_layer)
    for x in range(0, WIDTH, 64):
        gd.line([(x, 0), (x, HEIGHT)], fill=(255, 255, 255, 10), width=1)
    for y in range(0, HEIGHT, 64):
        gd.line([(0, y), (WIDTH, y)], fill=(255, 255, 255, 10), width=1)
    canvas = Image.alpha_composite(canvas, grid_layer)

    # Outer page padding: 58 top, 66 right, 52 bottom, 66 left
    pad_l, pad_r, pad_t, pad_b = 66, 66, 58, 52
    content_w = WIDTH - pad_l - pad_r

    # --- Top header row: Brand lockup pill + Page counter pill ---
    pill_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pill_layer)
    f_brand = _font("ArchivoBlack-Regular.ttf", 22)
    brand_txt = "AI With Aftab"
    bb = pd.textbbox((0, 0), brand_txt, font=f_brand)
    logo_sz = 44
    bp_w = 11 + logo_sz + 14 + (bb[2] - bb[0]) + 24
    bp_h = 62
    pd.rounded_rectangle(
        (pad_l, pad_t, pad_l + bp_w, pad_t + bp_h),
        radius=bp_h // 2,
        fill=(13, 21, 31, 235),
        outline=(*cyan, 102),
        width=2,
    )
    # Page counter pill (slot_num / total_slots)
    f_cnt = _font("JetBrainsMono-Bold.ttf", 20)
    cnt_txt = f"{slot_num:02d} / {total_slots:02d}"
    cb = pd.textbbox((0, 0), cnt_txt, font=f_cnt)
    cp_w = (cb[2] - cb[0]) + 40
    cp_h = 52
    cp_x = WIDTH - pad_r - cp_w
    cp_y = pad_t + (bp_h - cp_h) // 2
    pd.rounded_rectangle(
        (cp_x, cp_y, cp_x + cp_w, cp_y + cp_h),
        radius=cp_h // 2,
        fill=(*gold, 31),
        outline=(*gold, 115),
        width=2,
    )
    canvas = Image.alpha_composite(canvas, pill_layer)

    d = ImageDraw.Draw(canvas)
    # 44x44 circular logo (object-fit: contain, #0A0E11 bg, #0E9EF8 ring)
    lx, ly = pad_l + 11, pad_t + (bp_h - logo_sz) // 2
    d.ellipse((lx, ly, lx + logo_sz, ly + logo_sz), fill=(*surface_logo, 255), outline=(*blue, 255), width=2)
    if LOGO_PATH.exists():
        lg = Image.open(LOGO_PATH).convert("RGBA")
        lg.thumbnail((logo_sz - 8, logo_sz - 8), Image.Resampling.LANCZOS)
        canvas.alpha_composite(lg, (lx + (logo_sz - lg.width) // 2, ly + (logo_sz - lg.height) // 2))
    d = ImageDraw.Draw(canvas)
    d.text((lx + logo_sz + 14, pad_t + (bp_h - (bb[3] - bb[1])) // 2 - bb[1]), brand_txt, font=f_brand, fill=white)
    d.text((cp_x + 20, cp_y + (cp_h - (cb[3] - cb[1])) // 2 - cb[1]), cnt_txt, font=f_cnt, fill=gold)

    # --- Kicker pill (#F9DF50 fill, #050507 ink, radius 6px) ---
    y = pad_t + bp_h + 44
    kicker = str(post.get("badge", "TECH BRIEF")).upper()[:24]
    f_kick = _font("JetBrainsMono-Bold.ttf", 17)
    kb = d.textbbox((0, 0), kicker, font=f_kick)
    kw = (kb[2] - kb[0]) + 36
    kh = 38
    d.rounded_rectangle((pad_l, y, pad_l + kw, y + kh), radius=6, fill=yellow)
    d.text((pad_l + 18, y + (kh - (kb[3] - kb[1])) // 2 - kb[1]), kicker, font=f_kick, fill=bg_obsidian)
    y += kh + 20

    # --- Slide Headline (Archivo Black, white + solid #29C5E6 with soft glow) ---
    t1 = str(post["title"]).upper()
    f_t1 = _fit(d, t1, "ArchivoBlack-Regular.ttf", 62, 42, content_w)
    d.text((pad_l, y), t1, font=f_t1, fill=white)
    y = d.textbbox((pad_l, y), t1, font=f_t1)[3] + 10

    hl = str(post["highlight"]).upper()
    f_hl = _fit(d, hl, "ArchivoBlack-Regular.ttf", 58, 38, content_w)
    glow_txt = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    ImageDraw.Draw(glow_txt).text((pad_l, y), hl, font=f_hl, fill=(*cyan, 75))
    glow_txt = glow_txt.filter(ImageFilter.GaussianBlur(radius=14))
    canvas = Image.alpha_composite(canvas, glow_txt)
    d = ImageDraw.Draw(canvas)
    d.text((pad_l, y), hl, font=f_hl, fill=cyan)
    y = d.textbbox((pad_l, y), hl, font=f_hl)[3] + 22

    # --- Subtitle (Inter 22px #CBD5E1) ---
    f_sub = _inter(23, "Medium")
    for ln in _wrap(d, str(post["subtitle"]), f_sub, content_w)[:2]:
        d.text((pad_l, y), ln, font=f_sub, fill=body_col)
        y += 33

    # --- Content Cards (#0D141D, radius 22, cyan 34% border, featured #1 gold #E5B82A) ---
    layout = post.get("layout", "checklist")
    raw_items = list(post.get("items", []))[:4]
    footer_top = HEIGHT - pad_b - 58
    cta_h = 56
    cta_y = footer_top - 26 - cta_h
    area_top = max(y + 34, 430)
    area_bot = cta_y - 24
    gap = 20 if len(raw_items) <= 3 else 16
    n = max(1, len(raw_items))
    max_ch = 210 if layout == "prompt_box" else (152 if n <= 3 else 132)
    card_h = min(max_ch, (area_bot - area_top - gap * (n - 1)) // n)
    total_h = n * card_h + (n - 1) * gap
    cy = area_top + max(0, (area_bot - area_top - total_h) // 2)

    f_chip = _font("ArchivoBlack-Regular.ttf", 21)
    f_ctitle = _font("ArchivoBlack-Regular.ttf", 26)
    f_cbody = _inter(22 if n <= 3 else 20, "Medium")
    f_code = _font("JetBrainsMono-Regular.ttf", 18)
    f_plbl = _font("JetBrainsMono-Bold.ttf", 12)

    for i, raw in enumerate(raw_items, start=1):
        is_feat = (i == 1)
        b_col = (*gold, 255) if is_feat else (*cyan, 87)

        # Soft drop shadow
        sh = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((pad_l, cy + 12, WIDTH - pad_r, cy + card_h + 12), radius=22, fill=(0, 0, 0, 108))
        sh = sh.filter(ImageFilter.GaussianBlur(radius=14))
        canvas = Image.alpha_composite(canvas, sh)

        # Card fill & border on alpha layer for crisp semi-transparent cyan border
        card_l = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card_l)
        cd.rounded_rectangle((pad_l, cy, WIDTH - pad_r, cy + card_h), radius=22, fill=(*surface_card, 255), outline=b_col, width=2)
        canvas = Image.alpha_composite(canvas, card_l)

        # Number chip (44x44, radius 12)
        chip_img = _linear_grad_rect((44, 44), yellow if is_feat else blue, gold if is_feat else cobalt, radius=12)
        chip_x = pad_l + 30
        chip_y = cy + (26 if (isinstance(raw, (list, tuple)) and len(raw) >= 2) or layout == "prompt_box" else (card_h - 44) // 2)
        canvas.alpha_composite(chip_img, (chip_x, chip_y))

        d = ImageDraw.Draw(canvas)
        num_s = f"{i:02d}"
        nb = d.textbbox((0, 0), num_s, font=f_chip)
        d.text((chip_x + (44 - (nb[2] - nb[0])) // 2, chip_y + (44 - (nb[3] - nb[1])) // 2 - nb[1]), num_s, font=f_chip, fill=bg_obsidian if is_feat else white)

        if layout == "prompt_box":
            # Terminal / copy-paste prompt box inside card (#06090E)
            txt = f"{raw[0]}: {raw[1]}" if isinstance(raw, (list, tuple)) and len(raw) >= 2 else str(raw)
            d.text((chip_x + 58, chip_y + 13), f"PROMPT STEP {i:02d}", font=f_plbl, fill=gold if is_feat else cyan)
            bx0, by0 = pad_l + 30, chip_y + 52
            bx1, by1 = WIDTH - pad_r - 30, cy + card_h - 18
            box_l = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
            ImageDraw.Draw(box_l).rounded_rectangle(
                (bx0, by0, bx1, by1),
                radius=14,
                fill=(*surface_code, 255),
                outline=(*(yellow if is_feat else cyan), 140),
                width=2,
            )
            canvas = Image.alpha_composite(canvas, box_l)
            d = ImageDraw.Draw(canvas)
            plines = _wrap(d, txt, f_code, bx1 - bx0 - 36)[:2]
            py = by0 + ((by1 - by0) - len(plines) * 26) // 2
            for ln in plines:
                d.text((bx0 + 18, py), ln, font=f_code, fill=body_bright)
                py += 26
        elif isinstance(raw, (list, tuple)) and len(raw) >= 2:
            # Paired label + description card (tool_card / myth_fact)
            lbl, desc = str(raw[0]).upper(), str(raw[1])
            d.text((chip_x + 58, chip_y + 8), lbl[:28], font=f_ctitle, fill=gold if is_feat else white)
            # Subtle right-aligned tag pill
            f_tag = _font("JetBrainsMono-Bold.ttf", 13)
            ttxt = "KEY" if is_feat else f"0{i}"
            tb2 = d.textbbox((0, 0), ttxt, font=f_tag)
            tp_w = (tb2[2] - tb2[0]) + 24
            tp_x = WIDTH - pad_r - 30 - tp_w
            tl = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
            ImageDraw.Draw(tl).rounded_rectangle((tp_x, chip_y + 8, tp_x + tp_w, chip_y + 34), radius=13, fill=(*blue, 35), outline=(*cyan, 115), width=2)
            canvas = Image.alpha_composite(canvas, tl)
            d = ImageDraw.Draw(canvas)
            d.text((tp_x + 12, chip_y + 13), ttxt, font=f_tag, fill=cyan)

            dlines = _wrap(d, desc, f_cbody, content_w - 118)[:3]
            dy = chip_y + 54
            for ln in dlines:
                d.text((chip_x + 58, dy), ln, font=f_cbody, fill=body_col)
                dy += 28
        else:
            # Clean single-point card (checklist / stat_tip)
            dlines = _wrap(d, str(raw), f_cbody, content_w - 120)[:3]
            lh = 28
            dy = cy + (card_h - len(dlines) * lh) // 2
            for ln in dlines:
                d.text((chip_x + 58, dy), ln, font=f_cbody, fill=body_bright)
                dy += lh

        cy += card_h + gap

    # --- CTA pill button (#F9DF50 fill, #050507 ArchivoBlack 20px) ---
    cta = str(post.get("cta", "SAVE & FOLLOW @AIWITHAFTAB")).upper()[:42]
    f_cta = _font("ArchivoBlack-Regular.ttf", 20)
    cb2 = d.textbbox((0, 0), cta, font=f_cta)
    btn_w = min(content_w, (cb2[2] - cb2[0]) + 68)
    d.rounded_rectangle((pad_l, cta_y, pad_l + btn_w, cta_y + cta_h), radius=cta_h // 2, fill=yellow)
    d.text((pad_l + (btn_w - (cb2[2] - cb2[0])) // 2, cta_y + (cta_h - (cb2[3] - cb2[1])) // 2 - cb2[1]), cta, font=f_cta, fill=bg_obsidian)

    # --- Bottom footer bar (1px rgba(255,255,255,0.10) divider + pagination dots) ---
    fl = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fl)
    fd.line([(pad_l, footer_top), (WIDTH - pad_r, footer_top)], fill=(255, 255, 255, 26), width=1)
    # 5 pagination dots matching STYLE_GUIDE.md (9px inactive, 38px active cyan-blue gradient pill)
    active_dot = (slot_num - 1) % 5
    dx = pad_l
    dot_y = footer_top + 26
    for di in range(5):
        if di == active_dot:
            pill = _linear_grad_rect((38, 9), blue, cyan, radius=5)
            fl.alpha_composite(pill, (dx, dot_y))
            dx += 38 + 8
        else:
            fd.ellipse((dx, dot_y, dx + 9, dot_y + 9), fill=(255, 255, 255, 51))
            dx += 9 + 8
    canvas = Image.alpha_composite(canvas, fl)

    d = ImageDraw.Draw(canvas)
    f_foot = _font("JetBrainsMono-Bold.ttf", 16)
    ht_b = d.textbbox((0, 0), handle, font=f_foot)
    d.text((WIDTH - pad_r - (ht_b[2] - ht_b[0]), footer_top + 22), handle, font=f_foot, fill=cyan)

    mid_txt = "AI With Aftab"
    f_mid = _font("JetBrainsMono-Regular.ttf", 16)
    mb = d.textbbox((0, 0), mid_txt, font=f_mid)
    d.text((WIDTH - pad_r - (ht_b[2] - ht_b[0]) - 24 - (mb[2] - mb[0]), footer_top + 22), mid_txt, font=f_mid, fill=muted)

    return _save_jpg(canvas, output_path)


# ==============================================================================
# STYLE 5: WARM EDITORIAL SPLIT (Off-white #F7F6F2 paper grid + #D96B43 coral)
# ==============================================================================
def render_split_editorial(post: dict, output_path: pathlib.Path, slot_num: int = 1, total_slots: int = 15, handle: str = "@aiwithaftab") -> pathlib.Path:
    canvas = Image.new("RGBA", (WIDTH, HEIGHT), (247, 246, 242, 255))
    d = ImageDraw.Draw(canvas)
    for x in range(0, WIDTH, 48):
        d.line([(x, 0), (x, HEIGHT)], fill=(229, 227, 220, 220), width=1)
    for y in range(0, HEIGHT, 48):
        d.line([(0, y), (WIDTH, y)], fill=(229, 227, 220, 220), width=1)

    ink = (30, 30, 30)
    coral = (217, 107, 67)
    muted = (92, 92, 86)

    # Top editorial header
    d.text((72, 62), f"NOTEBOOK  ·  {post.get('badge', 'AI GUIDE')}", font=_font("JetBrainsMono-Bold.ttf", 21), fill=coral)
    d.line([(72, 102), (WIDTH - 72, 102)], fill=ink, width=3)

    # Headline + Caveat marker accent
    max_w = WIDTH - 144
    t1 = str(post["title"]).upper()
    f_t1 = _fit(d, t1, "Poppins-Black.ttf", 84, 48, max_w)
    d.text((72, 128), t1, font=f_t1, fill=ink)
    b1 = d.textbbox((72, 128), t1, font=f_t1)
    y = b1[3] + 12

    hl = str(post["highlight"])
    hl = hl if any(len(w) <= 3 and w.isupper() for w in hl.split()) else hl.title()
    f_hl = _fit(d, hl, "Caveat-Bold.ttf", 92, 54, max_w)
    d.text((72, y), hl, font=f_hl, fill=coral)
    y += 108

    for ln in _wrap(d, str(post["subtitle"]), _font("Poppins-Bold.ttf", 26), max_w)[:2]:
        d.text((72, y), ln, font=_font("Poppins-Bold.ttf", 26), fill=muted)
        y += 38

    # Stacked crisp white editorial cards (vertically balanced for 2, 3, or 4 items!)
    items = _flatten_items(post)[:4]
    area_top = max(y + 34, 470)
    bot = 1135
    gap = 24
    card_h = min(210 if len(items) <= 2 else 160, (bot - area_top - gap * (len(items) - 1)) // max(len(items), 1))
    total_h = len(items) * card_h + max(0, len(items) - 1) * gap
    cy = area_top + max(0, (bot - area_top - total_h) // 2)
    for i, txt in enumerate(items, start=1):
        d.rounded_rectangle((72, cy + 5, WIDTH - 72, cy + card_h + 5), radius=22, fill=(224, 222, 214))
        d.rounded_rectangle((72, cy, WIDTH - 72, cy + card_h), radius=22, fill=(255, 255, 255), outline=(224, 220, 210), width=2)
        d.rounded_rectangle((96, cy + (card_h - 56) // 2, 152, cy + (card_h - 56) // 2 + 56), radius=14, fill=coral if i == 1 else ink)
        d.text((114, cy + (card_h - 56) // 2 + 8), str(i), font=_font("Poppins-Black.ttf", 30), fill=(255, 255, 255))
        lines = _wrap(d, txt, _font("Poppins-Bold.ttf", 26 if len(items) <= 2 else 24), WIDTH - 290)[:3]
        lh = 35 if len(items) <= 2 else 32
        ly = cy + (card_h - len(lines) * lh) // 2
        for ln in lines:
            d.text((178, ly), ln, font=_font("Poppins-Bold.ttf", 26 if len(items) <= 2 else 24), fill=ink)
            ly += lh
        cy += card_h + gap

    # Clean minimal author bar (no photo — portrait reserved for hero & news cards!)
    d.line([(72, 1180), (WIDTH - 72, 1180)], fill=(214, 210, 200), width=2)
    d.text((72, 1216), f"Aftab Hussain  ·  {handle}", font=_font("ArchivoBlack-Regular.ttf", 26), fill=ink)
    d.text((72, 1254), str(post.get("cta", "Save this framework for later")).title()[:46], font=_inter(21, "Bold"), fill=coral)
    if LOGO_PATH.exists():
        lg = Image.open(LOGO_PATH).convert("RGBA")
        lg.thumbnail((52, 52), Image.Resampling.LANCZOS)
        d.ellipse((WIDTH - 134, 1214, WIDTH - 72, 1276), fill=(15, 23, 42))
        canvas.alpha_composite(lg, (WIDTH - 103 - lg.width // 2, 1245 - lg.height // 2))
    return _save_jpg(canvas, output_path)


# ==============================================================================
# STYLE 6: MODERN SAAS GUIDE (Clean white/navy/blue editorial — ZERO mascot!)
# ==============================================================================
def render_modern_guide(post: dict, output_path: pathlib.Path, slot_num: int = 1, total_slots: int = 15, handle: str = "@aiwithaftab") -> pathlib.Path:
    canvas = Image.new("RGBA", (WIDTH, HEIGHT), (244, 247, 252, 255))
    d = ImageDraw.Draw(canvas)

    # Subtle architectural dot grid
    for x in range(48, WIDTH, 48):
        for y in range(48, HEIGHT, 48):
            d.ellipse((x - 1, y - 1, x + 1, y + 1), fill=(203, 213, 225, 190))

    navy = (15, 23, 42)
    royal = (29, 78, 216)
    sky = (219, 234, 254)
    slate = (71, 85, 105)
    white = (255, 255, 255)

    # Crisp top bar
    d.rectangle((0, 0, WIDTH, 14), fill=royal)

    # Top row: clean topic pill + slot counter
    badge = str(post.get("badge", "PRACTICAL GUIDE")).upper()[:22]
    f_b = _font("Poppins-Bold.ttf", 20)
    bb = d.textbbox((0, 0), badge, font=f_b)
    d.rounded_rectangle((68, 56, 68 + (bb[2] - bb[0]) + 44, 104), radius=24, fill=sky, outline=royal, width=2)
    d.text((90, 67), badge, font=f_b, fill=royal)

    st = f"{handle}  ·  {slot_num:02d}/{total_slots:02d}"
    f_st = _font("JetBrainsMono-Bold.ttf", 19)
    sb = d.textbbox((0, 0), st, font=f_st)
    d.text((WIDTH - 68 - (sb[2] - sb[0]), 68), st, font=f_st, fill=slate)

    # Authoritative headline
    max_w = WIDTH - 136
    t1 = str(post["title"]).upper()
    f_t1 = _fit(d, t1, "Poppins-Black.ttf", 84, 48, max_w)
    d.text((68, 146), t1, font=f_t1, fill=navy)
    y = d.textbbox((68, 146), t1, font=f_t1)[3] + 10

    t2 = str(post["highlight"]).upper()
    f_t2 = _fit(d, t2, "Poppins-Black.ttf", 68, 40, max_w)
    d.text((68, y), t2, font=f_t2, fill=royal)
    y = d.textbbox((68, y), t2, font=f_t2)[3] + 22

    # Crisp accent underline + subtitle
    y += 10
    d.rectangle((68, y, 220, y + 7), fill=royal)
    y += 28
    for ln in _wrap(d, str(post["subtitle"]), _font("Poppins-Bold.ttf", 27), max_w)[:2]:
        d.text((68, y), ln, font=_font("Poppins-Bold.ttf", 27), fill=slate)
        y += 39

    # Clean elevated white stacked cards (no mascot, crisp hierarchy!)
    items = _flatten_items(post)[:4]
    area_top = max(y + 34, 470)
    area_bot = 1140
    gap = 20
    ch = min(195 if len(items) <= 2 else 155, (area_bot - area_top - gap * (len(items) - 1)) // max(len(items), 1))
    total_h = len(items) * ch + max(0, len(items) - 1) * gap
    cy = area_top + max(0, (area_bot - area_top - total_h) // 2)

    for i, txt in enumerate(items, start=1):
        d.rounded_rectangle((68, cy + 6, WIDTH - 68, cy + ch + 6), radius=20, fill=(216, 226, 240))
        d.rounded_rectangle((68, cy, WIDTH - 68, cy + ch), radius=20, fill=white, outline=(203, 213, 225), width=2)
        d.rectangle((68, cy + 22, 78, cy + ch - 22), fill=royal if i % 2 == 1 else navy)
        # Number circle
        d.ellipse((104, cy + (ch - 52) // 2, 156, cy + (ch - 52) // 2 + 52), fill=sky)
        d.text((120, cy + (ch - 52) // 2 + 8), str(i), font=_font("Poppins-Black.ttf", 26), fill=royal)
        lines = _wrap(d, txt, _font("Poppins-Bold.ttf", 25 if len(items) <= 3 else 23), WIDTH - 280)[:3]
        lh = 34 if len(items) <= 3 else 31
        ly = cy + (ch - len(lines) * lh) // 2
        for ln in lines:
            d.text((180, ly), ln, font=_font("Poppins-Bold.ttf", 25 if len(items) <= 3 else 23), fill=navy)
            ly += lh
        cy += ch + gap

    # Clean footer bar
    d.line([(68, 1200), (WIDTH - 68, 1200)], fill=(203, 213, 225), width=2)
    cta = str(post.get("cta", "Save for later & follow @aiwithaftab")).upper()[:46]
    f_cta = _fit(d, cta, "Poppins-Black.ttf", 24, 18, WIDTH - 240)
    d.text((68, 1236), cta, font=f_cta, fill=navy)
    if LOGO_PATH.exists():
        lg = Image.open(LOGO_PATH).convert("RGBA").resize((52, 52), Image.Resampling.LANCZOS)
        d.ellipse((WIDTH - 122, 1224, WIDTH - 66, 1280), fill=navy)
        canvas.alpha_composite(lg, (WIDTH - 120, 1226))
    return _save_jpg(canvas, output_path)
