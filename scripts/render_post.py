"""
Branded 1080x1350 (4:5 portrait) sRGB JPEG post renderer for @aiwithaftab.
Matches AI with Aftab BRAND_RULES.md:
  - Deep obsidian starfield-grid canvas (#050507 + #1B1D24 subtle grid)
  - Sharp highlighter-yellow keyword block (#F9DF50 fill, #050507 ink)
  - Glowing rectilinear card border accented by content pillar
  - Exact 1:1 logo placement + local brand fonts (BebasNeue, JetBrainsMono, Caveat)
  - Outputs JPEG (required by Instagram Content Publishing Graph API!)
"""

from __future__ import annotations

import pathlib
import random
from typing import Dict, List, Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from content_bank import PILLAR_META

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
LOGO_PATH = ASSETS_DIR / "ai_with_aftab_logo.png"

WIDTH, HEIGHT = 1080, 1350
MARGIN_X = 72

BG_DARK = (5, 5, 7)          # #050507
GRID_LINE = (27, 29, 36)     # #1B1D24
CARD_BG = (14, 16, 22)       # deep slate card
CARD_ALT = (20, 23, 32)
YELLOW = (249, 223, 80)      # #F9DF50
WHITE = (248, 249, 252)
MUTED = (168, 176, 192)
CRIMSON = (170, 20, 45)      # #AA142D
CRIMSON_BG = (38, 10, 16)
GREEN = (0, 200, 83)         # #00C853
GREEN_BG = (9, 34, 20)


def _hex_to_rgb(hx: str) -> Tuple[int, int, int]:
    hx = hx.lstrip("#")
    return tuple(int(hx[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def _load_font(filename: str, size: int) -> ImageFont.FreeTypeFont:
    path = FONTS_DIR / filename
    if path.exists():
        return ImageFont.truetype(str(path), size=size)
    return ImageFont.load_default()  # type: ignore[return-value]


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> List[str]:
    words = text.split()
    if not words:
        return []
    lines: List[str] = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        bbox = draw.textbbox((0, 0), candidate, font=font)
        if bbox[2] - bbox[0] <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def _fit_single_line(
    draw: ImageDraw.ImageDraw,
    text: str,
    font_file: str,
    start_size: int,
    min_size: int,
    max_width: int,
) -> ImageFont.FreeTypeFont:
    size = start_size
    while size >= min_size:
        font = _load_font(font_file, size)
        bbox = draw.textbbox((0, 0), text, font=font)
        if bbox[2] - bbox[0] <= max_width:
            return font
        size -= 4
    return _load_font(font_file, min_size)


def _draw_background(accent: Tuple[int, int, int], seed: str) -> Image.Image:
    base = Image.new("RGBA", (WIDTH, HEIGHT), (*BG_DARK, 255))
    glow = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)

    # Subtle pillar glow (top-right) and brand violet/blue depth (bottom-left)
    gd.ellipse((620, -140, 1280, 520), fill=(*accent, 52))
    gd.ellipse((-240, 860, 480, 1520), fill=(159, 84, 232, 34))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=90))
    base = Image.alpha_composite(base, glow)

    # Subtle grid
    grid = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    d = ImageDraw.Draw(grid)
    step = 60
    for x in range(0, WIDTH, step):
        d.line([(x, 0), (x, HEIGHT)], fill=(*GRID_LINE, 155), width=1)
    for y in range(0, HEIGHT, step):
        d.line([(0, y), (WIDTH, y)], fill=(*GRID_LINE, 155), width=1)

    # Deterministic subtle starfield particles
    rng = random.Random(seed)
    for _ in range(55):
        sx = rng.randint(20, WIDTH - 20)
        sy = rng.randint(20, HEIGHT - 20)
        sr = rng.choice([1, 1, 2])
        alpha = rng.randint(45, 130)
        color = accent if rng.random() < 0.22 else WHITE
        d.ellipse((sx - sr, sy - sr, sx + sr, sy + sr), fill=(*color, alpha))

    return Image.alpha_composite(base, grid)


def _draw_glow_rect(
    canvas: Image.Image,
    box: Tuple[int, int, int, int],
    fill: Tuple[int, int, int],
    border: Tuple[int, int, int],
    width: int = 4,
    radius: int = 6,
) -> Image.Image:
    glow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.rounded_rectangle(box, radius=radius, outline=(*border, 120), width=width + 8)
    glow = glow.filter(ImageFilter.GaussianBlur(radius=10))
    out = Image.alpha_composite(canvas, glow)
    d = ImageDraw.Draw(out)
    d.rounded_rectangle(box, radius=radius, fill=(*fill, 245), outline=(*border, 255), width=width)
    return out


def _draw_check_icon(draw: ImageDraw.ImageDraw, cx: int, cy: int, size: int, color: Tuple[int, int, int]) -> None:
    r = size // 2
    draw.rectangle((cx - r, cy - r, cx + r, cy + r), fill=(*color, 255))
    draw.line(
        [(cx - r + 7, cy), (cx - 2, cy + r - 9), (cx + r - 7, cy - r + 9)],
        fill=(*BG_DARK, 255),
        width=5,
        joint="curve",
    )


def _draw_header(
    canvas: Image.Image,
    draw: ImageDraw.ImageDraw,
    post: dict,
    accent: Tuple[int, int, int],
    pillar_label: str,
    slot_num: int,
    total_slots: int,
    handle: str,
) -> int:
    # Top accent bar
    draw.rectangle((0, 0, WIDTH, 10), fill=(*accent, 255))

    # Brand row: logo + @aiwithaftab on left, pillar badge + slot on right
    top_y = 54
    logo_size = 56
    if LOGO_PATH.exists():
        logo = Image.open(LOGO_PATH).convert("RGBA").resize((logo_size, logo_size), Image.Resampling.LANCZOS)
        canvas.alpha_composite(logo, (MARGIN_X, top_y))
        text_x = MARGIN_X + logo_size + 16
    else:
        text_x = MARGIN_X

    f_brand = _load_font("JetBrainsMono-Bold.ttf", 24)
    f_sub = _load_font("JetBrainsMono-Regular.ttf", 18)
    draw.text((text_x, top_y + 4), handle, font=f_brand, fill=WHITE)
    draw.text((text_x, top_y + 32), f"DAILY DROP  {slot_num:02d}/{total_slots:02d}", font=f_sub, fill=MUTED)

    # Pillar pill on top right
    f_pill = _load_font("JetBrainsMono-Bold.ttf", 20)
    pill_text = pillar_label
    pb = draw.textbbox((0, 0), pill_text, font=f_pill)
    pw = (pb[2] - pb[0]) + 34
    ph = 44
    px = WIDTH - MARGIN_X - pw
    py = top_y + 6
    draw.rectangle((px, py, px + pw, py + ph), fill=(*BG_DARK, 255), outline=(*accent, 255), width=3)
    draw.text((px + 17, py + 10), pill_text, font=f_pill, fill=(*accent, 255))

    # Small category kicker
    y = 148
    f_badge = _load_font("JetBrainsMono-Bold.ttf", 22)
    draw.text((MARGIN_X, y), f"// {post['badge']}", font=f_badge, fill=(*accent, 255))
    y += 42

    # Big Title
    max_w = WIDTH - 2 * MARGIN_X
    f_title = _fit_single_line(draw, post["title"], "BebasNeue-Regular.ttf", 122, 68, max_w)
    draw.text((MARGIN_X, y), post["title"], font=f_title, fill=WHITE)
    tb = draw.textbbox((MARGIN_X, y), post["title"], font=f_title)
    y = tb[3] + 18

    # Signature highlighter-yellow block (newstyle.mp4 DNA)
    f_hl = _fit_single_line(draw, post["highlight"], "BebasNeue-Regular.ttf", 86, 48, max_w - 40)
    hb = draw.textbbox((0, 0), post["highlight"], font=f_hl)
    hw = (hb[2] - hb[0]) + 36
    hh = (hb[3] - hb[1]) + 24
    draw.rectangle((MARGIN_X, y, MARGIN_X + hw, y + hh), fill=(*YELLOW, 255))
    draw.text((MARGIN_X + 18, y + 10 - hb[1]), post["highlight"], font=f_hl, fill=(*BG_DARK, 255))
    y += hh + 28

    # Subtitle
    f_subt = _load_font("JetBrainsMono-Regular.ttf", 27)
    lines = _wrap_text(draw, post["subtitle"], f_subt, max_w)
    for line in lines[:2]:
        draw.text((MARGIN_X, y), line, font=f_subt, fill=MUTED)
        y += 38

    return y + 24


def _render_checklist(canvas: Image.Image, post: dict, y_start: int, accent: Tuple[int, int, int]) -> Image.Image:
    items = post["items"][:4]
    box_top = max(y_start, 510)
    box_bottom = 1130
    gap = 20
    n = len(items)
    card_h = min(132, (box_bottom - box_top - gap * (n - 1)) // max(n, 1))
    total_h = n * card_h + (n - 1) * gap
    cur_y = box_top + (box_bottom - box_top - total_h) // 2

    f_item = _load_font("JetBrainsMono-Bold.ttf", 25)
    f_idx = _load_font("BebasNeue-Regular.ttf", 44)
    text_max_w = WIDTH - 2 * MARGIN_X - 185

    for idx, item in enumerate(items, start=1):
        canvas = _draw_glow_rect(
            canvas,
            (MARGIN_X, cur_y, WIDTH - MARGIN_X, cur_y + card_h),
            CARD_BG,
            accent if idx == 1 else GRID_LINE,
            width=3,
            radius=4,
        )
        d = ImageDraw.Draw(canvas)
        _draw_check_icon(d, MARGIN_X + 46, cur_y + card_h // 2, 38, accent)
        # Subtle number tag vertically centered on far right with clear padding
        d.text((WIDTH - MARGIN_X - 60, cur_y + card_h // 2 - 26), f"0{idx}", font=f_idx, fill=(*accent, 115))
        lines = _wrap_text(d, str(item), f_item, text_max_w)[:2]
        line_h = 34
        ty = cur_y + (card_h - len(lines) * line_h) // 2 - 2
        for line in lines:
            d.text((MARGIN_X + 86, ty), line, font=f_item, fill=WHITE)
            ty += line_h
        cur_y += card_h + gap
    return canvas


def _render_tool_card(canvas: Image.Image, post: dict, y_start: int, accent: Tuple[int, int, int]) -> Image.Image:
    items = post["items"][:3]
    top = max(y_start, 520)
    bottom = 1125
    canvas = _draw_glow_rect(canvas, (MARGIN_X, top, WIDTH - MARGIN_X, bottom), CARD_BG, accent, width=4, radius=6)
    d = ImageDraw.Draw(canvas)

    # Terminal window header bar
    d.rectangle((MARGIN_X + 2, top + 2, WIDTH - MARGIN_X - 2, top + 58), fill=(*CARD_ALT, 255))
    d.line([(MARGIN_X, top + 58), (WIDTH - MARGIN_X, top + 58)], fill=(*accent, 140), width=2)
    for i, dot_col in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))):
        cx = MARGIN_X + 34 + i * 28
        d.ellipse((cx - 8, top + 21, cx + 8, top + 37), fill=(*dot_col, 255))
    f_win = _load_font("JetBrainsMono-Regular.ttf", 20)
    d.text((MARGIN_X + 130, top + 17), f"{post['id']}.brief", font=f_win, fill=MUTED)

    f_lbl = _load_font("JetBrainsMono-Bold.ttf", 22)
    f_body = _load_font("JetBrainsMono-Regular.ttf", 28)
    inner_w = WIDTH - 2 * MARGIN_X - 88
    cur_y = top + 92
    row_h = (bottom - top - 115) // max(len(items), 1)

    for idx, pair in enumerate(items):
        label, desc = pair[0], pair[1]
        # Accent bar on left of each section
        d.rectangle((MARGIN_X + 40, cur_y + 4, MARGIN_X + 48, cur_y + row_h - 32), fill=(*accent, 255))
        d.text((MARGIN_X + 68, cur_y), str(label), font=f_lbl, fill=(*YELLOW, 255))
        lines = _wrap_text(d, str(desc), f_body, inner_w)[:3]
        ly = cur_y + 38
        for line in lines:
            d.text((MARGIN_X + 68, ly), line, font=f_body, fill=WHITE)
            ly += 38
        if idx < len(items) - 1:
            d.line(
                [(MARGIN_X + 40, cur_y + row_h - 14), (WIDTH - MARGIN_X - 40, cur_y + row_h - 14)],
                fill=(*GRID_LINE, 255),
                width=2,
            )
        cur_y += row_h
    return canvas


def _render_myth_fact(canvas: Image.Image, post: dict, y_start: int, accent: Tuple[int, int, int]) -> Image.Image:
    items = post["items"][:2]
    myth_lbl, myth_txt = items[0][0], items[0][1]
    fact_lbl, fact_txt = items[1][0], items[1][1]

    top = max(y_start, 520)
    card_h = 258
    f_lbl = _load_font("BebasNeue-Regular.ttf", 48)
    f_body = _load_font("JetBrainsMono-Bold.ttf", 28)
    text_w = WIDTH - 2 * MARGIN_X - 96

    # Myth / Old way (Crimson)
    canvas = _draw_glow_rect(canvas, (MARGIN_X, top, WIDTH - MARGIN_X, top + card_h), CRIMSON_BG, CRIMSON, width=4, radius=6)
    d = ImageDraw.Draw(canvas)
    f_tag = _load_font("JetBrainsMono-Bold.ttf", 22)
    m_tag_txt = f"X  {str(myth_lbl)[:16]}"
    mb = d.textbbox((0, 0), m_tag_txt, font=f_tag)
    d.rectangle((MARGIN_X + 34, top + 28, MARGIN_X + 34 + (mb[2] - mb[0]) + 36, top + 76), fill=(*CRIMSON, 255))
    d.text((MARGIN_X + 52, top + 39), m_tag_txt, font=f_tag, fill=WHITE)
    lines = _wrap_text(d, str(myth_txt), f_body, text_w)[:3]
    ly = top + 106 + max(0, (3 - len(lines)) * 14)
    for line in lines:
        d.text((MARGIN_X + 38, ly), line, font=f_body, fill=WHITE)
        ly += 40

    # VS divider pill
    mid_y = top + card_h + 38
    d.line([(MARGIN_X, mid_y), (WIDTH - MARGIN_X, mid_y)], fill=(*GRID_LINE, 255), width=3)
    d.ellipse((WIDTH // 2 - 42, mid_y - 42, WIDTH // 2 + 42, mid_y + 42), fill=(*YELLOW, 255), outline=(*BG_DARK, 255), width=6)
    vb = d.textbbox((0, 0), "VS", font=f_lbl)
    d.text((WIDTH // 2 - (vb[2] - vb[0]) // 2, mid_y - 28), "VS", font=f_lbl, fill=(*BG_DARK, 255))

    # Reality / Better way (Green)
    top2 = mid_y + 38
    canvas = _draw_glow_rect(canvas, (MARGIN_X, top2, WIDTH - MARGIN_X, top2 + card_h), GREEN_BG, GREEN, width=4, radius=6)
    d = ImageDraw.Draw(canvas)
    f_tag_txt = f">  {str(fact_lbl)[:16]}"
    fb = d.textbbox((0, 0), f_tag_txt, font=f_tag)
    d.rectangle((MARGIN_X + 34, top2 + 28, MARGIN_X + 34 + (fb[2] - fb[0]) + 36, top2 + 76), fill=(*GREEN, 255))
    d.text((MARGIN_X + 52, top2 + 39), f_tag_txt, font=f_tag, fill=(*BG_DARK, 255))
    lines = _wrap_text(d, str(fact_txt), f_body, text_w)[:3]
    ly = top2 + 106 + max(0, (3 - len(lines)) * 14)
    for line in lines:
        d.text((MARGIN_X + 38, ly), line, font=f_body, fill=WHITE)
        ly += 40
    return canvas


def _render_prompt_box(canvas: Image.Image, post: dict, y_start: int, accent: Tuple[int, int, int]) -> Image.Image:
    top = max(y_start, 520)
    bottom = 1120
    canvas = _draw_glow_rect(canvas, (MARGIN_X, top, WIDTH - MARGIN_X, bottom), (10, 12, 18), accent, width=4, radius=6)
    d = ImageDraw.Draw(canvas)

    # Top strip
    d.rectangle((MARGIN_X + 2, top + 2, WIDTH - MARGIN_X - 2, top + 62), fill=(*CARD_ALT, 255))
    f_hdr = _load_font("JetBrainsMono-Bold.ttf", 22)
    d.text((MARGIN_X + 34, top + 18), "COPY-PASTE BLUEPRINT", font=f_hdr, fill=(*YELLOW, 255))
    d.text((WIDTH - MARGIN_X - 150, top + 18), "[PROMPT]", font=f_hdr, fill=(*accent, 255))

    f_code = _load_font("JetBrainsMono-Bold.ttf", 29)
    f_num = _load_font("JetBrainsMono-Regular.ttf", 24)
    text_w = WIDTH - 2 * MARGIN_X - 120
    cur_y = top + 102

    for idx, line_raw in enumerate(post["items"][:4], start=1):
        d.text((MARGIN_X + 34, cur_y + 4), f"0{idx}", font=f_num, fill=(*accent, 180))
        wrapped = _wrap_text(d, str(line_raw), f_code, text_w)[:2]
        for wline in wrapped:
            d.text((MARGIN_X + 90, cur_y), wline, font=f_code, fill=WHITE)
            cur_y += 42
        cur_y += 32

    # Handwritten marker note inside bottom of terminal
    f_note = _load_font("Caveat-Bold.ttf", 44)
    d.text((MARGIN_X + 38, bottom - 86), "Save this & test on your next task ->", font=f_note, fill=(*YELLOW, 255))
    return canvas


def _render_stat_tip(canvas: Image.Image, post: dict, y_start: int, accent: Tuple[int, int, int]) -> Image.Image:
    top = max(y_start, 520)
    bottom = 1125
    canvas = _draw_glow_rect(canvas, (MARGIN_X, top, WIDTH - MARGIN_X, bottom), CARD_BG, accent, width=4, radius=6)
    d = ImageDraw.Draw(canvas)

    # Big marker callout banner inside card
    f_kicker = _load_font("Caveat-Bold.ttf", 52)
    d.text((MARGIN_X + 46, top + 34), "The Playbook:", font=f_kicker, fill=(*YELLOW, 255))
    d.line([(MARGIN_X + 46, top + 104), (WIDTH - MARGIN_X - 46, top + 104)], fill=(*accent, 180), width=3)

    f_num = _load_font("BebasNeue-Regular.ttf", 68)
    f_body = _load_font("JetBrainsMono-Bold.ttf", 28)
    text_w = WIDTH - 2 * MARGIN_X - 160
    cur_y = top + 144

    for idx, item in enumerate(post["items"][:3], start=1):
        d.rectangle((MARGIN_X + 46, cur_y, MARGIN_X + 114, cur_y + 72), fill=(*accent, 255))
        nb = d.textbbox((0, 0), f"0{idx}", font=f_num)
        d.text(
            (MARGIN_X + 80 - (nb[2] - nb[0]) // 2, cur_y + 4),
            f"0{idx}",
            font=f_num,
            fill=(*BG_DARK, 255),
        )
        lines = _wrap_text(d, str(item), f_body, text_w)[:3]
        ly = cur_y + (76 - len(lines) * 36) // 2
        for line in lines:
            d.text((MARGIN_X + 138, ly), line, font=f_body, fill=WHITE)
            ly += 36
        cur_y += 146
    return canvas


def _draw_footer(canvas: Image.Image, post: dict, accent: Tuple[int, int, int], handle: str) -> None:
    d = ImageDraw.Draw(canvas)
    cta_y = 1170
    # Sharp highlighter CTA strip
    d.rectangle((MARGIN_X, cta_y, WIDTH - MARGIN_X, cta_y + 72), fill=(*YELLOW, 255))
    f_cta = _fit_single_line(d, post["cta"], "BebasNeue-Regular.ttf", 44, 28, WIDTH - 2 * MARGIN_X - 40)
    cb = d.textbbox((0, 0), post["cta"], font=f_cta)
    d.text((WIDTH // 2 - (cb[2] - cb[0]) // 2, cta_y + 14), post["cta"], font=f_cta, fill=(*BG_DARK, 255))

    # Bottom metadata bar
    foot_y = 1270
    f_foot = _load_font("JetBrainsMono-Bold.ttf", 21)
    d.text((MARGIN_X, foot_y), f"FOLLOW {handle}", font=f_foot, fill=WHITE)
    right_txt = "AI TOOLS | LEARNING | BUSINESS | AUTOMATION"
    f_r = _load_font("JetBrainsMono-Regular.ttf", 17)
    rb = d.textbbox((0, 0), right_txt, font=f_r)
    d.text((WIDTH - MARGIN_X - (rb[2] - rb[0]), foot_y + 4), right_txt, font=f_r, fill=MUTED)

    # Bottom accent line
    d.rectangle((0, HEIGHT - 10, WIDTH, HEIGHT), fill=(*accent, 255))


def render_post_jpeg(
    post: dict,
    output_path: pathlib.Path,
    slot_num: int = 1,
    total_slots: int = 15,
    handle: str = "@aiwithaftab",
) -> pathlib.Path:
    """Render a branded 1080x1350 sRGB JPEG image for Facebook & Instagram Graph API."""
    meta: Dict[str, str] = PILLAR_META[post["pillar"]]
    accent = _hex_to_rgb(meta["accent"])

    canvas = _draw_background(accent, seed=post["id"])
    draw = ImageDraw.Draw(canvas)
    y_after_header = _draw_header(
        canvas,
        draw,
        post,
        accent,
        pillar_label=meta["label"],
        slot_num=slot_num,
        total_slots=total_slots,
        handle=handle,
    )

    layout = post.get("layout", "checklist")
    if layout == "tool_card":
        canvas = _render_tool_card(canvas, post, y_after_header, accent)
    elif layout == "myth_fact":
        canvas = _render_myth_fact(canvas, post, y_after_header, accent)
    elif layout == "prompt_box":
        canvas = _render_prompt_box(canvas, post, y_after_header, accent)
    elif layout == "stat_tip":
        canvas = _render_stat_tip(canvas, post, y_after_header, accent)
    else:
        canvas = _render_checklist(canvas, post, y_after_header, accent)

    _draw_footer(canvas, post, accent, handle)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    # Instagram Graph API requires RGB JPEG (no alpha channel)
    rgb = canvas.convert("RGB")
    rgb.save(output_path, format="JPEG", quality=92, optimize=True, progressive=True)
    return output_path
