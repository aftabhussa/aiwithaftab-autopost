"""
Executive 1080x1350 (4:5 sRGB JPEG) Card Renderer for Aftab Hussain (@aiwithaftab) on LinkedIn.

Zero cartoon mascots. Three clean, consulting-grade visual archetypes reusing existing brand assets:
  1. portrait_brief    — Deep obsidian-navy authority brief with brass gold accents & Aftab's real headshot
  2. saas_framework    — Architectural light slate blueprint card with cobalt rail connectors (01 -> 04)
  3. model_comparison  — Executive comparison brief table (MODEL | BEST WORKLOAD | WATCHOUT)
"""

from __future__ import annotations

import pathlib
from typing import List, Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from linkedin_content_bank import LINKEDIN_PILLARS, to_ascii_clean

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
LOGO_PATH = ASSETS_DIR / "ai_with_aftab_logo.png"
PORTRAIT_PATH = ASSETS_DIR / "aftab_portrait.jpg"

WIDTH, HEIGHT = 1080, 1350


def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    path = FONTS_DIR / name
    if path.exists():
        return ImageFont.truetype(str(path), size=size)
    for fallback in ("Poppins-Bold.ttf", "Poppins-ExtraBold.ttf", "JetBrainsMono-Bold.ttf", "BebasNeue-Regular.ttf"):
        fp = FONTS_DIR / fallback
        if fp.exists():
            return ImageFont.truetype(str(fp), size=size)
    return ImageFont.load_default()  # type: ignore[return-value]


def _text_size(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont) -> Tuple[int, int]:
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]


def _fit(
    draw: ImageDraw.ImageDraw,
    text: str,
    font_name: str,
    start: int,
    minimum: int,
    max_w: int,
) -> ImageFont.FreeTypeFont:
    size = start
    while size >= minimum:
        f = _font(font_name, size)
        w, _ = _text_size(draw, text, f)
        if w <= max_w:
            return f
        size -= 2
    return _font(font_name, minimum)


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


def _hex_rgb(hex_color: str, fallback: Tuple[int, int, int] = (29, 78, 216)) -> Tuple[int, int, int]:
    c = hex_color.strip().lstrip("#")
    if len(c) == 6:
        try:
            return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))
        except ValueError:
            pass
    return fallback


def _circular_portrait(size: int, border_rgb: Tuple[int, int, int], border_w: int = 5) -> Image.Image:
    total = size + border_w * 2
    out = Image.new("RGBA", (total, total), (0, 0, 0, 0))
    od = ImageDraw.Draw(out)
    od.ellipse((0, 0, total - 1, total - 1), fill=(*border_rgb, 255))
    if PORTRAIT_PATH.exists():
        src = Image.open(PORTRAIT_PATH).convert("RGB")
        w, h = src.size
        side = min(w, h)
        left = (w - side) // 2
        # Slight upward bias keeps eyes/head framed naturally
        top = max(0, (h - side) // 5)
        cropped = src.crop((left, top, left + side, top + side)).resize((size, size), Image.Resampling.LANCZOS)
        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
        out.paste(cropped.convert("RGBA"), (border_w, border_w), mask)
    return out


def _normalize_items(post: dict) -> List[Tuple[str, str, str]]:
    """Normalize 1/2/3-element items cleanly into ASCII triples (col1, col2, col3)."""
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
    rgb = canvas.convert("RGB")
    rgb.save(output_path, format="JPEG", quality=93, optimize=True, progressive=True)
    return output_path


def _draw_top_eyebrow(
    draw: ImageDraw.ImageDraw,
    badge: str,
    right_label: str,
    pill_bg: Tuple[int, int, int],
    pill_border: Tuple[int, int, int],
    pill_fg: Tuple[int, int, int],
    right_fg: Tuple[int, int, int],
    y: int = 50,
) -> None:
    f_badge = _font("Poppins-Black.ttf", 21)
    bw, bh = _text_size(draw, badge, f_badge)
    pad_x, pill_h = 24, 48
    draw.rounded_rectangle((68, y, 68 + bw + pad_x * 2, y + pill_h), radius=8, fill=pill_bg, outline=pill_border, width=3)
    draw.text((68 + pad_x, y + (pill_h - bh) // 2 - 2), badge, font=f_badge, fill=pill_fg)

    f_right = _font("Poppins-Bold.ttf", 20)
    rw, rh = _text_size(draw, right_label, f_right)
    draw.text((WIDTH - 68 - rw, y + (pill_h - rh) // 2 - 2), right_label, font=f_right, fill=right_fg)


def _draw_footer_author(
    canvas: Image.Image,
    y_line: int,
    line_rgb: Tuple[int, int, int],
    name_rgb: Tuple[int, int, int],
    meta_rgb: Tuple[int, int, int],
    accent_rgb: Tuple[int, int, int],
    cta_text: str,
    handle: str = "@aiwithaftab",
    dark: bool = False,
    show_avatar: bool = True,
) -> None:
    d = ImageDraw.Draw(canvas)
    d.line([(68, y_line), (WIDTH - 68, y_line)], fill=line_rgb, width=3)

    ay = y_line + 24
    text_x = 68
    if show_avatar:
        avatar = _circular_portrait(78, border_rgb=accent_rgb, border_w=4)
        canvas.alpha_composite(avatar, (68, ay))
        d = ImageDraw.Draw(canvas)
        text_x = 168
    elif LOGO_PATH.exists():
        lg = Image.open(LOGO_PATH).convert("RGBA").resize((70, 70), Image.Resampling.LANCZOS)
        canvas.alpha_composite(lg, (68, ay + 6))
        d = ImageDraw.Draw(canvas)
        text_x = 156

    d.text((text_x, ay + 8), "Aftab Hussain", font=_font("Poppins-Black.ttf", 29), fill=name_rgb)
    d.text((text_x, ay + 46), f"AI Consultant  |  {handle}", font=_font("Poppins-Bold.ttf", 21), fill=meta_rgb)

    cta_clean = to_ascii_clean(cta_text).upper()[:38]
    f_cta = _fit(d, cta_clean, "Poppins-Black.ttf", 19, 13, 415)
    cw, ch = _text_size(d, cta_clean, f_cta)
    pill_w = cw + 30
    px = WIDTH - 68 - pill_w
    py = ay + 16
    fill_bg = (22, 33, 56) if dark else (239, 246, 255)
    d.rounded_rectangle((px, py, px + pill_w, py + 50), radius=8, fill=fill_bg, outline=accent_rgb, width=3)
    d.text((px + 15, py + (50 - ch) // 2 - 2), cta_clean, font=f_cta, fill=accent_rgb if dark else (15, 23, 42))


# ==============================================================================
# ARCHETYPE 1: PORTRAIT BRIEF (Deep Obsidian Navy + Brass Gold + Real Headshot)
# ==============================================================================
def render_portrait_brief(
    post: dict,
    output_path: pathlib.Path,
    slot_num: int = 1,
    total_slots: int = 3,
    handle: str = "@aiwithaftab",
) -> pathlib.Path:
    canvas = Image.new("RGBA", (WIDTH, HEIGHT), (11, 18, 32, 255))

    # Subtle vertical navy gradient
    grad = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(HEIGHT):
        t = y / HEIGHT
        r = int(14 * (1 - t) + 7 * t)
        g = int(24 * (1 - t) + 12 * t)
        b = int(44 * (1 - t) + 24 * t)
        gd.line([(0, y), (WIDTH, y)], fill=(r, g, b, 255))
    canvas = Image.alpha_composite(canvas, grad)

    # Restrained ambient light sheen (executive, never neon)
    glow = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    gl = ImageDraw.Draw(glow)
    gl.ellipse((610, -160, 1260, 520), fill=(59, 130, 246, 36))
    gl.ellipse((-220, 900, 440, 1500), fill=(217, 164, 65, 22))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=110))
    canvas = Image.alpha_composite(canvas, glow)

    # Faint architectural grid on its own RGBA layer so alpha blends softly (never overwrites!)
    grid_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    grid_d = ImageDraw.Draw(grid_layer)
    for x in range(0, WIDTH, 90):
        grid_d.line([(x, 0), (x, HEIGHT)], fill=(255, 255, 255, 14), width=1)
    for y in range(0, HEIGHT, 90):
        grid_d.line([(0, y), (WIDTH, y)], fill=(255, 255, 255, 14), width=1)
    canvas = Image.alpha_composite(canvas, grid_layer)

    d = ImageDraw.Draw(canvas)

    gold = (217, 164, 65)
    ivory = (248, 250, 252)
    slate = (176, 190, 212)
    panel_bg = (19, 30, 50)
    panel_border = (48, 66, 98)

    # Thin brass top rule
    d.rectangle((0, 0, WIDTH, 8), fill=gold)

    badge = to_ascii_clean(post.get("badge", "EXECUTIVE BRIEF")).upper()[:24]
    right_lbl = f"BRIEF {slot_num:02d}/{total_slots:02d}  |  LINKEDIN"
    _draw_top_eyebrow(d, badge, right_lbl, (20, 32, 54), gold, gold, slate, y=54)

    # Asymmetric Executive Header: Bold Headline on left, Aftab's real portrait framed on right
    port = _circular_portrait(218, border_rgb=gold, border_w=7)
    canvas.alpha_composite(port, (WIDTH - 68 - port.width, 134))
    d = ImageDraw.Draw(canvas)

    # Bold caption under portrait
    cap_txt = "AFTAB HUSSAIN"
    f_cap = _font("Poppins-Black.ttf", 19)
    cw, _ = _text_size(d, cap_txt, f_cap)
    cx_center = WIDTH - 68 - port.width // 2
    d.text((cx_center - cw // 2, 134 + port.height + 12), cap_txt, font=f_cap, fill=gold)
    sub_cap = "AI CONSULTANT"
    f_sc = _font("Poppins-Bold.ttf", 16)
    scw, _ = _text_size(d, sub_cap, f_sc)
    d.text((cx_center - scw // 2, 134 + port.height + 38), sub_cap, font=f_sc, fill=(215, 226, 242))

    left_max_w = WIDTH - 68 - port.width - 102
    t1 = to_ascii_clean(post.get("title", "")).upper()
    t2 = to_ascii_clean(post.get("highlight", "")).upper()
    f_t1 = _fit(d, t1, "Poppins-Black.ttf", 66, 40, left_max_w)
    f_t2 = _fit(d, t2, "Poppins-Black.ttf", 54, 34, left_max_w)

    hy = 146
    for ln in _wrap(d, t1, f_t1, left_max_w)[:2]:
        d.text((68, hy), ln, font=f_t1, fill=ivory)
        hy += f_t1.size + 6
    hy += 8
    for ln in _wrap(d, t2, f_t2, left_max_w)[:2]:
        d.text((68, hy), ln, font=f_t2, fill=gold)
        hy += f_t2.size + 6

    hy = max(hy + 22, 412)
    d.rectangle((68, hy, 200, hy + 6), fill=gold)
    hy += 22
    sub = to_ascii_clean(post.get("subtitle", ""))
    f_sub = _font("Poppins-Bold.ttf", 29)
    for ln in _wrap(d, sub, f_sub, WIDTH - 136)[:2]:
        d.text((68, hy), ln, font=f_sub, fill=(222, 232, 246))
        hy += 40

    # Stacked Bold Executive Cards (bigger mobile-first fonts!)
    items = _normalize_items(post)[:4]
    area_top = max(hy + 26, 520)
    area_bot = 1176
    gap = 18
    n = max(len(items), 1)
    card_h = min(182 if n <= 3 else 148, (area_bot - area_top - gap * (n - 1)) // n)
    total_h = n * card_h + (n - 1) * gap
    cy = area_top + max(0, (area_bot - area_top - total_h) // 2)

    for idx, (label, desc, extra) in enumerate(items, start=1):
        d.rounded_rectangle((68, cy, WIDTH - 68, cy + card_h), radius=14, fill=panel_bg, outline=(62, 84, 120), width=3)
        d.rectangle((68, cy + 18, 78, cy + card_h - 18), fill=gold)

        # Bold Index number
        num_txt = f"0{idx}"
        f_num = _font("Poppins-Black.ttf", 38)
        nw, nh = _text_size(d, num_txt, f_num)
        d.text((98, cy + (card_h - nh) // 2 - 4), num_txt, font=f_num, fill=gold)

        # Divider line
        d.line([(168, cy + 26), (168, cy + card_h - 26)], fill=(62, 84, 120), width=2)

        body_x = 194
        body_w = WIDTH - 68 - 28 - body_x
        body_txt = f"{desc} {extra}".strip() if extra else desc
        if label:
            clean_lbl = label.split("|", 1)[-1].strip() if "|" in label else label
            f_lbl = _font("Poppins-Black.ttf", 24 if n <= 3 else 22)
            f_desc = _font("Poppins-Bold.ttf", 28 if n <= 3 else 24)
            lines = _wrap(d, body_txt, f_desc, body_w)[:2]
            lh = 35 if n <= 3 else 30
            block_h = 33 + len(lines) * lh
            ty = cy + (card_h - block_h) // 2
            d.text((body_x, ty), clean_lbl.upper()[:24], font=f_lbl, fill=gold)
            ty += 34
            for ln in lines:
                d.text((body_x, ty), ln, font=f_desc, fill=ivory)
                ty += lh
        else:
            f_desc = _font("Poppins-Bold.ttf", 29 if n <= 3 else 25)
            lines = _wrap(d, body_txt, f_desc, body_w)[:3]
            lh = 37 if n <= 3 else 32
            ty = cy + (card_h - len(lines) * lh) // 2
            for ln in lines:
                d.text((body_x, ty), ln, font=f_desc, fill=ivory)
                ty += lh
        cy += card_h + gap

    _draw_footer_author(
        canvas,
        y_line=1204,
        line_rgb=(42, 58, 86),
        name_rgb=ivory,
        meta_rgb=slate,
        accent_rgb=gold,
        cta_text=post.get("cta", "DM 'AUDIT' TO DISCUSS"),
        handle=handle,
        dark=True,
        show_avatar=False,
    )
    return _save_jpeg(canvas, output_path)


# ==============================================================================
# ARCHETYPE 2: SAAS FRAMEWORK (Crisp Architectural Slate + Cobalt Step Rail)
# ==============================================================================
def render_saas_framework(
    post: dict,
    output_path: pathlib.Path,
    slot_num: int = 1,
    total_slots: int = 3,
    handle: str = "@aiwithaftab",
) -> pathlib.Path:
    canvas = Image.new("RGBA", (WIDTH, HEIGHT), (248, 250, 252, 255))
    d = ImageDraw.Draw(canvas)

    # Subtle architectural dot grid on transparent layer for clean alpha compositing
    dot_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    dot_d = ImageDraw.Draw(dot_layer)
    for x in range(48, WIDTH, 48):
        for y in range(48, HEIGHT, 48):
            dot_d.ellipse((x - 1, y - 1, x + 1, y + 1), fill=(180, 194, 212, 160))
    canvas = Image.alpha_composite(canvas, dot_layer)
    d = ImageDraw.Draw(canvas)

    pillar = post.get("pillar", "BUILD_FOR_BUSINESS")
    accent = _hex_rgb(LINKEDIN_PILLARS.get(pillar, {}).get("accent", "#1D4ED8"), (29, 78, 216))
    ink = (15, 23, 42)
    slate = (71, 85, 105)
    line_soft = (203, 213, 225)
    white = (255, 255, 255)
    tint = (239, 246, 255) if accent == (29, 78, 216) else (241, 245, 249)

    d.rectangle((0, 0, WIDTH, 10), fill=accent)

    badge = to_ascii_clean(post.get("badge", "SYSTEM FRAMEWORK")).upper()[:24]
    right_lbl = f"PLAYBOOK  |  {slot_num:02d}/{total_slots:02d}"
    _draw_top_eyebrow(d, badge, right_lbl, tint, accent, accent, slate, y=54)

    # Clean authoritative bold headline
    max_w = WIDTH - 136
    t1 = to_ascii_clean(post.get("title", "")).upper()
    t2 = to_ascii_clean(post.get("highlight", "")).upper()
    f_t1 = _fit(d, t1, "Poppins-Black.ttf", 78, 44, max_w)
    f_t2 = _fit(d, t2, "Poppins-Black.ttf", 64, 38, max_w)

    y = 128
    d.text((68, y), t1, font=f_t1, fill=ink)
    y = d.textbbox((68, y), t1, font=f_t1)[3] + 10
    d.text((68, y), t2, font=f_t2, fill=accent)
    y = d.textbbox((68, y), t2, font=f_t2)[3] + 22

    d.rectangle((68, y, 220, y + 7), fill=accent)
    y += 24
    sub = to_ascii_clean(post.get("subtitle", ""))
    f_sub = _font("Poppins-Bold.ttf", 29)
    for ln in _wrap(d, sub, f_sub, max_w)[:2]:
        d.text((68, y), ln, font=f_sub, fill=(51, 65, 85))
        y += 40

    # Vertical connector rail + bold SaaS step cards (mobile-first readability!)
    items = _normalize_items(post)[:5]
    n = max(len(items), 1)
    area_top = max(y + 26, 430)
    area_bot = 1176
    gap = 20 if n <= 4 else 14
    card_h = min(186 if n <= 3 else 154, (area_bot - area_top - gap * (n - 1)) // n)
    total_h = n * card_h + (n - 1) * gap
    start_y = area_top + max(0, (area_bot - area_top - total_h) // 2)

    rail_x = 100
    first_cy = start_y + card_h // 2
    last_cy = start_y + (n - 1) * (card_h + gap) + card_h // 2
    if n > 1:
        d.line([(rail_x, first_cy), (rail_x, last_cy)], fill=accent, width=5)

    cy = start_y
    for idx, (label, desc, extra) in enumerate(items, start=1):
        # Bold node circle on left connector rail
        node_r = 32
        nc_y = cy + card_h // 2
        d.ellipse((rail_x - node_r, nc_y - node_r, rail_x + node_r, nc_y + node_r), fill=accent if idx == 1 else white, outline=accent, width=5)
        nt = f"{idx:02d}"
        f_nt = _font("Poppins-Black.ttf", 25)
        nw, nh = _text_size(d, nt, f_nt)
        d.text((rail_x - nw // 2, nc_y - nh // 2 - 3), nt, font=f_nt, fill=white if idx == 1 else accent)

        # Clean elevated card to the right of rail
        cx1 = 156
        cx2 = WIDTH - 68
        d.rounded_rectangle((cx1, cy + 5, cx2, cy + card_h + 5), radius=14, fill=(214, 224, 238))
        d.rounded_rectangle((cx1, cy, cx2, cy + card_h), radius=14, fill=white, outline=(180, 194, 212), width=3)

        clean_lbl = label.split("|", 1)[-1].strip() if "|" in label else label
        body_x = cx1 + 28
        body_w = cx2 - body_x - 24
        body_txt = f"{desc} {extra}".strip() if extra else desc

        if clean_lbl:
            f_lbl = _font("Poppins-Black.ttf", 23 if n <= 4 else 21)
            f_desc = _font("Poppins-Bold.ttf", 28 if n <= 3 else 25 if n == 4 else 22)
            lines = _wrap(d, body_txt, f_desc, body_w)[:2]
            lh = 35 if n <= 3 else 31
            block_h = 31 + len(lines) * lh
            ty = cy + (card_h - block_h) // 2
            d.text((body_x, ty), clean_lbl.upper()[:24], font=f_lbl, fill=accent)
            ty += 32
            for ln in lines:
                d.text((body_x, ty), ln, font=f_desc, fill=ink)
                ty += lh
        else:
            f_desc = _font("Poppins-Bold.ttf", 29 if n <= 3 else 25)
            lines = _wrap(d, body_txt, f_desc, body_w)[:3]
            lh = 36 if n <= 3 else 32
            ty = cy + (card_h - len(lines) * lh) // 2
            for ln in lines:
                d.text((body_x, ty), ln, font=f_desc, fill=ink)
                ty += lh

        cy += card_h + gap

    _draw_footer_author(
        canvas,
        y_line=1204,
        line_rgb=line_soft,
        name_rgb=ink,
        meta_rgb=slate,
        accent_rgb=accent,
        cta_text=post.get("cta", "SAVE & FOLLOW @AIWITHAFTAB"),
        handle=handle,
        dark=False,
    )
    return _save_jpeg(canvas, output_path)


# ==============================================================================
# ARCHETYPE 3: MODEL COMPARISON (Executive Matrix Brief — Built for Saves)
# ==============================================================================
def render_model_comparison(
    post: dict,
    output_path: pathlib.Path,
    slot_num: int = 1,
    total_slots: int = 3,
    handle: str = "@aiwithaftab",
) -> pathlib.Path:
    canvas = Image.new("RGBA", (WIDTH, HEIGHT), (244, 246, 250, 255))
    d = ImageDraw.Draw(canvas)

    charcoal = (15, 23, 42)
    amber = (180, 83, 9)
    gold_soft = (254, 243, 199)
    gold_bright = (245, 190, 72)
    slate = (71, 85, 105)
    white = (255, 255, 255)
    border = (203, 213, 225)

    # Dark charcoal executive header band
    header_h = 382
    d.rectangle((0, 0, WIDTH, header_h), fill=charcoal)
    d.rectangle((0, 0, WIDTH, 10), fill=gold_bright)

    badge = to_ascii_clean(post.get("badge", "EXECUTIVE BRIEF")).upper()[:24]
    right_lbl = f"COMPARISON  |  {slot_num:02d}/{total_slots:02d}"
    _draw_top_eyebrow(d, badge, right_lbl, (30, 41, 59), gold_bright, gold_bright, (186, 199, 218), y=48)

    max_w = WIDTH - 136
    t1 = to_ascii_clean(post.get("title", "")).upper()
    t2 = to_ascii_clean(post.get("highlight", "")).upper()
    f_t1 = _fit(d, t1, "Poppins-Black.ttf", 74, 42, max_w)
    f_t2 = _fit(d, t2, "Poppins-Black.ttf", 56, 36, max_w)

    y = 118
    d.text((68, y), t1, font=f_t1, fill=white)
    y = d.textbbox((68, y), t1, font=f_t1)[3] + 8
    d.text((68, y), t2, font=f_t2, fill=gold_bright)
    y = d.textbbox((68, y), t2, font=f_t2)[3] + 16

    sub = to_ascii_clean(post.get("subtitle", ""))
    f_sub = _font("Poppins-Bold.ttf", 27)
    for ln in _wrap(d, sub, f_sub, max_w)[:2]:
        d.text((68, y), ln, font=f_sub, fill=(226, 232, 240))
        y += 36

    # Structured comparison table container
    items = _normalize_items(post)[:5]
    headers_raw = post.get("table_headers") or ("OPTION", "BEST FOR", "WATCHOUT")
    h1 = to_ascii_clean(headers_raw[0]).upper()[:16] if len(headers_raw) >= 1 else "OPTION"
    h2 = to_ascii_clean(headers_raw[1]).upper()[:20] if len(headers_raw) >= 2 else "BEST FOR"
    h3 = to_ascii_clean(headers_raw[2]).upper()[:20] if len(headers_raw) >= 3 else "WATCHOUT"

    tbl_x1, tbl_x2 = 58, WIDTH - 58
    tbl_y1 = 414
    tbl_y2 = 1172

    d.rounded_rectangle((tbl_x1, tbl_y1 + 6, tbl_x2, tbl_y2 + 6), radius=16, fill=(210, 218, 230))
    d.rounded_rectangle((tbl_x1, tbl_y1, tbl_x2, tbl_y2), radius=16, fill=white, outline=(180, 194, 212), width=3)

    # Bold table header row
    hdr_h = 68
    d.rounded_rectangle((tbl_x1, tbl_y1, tbl_x2, tbl_y1 + hdr_h), radius=16, fill=(30, 41, 59))
    d.rectangle((tbl_x1, tbl_y1 + hdr_h - 18, tbl_x2, tbl_y1 + hdr_h), fill=(30, 41, 59))

    col1_x = tbl_x1 + 22
    col1_w = 224
    col2_x = col1_x + col1_w + 16
    col2_w = 342
    col3_x = col2_x + col2_w + 16
    col3_w = tbl_x2 - col3_x - 20

    f_hdr = _font("Poppins-Black.ttf", 21)
    d.text((col1_x, tbl_y1 + 21), h1, font=f_hdr, fill=gold_bright)
    d.text((col2_x, tbl_y1 + 21), h2, font=f_hdr, fill=white)
    d.text((col3_x, tbl_y1 + 21), h3, font=f_hdr, fill=white)

    # Table body rows (bold, high-contrast mobile-first typography!)
    n = max(len(items), 1)
    body_top = tbl_y1 + hdr_h
    body_h = tbl_y2 - body_top
    row_h = body_h // n

    for idx, (c1, c2, c3) in enumerate(items):
        ry = body_top + idx * row_h
        ry_end = body_top + (idx + 1) * row_h if idx < n - 1 else tbl_y2 - 2
        if idx % 2 == 1:
            d.rectangle((tbl_x1 + 3, ry, tbl_x2 - 3, ry_end), fill=(244, 247, 252))
        if idx > 0:
            d.line([(tbl_x1 + 18, ry), (tbl_x2 - 18, ry)], fill=(203, 213, 225), width=2)

        # Column 1: bold badge pill (strip redundant '01 |' prefix if present)
        raw_c1 = c1.split("|", 1)[-1].strip() if "|" in c1 else c1
        c1_disp = (raw_c1 or f"ITEM {idx + 1}").upper()[:20]
        f_c1 = _fit(d, c1_disp, "Poppins-Black.ttf", 22, 14, col1_w - 28)
        c1w, c1h = _text_size(d, c1_disp, f_c1)
        pill_h = 52
        py = ry + (ry_end - ry - pill_h) // 2
        d.rounded_rectangle((col1_x, py, col1_x + min(col1_w, c1w + 28), py + pill_h), radius=8, fill=gold_soft, outline=amber, width=3)
        d.text((col1_x + 14, py + (pill_h - c1h) // 2 - 2), c1_disp, font=f_c1, fill=charcoal)

        # Column 2: Best workload (bolder & larger)
        f_c2 = _font("Poppins-Bold.ttf", 25 if n <= 3 else 23 if n == 4 else 21)
        l2 = _wrap(d, c2, f_c2, col2_w)[:3]
        lh2 = 31 if n <= 3 else 28 if n == 4 else 26
        y2 = ry + (ry_end - ry - len(l2) * lh2) // 2
        for ln in l2:
            d.text((col2_x, y2), ln, font=f_c2, fill=charcoal)
            y2 += lh2

        # Column 3: Watchout (higher contrast!)
        w3_txt = c3 if c3 else "Test on real work"
        f_c3 = _font("Poppins-Bold.ttf", 23 if n <= 3 else 21 if n == 4 else 20)
        l3 = _wrap(d, w3_txt, f_c3, col3_w)[:3]
        lh3 = 29 if n <= 3 else 27 if n == 4 else 25
        y3 = ry + (ry_end - ry - len(l3) * lh3) // 2
        for ln in l3:
            d.text((col3_x, y3), ln, font=f_c3, fill=(30, 41, 59))
            y3 += lh3

    # Subtle bottom executive takeaway note inside white canvas edge
    _draw_footer_author(
        canvas,
        y_line=1204,
        line_rgb=border,
        name_rgb=charcoal,
        meta_rgb=slate,
        accent_rgb=amber,
        cta_text=post.get("cta", "SAVE THIS BRIEF | @AIWITHAFTAB"),
        handle=handle,
        dark=False,
    )
    return _save_jpeg(canvas, output_path)


def render_linkedin_card(
    post: dict,
    output_path: pathlib.Path,
    slot_num: int = 1,
    total_slots: int = 3,
    handle: str = "@aiwithaftab",
) -> pathlib.Path:
    """Dispatch executive LinkedIn post to the matching 1080x1350 card archetype."""
    style = post.get("card_style", "portrait_brief")
    if style == "saas_framework":
        return render_saas_framework(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    if style == "model_comparison":
        return render_model_comparison(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    return render_portrait_brief(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
