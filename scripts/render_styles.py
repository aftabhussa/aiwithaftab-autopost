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


# ==============================================================================
# STYLE 2: FOUNDER PORTRAIT (Aftab's REAL headshot — authority & personal brand)
# ==============================================================================
def render_founder_portrait(post: dict, output_path: pathlib.Path, slot_num: int = 1, total_slots: int = 15, handle: str = "@aiwithaftab") -> pathlib.Path:
    # Rich royal-blue to deep-navy vertical gradient
    canvas = Image.new("RGBA", (WIDTH, HEIGHT), (12, 52, 138, 255))
    grad = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(HEIGHT):
        t = y / HEIGHT
        r = int(18 * (1 - t) + 7 * t)
        g = int(78 * (1 - t) + 22 * t)
        b = int(184 * (1 - t) + 64 * t)
        gd.line([(0, y), (WIDTH, y)], fill=(r, g, b, 255))
    canvas = Image.alpha_composite(canvas, grad)

    # Subtle diagonal light sheen
    sheen = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sheen)
    sd.ellipse((540, -180, 1280, 560), fill=(96, 165, 250, 72))
    sheen = sheen.filter(ImageFilter.GaussianBlur(radius=95))
    canvas = Image.alpha_composite(canvas, sheen)

    d = ImageDraw.Draw(canvas)
    yellow = (249, 223, 80)
    white = (255, 255, 255)
    soft_blue = (191, 219, 254)

    # Top accent bar + pill (solid dark-blue fill so yellow text stays crisp!)
    d.rectangle((0, 0, WIDTH, 10), fill=(*yellow, 255))
    f_badge = _font("Poppins-Bold.ttf", 20)
    b_txt = str(post.get("badge", "AFTAB'S TAKE")).upper()[:22]
    bb = d.textbbox((0, 0), b_txt, font=f_badge)
    d.rounded_rectangle((68, 56, 68 + (bb[2] - bb[0]) + 48, 106), radius=25, fill=(10, 40, 116), outline=(*yellow, 255), width=3)
    d.text((92, 68), b_txt, font=f_badge, fill=yellow)

    f_slot = _font("JetBrainsMono-Bold.ttf", 20)
    st = f"INSIGHT  {slot_num:02d}/{total_slots:02d}"
    sb = d.textbbox((0, 0), st, font=f_slot)
    d.text((WIDTH - 68 - (sb[2] - sb[0]), 69), st, font=f_slot, fill=soft_blue)

    # Real circular portrait hero on top center
    port = _circular_portrait(270, border_col=yellow, border_w=9)
    canvas.alpha_composite(port, ((WIDTH - port.width) // 2, 148))
    d = ImageDraw.Draw(canvas)

    # Name badge directly overlapping bottom of portrait
    nb_w, nb_h = 340, 54
    nb_x, nb_y = (WIDTH - nb_w) // 2, 412
    d.rounded_rectangle((nb_x, nb_y, nb_x + nb_w, nb_y + nb_h), radius=27, fill=yellow)
    f_name = _font("Poppins-Black.ttf", 25)
    nt = "AFTAB HUSSAIN"
    ntb = d.textbbox((0, 0), nt, font=f_name)
    d.text((WIDTH // 2 - (ntb[2] - ntb[0]) // 2, nb_y + 11), nt, font=f_name, fill=(10, 16, 30))

    # Big stacked title + highlight
    max_w = WIDTH - 140
    t1 = str(post["title"]).upper()
    t2 = str(post["highlight"]).upper()
    f_t1 = _fit(d, t1, "Poppins-Black.ttf", 78, 44, max_w)
    f_t2 = _fit(d, t2, "Poppins-Black.ttf", 70, 40, max_w)
    b1 = d.textbbox((0, 0), t1, font=f_t1)
    y = 500
    d.text(((WIDTH - (b1[2] - b1[0])) // 2, y), t1, font=f_t1, fill=white)
    y += (b1[3] - b1[1]) + 22
    b2 = d.textbbox((0, 0), t2, font=f_t2)
    d.text(((WIDTH - (b2[2] - b2[0])) // 2, y), t2, font=f_t2, fill=yellow)
    y += (b2[3] - b2[1]) + 34

    # Crisp white takeaway card
    card_top = max(y, 700)
    card_bot = 1196
    d.rounded_rectangle((68, card_top, WIDTH - 68, card_bot), radius=30, fill=(255, 255, 255, 248))

    # Subtitle quote at top of card
    f_sub = _font("Poppins-Bold.ttf", 24)
    sub_lines = _wrap(d, str(post["subtitle"]), f_sub, WIDTH - 208)[:2]
    cy = card_top + 38
    for ln in sub_lines:
        d.text((108, cy), ln, font=f_sub, fill=(12, 42, 108))
        cy += 34
    d.line([(108, cy + 12), (WIDTH - 108, cy + 12)], fill=(219, 234, 254), width=3)
    cy += 34

    items = _flatten_items(post)[:4]
    f_item = _font("Poppins-Bold.ttf", 22)
    row_gap = max(68, (card_bot - 30 - cy) // max(len(items), 1))
    for i, txt in enumerate(items, start=1):
        d.ellipse((108, cy + 2, 150, cy + 44), fill=(18, 78, 184))
        f_idx = _font("Poppins-Black.ttf", 22)
        d.text((122, cy + 8), str(i), font=f_idx, fill=white)
        lines = _wrap(d, txt, f_item, WIDTH - 280)[:2]
        ly = cy + (0 if len(lines) == 2 else 8)
        for ln in lines:
            d.text((170, ly), ln, font=f_item, fill=(17, 24, 39))
            ly += 29
        cy += row_gap

    # Bottom footer
    f_foot = _font("Poppins-Bold.ttf", 24)
    d.text((68, 1244), f"FOLLOW {handle}", font=f_foot, fill=yellow)
    rt = "AI EDUCATION  ·  TOOLS  ·  AUTOMATION"
    f_r = _font("JetBrainsMono-Regular.ttf", 19)
    rb = d.textbbox((0, 0), rt, font=f_r)
    d.text((WIDTH - 68 - (rb[2] - rb[0]), 1248), rt, font=f_r, fill=soft_blue)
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

    # Bottom reporter strip with Aftab's real headshot!
    strip_y = 1140
    d.line([(68, strip_y), (WIDTH - 68, strip_y)], fill=ink, width=3)
    avatar = _circular_portrait(96, border_col=blue, border_w=4)
    canvas.alpha_composite(avatar, (68, strip_y + 34))
    d = ImageDraw.Draw(canvas)
    f_rep = _font("Poppins-Black.ttf", 28)
    f_subrep = _font("Poppins-Bold.ttf", 21)
    d.text((188, strip_y + 44), f"Curated by Aftab Hussain  ({handle})", font=f_rep, fill=ink)
    d.text((188, strip_y + 84), "Daily AI News Brief  ·  Read the full story in caption", font=f_subrep, fill=slate)
    return _save_jpg(canvas, output_path)


# ==============================================================================
# STYLE 4: DARK GRID TECH (Obsidian #050507 + #F9DF50 highlighter — newstyle DNA)
# ==============================================================================
def render_dark_grid_tech(post: dict, output_path: pathlib.Path, slot_num: int = 1, total_slots: int = 15, handle: str = "@aiwithaftab") -> pathlib.Path:
    canvas = Image.new("RGBA", (WIDTH, HEIGHT), (5, 5, 7, 255))
    glow = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((560, -140, 1280, 560), fill=(159, 84, 232, 62))
    gd.ellipse((-240, 820, 480, 1520), fill=(41, 197, 230, 44))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=90))
    canvas = Image.alpha_composite(canvas, glow)

    d = ImageDraw.Draw(canvas)
    for x in range(0, WIDTH, 56):
        d.line([(x, 0), (x, HEIGHT)], fill=(27, 29, 36, 175), width=1)
    for y in range(0, HEIGHT, 56):
        d.line([(0, y), (WIDTH, y)], fill=(27, 29, 36, 175), width=1)
    rng = random.Random(post["id"])
    for _ in range(45):
        sx, sy = rng.randint(20, WIDTH - 20), rng.randint(20, HEIGHT - 20)
        d.ellipse((sx - 1, sy - 1, sx + 1, sy + 1), fill=(255, 255, 255, rng.randint(55, 130)))

    yellow = (249, 223, 80)
    cyan = (41, 197, 230)
    violet = (159, 84, 232)
    white = (248, 249, 252)
    muted = (168, 176, 192)

    d.rectangle((0, 0, WIDTH, 10), fill=cyan)

    # Top row with logo
    if LOGO_PATH.exists():
        lg = Image.open(LOGO_PATH).convert("RGBA").resize((54, 54), Image.Resampling.LANCZOS)
        canvas.alpha_composite(lg, (68, 52))
    d = ImageDraw.Draw(canvas)
    d.text((138, 56), handle, font=_font("JetBrainsMono-Bold.ttf", 24), fill=white)
    d.text((138, 86), f"// {post.get('badge', 'TECH BRIEF')}", font=_font("JetBrainsMono-Regular.ttf", 18), fill=cyan)

    # Stacked Bebas headline + yellow block
    max_w = WIDTH - 136
    t1 = str(post["title"]).upper()
    f_t1 = _fit(d, t1, "BebasNeue-Regular.ttf", 122, 68, max_w)
    d.text((68, 154), t1, font=f_t1, fill=white)
    tb = d.textbbox((68, 154), t1, font=f_t1)
    y = tb[3] + 18

    hl = str(post["highlight"]).upper()
    f_hl = _fit(d, hl, "BebasNeue-Regular.ttf", 84, 48, max_w - 40)
    hb = d.textbbox((0, 0), hl, font=f_hl)
    d.rectangle((68, y, 68 + (hb[2] - hb[0]) + 38, y + (hb[3] - hb[1]) + 26), fill=yellow)
    d.text((87, y + 10 - hb[1]), hl, font=f_hl, fill=(5, 5, 7))
    y += (hb[3] - hb[1]) + 56

    for ln in _wrap(d, str(post["subtitle"]), _font("JetBrainsMono-Regular.ttf", 25), max_w)[:2]:
        d.text((68, y), ln, font=_font("JetBrainsMono-Regular.ttf", 25), fill=muted)
        y += 36

    # Glowing terminal box
    top = max(y + 30, 520)
    bot = 1125
    d.rounded_rectangle((68, top, WIDTH - 68, bot), radius=8, fill=(13, 16, 24), outline=violet, width=4)
    d.rectangle((70, top + 2, WIDTH - 70, top + 60), fill=(22, 26, 38))
    for i, c in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))):
        d.ellipse((100 + i * 28, top + 22, 116 + i * 28, top + 38), fill=c)
    d.text((196, top + 19), f"{post['id'][:22]}.workflow", font=_font("JetBrainsMono-Regular.ttf", 19), fill=muted)

    items = _flatten_items(post)[:4]
    cy = top + 96
    row_h = (bot - 36 - cy) // max(len(items), 1)
    for i, txt in enumerate(items, start=1):
        d.text((104, cy + 2), f"0{i}", font=_font("BebasNeue-Regular.ttf", 48), fill=cyan)
        lines = _wrap(d, txt, _font("JetBrainsMono-Bold.ttf", 25), WIDTH - 270)[:2]
        ly = cy + (0 if len(lines) == 2 else 8)
        for ln in lines:
            d.text((168, ly), ln, font=_font("JetBrainsMono-Bold.ttf", 25), fill=white)
            ly += 33
        if i < len(items):
            d.line([(104, cy + row_h - 14), (WIDTH - 104, cy + row_h - 14)], fill=(30, 35, 48), width=2)
        cy += row_h

    # Yellow CTA strip
    d.rectangle((68, 1170, WIDTH - 68, 1244), fill=yellow)
    cta = str(post.get("cta", "SAVE THIS & FOLLOW @AIWITHAFTAB")).upper()
    f_cta = _fit(d, cta, "BebasNeue-Regular.ttf", 42, 28, WIDTH - 180)
    cb = d.textbbox((0, 0), cta, font=f_cta)
    d.text((WIDTH // 2 - (cb[2] - cb[0]) // 2, 1185), cta, font=f_cta, fill=(5, 5, 7))
    d.text((68, 1272), f"FOLLOW {handle}", font=_font("JetBrainsMono-Bold.ttf", 21), fill=white)
    d.rectangle((0, HEIGHT - 10, WIDTH, HEIGHT), fill=cyan)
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

    hl = str(post["highlight"]).title()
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

    # Bottom author bar with Aftab's real portrait!
    avatar = _circular_portrait(76, border_col=coral, border_w=4)
    canvas.alpha_composite(avatar, (72, 1188))
    d = ImageDraw.Draw(canvas)
    d.text((168, 1200), f"Aftab Hussain  ·  {handle}", font=_font("Poppins-Black.ttf", 25), fill=ink)
    d.text((168, 1236), str(post.get("cta", "Save this framework for later")).title()[:44], font=_font("Poppins-Bold.ttf", 20), fill=coral)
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
