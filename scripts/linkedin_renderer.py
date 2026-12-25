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
    y: int = 58,
) -> None:
    f_badge = _font("JetBrainsMono-Bold.ttf", 19)
    bw, bh = _text_size(draw, badge, f_badge)
    pad_x, pill_h = 22, 44
    draw.rounded_rectangle((72, y, 72 + bw + pad_x * 2, y + pill_h), radius=6, fill=pill_bg, outline=pill_border, width=2)
    draw.text((72 + pad_x, y + (pill_h - bh) // 2 - 2), badge, font=f_badge, fill=pill_fg)

    f_right = _font("JetBrainsMono-Regular.ttf", 18)
    rw, rh = _text_size(draw, right_label, f_right)
    draw.text((WIDTH - 72 - rw, y + (pill_h - rh) // 2 - 1), right_label, font=f_right, fill=right_fg)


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
    d.line([(72, y_line), (WIDTH - 72, y_line)], fill=line_rgb, width=2)

    ay = y_line + 26
    text_x = 72
    if show_avatar:
        avatar = _circular_portrait(74, border_rgb=accent_rgb, border_w=4)
        canvas.alpha_composite(avatar, (72, ay))
        d = ImageDraw.Draw(canvas)
        text_x = 168
    elif LOGO_PATH.exists():
        lg = Image.open(LOGO_PATH).convert("RGBA").resize((66, 66), Image.Resampling.LANCZOS)
        canvas.alpha_composite(lg, (72, ay + 6))
        d = ImageDraw.Draw(canvas)
        text_x = 156

    d.text((text_x, ay + 10), "Aftab Hussain", font=_font("Poppins-Bold.ttf", 25), fill=name_rgb)
    d.text((text_x, ay + 44), f"AI Expert & Consultant  |  {handle}", font=_font("JetBrainsMono-Regular.ttf", 17), fill=meta_rgb)

    cta_clean = to_ascii_clean(cta_text).upper()[:38]
    f_cta = _fit(d, cta_clean, "JetBrainsMono-Bold.ttf", 17, 13, 410)
    cw, ch = _text_size(d, cta_clean, f_cta)
    pill_w = cw + 30
    px = WIDTH - 72 - pill_w
    py = ay + 18
    fill_bg = (22, 33, 56) if dark else (239, 246, 255)
    d.rounded_rectangle((px, py, px + pill_w, py + 44), radius=6, fill=fill_bg, outline=accent_rgb, width=2)
    d.text((px + 15, py + (44 - ch) // 2 - 2), cta_clean, font=f_cta, fill=accent_rgb if dark else (30, 58, 138))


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

    # Asymmetric Executive Header: Headline on left, Aftab's real portrait framed on right
    port = _circular_portrait(214, border_rgb=gold, border_w=6)
    canvas.alpha_composite(port, (WIDTH - 72 - port.width, 138))
    d = ImageDraw.Draw(canvas)

    # Small caption under portrait
    cap_txt = "AFTAB HUSSAIN"
    f_cap = _font("JetBrainsMono-Bold.ttf", 16)
    cw, _ = _text_size(d, cap_txt, f_cap)
    cx_center = WIDTH - 72 - port.width // 2
    d.text((cx_center - cw // 2, 138 + port.height + 14), cap_txt, font=f_cap, fill=gold)
    sub_cap = "AI CONSULTANT"
    f_sc = _font("JetBrainsMono-Regular.ttf", 14)
    scw, _ = _text_size(d, sub_cap, f_sc)
    d.text((cx_center - scw // 2, 138 + port.height + 36), sub_cap, font=f_sc, fill=slate)

    left_max_w = WIDTH - 72 - port.width - 108
    t1 = to_ascii_clean(post.get("title", "")).upper()
    t2 = to_ascii_clean(post.get("highlight", "")).upper()
    f_t1 = _fit(d, t1, "Poppins-Black.ttf", 58, 36, left_max_w)
    f_t2 = _fit(d, t2, "Poppins-Black.ttf", 48, 32, left_max_w)

    hy = 152
    for ln in _wrap(d, t1, f_t1, left_max_w)[:2]:
        d.text((72, hy), ln, font=f_t1, fill=ivory)
        hy += f_t1.size + 6
    hy += 6
    for ln in _wrap(d, t2, f_t2, left_max_w)[:2]:
        d.text((72, hy), ln, font=f_t2, fill=gold)
        hy += f_t2.size + 6

    hy = max(hy + 22, 412)
    d.rectangle((72, hy, 180, hy + 5), fill=gold)
    hy += 24
    sub = to_ascii_clean(post.get("subtitle", ""))
    f_sub = _font("Poppins-Bold.ttf", 25)
    for ln in _wrap(d, sub, f_sub, WIDTH - 144)[:2]:
        d.text((72, hy), ln, font=f_sub, fill=slate)
        hy += 36

    # Stacked Executive Brief Cards
    items = _normalize_items(post)[:4]
    area_top = max(hy + 34, 520)
    area_bot = 1172
    gap = 18
    n = max(len(items), 1)
    card_h = min(168 if n <= 3 else 142, (area_bot - area_top - gap * (n - 1)) // n)
    total_h = n * card_h + (n - 1) * gap
    cy = area_top + max(0, (area_bot - area_top - total_h) // 2)

    for idx, (label, desc, extra) in enumerate(items, start=1):
        d.rounded_rectangle((72, cy, WIDTH - 72, cy + card_h), radius=14, fill=panel_bg, outline=panel_border, width=2)
        d.rectangle((72, cy + 20, 79, cy + card_h - 20), fill=gold)

        # Index number
        num_txt = f"0{idx}"
        f_num = _font("JetBrainsMono-Bold.ttf", 28)
        d.text((104, cy + (card_h - 36) // 2), num_txt, font=f_num, fill=gold)

        # Divider line
        d.line([(168, cy + 28), (168, cy + card_h - 28)], fill=(48, 66, 98), width=2)

        body_x = 196
        body_w = WIDTH - 72 - 34 - body_x
        body_txt = f"{desc} {extra}".strip() if extra else desc
        if label:
            f_lbl = _font("JetBrainsMono-Bold.ttf", 19)
            f_desc = _font("Poppins-Bold.ttf", 23 if n <= 3 else 21)
            lines = _wrap(d, body_txt, f_desc, body_w)[:2]
            block_h = 28 + len(lines) * 31
            ty = cy + (card_h - block_h) // 2
            d.text((body_x, ty), label.upper()[:28], font=f_lbl, fill=gold)
            ty += 31
            for ln in lines:
                d.text((body_x, ty), ln, font=f_desc, fill=ivory)
                ty += 30
        else:
            f_desc = _font("Poppins-Bold.ttf", 24 if n <= 3 else 22)
            lines = _wrap(d, body_txt, f_desc, body_w)[:3]
            ty = cy + (card_h - len(lines) * 33) // 2
            for ln in lines:
                d.text((body_x, ty), ln, font=f_desc, fill=ivory)
                ty += 32
        cy += card_h + gap

    _draw_footer_author(
        canvas,
        y_line=1204,
        line_rgb=(42, 58, 86),
        name_rgb=ivory,
        meta_rgb=slate,
        accent_rgb=gold,
        cta_text=post.get("cta", "DM OR VISIT CONTRA"),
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

    # Clean authoritative headline
    max_w = WIDTH - 144
    t1 = to_ascii_clean(post.get("title", "")).upper()
    t2 = to_ascii_clean(post.get("highlight", "")).upper()
    f_t1 = _fit(d, t1, "Poppins-Black.ttf", 72, 42, max_w)
    f_t2 = _fit(d, t2, "Poppins-Black.ttf", 58, 36, max_w)

    y = 136
    d.text((72, y), t1, font=f_t1, fill=ink)
    y = d.textbbox((72, y), t1, font=f_t1)[3] + 10
    d.text((72, y), t2, font=f_t2, fill=accent)
    y = d.textbbox((72, y), t2, font=f_t2)[3] + 24

    d.rectangle((72, y, 210, y + 6), fill=accent)
    y += 26
    sub = to_ascii_clean(post.get("subtitle", ""))
    f_sub = _font("Poppins-Bold.ttf", 25)
    for ln in _wrap(d, sub, f_sub, max_w)[:2]:
        d.text((72, y), ln, font=f_sub, fill=slate)
        y += 36

    # Vertical connector rail + structured SaaS step cards
    items = _normalize_items(post)[:5]
    n = max(len(items), 1)
    area_top = max(y + 38, 430)
    area_bot = 1170
    gap = 22 if n <= 4 else 16
    card_h = min(172 if n <= 3 else 148, (area_bot - area_top - gap * (n - 1)) // n)
    total_h = n * card_h + (n - 1) * gap
    start_y = area_top + max(0, (area_bot - area_top - total_h) // 2)

    rail_x = 104
    first_cy = start_y + card_h // 2
    last_cy = start_y + (n - 1) * (card_h + gap) + card_h // 2
    if n > 1:
        d.line([(rail_x, first_cy), (rail_x, last_cy)], fill=accent, width=4)

    cy = start_y
    for idx, (label, desc, extra) in enumerate(items, start=1):
        # Node circle on left connector rail
        node_r = 28
        nc_y = cy + card_h // 2
        d.ellipse((rail_x - node_r, nc_y - node_r, rail_x + node_r, nc_y + node_r), fill=accent if idx == 1 else white, outline=accent, width=4)
        nt = f"{idx:02d}"
        f_nt = _font("JetBrainsMono-Bold.ttf", 20)
        nw, nh = _text_size(d, nt, f_nt)
        d.text((rail_x - nw // 2, nc_y - nh // 2 - 2), nt, font=f_nt, fill=white if idx == 1 else accent)

        # Clean elevated card to the right of rail
        cx1 = 158
        cx2 = WIDTH - 72
        d.rounded_rectangle((cx1, cy + 5, cx2, cy + card_h + 5), radius=14, fill=(222, 230, 240))
        d.rounded_rectangle((cx1, cy, cx2, cy + card_h), radius=14, fill=white, outline=line_soft, width=2)

        # Strip redundant "01 |" prefix from label since node already carries step number
        clean_lbl = label.split("|", 1)[-1].strip() if "|" in label else label
        body_x = cx1 + 32
        body_w = cx2 - body_x - 30
        body_txt = f"{desc} {extra}".strip() if extra else desc

        if clean_lbl:
            f_lbl = _font("JetBrainsMono-Bold.ttf", 18)
            f_desc = _font("Poppins-Bold.ttf", 23 if n <= 4 else 20)
            lines = _wrap(d, body_txt, f_desc, body_w)[:2]
            block_h = 28 + len(lines) * 30
            ty = cy + (card_h - block_h) // 2
            d.text((body_x, ty), clean_lbl.upper()[:28], font=f_lbl, fill=accent)
            ty += 29
            for ln in lines:
                d.text((body_x, ty), ln, font=f_desc, fill=ink)
                ty += 30
        else:
            f_desc = _font("Poppins-Bold.ttf", 24 if n <= 3 else 22)
            lines = _wrap(d, body_txt, f_desc, body_w)[:3]
            ty = cy + (card_h - len(lines) * 32) // 2
            for ln in lines:
                d.text((body_x, ty), ln, font=f_desc, fill=ink)
                ty += 31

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

    max_w = WIDTH - 144
    t1 = to_ascii_clean(post.get("title", "")).upper()
    t2 = to_ascii_clean(post.get("highlight", "")).upper()
    f_t1 = _fit(d, t1, "Poppins-Black.ttf", 68, 40, max_w)
    f_t2 = _fit(d, t2, "Poppins-Black.ttf", 52, 34, max_w)

    y = 122
    d.text((72, y), t1, font=f_t1, fill=white)
    y = d.textbbox((72, y), t1, font=f_t1)[3] + 8
    d.text((72, y), t2, font=f_t2, fill=gold_bright)
    y = d.textbbox((72, y), t2, font=f_t2)[3] + 18

    sub = to_ascii_clean(post.get("subtitle", ""))
    f_sub = _font("Poppins-Bold.ttf", 23)
    for ln in _wrap(d, sub, f_sub, max_w)[:2]:
        d.text((72, y), ln, font=f_sub, fill=(203, 213, 225))
        y += 32

    # Structured comparison table container
    items = _normalize_items(post)[:5]
    headers_raw = post.get("table_headers") or ("OPTION", "BEST FOR", "WATCHOUT")
    h1 = to_ascii_clean(headers_raw[0]).upper()[:18] if len(headers_raw) >= 1 else "OPTION"
    h2 = to_ascii_clean(headers_raw[1]).upper()[:22] if len(headers_raw) >= 2 else "BEST FOR"
    h3 = to_ascii_clean(headers_raw[2]).upper()[:22] if len(headers_raw) >= 3 else "WATCHOUT"

    tbl_x1, tbl_x2 = 64, WIDTH - 64
    tbl_w = tbl_x2 - tbl_x1
    tbl_y1 = 420
    tbl_y2 = 1168

    d.rounded_rectangle((tbl_x1, tbl_y1 + 6, tbl_x2, tbl_y2 + 6), radius=16, fill=(216, 222, 232))
    d.rounded_rectangle((tbl_x1, tbl_y1, tbl_x2, tbl_y2), radius=16, fill=white, outline=border, width=2)

    # Table header row
    hdr_h = 64
    d.rounded_rectangle((tbl_x1, tbl_y1, tbl_x2, tbl_y1 + hdr_h), radius=16, fill=(30, 41, 59))
    d.rectangle((tbl_x1, tbl_y1 + hdr_h - 18, tbl_x2, tbl_y1 + hdr_h), fill=(30, 41, 59))

    col1_x = tbl_x1 + 26
    col1_w = 210
    col2_x = col1_x + col1_w + 18
    col2_w = 344
    col3_x = col2_x + col2_w + 18
    col3_w = tbl_x2 - col3_x - 24

    f_hdr = _font("JetBrainsMono-Bold.ttf", 17)
    d.text((col1_x, tbl_y1 + 22), h1, font=f_hdr, fill=gold_bright)
    d.text((col2_x, tbl_y1 + 22), h2, font=f_hdr, fill=white)
    d.text((col3_x, tbl_y1 + 22), h3, font=f_hdr, fill=white)

    # Table body rows
    n = max(len(items), 1)
    body_top = tbl_y1 + hdr_h
    body_h = tbl_y2 - body_top
    row_h = body_h // n

    for idx, (c1, c2, c3) in enumerate(items):
        ry = body_top + idx * row_h
        ry_end = body_top + (idx + 1) * row_h if idx < n - 1 else tbl_y2 - 2
        if idx % 2 == 1:
            d.rectangle((tbl_x1 + 2, ry, tbl_x2 - 2, ry_end), fill=(248, 250, 252))
        if idx > 0:
            d.line([(tbl_x1 + 20, ry), (tbl_x2 - 20, ry)], fill=(226, 232, 240), width=2)

        # Column 1: badge pill for model/tier name
        c1_disp = (c1 or f"ITEM {idx + 1}").upper()[:16]
        f_c1 = _fit(d, c1_disp, "Poppins-Black.ttf", 21, 15, col1_w - 22)
        c1w, c1h = _text_size(d, c1_disp, f_c1)
        pill_h = 46
        py = ry + (ry_end - ry - pill_h) // 2
        d.rounded_rectangle((col1_x, py, col1_x + min(col1_w, c1w + 28), py + pill_h), radius=8, fill=gold_soft, outline=amber, width=2)
        d.text((col1_x + 14, py + (pill_h - c1h) // 2 - 2), c1_disp, font=f_c1, fill=charcoal)

        # Column 2: Best workload
        f_c2 = _font("Poppins-Bold.ttf", 21 if n <= 4 else 19)
        l2 = _wrap(d, c2, f_c2, col2_w)[:3]
        lh2 = 27 if n <= 4 else 24
        y2 = ry + (ry_end - ry - len(l2) * lh2) // 2
        for ln in l2:
            d.text((col2_x, y2), ln, font=f_c2, fill=charcoal)
            y2 += lh2

        # Column 3: Watchout / guardrail
        w3_txt = c3 if c3 else "Verify on real inputs"
        f_c3 = _font("Poppins-Bold.ttf", 19 if n <= 4 else 18)
        l3 = _wrap(d, w3_txt, f_c3, col3_w)[:3]
        lh3 = 25 if n <= 4 else 23
        y3 = ry + (ry_end - ry - len(l3) * lh3) // 2
        for ln in l3:
            d.text((col3_x, y3), ln, font=f_c3, fill=slate)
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
