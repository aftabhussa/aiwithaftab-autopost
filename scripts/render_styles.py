"""
Exact Flagship Post Renderers (1080x1350 4:5 sRGB JPEG) for @aiwithaftab.

Built strictly from Aftab's 4 uploaded approved images — NEVER generates any new avatar!
  - Avatar used ONLY on 2 hero slots/day:
      1. dark_gold_executive_hero  : Exact arms-crossed suit portrait (`assets/avatars/aftab_exec_suit_arms.png`)
      2. avatar_3d_royal_blue_hero : Exact 3D blue-hoodie avatar (`assets/avatars/avatar_3d_royal_blue.png`)
  - All other image posts (8/day) are FULL-WIDTH, BIG-FONT, TIGHT-SPACING typographic/UI cards
    sharing the exact same fonts, color palettes, borders, and icon badges:
      3. dark_gold_executive       : Obsidian charcoal-navy + brushed-gold gradient & 2.5px gold borders
      4. royal_blue_tech           : Deep royal-navy + cyan-to-gold gradient + 2x2 glowing icon cards
      5. isometric_emerald_light   : Bright studio white-emerald + emerald/gold cards & deep footer bar
      6. electric_blue_hud         : Electric royal-blue + 15% cyan grid + dark #090E18 HUD panels
      7. breaking_news_text        : Clean white editorial news brief (clean circular headshot only!)

Pure Pillow + numpy — fast $0/month GitHub Actions execution.
"""

from __future__ import annotations

import pathlib
from typing import List, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
AVATARS_DIR = ASSETS_DIR / "avatars"
LOGO_PATH = ASSETS_DIR / "ai_with_aftab_logo.png"
PORTRAIT_PATH = ASSETS_DIR / "aftab_portrait.jpg"
EXEC_SUIT_ARMS = AVATARS_DIR / "aftab_exec_suit_arms.png"
HIRING_SUIT = AVATARS_DIR / "aftab_hiring_suit.png"
HUD_PHONE_HERO = AVATARS_DIR / "aftab_hud_phone.png"
AVATAR_3D_BLUE = AVATARS_DIR / "avatar_3d_royal_blue.png"

WIDTH = 1080
HEIGHT = 1350
PAD_X = 52
CW = WIDTH - PAD_X * 2
EXPERTISE_SHORT = "AI Agent · Automation · Consultant"

WHITE = (255, 255, 255)
INK_DARK = (15, 23, 42)
SLATE = (71, 85, 105)
MUTED_LIGHT = (214, 224, 236)
CYAN = (41, 197, 230)
CYAN_NEON = (24, 240, 255)
BLUE = (14, 158, 248)
ROYAL = (29, 78, 216)
GOLD_BRIGHT = (245, 213, 128)
GOLD_HIRE_TOP = (255, 232, 148)
GOLD_HIRE_BOT = (196, 142, 42)
GOLD_MID = (212, 175, 86)
GOLD_DEEP = (156, 122, 48)
EMERALD = (4, 120, 87)
EMERALD_BRIGHT = (16, 185, 129)
EMERALD_DEEP = (6, 59, 44)
EMERALD_BORDER = (182, 220, 204)
YELLOW = (249, 223, 80)


# ==============================================================================
# FONT, TEXT, BORDER & GRADIENT HELPERS
# ==============================================================================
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


def _inter(size: int, weight: str = "SemiBold") -> ImageFont.FreeTypeFont:
    return _font("Inter.ttf", size, variation=weight) if (FONTS_DIR / "Inter.ttf").exists() else _font("Poppins-Bold.ttf", size)


def _archivo(size: int) -> ImageFont.FreeTypeFont:
    return _font("ArchivoBlack-Regular.ttf", size)


def _mono(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    return _font("JetBrainsMono-Bold.ttf" if bold else "JetBrainsMono-Regular.ttf", size)


def _text_size(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont) -> Tuple[int, int]:
    b = draw.textbbox((0, 0), text, font=font)
    return b[2] - b[0], b[3] - b[1]


def _fit(draw: ImageDraw.ImageDraw, text: str, font_factory, start: int, minimum: int, max_w: int) -> ImageFont.FreeTypeFont:
    s = start
    while s >= minimum:
        f = font_factory(s)
        if _text_size(draw, text, f)[0] <= max_w:
            return f
        s -= 2
    return font_factory(minimum)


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
            for sep in (" — ", " - ", ": "):
                if sep in s and len(s.split(sep, 1)[0]) <= 26:
                    l, r = s.split(sep, 1)
                    out.append((l.strip(), r.strip()))
                    break
            else:
                out.append(("", s))
    return out


def _short_cta(raw: str, max_chars: int = 34, fallback: str = "FOLLOW @AIWITHAFTAB") -> str:
    clean = " ".join(str(raw).upper().replace("—", "-").split()).strip()
    if not clean:
        return fallback
    if len(clean) <= max_chars:
        return clean
    if clean.startswith("DM "):
        head = clean.split(" FOR ", 1)[0].split(" TO ", 1)[0].strip()
        if len(head) <= max_chars:
            return head
    return fallback


def _save_jpg(canvas: Image.Image, output_path: pathlib.Path) -> pathlib.Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(output_path, format="JPEG", quality=93, optimize=True, progressive=True)
    return output_path


def _vertical_gradient(w: int, h: int, c_top: Tuple[int, int, int], c_bot: Tuple[int, int, int]) -> Image.Image:
    t = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    rgb = np.array(c_top, dtype=np.float32)[None, :] * (1.0 - t) + np.array(c_bot, dtype=np.float32)[None, :] * t
    arr = np.broadcast_to(rgb[:, None, :], (h, w, 3)).astype(np.uint8)
    alpha = np.full((h, w, 1), 255, dtype=np.uint8)
    return Image.fromarray(np.concatenate([arr, alpha], axis=2), mode="RGBA")


def _soft_glow(w: int, h: int, cx: float, cy: float, radius: float, rgba: Tuple[int, int, int, int]) -> Image.Image:
    sw, sh = max(16, w // 6), max(16, h // 6)
    layer = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    scx, scy, sr = cx / 6.0, cy / 6.0, radius / 6.0
    ImageDraw.Draw(layer).ellipse((scx - sr * 0.65, scy - sr * 0.65, scx + sr * 0.65, scy + sr * 0.65), fill=rgba)
    layer = layer.filter(ImageFilter.GaussianBlur(radius=max(4.0, sr * 0.36)))
    return layer.resize((w, h), Image.Resampling.BILINEAR)


def _draw_gradient_text(canvas: Image.Image, xy: Tuple[int, int], text: str, font: ImageFont.FreeTypeFont, c1: Tuple[int, int, int], c2: Tuple[int, int, int]) -> Tuple[int, int]:
    tmp = ImageDraw.Draw(Image.new("RGBA", (16, 16)))
    bbox = tmp.textbbox((0, 0), text, font=font)
    tw = max(1, bbox[2] - bbox[0] + 8)
    th = max(1, bbox[3] - bbox[1] + 12)
    mask = Image.new("L", (tw, th), 0)
    ImageDraw.Draw(mask).text((4 - bbox[0], 4 - bbox[1]), text, font=font, fill=255)
    t = np.linspace(0.0, 1.0, tw, dtype=np.float32)[:, None]
    rgb = np.array(c1, dtype=np.float32)[None, :] * (1.0 - t) + np.array(c2, dtype=np.float32)[None, :] * t
    grad = np.broadcast_to(rgb[None, :, :], (th, tw, 3)).astype(np.uint8)
    grad_img = Image.fromarray(grad, mode="RGB").convert("RGBA")
    grad_img.putalpha(mask)
    canvas.alpha_composite(grad_img, (int(xy[0] - 4), int(xy[1] + bbox[1] - 4)))
    return bbox[2] - bbox[0], bbox[3] - bbox[1]


def _draw_rounded_card(canvas: Image.Image, box: Tuple[int, int, int, int], radius: int, fill: Tuple[int, int, int, int], border: Tuple[int, int, int, int], border_w: int = 3) -> None:
    x1, y1, x2, y2 = box
    layer = Image.new("RGBA", (x2 - x1 + 4, y2 - y1 + 4), (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle((2, 2, x2 - x1 + 2, y2 - y1 + 2), radius=radius, fill=fill, outline=border, width=border_w)
    canvas.alpha_composite(layer, (x1 - 2, y1 - 2))


def _circular_logo(size: int = 62, ring_rgb: Tuple[int, int, int] = BLUE, bg_rgb: Tuple[int, int, int] = (10, 14, 17), ring_w: int = 3) -> Image.Image:
    total = size + ring_w * 2
    out = Image.new("RGBA", (total, total), (0, 0, 0, 0))
    od = ImageDraw.Draw(out)
    od.ellipse((0, 0, total - 1, total - 1), fill=(*ring_rgb, 255))
    od.ellipse((ring_w, ring_w, total - ring_w - 1, total - ring_w - 1), fill=(*bg_rgb, 255))
    if LOGO_PATH.exists():
        lg = Image.open(LOGO_PATH).convert("RGBA")
        inner = int(size * 0.80)
        lg.thumbnail((inner, inner), Image.Resampling.LANCZOS)
        out.alpha_composite(lg, ((total - lg.width) // 2, (total - lg.height) // 2))
    return out


def _draw_brand_lockup(canvas: Image.Image, x: int, y: int, handle: str, dark: bool = True, sub_override: str | None = None, ring_rgb: Tuple[int, int, int] = BLUE) -> int:
    bg = (10, 14, 17) if dark else WHITE
    lg = _circular_logo(58, ring_rgb=ring_rgb, bg_rgb=bg, ring_w=3)
    canvas.alpha_composite(lg, (x, y))
    d = ImageDraw.Draw(canvas)
    tx = x + lg.width + 16
    d.text((tx, y + 3), "AI WITH AFTAB", font=_archivo(27), fill=WHITE if dark else INK_DARK)
    d.text((tx, y + 36), sub_override or handle, font=_mono(18, bold=False), fill=CYAN if dark else SLATE)
    return y + lg.height


def _circular_portrait(size: int, border_col: Tuple[int, int, int] = (18, 78, 184), border_w: int = 3) -> Image.Image:
    total = size + border_w * 2
    out = Image.new("RGBA", (total, total), (0, 0, 0, 0))
    ImageDraw.Draw(out).ellipse((0, 0, total - 1, total - 1), fill=(*border_col, 255))
    if PORTRAIT_PATH.exists():
        im = Image.open(PORTRAIT_PATH).convert("RGB")
        w, h = im.size
        side = min(w, h)
        crop = im.crop(((w - side) // 2, max(0, (h - side) // 4), (w - side) // 2 + side, max(0, (h - side) // 4) + side)).resize((size, size), Image.Resampling.LANCZOS)
        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
        out.paste(crop.convert("RGBA"), (border_w, border_w), mask)
    return out


def _draw_vector_icon(draw: ImageDraw.ImageDraw, kind: str, cx: int, cy: int, size: int, color: Tuple[int, int, int]) -> None:
    r = size // 2
    lw = max(3, size // 10)
    if kind == "shield":
        draw.polygon([(cx, cy - r), (cx + r - 3, cy - r + 10), (cx + r - 5, cy + 4), (cx, cy + r), (cx - r + 5, cy + 4), (cx - r + 3, cy - r + 10)], outline=color, width=lw)
        draw.line([(cx - 9, cy + 1), (cx - 2, cy + 9), (cx + 11, cy - 8)], fill=color, width=lw)
    elif kind == "doc":
        draw.rounded_rectangle((cx - r + 4, cy - r + 2, cx + r - 4, cy + r - 2), radius=5, outline=color, width=lw)
        draw.line([(cx - 10, cy - 7), (cx + 10, cy - 7)], fill=color, width=lw)
        draw.line([(cx - 10, cy + 2), (cx + 8, cy + 2)], fill=color, width=lw)
        draw.line([(cx - 10, cy + 11), (cx + 4, cy + 11)], fill=color, width=lw)
    elif kind == "code":
        draw.line([(cx - 8, cy - 11), (cx - r + 2, cy), (cx - 8, cy + 11)], fill=color, width=lw)
        draw.line([(cx + 8, cy - 11), (cx + r - 2, cy), (cx + 8, cy + 11)], fill=color, width=lw)
        draw.line([(cx + 4, cy - 13), (cx - 4, cy + 13)], fill=color, width=lw)
    elif kind == "user":
        draw.ellipse((cx - 9, cy - r + 2, cx + 9, cy - r + 20), outline=color, width=lw)
        draw.arc((cx - r + 3, cy + 2, cx + r - 3, cy + r + 12), start=190, end=350, fill=color, width=lw)
    elif kind == "chart":
        draw.line([(cx - r + 3, cy + 9), (cx - 5, cy - 4), (cx + 3, cy + 4), (cx + r - 3, cy - 11)], fill=color, width=lw)
        draw.polygon([(cx + r - 2, cy - 13), (cx + r - 13, cy - 11), (cx + r - 3, cy - 2)], fill=color)
    elif kind == "chat":
        draw.rounded_rectangle((cx - r + 2, cy - r + 4, cx + r - 2, cy + r - 8), radius=8, outline=color, width=lw)
        draw.polygon([(cx - 6, cy + r - 8), (cx - 11, cy + r - 1), (cx + 3, cy + r - 8)], fill=color)
    else:
        draw.rounded_rectangle((cx - r + 4, cy - r + 4, cx + r - 4, cy + r - 4), radius=7, outline=color, width=lw)
        draw.line([(cx - 9, cy + 1), (cx - 2, cy + 8), (cx + 10, cy - 7)], fill=color, width=lw)


def _pill_cta(canvas: Image.Image, box: Tuple[int, int, int, int], text: str, font: ImageFont.FreeTypeFont, fill: Tuple[int, int, int, int], text_color: Tuple[int, int, int], outline: Tuple[int, int, int, int] | None = None, outline_w: int = 3) -> None:
    x1, y1, x2, y2 = box
    _draw_rounded_card(canvas, box, (y2 - y1) // 2, fill, outline or fill, outline_w)
    d = ImageDraw.Draw(canvas)
    tw, th = _text_size(d, text, font)
    d.text((x1 + ((x2 - x1) - tw) // 2, y1 + ((y2 - y1) - th) // 2 - 2), text, font=font, fill=text_color)


def _fit_big_rows(d: ImageDraw.ImageDraw, items: List[Tuple[str, str]], text_w: int, y_top: int, y_bot: int, gap: int = 16) -> Tuple[int, int, List[Tuple[str, List[str], ImageFont.FreeTypeFont, ImageFont.FreeTypeFont]]]:
    """Choose the LARGEST crisp font sizes that fill the exact card height with ZERO dead space."""
    n = max(1, len(items))
    row_h = (y_bot - y_top - gap * (n - 1)) // n
    # Try descending sizes so bold mobile typography fills cards tightly with minimal dead space.
    for f_lbl_sz, f_desc_sz in ((42, 34), (39, 32), (36, 30), (34, 29), (32, 27), (30, 25), (28, 24), (26, 22)):
        fl = _archivo(f_lbl_sz)
        fd = _inter(f_desc_sz, "SemiBold")
        specs = []
        fits = True
        for lbl, desc in items:
            lns = _wrap(d, desc, fd, text_w)[:4]
            needed = (f_lbl_sz + 14 if lbl else 0) + len(lns) * (f_desc_sz + 9) + 34
            if needed > row_h:
                fits = False
                break
            specs.append((lbl, lns, fl, fd))
        if fits:
            return row_h, gap, specs
    fl, fd = _archivo(24), _inter(21, "SemiBold")
    return row_h, gap, [(lbl, _wrap(d, desc, fd, text_w)[:4], fl, fd) for lbl, desc in items]


# ==============================================================================
# STYLE 1A (HERO AVATAR #1/DAY): DARK GOLD EXECUTIVE + EXACT ARMS-CROSSED SUIT
# ==============================================================================
def render_dark_gold_executive_hero(post: dict, output_path: pathlib.Path, slot_num: int = 1, total_slots: int = 15, handle: str = "@aiwithaftab") -> pathlib.Path:
    canvas = _vertical_gradient(WIDTH, HEIGHT, (10, 14, 24), (5, 8, 14))
    canvas = Image.alpha_composite(canvas, _soft_glow(WIDTH, HEIGHT, 830, 460, 460, (*GOLD_MID, 48)))

    arcs = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    ad = ImageDraw.Draw(arcs)
    ad.arc((520, 40, 1420, 1020), start=112, end=270, fill=(*GOLD_MID, 88), width=3)
    ad.arc((590, 140, 1480, 1140), start=125, end=260, fill=(*GOLD_BRIGHT, 58), width=2)
    canvas = Image.alpha_composite(canvas, arcs)

    # EXACT user-uploaded arms-crossed dark-suit portrait (no new avatar generated!)
    if EXEC_SUIT_ARMS.exists():
        sp = Image.open(EXEC_SUIT_ARMS).convert("RGBA")
        th = 1140
        tw = int(sp.width * (th / max(1, sp.height)))
        sp_fit = sp.resize((tw, th), Image.Resampling.LANCZOS)
        canvas.alpha_composite(sp_fit, (WIDTH - tw + 4, HEIGHT - th))

    _draw_brand_lockup(canvas, PAD_X, 48, handle=handle, dark=True, ring_rgb=GOLD_MID)
    d = ImageDraw.Draw(canvas)
    lw = 515
    d.text((PAD_X, 148), str(post.get("badge", "AI WITH AFTAB")).upper()[:26], font=_mono(21, bold=True), fill=GOLD_BRIGHT)

    t1 = str(post.get("title", "")).upper().strip()
    t2 = str(post.get("highlight", "")).upper().strip()
    f_t1 = _fit(d, t1, _archivo, 68, 40, lw)
    y = 188
    for ln in _wrap(d, t1, f_t1, lw)[:2]:
        d.text((PAD_X, y), ln, font=f_t1, fill=WHITE)
        y += f_t1.size + 4
    f_t2 = _fit(d, t2, _archivo, 62, 36, lw)
    for ln in _wrap(d, t2, f_t2, lw)[:2]:
        _draw_gradient_text(canvas, (PAD_X, y), ln, f_t2, GOLD_BRIGHT, GOLD_DEEP)
        y += f_t2.size + 8
    d = ImageDraw.Draw(canvas)
    y += 4
    d.rectangle((PAD_X, y, PAD_X + 120, y + 5), fill=GOLD_MID)
    y += 18
    for ln in _wrap(d, str(post.get("subtitle", "")).strip(), _inter(27, "Medium"), lw - 35)[:3]:
        d.text((PAD_X, y), ln, font=_inter(27, "Medium"), fill=MUTED_LIGHT)
        y += 35

    items = _normalize_items(post)[:4]
    icons = ("shield", "doc", "code", "user")
    row_top = max(y + 18, 468)
    row_h, gap, _ = _fit_big_rows(d, items, 390, row_top, 1188, gap=12)
    ry = row_top
    for i, (lbl, desc) in enumerate(items):
        badge = Image.new("RGBA", (88, 88), (0, 0, 0, 0))
        bd = ImageDraw.Draw(badge)
        bd.ellipse((2, 2, 85, 85), fill=(18, 22, 30, 238), outline=(*GOLD_MID, 200), width=3)
        _draw_vector_icon(bd, icons[i % 4], 44, 44, 40, GOLD_BRIGHT)
        canvas.alpha_composite(badge, (PAD_X, ry + (row_h - 88) // 2))
        d = ImageDraw.Draw(canvas)
        tx = PAD_X + 108
        if lbl:
            f_l = _inter(32, "Bold")
            f_d = _inter(25, "Medium")
            lns = _wrap(d, desc, f_d, 385)[:3]
            bh = 38 + len(lns) * 31
            ty = ry + (row_h - bh) // 2 - 1
            d.text((tx, ty), lbl.title()[:22], font=f_l, fill=WHITE)
            ty += 38
            for ln in lns:
                d.text((tx, ty), ln, font=f_d, fill=MUTED_LIGHT)
                ty += 31
        else:
            f_d = _inter(28, "SemiBold")
            lns = _wrap(d, desc, f_d, 385)[:3]
            ty = ry + (row_h - len(lns) * 35) // 2 - 1
            for ln in lns:
                d.text((tx, ty), ln, font=f_d, fill=WHITE)
                ty += 35
        ry += row_h + gap

    cta = _short_cta(str(post.get("cta", "")), max_chars=34, fallback="DM 'GUARDRAIL' FOR AN AUDIT")
    _pill_cta(canvas, (PAD_X, 1214, 578, 1288), cta, _fit(d, cta, lambda s: _mono(s, bold=True), 21, 15, 480), (14, 20, 30, 240), GOLD_BRIGHT, outline=(*GOLD_MID, 220), outline_w=3)
    return _save_jpg(canvas, output_path)


# ==============================================================================
# STYLE 1B (NO AVATAR — FULL-WIDTH BIG-FONT TIGHT): DARK GOLD EXECUTIVE
# ==============================================================================
def render_dark_gold_executive(post: dict, output_path: pathlib.Path, slot_num: int = 1, total_slots: int = 15, handle: str = "@aiwithaftab") -> pathlib.Path:
    canvas = _vertical_gradient(WIDTH, HEIGHT, (10, 14, 24), (5, 8, 14))
    canvas = Image.alpha_composite(canvas, _soft_glow(WIDTH, HEIGHT, 860, 260, 460, (*GOLD_MID, 46)))
    canvas = Image.alpha_composite(canvas, _soft_glow(WIDTH, HEIGHT, 180, 1080, 420, (24, 52, 98, 52)))

    arcs = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    ad = ImageDraw.Draw(arcs)
    ad.arc((600, -140, 1400, 680), start=95, end=260, fill=(*GOLD_MID, 80), width=3)
    ad.arc((-240, 740, 560, 1520), start=270, end=70, fill=(*GOLD_BRIGHT, 46), width=2)
    canvas = Image.alpha_composite(canvas, arcs)

    _draw_brand_lockup(canvas, PAD_X, 46, handle=handle, dark=True, ring_rgb=GOLD_MID)
    d = ImageDraw.Draw(canvas)
    t1 = str(post.get("title", "")).upper().strip()
    t2 = str(post.get("highlight", "")).upper().strip()
    f_t1 = _fit(d, t1, _archivo, 78, 44, CW)
    y = 138
    for ln in _wrap(d, t1, f_t1, CW)[:2]:
        d.text((PAD_X, y), ln, font=f_t1, fill=WHITE)
        y += f_t1.size + 4
    f_t2 = _fit(d, t2, _archivo, 70, 40, CW)
    for ln in _wrap(d, t2, f_t2, CW)[:2]:
        _draw_gradient_text(canvas, (PAD_X, y), ln, f_t2, GOLD_BRIGHT, GOLD_DEEP)
        y += f_t2.size + 6
    d = ImageDraw.Draw(canvas)
    y += 4
    d.rectangle((PAD_X, y, PAD_X + 148, y + 6), fill=GOLD_MID)
    y += 18
    for ln in _wrap(d, str(post.get("subtitle", "")).strip(), _inter(30, "Medium"), CW)[:2]:
        d.text((PAD_X, y), ln, font=_inter(30, "Medium"), fill=MUTED_LIGHT)
        y += 38

    items = _normalize_items(post)[:4]
    icons = ("shield", "doc", "code", "user")
    area_top = y + 18
    area_bot = 1172
    text_w = CW - 166
    row_h, gap, specs = _fit_big_rows(d, items, text_w, area_top, area_bot, gap=14)
    cy = area_top
    for i, (lbl, lns, fl, fd) in enumerate(specs):
        _draw_rounded_card(canvas, (PAD_X, cy, WIDTH - PAD_X, cy + row_h), 22, (16, 22, 34, 246), (*GOLD_MID, 200 if i == 0 else 135), 3 if i == 0 else 2)
        badge = Image.new("RGBA", (92, 92), (0, 0, 0, 0))
        bd = ImageDraw.Draw(badge)
        bd.ellipse((2, 2, 89, 89), fill=(24, 28, 38, 255), outline=(*GOLD_BRIGHT, 220), width=3)
        _draw_vector_icon(bd, icons[i % 4], 46, 46, 42, GOLD_BRIGHT)
        canvas.alpha_composite(badge, (PAD_X + 26, cy + (row_h - 92) // 2))
        d = ImageDraw.Draw(canvas)
        tx = PAD_X + 142
        lh = fd.size + 8
        bh = (fl.size + 12 if lbl else 0) + len(lns) * lh
        ty = cy + (row_h - bh) // 2 - 2
        if lbl:
            d.text((tx, ty), lbl.upper()[:28], font=fl, fill=GOLD_BRIGHT if i == 0 else WHITE)
            ty += fl.size + 12
        for ln in lns:
            d.text((tx, ty), ln, font=fd, fill=MUTED_LIGHT if lbl else WHITE)
            ty += lh
        cy += row_h + gap

    cta = _short_cta(str(post.get("cta", "")), max_chars=36, fallback="DM 'GUARDRAIL' FOR AN AUDIT")
    _pill_cta(canvas, (PAD_X, 1196, WIDTH - PAD_X, 1272), cta, _fit(d, cta, lambda s: _mono(s, bold=True), 23, 16, CW - 80), (14, 20, 30, 242), GOLD_BRIGHT, outline=(*GOLD_MID, 220), outline_w=3)
    d = ImageDraw.Draw(canvas)
    fw, _ = _text_size(d, f"{EXPERTISE_SHORT}  ·  {handle}", _mono(18, bold=False))
    d.text(((WIDTH - fw) // 2, 1296), f"{EXPERTISE_SHORT}  ·  {handle}", font=_mono(18, bold=False), fill=MUTED_LIGHT)
    return _save_jpg(canvas, output_path)


# ==============================================================================
# STYLE 2A (HERO AVATAR #2/DAY): ROYAL BLUE + EXACT 3D BLUE-HOODIE AVATAR
# ==============================================================================
def render_avatar_3d_royal_blue_hero(post: dict, output_path: pathlib.Path, slot_num: int = 1, total_slots: int = 15, handle: str = "@aiwithaftab") -> pathlib.Path:
    canvas = _vertical_gradient(WIDTH, HEIGHT, (6, 16, 43), (12, 30, 82))
    canvas = Image.alpha_composite(canvas, _soft_glow(WIDTH, HEIGHT, 780, 520, 460, (*CYAN, 64)))
    canvas = Image.alpha_composite(canvas, _soft_glow(WIDTH, HEIGHT, 240, 960, 400, (108, 43, 217, 48)))

    orbs = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    od = ImageDraw.Draw(orbs)
    od.ellipse((500, 220, 1140, 860), outline=(*CYAN, 48), width=2)
    od.ellipse((580, 300, 1060, 780), outline=(*YELLOW, 40), width=2)
    canvas = Image.alpha_composite(canvas, orbs)

    if AVATAR_3D_BLUE.exists():
        sp = Image.open(AVATAR_3D_BLUE).convert("RGBA")
        th = 1040
        tw = int(sp.width * (th / max(1, sp.height)))
        canvas.alpha_composite(sp.resize((tw, th), Image.Resampling.LANCZOS), (WIDTH - tw + 6, 174))

    _draw_brand_lockup(canvas, PAD_X, 46, handle=handle, dark=True, ring_rgb=CYAN)
    d = ImageDraw.Draw(canvas)
    lw = 530
    t1 = str(post.get("title", "")).upper().strip()
    t2 = str(post.get("highlight", "")).upper().strip()
    f_t1 = _fit(d, t1, _archivo, 72, 42, lw)
    y = 148
    for ln in _wrap(d, t1, f_t1, lw)[:2]:
        d.text((PAD_X, y), ln, font=f_t1, fill=WHITE)
        y += f_t1.size + 4
    f_t2 = _fit(d, t2, _archivo, 64, 38, lw)
    for ln in _wrap(d, t2, f_t2, lw)[:2]:
        _draw_gradient_text(canvas, (PAD_X, y), ln, f_t2, CYAN, YELLOW)
        y += f_t2.size + 8
    d = ImageDraw.Draw(canvas)
    y += 8
    for ln in _wrap(d, str(post.get("subtitle", "")).strip(), _inter(26, "Medium"), lw)[:3]:
        d.text((PAD_X, y), ln, font=_inter(26, "Medium"), fill=MUTED_LIGHT)
        y += 33

    items = _normalize_items(post)[:4]
    grid_top = max(y + 22, 510)
    col_w = 262
    row_h = (1110 - grid_top) // 2
    cell_cols = [BLUE, (168, 85, 247), EMERALD_BRIGHT, GOLD_MID]
    icons = ("code", "chat", "chart", "shield")
    for i, (lbl, desc) in enumerate(items):
        gx = PAD_X + (i % 2) * (col_w + 18)
        gy = grid_top + (i // 2) * row_h
        col = cell_cols[i % 4]
        circ = Image.new("RGBA", (74, 74), (0, 0, 0, 0))
        cd = ImageDraw.Draw(circ)
        cd.ellipse((2, 2, 71, 71), fill=(*col, 58), outline=(*col, 225), width=3)
        _draw_vector_icon(cd, icons[i % 4], 37, 37, 36, WHITE)
        canvas.alpha_composite(circ, (gx, gy))
        d = ImageDraw.Draw(canvas)
        d.text((gx, gy + 86), (lbl or f"Step 0{i+1}").upper()[:18], font=_inter(25, "Bold"), fill=WHITE)
        f_desc = _inter(23, "Medium")
        lines = _wrap(d, desc, f_desc, col_w - 6)[:5]
        dy = gy + 122
        for ln in lines:
            d.text((gx, dy), ln, font=f_desc, fill=MUTED_LIGHT)
            dy += 29
        if i % 2 == 1:
            d.line([(gx - 10, gy + 6), (gx - 10, max(gy + 160, dy + 6))], fill=(255, 255, 255, 52), width=2)

    cta = _short_cta(str(post.get("cta", "")), max_chars=26, fallback="SAVE THIS GUIDE").rstrip("->").strip()
    bx1, by1, bx2, by2 = PAD_X, 1134, 560, 1212
    bw, bh = bx2 - bx1, by2 - by1
    t = np.linspace(0.0, 1.0, bw, dtype=np.float32)[:, None]
    rgb = np.array(CYAN, dtype=np.float32)[None, :] * (1.0 - t) + np.array(YELLOW, dtype=np.float32)[None, :] * t
    btn = Image.fromarray(np.broadcast_to(rgb[None, :, :], (bh, bw, 3)).astype(np.uint8), mode="RGB").convert("RGBA")
    mask = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, bw - 1, bh - 1), radius=bh // 2, fill=255)
    btn.putalpha(mask)
    canvas.alpha_composite(btn, (bx1, by1))
    f_cta = _fit(d, cta, _archivo, 26, 18, bw - 82)
    tw, th = _text_size(d, cta, f_cta)
    tx_c = bx1 + (bw - tw - 28) // 2
    d.text((tx_c, by1 + (bh - th) // 2 - 2), cta, font=f_cta, fill=INK_DARK)
    ax, ay = tx_c + tw + 16, by1 + bh // 2
    d.line([(ax, ay), (ax + 18, ay)], fill=INK_DARK, width=4)
    d.line([(ax + 10, ay - 8), (ax + 19, ay), (ax + 10, ay + 8)], fill=INK_DARK, width=4)

    d.line([(PAD_X, 1252), (WIDTH - PAD_X, 1252)], fill=(*CYAN, 88), width=2)
    foot = f"{EXPERTISE_SHORT}  ·  {handle}"
    fw, _ = _text_size(d, foot, _mono(21, bold=False))
    d.text(((WIDTH - fw) // 2, 1278), foot, font=_mono(21, bold=False), fill=MUTED_LIGHT)
    return _save_jpg(canvas, output_path)


# ==============================================================================
# STYLE 2B (NO AVATAR — FULL-WIDTH BIG-FONT TIGHT): ROYAL BLUE TECH 2x2 GRID
# ==============================================================================
def render_royal_blue_tech(post: dict, output_path: pathlib.Path, slot_num: int = 1, total_slots: int = 15, handle: str = "@aiwithaftab") -> pathlib.Path:
    canvas = _vertical_gradient(WIDTH, HEIGHT, (6, 16, 43), (12, 30, 82))
    canvas = Image.alpha_composite(canvas, _soft_glow(WIDTH, HEIGHT, 820, 260, 440, (*CYAN, 58)))
    canvas = Image.alpha_composite(canvas, _soft_glow(WIDTH, HEIGHT, 220, 1040, 420, (108, 43, 217, 50)))

    _draw_brand_lockup(canvas, PAD_X, 46, handle=handle, dark=True, ring_rgb=CYAN)
    d = ImageDraw.Draw(canvas)
    t1 = str(post.get("title", "")).upper().strip()
    t2 = str(post.get("highlight", "")).upper().strip()
    f_t1 = _fit(d, t1, _archivo, 80, 44, CW)
    y = 136
    for ln in _wrap(d, t1, f_t1, CW)[:2]:
        d.text((PAD_X, y), ln, font=f_t1, fill=WHITE)
        y += f_t1.size + 4
    f_t2 = _fit(d, t2, _archivo, 70, 40, CW)
    for ln in _wrap(d, t2, f_t2, CW)[:2]:
        _draw_gradient_text(canvas, (PAD_X, y), ln, f_t2, CYAN, YELLOW)
        y += f_t2.size + 8
    d = ImageDraw.Draw(canvas)
    y += 4
    for ln in _wrap(d, str(post.get("subtitle", "")).strip(), _inter(30, "Medium"), CW)[:2]:
        d.text((PAD_X, y), ln, font=_inter(30, "Medium"), fill=MUTED_LIGHT)
        y += 38

    items = _normalize_items(post)[:4]
    n = len(items)
    grid_top = y + 22
    grid_bot = 1152
    cols = 2 if n >= 4 else 1
    cell_cols = [BLUE, (168, 85, 247), EMERALD_BRIGHT, GOLD_MID]
    icons = ("code", "chat", "chart", "shield")
    if cols == 2:
        gap = 20
        cw_cell = (CW - gap) // 2
        ch_cell = (grid_bot - grid_top - gap) // 2
        for i, (lbl, desc) in enumerate(items):
            gx = PAD_X + (i % 2) * (cw_cell + gap)
            gy = grid_top + (i // 2) * (ch_cell + gap)
            col = cell_cols[i % 4]
            _draw_rounded_card(canvas, (gx, gy, gx + cw_cell, gy + ch_cell), 24, (12, 24, 56, 240), (*col, 200), 3)
            circ = Image.new("RGBA", (88, 88), (0, 0, 0, 0))
            cd = ImageDraw.Draw(circ)
            cd.ellipse((2, 2, 85, 85), fill=(*col, 62), outline=(*col, 235), width=3)
            _draw_vector_icon(cd, icons[i % 4], 44, 44, 42, WHITE)
            canvas.alpha_composite(circ, (gx + 28, gy + 28))
            d = ImageDraw.Draw(canvas)
            head = (lbl or f"POINT 0{i+1}").upper()[:20]
            d.text((gx + 28, gy + 136), head, font=_archivo(30), fill=WHITE)
            f_desc = _inter(28, "SemiBold")
            dy = gy + 186
            for ln in _wrap(d, desc, f_desc, cw_cell - 56)[:4]:
                d.text((gx + 28, dy), ln, font=f_desc, fill=MUTED_LIGHT)
                dy += 36
    else:
        row_h, gap, specs = _fit_big_rows(d, items, CW - 166, grid_top, grid_bot, gap=18)
        cy = grid_top
        for i, (lbl, lns, fl, fd) in enumerate(specs):
            col = cell_cols[i % 4]
            _draw_rounded_card(canvas, (PAD_X, cy, WIDTH - PAD_X, cy + row_h), 24, (12, 24, 56, 240), (*col, 205), 3)
            circ = Image.new("RGBA", (88, 88), (0, 0, 0, 0))
            cd = ImageDraw.Draw(circ)
            cd.ellipse((2, 2, 85, 85), fill=(*col, 62), outline=(*col, 235), width=3)
            _draw_vector_icon(cd, icons[i % 4], 44, 44, 42, WHITE)
            canvas.alpha_composite(circ, (PAD_X + 26, cy + (row_h - 88) // 2))
            d = ImageDraw.Draw(canvas)
            tx = PAD_X + 140
            lh = fd.size + 8
            bh = (fl.size + 12 if lbl else 0) + len(lns) * lh
            ty = cy + (row_h - bh) // 2 - 2
            if lbl:
                d.text((tx, ty), lbl.upper()[:28], font=fl, fill=WHITE)
                ty += fl.size + 12
            for ln in lns:
                d.text((tx, ty), ln, font=fd, fill=MUTED_LIGHT if lbl else WHITE)
                ty += lh
            cy += row_h + gap

    cta = _short_cta(str(post.get("cta", "")), max_chars=30, fallback="SAVE THIS 2027 GUIDE").rstrip("->").strip()
    bx1, by1, bx2, by2 = PAD_X, 1178, WIDTH - PAD_X, 1254
    bw, bh = bx2 - bx1, by2 - by1
    t = np.linspace(0.0, 1.0, bw, dtype=np.float32)[:, None]
    rgb = np.array(CYAN, dtype=np.float32)[None, :] * (1.0 - t) + np.array(YELLOW, dtype=np.float32)[None, :] * t
    btn = Image.fromarray(np.broadcast_to(rgb[None, :, :], (bh, bw, 3)).astype(np.uint8), mode="RGB").convert("RGBA")
    mask = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, bw - 1, bh - 1), radius=bh // 2, fill=255)
    btn.putalpha(mask)
    canvas.alpha_composite(btn, (bx1, by1))
    f_cta = _fit(d, cta, _archivo, 28, 18, bw - 96)
    tw, th = _text_size(d, cta, f_cta)
    tx_c = bx1 + (bw - tw - 28) // 2
    d.text((tx_c, by1 + (bh - th) // 2 - 2), cta, font=f_cta, fill=INK_DARK)
    ax, ay = tx_c + tw + 16, by1 + bh // 2
    d.line([(ax, ay), (ax + 18, ay)], fill=INK_DARK, width=4)
    d.line([(ax + 10, ay - 8), (ax + 19, ay), (ax + 10, ay + 8)], fill=INK_DARK, width=4)

    d.line([(PAD_X, 1278), (WIDTH - PAD_X, 1278)], fill=(*CYAN, 88), width=2)
    foot = f"{EXPERTISE_SHORT}  ·  {handle}"
    fw, _ = _text_size(d, foot, _mono(20, bold=False))
    d.text(((WIDTH - fw) // 2, 1296), foot, font=_mono(20, bold=False), fill=MUTED_LIGHT)
    return _save_jpg(canvas, output_path)


# ==============================================================================
# STYLE 3 (NO AVATAR — FULL-WIDTH BIG-FONT TIGHT): EMERALD & GOLD STUDIO LIGHT
# ==============================================================================
def render_isometric_emerald_light(post: dict, output_path: pathlib.Path, slot_num: int = 1, total_slots: int = 15, handle: str = "@aiwithaftab") -> pathlib.Path:
    canvas = _vertical_gradient(WIDTH, HEIGHT, (244, 250, 248), (232, 245, 240))
    canvas = Image.alpha_composite(canvas, _soft_glow(WIDTH, HEIGHT, 880, 240, 440, (16, 185, 129, 46)))
    canvas = Image.alpha_composite(canvas, _soft_glow(WIDTH, HEIGHT, 180, 1080, 380, (245, 213, 128, 46)))

    _draw_brand_lockup(canvas, PAD_X, 44, handle=handle, dark=False, sub_override=EXPERTISE_SHORT, ring_rgb=EMERALD)
    d = ImageDraw.Draw(canvas)
    t1 = str(post.get("title", "")).strip().title()
    t2 = str(post.get("highlight", "")).strip().title()
    for acr in ("Ai ", "Json", "Rag", "Roi", "Faq", "Sme", "Api", "Pdf"):
        t1 = t1.replace(acr, acr.upper())
        t2 = t2.replace(acr, acr.upper())
    if t1.endswith(" Ai"):
        t1 = t1[:-3] + " AI"
    if t2.endswith(" Ai"):
        t2 = t2[:-3] + " AI"

    f_t1 = _fit(d, t1, _archivo, 78, 44, CW)
    y = 132
    for ln in _wrap(d, t1, f_t1, CW)[:2]:
        d.text((PAD_X, y), ln, font=f_t1, fill=INK_DARK)
        y += f_t1.size + 4
    f_t2 = _fit(d, t2, _archivo, 70, 40, CW)
    for ln in _wrap(d, t2, f_t2, CW)[:2]:
        d.text((PAD_X, y), ln, font=f_t2, fill=EMERALD)
        y += f_t2.size + 6

    y += 10
    tag = "Practical Skills. Honest Path."
    f_tag = _inter(24, "Bold")
    tw_tag, _ = _text_size(d, tag, f_tag)
    d.rounded_rectangle((PAD_X, y, PAD_X + tw_tag + 44, y + 50), radius=25, fill=EMERALD)
    d.text((PAD_X + 22, y + 10), tag, font=f_tag, fill=WHITE)
    y += 66
    for ln in _wrap(d, str(post.get("subtitle", "")).strip(), _inter(29, "SemiBold"), CW)[:2]:
        d.text((PAD_X, y), ln, font=_inter(29, "SemiBold"), fill=SLATE)
        y += 37

    items = _normalize_items(post)[:4]
    area_top = y + 18
    area_bot = 1146
    row_h, gap, specs = _fit_big_rows(d, items, CW - 134, area_top, area_bot, gap=16)
    cy = area_top
    for i, (lbl, lns, fl, fd) in enumerate(specs):
        _draw_rounded_card(canvas, (PAD_X, cy, WIDTH - PAD_X, cy + row_h), 22, (255, 255, 255, 252), (*EMERALD_BORDER, 255) if i != 0 else (*EMERALD, 255), 3)
        d = ImageDraw.Draw(canvas)
        chip_sz = 64
        cx0, cy0 = PAD_X + 24, cy + (row_h - chip_sz) // 2
        d.rounded_rectangle((cx0, cy0, cx0 + chip_sz, cy0 + chip_sz), radius=16, fill=EMERALD if i == 0 else INK_DARK)
        ns = f"0{i+1}"
        nw, nh = _text_size(d, ns, _mono(27, bold=True))
        d.text((cx0 + (chip_sz - nw) // 2, cy0 + (chip_sz - nh) // 2 - 2), ns, font=_mono(27, bold=True), fill=YELLOW if i == 0 else WHITE)
        tx = cx0 + chip_sz + 24
        lh = fd.size + 8
        bh = (fl.size + 12 if lbl else 0) + len(lns) * lh
        ty = cy + (row_h - bh) // 2 - 2
        if lbl:
            d.text((tx, ty), lbl.upper()[:28], font=fl, fill=EMERALD if i == 0 else INK_DARK)
            ty += fl.size + 12
        for ln in lns:
            d.text((tx, ty), ln, font=fd, fill=INK_DARK)
            ty += lh
        cy += row_h + gap

    cta_y = 1170
    cta = _short_cta(str(post.get("cta", "")), max_chars=26, fallback="DM 'ROADMAP'")
    f_cta = _fit(d, cta, _archivo, 28, 18, 430)
    d.rounded_rectangle((PAD_X, cta_y, 600, cta_y + 72), radius=36, fill=EMERALD)
    tw_c, th_c = _text_size(d, cta, f_cta)
    d.text((PAD_X + (484 - tw_c) // 2, cta_y + (72 - th_c) // 2 - 2), cta, font=f_cta, fill=WHITE)
    d.ellipse((536, cta_y + 8, 592, cta_y + 64), fill=YELLOW)
    d.line([(552, cta_y + 36), (574, cta_y + 36)], fill=EMERALD_DEEP, width=5)
    d.line([(565, cta_y + 26), (575, cta_y + 36), (565, cta_y + 46)], fill=EMERALD_DEEP, width=5)

    d.rectangle((0, 1262, WIDTH, HEIGHT), fill=EMERALD_DEEP)
    foot = f"{handle}   |   AI Guardrails · AI Income · Automation · 2027"
    fw, _ = _text_size(d, foot, _mono(21, bold=True))
    d.text(((WIDTH - fw) // 2, 1294), foot, font=_mono(21, bold=True), fill=WHITE)
    return _save_jpg(canvas, output_path)


# ==============================================================================
# STYLE 4 (NO AVATAR — FULL-WIDTH BIG-FONT TIGHT): ELECTRIC BLUE HUD
# ==============================================================================
def render_electric_blue_hud(post: dict, output_path: pathlib.Path, slot_num: int = 1, total_slots: int = 15, handle: str = "@aiwithaftab") -> pathlib.Path:
    canvas = _vertical_gradient(WIDTH, HEIGHT, (7, 26, 82), (20, 80, 200))
    canvas = Image.alpha_composite(canvas, _soft_glow(WIDTH, HEIGHT, 840, 280, 480, (*CYAN, 84)))
    canvas = Image.alpha_composite(canvas, _soft_glow(WIDTH, HEIGHT, 180, 1020, 420, (*BLUE, 56)))

    grid = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    for x in range(0, WIDTH, 64):
        gd.line([(x, 0), (x, HEIGHT)], fill=(255, 255, 255, 34), width=1)
    for y in range(0, HEIGHT, 64):
        gd.line([(0, y), (WIDTH, y)], fill=(255, 255, 255, 34), width=1)
    canvas = Image.alpha_composite(canvas, grid)

    _draw_brand_lockup(canvas, PAD_X, 46, handle=handle, dark=True, ring_rgb=CYAN)
    d = ImageDraw.Draw(canvas)
    top_pill = str(post.get("badge", "PRACTICAL GUIDE")).upper()[:18]
    tp_w = _text_size(d, top_pill, _mono(19, bold=True))[0] + 44
    _pill_cta(canvas, (WIDTH - PAD_X - tp_w, 52, WIDTH - PAD_X, 104), top_pill, _mono(19, bold=True), (255, 255, 255, 250), ROYAL)

    d = ImageDraw.Draw(canvas)
    t1 = str(post.get("title", "")).upper().strip()
    t2 = str(post.get("highlight", "")).upper().strip()
    f_t1 = _fit(d, t1, _archivo, 80, 44, CW)
    y = 138
    for ln in _wrap(d, t1, f_t1, CW)[:2]:
        d.text((PAD_X, y), ln, font=f_t1, fill=WHITE)
        y += f_t1.size + 4
    f_t2 = _fit(d, t2, _archivo, 72, 40, CW)
    for ln in _wrap(d, t2, f_t2, CW)[:2]:
        d.text((PAD_X, y), ln, font=f_t2, fill=CYAN)
        y += f_t2.size + 8
    y += 4
    for ln in _wrap(d, str(post.get("subtitle", "")).strip(), _inter(30, "Medium"), CW)[:2]:
        d.text((PAD_X, y), ln, font=_inter(30, "Medium"), fill=(224, 242, 254))
        y += 38

    # Crisp dark #090E18 HUD window frame containing ALL post items cleanly!
    items = _normalize_items(post)[:4]
    win_y1 = y + 20
    win_y2 = 1152
    _draw_rounded_card(canvas, (PAD_X, win_y1, WIDTH - PAD_X, win_y2), 28, (9, 14, 24, 248), (*CYAN, 225), 3)
    d = ImageDraw.Draw(canvas)
    # macOS dots + header bar
    for di, dc in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))):
        d.ellipse((PAD_X + 26 + di * 26, win_y1 + 22, PAD_X + 42 + di * 26, win_y1 + 38), fill=dc)
    d.text((PAD_X + 116, win_y1 + 19), "AI PLAYBOOK  ·  @AIWITHAFTAB", font=_mono(18, bold=True), fill=CYAN)
    d.line([(PAD_X + 2, win_y1 + 58), (WIDTH - PAD_X - 2, win_y1 + 58)], fill=(*CYAN, 110), width=2)

    inner_top = win_y1 + 78
    inner_bot = win_y2 - 22
    icons = ("shield", "code", "chart", "doc")
    row_h, gap, specs = _fit_big_rows(d, items, CW - 196, inner_top, inner_bot, gap=14)
    cy = inner_top
    for i, (lbl, lns, fl, fd) in enumerate(specs):
        _draw_rounded_card(canvas, (PAD_X + 22, cy, WIDTH - PAD_X - 22, cy + row_h), 20, (17, 29, 52, 255), (*CYAN, 195 if i == 0 else 115), 3 if i == 0 else 2)
        d = ImageDraw.Draw(canvas)
        bx, by = PAD_X + 82, cy + row_h // 2
        d.ellipse((bx - 38, by - 38, bx + 38, by + 38), fill=WHITE)
        _draw_vector_icon(d, icons[i % 4], bx, by, 38, ROYAL)
        tx = PAD_X + 142
        lh = fd.size + 8
        bh = (fl.size + 12 if lbl else 0) + len(lns) * lh
        ty = cy + (row_h - bh) // 2 - 2
        if lbl:
            d.text((tx, ty), lbl.upper()[:26], font=fl, fill=YELLOW if i == 0 else CYAN)
            ty += fl.size + 12
        for ln in lns:
            d.text((tx, ty), ln, font=fd, fill=WHITE)
            ty += lh
        cy += row_h + gap

    cta = _short_cta(str(post.get("cta", "")), max_chars=30, fallback=f"FOLLOW {handle.upper()}").rstrip("->").strip()
    _pill_cta(canvas, (PAD_X, 1176, WIDTH - PAD_X, 1252), cta, _fit(d, cta, _archivo, 28, 18, CW - 90), (255, 255, 255, 255), ROYAL)
    d = ImageDraw.Draw(canvas)
    f_cta_hud = _fit(d, cta, _archivo, 28, 18, CW - 90)
    tw_h, _ = _text_size(d, cta, f_cta_hud)
    ax, ay = PAD_X + (CW + tw_h) // 2 + 16, 1214
    d.line([(ax, ay), (ax + 18, ay)], fill=ROYAL, width=4)
    d.line([(ax + 10, ay - 8), (ax + 19, ay), (ax + 10, ay + 8)], fill=ROYAL, width=4)
    bar_txt = "LEARN   ·   BUILD   ·   PROTECT   ·   GROW"
    bw, _ = _text_size(d, bar_txt, _mono(21, bold=True))
    d.text(((WIDTH - bw) // 2, 1280), bar_txt, font=_mono(21, bold=True), fill=WHITE)
    return _save_jpg(canvas, output_path)


# ==============================================================================
# STYLE 5: BREAKING AI NEWS BRIEF (Tight, BIG font, CLEAN circular headshot!)
# ==============================================================================
def render_breaking_news_card(post: dict, output_path: pathlib.Path, slot_num: int = 1, total_slots: int = 15, handle: str = "@aiwithaftab") -> pathlib.Path:
    canvas = Image.new("RGBA", (WIDTH, HEIGHT), (248, 250, 252, 255))
    d = ImageDraw.Draw(canvas)
    red = (200, 24, 48)
    blue = (18, 78, 184)
    d.rectangle((0, 0, WIDTH, 10), fill=red)

    source = str(post.get("news_source", "AI NEWS")).upper()
    d.ellipse((PAD_X, 46, PAD_X + 18, 64), fill=red)
    d.text((PAD_X + 30, 40), f"AI NEWS BRIEF  ·  {source}", font=_mono(22, bold=True), fill=red)
    d.line([(PAD_X, 82), (WIDTH - PAD_X, 82)], fill=INK_DARK, width=3)

    t1 = str(post.get("title", "")).upper().strip()
    f_t1 = _fit(d, t1, _archivo, 72, 40, CW)
    y = 108
    for ln in _wrap(d, t1, f_t1, CW)[:2]:
        d.text((PAD_X, y), ln, font=f_t1, fill=INK_DARK)
        y += f_t1.size + 6

    hl = str(post.get("highlight", "")).upper().strip()
    f_hl = _fit(d, hl, _archivo, 46, 28, CW - 40)
    hb = d.textbbox((0, 0), hl, font=f_hl)
    hw = min(CW, (hb[2] - hb[0]) + 42)
    hh = (hb[3] - hb[1]) + 28
    y += 12
    d.rounded_rectangle((PAD_X, y, PAD_X + hw, y + hh), radius=10, fill=red)
    d.text((PAD_X + 21, y + 12 - hb[1]), hl, font=f_hl, fill=WHITE)
    y += hh + 20

    for ln in _wrap(d, str(post.get("subtitle", "")).strip(), _inter(30, "SemiBold"), CW)[:3]:
        d.text((PAD_X, y), ln, font=_inter(30, "SemiBold"), fill=SLATE)
        y += 38

    items = _normalize_items(post)[:3]
    area_top = y + 22
    area_bot = 1192
    row_h, gap, specs = _fit_big_rows(d, items, CW - 138, area_top, area_bot, gap=18)
    cy = area_top
    for idx, (lbl, lns, fl, fd) in enumerate(specs, start=1):
        _draw_rounded_card(canvas, (PAD_X, cy, WIDTH - PAD_X, cy + row_h), 22, (255, 255, 255, 255), (203, 213, 225, 255), 3)
        d = ImageDraw.Draw(canvas)
        d.rounded_rectangle((PAD_X + 26, cy + (row_h - 62) // 2, PAD_X + 88, cy + (row_h + 62) // 2), radius=14, fill=blue if idx == 1 else INK_DARK)
        nt = f"0{idx}"
        nw, nh = _text_size(d, nt, _mono(26, bold=True))
        d.text((PAD_X + 26 + (62 - nw) // 2, cy + (row_h - nh) // 2 - 2), nt, font=_mono(26, bold=True), fill=WHITE if idx == 1 else YELLOW)
        tx = PAD_X + 114
        lh = fd.size + 9
        bh = (fl.size + 12 if lbl else 0) + len(lns) * lh
        ty = cy + (row_h - bh) // 2 - 2
        if lbl:
            d.text((tx, ty), lbl.upper()[:26], font=fl, fill=blue)
            ty += fl.size + 12
        for ln in lns:
            d.text((tx, ty), ln, font=fd, fill=INK_DARK)
            ty += lh
        cy += row_h + gap

    d.line([(PAD_X, 1218), (WIDTH - PAD_X, 1218)], fill=INK_DARK, width=2)
    av = _circular_portrait(60, border_col=blue, border_w=3)
    canvas.alpha_composite(av, (PAD_X, 1244))
    d = ImageDraw.Draw(canvas)
    d.text((PAD_X + 82, 1248), "Aftab Hussain", font=_archivo(25), fill=INK_DARK)
    d.text((PAD_X + 82, 1280), EXPERTISE_SHORT, font=_mono(18, bold=False), fill=SLATE)
    hw_h, _ = _text_size(d, handle, _mono(21, bold=True))
    d.text((WIDTH - PAD_X - hw_h, 1264), handle, font=_mono(21, bold=True), fill=blue)
    return _save_jpg(canvas, output_path)


# ==============================================================================
# SHARED HIRING CYAN+GOLD CIRCUIT BACKGROUND & GLOW HELPERS
# ==============================================================================
def _draw_glow_bar(canvas: Image.Image, cx: int, y: int, half_w: int, color: Tuple[int, int, int]) -> None:
    glow = Image.new("RGBA", (WIDTH, 48), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.line([(cx - half_w, 24), (cx + half_w, 24)], fill=(*color, 210), width=4)
    gd.ellipse((cx - half_w // 2, 18, cx + half_w // 2, 30), fill=(*WHITE, 180))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=6))
    canvas.alpha_composite(glow, (0, y - 24))
    d = ImageDraw.Draw(canvas)
    d.line([(cx - half_w, y), (cx + half_w, y)], fill=(*color, 255), width=3)


def _draw_hiring_circuit_bg(canvas: Image.Image, show_ai_corner: bool = True) -> Image.Image:
    # Subtle radial cyan & warm-gold energy orbs matching the exact Hiring Post palette
    canvas = Image.alpha_composite(canvas, _soft_glow(WIDTH, HEIGHT, 310, 420, 480, (14, 165, 233, 62)))
    canvas = Image.alpha_composite(canvas, _soft_glow(WIDTH, HEIGHT, 780, 460, 420, (245, 198, 92, 46)))
    canvas = Image.alpha_composite(canvas, _soft_glow(WIDTH, HEIGHT, 960, 120, 260, (212, 162, 62, 66)))

    net = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    nd = ImageDraw.Draw(net)
    # Cyan constellation mesh across middle-top
    nodes = [(410, 190), (520, 150), (610, 240), (500, 310), (350, 280), (460, 420), (630, 370), (260, 190), (140, 250)]
    edges = [(0, 1), (1, 2), (2, 3), (3, 0), (0, 4), (3, 5), (2, 6), (5, 6), (0, 7), (7, 8), (4, 8)]
    for a, b in edges:
        nd.line([nodes[a], nodes[b]], fill=(*CYAN_NEON, 44), width=2)
    for nx, ny in nodes:
        nd.ellipse((nx - 4, ny - 4, nx + 4, ny + 4), fill=(*CYAN_NEON, 115))

    # Brushed-gold PCB circuit traces top-right & bottom-right
    gold_t = (*GOLD_HIRE_TOP, 115)
    for trace in (
        [(770, 0), (770, 56), (820, 106), (920, 106)],
        [(835, 0), (835, 38), (890, 92), (960, 92)],
        [(790, 128), (860, 128), (920, 188), (1080, 188)],
        [(880, 1220), (960, 1220), (1010, 1270), (1080, 1270)],
        [(700, 1300), (850, 1300), (890, 1350)],
        [(620, 1326), (790, 1326), (830, 1350)],
    ):
        nd.line(trace, fill=gold_t, width=2)
        end = trace[-1]
        nd.ellipse((end[0] - 4, end[1] - 4, end[0] + 4, end[1] + 4), fill=(*GOLD_HIRE_TOP, 190))

    if show_ai_corner:
        nd.ellipse((948, -46, 1138, 144), outline=(*GOLD_HIRE_TOP, 140), width=3)
        nd.ellipse((962, -32, 1124, 130), outline=(*GOLD_HIRE_TOP, 75), width=2)
        nd.text((996, 28), "AI", font=_archivo(52), fill=(*GOLD_HIRE_TOP, 215))

    return Image.alpha_composite(canvas, net)


# ==============================================================================
# FLAGSHIP PRIMARY HERO #1: EXACT HIRING POST CYAN + GOLD + REAL SUIT PORTRAIT
# ==============================================================================
def render_hiring_cyan_gold_hero(post: dict, output_path: pathlib.Path, slot_num: int = 1, total_slots: int = 15, handle: str = "@aiwithaftab") -> pathlib.Path:
    canvas = _vertical_gradient(WIDTH, HEIGHT, (3, 12, 26), (7, 30, 52))
    canvas = _draw_hiring_circuit_bg(canvas, show_ai_corner=True)

    # Exact real portrait cutout on the LEFT with smooth bottom smoke fade
    if HIRING_SUIT.exists():
        sp = Image.open(HIRING_SUIT).convert("RGBA")
        target_h = 980
        target_w = int(sp.width * (target_h / max(1, sp.height)))
        sp_fit = sp.resize((target_w, target_h), Image.Resampling.LANCZOS)
        canvas.alpha_composite(sp_fit, (-56, 178))

    # Subtle bottom dark haze so name lockup reads razor-sharp
    smoke = _vertical_gradient(WIDTH, 320, (3, 14, 28), (2, 10, 22))
    sm_a = np.linspace(0.0, 0.94, 320, dtype=np.float32)[:, None]
    smoke.putalpha(Image.fromarray(np.broadcast_to((sm_a * 255).astype(np.uint8), (320, WIDTH)), mode="L"))
    canvas.alpha_composite(smoke, (0, HEIGHT - 320))

    # Centered cyan -> gold brand header + glowing gold flare bar (exact Hiring Post signature!)
    hdr = "AI WITH AFTAB"
    d = ImageDraw.Draw(canvas)
    f_hdr = _archivo(48)
    hw, _ = _text_size(d, hdr, f_hdr)
    _draw_gradient_text(canvas, ((WIDTH - hw) // 2, 42), hdr, f_hdr, CYAN_NEON, GOLD_HIRE_TOP)
    _draw_glow_bar(canvas, WIDTH // 2, 108, hw // 2 - 20, GOLD_HIRE_TOP)

    # Left-side name & role beneath the portrait
    d = ImageDraw.Draw(canvas)
    d.text((48, 1140), "AFTAB HUSSAIN", font=_archivo(42), fill=WHITE)
    d.text((48, 1192), "AI Agent · Automation Leader", font=_inter(26, "SemiBold"), fill=MUTED_LIGHT)
    d.text((48, 1234), handle, font=_mono(21, bold=True), fill=CYAN_NEON)

    # RIGHT column — HUGE stacked White / Electric Cyan / Brushed Gold typography!
    rx = 514
    rw = WIDTH - rx - 38
    t_raw = str(post.get("title", "")).upper().strip()
    hl_raw = str(post.get("highlight", "")).upper().strip()
    t_words = t_raw.split()
    short_stops = {"TO", "IN", "OF", "A", "AN", "THE", "FOR", "BY", "ON", "WITH", "AND", "OR", "AT"}
    if len(t_words) >= 3 and not hl_raw:
        kicker = " ".join(t_words[:2])
        big_cyan = t_words[2]
        big_gold = " ".join(t_words[3:]) or "GUIDE"
    else:
        kicker = t_raw[:18] if len(t_raw) <= 18 else " ".join(t_words[:2])
        hl_words = hl_raw.split()
        if len(hl_words) >= 3 and hl_words[0] in short_stops:
            big_cyan = " ".join(hl_words[:2])
            big_gold = " ".join(hl_words[2:])
        elif len(hl_words) >= 2:
            big_cyan = hl_words[0]
            big_gold = " ".join(hl_words[1:])
        else:
            big_cyan = hl_raw or "IN 2027"
            big_gold = " ".join(t_words[2:]) if len(t_words) > 2 else ""

    y = 200
    if kicker:
        f_k = _fit(d, kicker, _archivo, 54, 30, rw)
        for ln in _wrap(d, kicker, f_k, rw)[:2]:
            tw_k, _ = _text_size(d, ln, f_k)
            d.text((rx + (rw - tw_k) // 2, y), ln, font=f_k, fill=WHITE)
            y += f_k.size + 6

    if big_cyan:
        f_c = _fit(d, big_cyan, _archivo, 94, 48, rw)
        for ln in _wrap(d, big_cyan, f_c, rw)[:2]:
            tw_c, _ = _text_size(d, ln, f_c)
            _draw_gradient_text(canvas, (rx + (rw - tw_c) // 2, y), ln, f_c, CYAN_NEON, (14, 152, 232))
            y += f_c.size + 6
        _draw_glow_bar(canvas, rx + rw // 2, y + 4, rw // 2 - 28, CYAN_NEON)
        y += 18

    if big_gold:
        f_g = _fit(d, big_gold, _archivo, 84, 44, rw)
        for ln in _wrap(d, big_gold, f_g, rw)[:2]:
            tw_g, _ = _text_size(d, ln, f_g)
            _draw_gradient_text(canvas, (rx + (rw - tw_g) // 2, y), ln, f_g, GOLD_HIRE_TOP, GOLD_HIRE_BOT)
            y += f_g.size + 6

    d = ImageDraw.Draw(canvas)
    y += 16
    # Bold cyan uppercase subtitle — allow up to 3 wrapped lines so text NEVER cuts off!
    sub = str(post.get("subtitle", "")).strip()
    f_sub = _inter(22, "Bold")
    for ln in _wrap(d, sub.upper(), f_sub, rw)[:3]:
        tw_s, _ = _text_size(d, ln, f_sub)
        d.text((rx + (rw - tw_s) // 2, y), ln, font=f_sub, fill=CYAN_NEON)
        y += 29

    y += 14
    items = _normalize_items(post)[:3]
    for idx, (lbl, desc) in enumerate(items):
        tag_txt = (lbl or desc).upper()[:30]
        body_txt = desc if lbl else ""
        row_box = (rx, y, WIDTH - 38, y + (92 if body_txt else 62))
        _draw_rounded_card(canvas, row_box, 16, (8, 28, 48, 225), (*CYAN_NEON, 150) if idx % 2 == 0 else (*GOLD_HIRE_TOP, 165), 2)
        d = ImageDraw.Draw(canvas)
        f_lbl = _fit(d, tag_txt, _archivo, 24, 17, rw - 36)
        d.text((rx + 18, y + 13), tag_txt, font=f_lbl, fill=GOLD_HIRE_TOP if idx % 2 else CYAN_NEON)
        if body_txt:
            f_b = _inter(20, "SemiBold")
            b_ln = _wrap(d, body_txt, f_b, rw - 36)[:2]
            by = y + 43
            for bl in b_ln:
                d.text((rx + 18, by), bl, font=f_b, fill=WHITE)
                by += 22
        y += (92 if body_txt else 62) + 12

    # Glowing dark rounded badge pill (exact Hiring Post "SERIOUS CANDIDATES ONLY" pill!)
    badge_txt = str(post.get("badge", "PRACTICAL PLAYBOOK")).upper()[:28]
    py = max(y + 16, 1020)
    f_p = _fit(d, badge_txt, _archivo, 27, 19, rw - 44)
    _draw_rounded_card(canvas, (rx, py, WIDTH - 38, py + 62), 31, (6, 26, 46, 240), (*CYAN_NEON, 220), 3)
    d = ImageDraw.Draw(canvas)
    tw_p, th_p = _text_size(d, badge_txt, f_p)
    d.text((rx + (rw - tw_p) // 2, py + (62 - th_p) // 2 - 2), badge_txt, font=f_p, fill=WHITE)
    _draw_glow_bar(canvas, rx + rw // 2, py + 64, rw // 2 - 40, GOLD_HIRE_TOP)

    # Gold-bordered bottom-right contact / CTA box (exact Hiring Post signature!)
    cta = _short_cta(str(post.get("cta", "")), max_chars=30, fallback="DM 'AUTOMATE' TO START")
    by1, by2 = 1138, 1252
    _draw_rounded_card(canvas, (rx, by1, WIDTH - 38, by2), 18, (8, 22, 38, 238), (*GOLD_HIRE_TOP, 225), 3)
    d = ImageDraw.Draw(canvas)
    f_c_top = _inter(22, "Bold")
    d.text((rx + 26, by1 + 20), cta, font=_fit(d, cta, _archivo, 25, 17, rw - 52), fill=GOLD_HIRE_TOP)
    d.text((rx + 26, by1 + 64), "linkedin.com/in/aftab-hussain120/", font=_mono(18, bold=True), fill=WHITE)
    return _save_jpg(canvas, output_path)


# ==============================================================================
# FLAGSHIP PRIMARY NO-AVATAR: HIRING CYAN + GOLD CIRCUIT (BIG FONT, TIGHT!)
# ==============================================================================
def render_hiring_cyan_gold(post: dict, output_path: pathlib.Path, slot_num: int = 1, total_slots: int = 15, handle: str = "@aiwithaftab") -> pathlib.Path:
    canvas = _vertical_gradient(WIDTH, HEIGHT, (3, 12, 26), (7, 30, 52))
    canvas = _draw_hiring_circuit_bg(canvas, show_ai_corner=True)

    # Centered cyan -> gold brand header + glowing gold flare bar
    hdr = "AI WITH AFTAB"
    d = ImageDraw.Draw(canvas)
    f_hdr = _archivo(48)
    hw, _ = _text_size(d, hdr, f_hdr)
    _draw_gradient_text(canvas, ((WIDTH - hw) // 2, 42), hdr, f_hdr, CYAN_NEON, GOLD_HIRE_TOP)
    _draw_glow_bar(canvas, WIDTH // 2, 108, hw // 2 - 20, GOLD_HIRE_TOP)

    # HUGE centered stacked White / Electric Cyan / Brushed Gold display headline
    d = ImageDraw.Draw(canvas)
    t1 = str(post.get("title", "")).upper().strip()
    t2 = str(post.get("highlight", "")).upper().strip()
    y = 136
    f_t1 = _fit(d, t1, _archivo, 78, 44, CW)
    for ln in _wrap(d, t1, f_t1, CW)[:2]:
        tw, _ = _text_size(d, ln, f_t1)
        d.text(((WIDTH - tw) // 2, y), ln, font=f_t1, fill=WHITE)
        y += f_t1.size + 4

    if t2:
        f_t2 = _fit(d, t2, _archivo, 74, 42, CW)
        t2_lns = _wrap(d, t2, f_t2, CW)[:2]
        for li, ln in enumerate(t2_lns):
            tw, _ = _text_size(d, ln, f_t2)
            c1, c2 = (CYAN_NEON, (14, 152, 232)) if li == 0 else (GOLD_HIRE_TOP, GOLD_HIRE_BOT)
            _draw_gradient_text(canvas, ((WIDTH - tw) // 2, y), ln, f_t2, c1, c2)
            y += f_t2.size + 6
    _draw_glow_bar(canvas, WIDTH // 2, y + 6, 300, CYAN_NEON)
    y += 24

    d = ImageDraw.Draw(canvas)
    sub = str(post.get("subtitle", "")).strip()
    for ln in _wrap(d, sub, _inter(30, "SemiBold"), CW - 20)[:2]:
        tw, _ = _text_size(d, ln, _inter(30, "SemiBold"))
        d.text(((WIDTH - tw) // 2, y), ln, font=_inter(30, "SemiBold"), fill=MUTED_LIGHT)
        y += 38

    # Full-width big-font tight-spacing glowing cyan/gold bordered rows!
    items = _normalize_items(post)[:4]
    icons = ("shield", "code", "chart", "doc")
    area_top = y + 20
    area_bot = 1138
    row_h, gap, specs = _fit_big_rows(d, items, CW - 164, area_top, area_bot, gap=16)
    cy = area_top
    for i, (lbl, lns, fl, fd) in enumerate(specs):
        is_cyan = (i % 2 == 0)
        accent = CYAN_NEON if is_cyan else GOLD_HIRE_TOP
        _draw_rounded_card(canvas, (PAD_X, cy, WIDTH - PAD_X, cy + row_h), 22, (7, 24, 44, 242), (*accent, 210 if i == 0 else 150), 3 if i == 0 else 2)
        badge = Image.new("RGBA", (88, 88), (0, 0, 0, 0))
        bd = ImageDraw.Draw(badge)
        bd.ellipse((2, 2, 85, 85), fill=(9, 32, 56, 255), outline=(*accent, 235), width=3)
        _draw_vector_icon(bd, icons[i % 4], 44, 44, 40, accent)
        canvas.alpha_composite(badge, (PAD_X + 26, cy + (row_h - 88) // 2))
        d = ImageDraw.Draw(canvas)
        tx = PAD_X + 138
        lh = fd.size + 9
        bh = (fl.size + 12 if lbl else 0) + len(lns) * lh
        ty = cy + (row_h - bh) // 2 - 2
        if lbl:
            d.text((tx, ty), lbl.upper()[:28], font=fl, fill=accent)
            ty += fl.size + 12
        for ln in lns:
            d.text((tx, ty), ln, font=fd, fill=WHITE)
            ty += lh
        cy += row_h + gap

    # Glowing gold-bordered bottom callout bar matching exact Hiring Post DNA!
    cta = _short_cta(str(post.get("cta", "")), max_chars=34, fallback="DM 'GUARDRAIL' FOR AN AUDIT").rstrip("->").strip()
    _draw_rounded_card(canvas, (PAD_X, 1166, WIDTH - PAD_X, 1246), 40, (8, 26, 46, 245), (*GOLD_HIRE_TOP, 230), 3)
    d = ImageDraw.Draw(canvas)
    f_cta = _fit(d, cta, _archivo, 28, 18, CW - 110)
    tw, th = _text_size(d, cta, f_cta)
    tx_c = PAD_X + (CW - tw - 28) // 2
    d.text((tx_c, 1166 + (80 - th) // 2 - 2), cta, font=f_cta, fill=GOLD_HIRE_TOP)
    ax, ay = tx_c + tw + 16, 1206
    d.line([(ax, ay), (ax + 18, ay)], fill=CYAN_NEON, width=4)
    d.line([(ax + 10, ay - 8), (ax + 19, ay), (ax + 10, ay + 8)], fill=CYAN_NEON, width=4)

    foot = f"{EXPERTISE_SHORT}   ·   {handle}"
    fw, _ = _text_size(d, foot, _mono(21, bold=False))
    d.text(((WIDTH - fw) // 2, 1278), foot, font=_mono(21, bold=False), fill=MUTED_LIGHT)
    return _save_jpg(canvas, output_path)


# ==============================================================================
# FLAGSHIP HERO #2: EXACT ELECTRIC-BLUE HUD + SMILING BLAZER/PHONE PORTRAIT
# ==============================================================================
def render_electric_blue_hud_hero(post: dict, output_path: pathlib.Path, slot_num: int = 1, total_slots: int = 15, handle: str = "@aiwithaftab") -> pathlib.Path:
    canvas = _vertical_gradient(WIDTH, HEIGHT, (6, 24, 82), (18, 86, 202))
    canvas = Image.alpha_composite(canvas, _soft_glow(WIDTH, HEIGHT, 780, 420, 460, (*CYAN_NEON, 66)))
    canvas = Image.alpha_composite(canvas, _soft_glow(WIDTH, HEIGHT, 220, 960, 420, (*BLUE, 58)))

    grid = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    for x in range(0, WIDTH, 64):
        gd.line([(x, 0), (x, HEIGHT)], fill=(255, 255, 255, 32), width=1)
    for y in range(0, HEIGHT, 64):
        gd.line([(0, y), (WIDTH, y)], fill=(255, 255, 255, 32), width=1)
    canvas = Image.alpha_composite(canvas, grid)

    # Exact user-uploaded smiling blazer + phone portrait + glowing 3 HUD widgets!
    if HUD_PHONE_HERO.exists():
        sp = Image.open(HUD_PHONE_HERO).convert("RGBA")
        th = 1090
        tw = int(sp.width * (th / max(1, sp.height)))
        canvas.alpha_composite(sp.resize((tw, th), Image.Resampling.LANCZOS), (WIDTH - tw + 12, 182))

    _draw_brand_lockup(canvas, PAD_X, 46, handle=handle, dark=True, ring_rgb=CYAN_NEON)
    d = ImageDraw.Draw(canvas)
    top_pill = str(post.get("badge", "NO PHD REQUIRED")).upper()[:20]
    tp_w = _text_size(d, top_pill, _archivo(20))[0] + 48
    _pill_cta(canvas, (WIDTH - PAD_X - tp_w, 54, WIDTH - PAD_X, 108), top_pill, _archivo(20), (255, 255, 255, 255), (10, 46, 132))

    d = ImageDraw.Draw(canvas)
    lw = 460
    t1 = str(post.get("title", "")).upper().strip()
    t2 = str(post.get("highlight", "")).upper().strip()
    y = 196
    f_t1 = _fit(d, t1, _archivo, 78, 42, lw)
    for ln in _wrap(d, t1, f_t1, lw)[:2]:
        d.text((PAD_X, y), ln, font=f_t1, fill=WHITE)
        y += f_t1.size + 6
    if t2:
        f_t2 = _fit(d, t2, _archivo, 72, 38, lw)
        for ln in _wrap(d, t2, f_t2, lw)[:2]:
            d.text((PAD_X, y), ln, font=f_t2, fill=CYAN_NEON)
            y += f_t2.size + 6
    y += 16
    for ln in _wrap(d, str(post.get("subtitle", "")).strip(), _inter(28, "SemiBold"), lw - 12)[:3]:
        d.text((PAD_X, y), ln, font=_inter(28, "SemiBold"), fill=(224, 242, 254))
        y += 36

    # Exact 2x2 solid WHITE circular icons with bold labels below (matching uploaded poster!)
    items = _normalize_items(post)[:4]
    icons = ("shield", "code", "chart", "doc")
    grid_top = max(y + 42, 650)
    col_w = 216
    row_h = 250
    for i, (lbl, desc) in enumerate(items):
        gx = PAD_X + (i % 2) * col_w
        gy = grid_top + (i // 2) * row_h
        cx0, cy0 = gx + 68, gy + 64
        d.ellipse((cx0 - 62, cy0 - 62, cx0 + 62, cy0 + 62), fill=WHITE)
        _draw_vector_icon(d, icons[i % 4], cx0, cy0, 56, ROYAL)
        txt = (lbl or desc).strip()
        f_l = _inter(27, "Bold")
        ty = gy + 144
        for ln in _wrap(d, txt, f_l, col_w - 24)[:2]:
            tw_l, _ = _text_size(d, ln, f_l)
            d.text((cx0 - tw_l // 2, ty), ln, font=f_l, fill=WHITE)
            ty += 33

    # Bottom-right white pill CTA matching uploaded poster
    cta = _short_cta(str(post.get("cta", "")), max_chars=24, fallback=f"FOLLOW {handle.upper()}").rstrip("->").strip()
    bx1, by1, bx2, by2 = 548, 1146, WIDTH - 38, 1222
    bw, bh = bx2 - bx1, by2 - by1
    _pill_cta(canvas, (bx1, by1, bx2, by2), "", _archivo(22), (255, 255, 255, 255), (10, 46, 132))
    d = ImageDraw.Draw(canvas)
    f_cta = _fit(d, cta, _archivo, 24, 17, bw - 82)
    tw_c, th_c = _text_size(d, cta, f_cta)
    tx_c = bx1 + (bw - tw_c - 28) // 2
    d.text((tx_c, by1 + (bh - th_c) // 2 - 2), cta, font=f_cta, fill=(10, 46, 132))
    ax, ay = tx_c + tw_c + 14, by1 + bh // 2
    d.line([(ax, ay), (ax + 16, ay)], fill=(10, 46, 132), width=4)
    d.line([(ax + 8, ay - 7), (ax + 17, ay), (ax + 8, ay + 7)], fill=(10, 46, 132), width=4)

    # Bottom bar strip matching uploaded poster
    d.rectangle((0, 1266, WIDTH, HEIGHT), fill=(6, 30, 96))
    bar_txt = "LEARN   ·   BUILD   ·   PROTECT   ·   GROW"
    bw_t, _ = _text_size(d, bar_txt, _archivo(25))
    d.text(((WIDTH - bw_t) // 2, 1294), bar_txt, font=_archivo(25), fill=WHITE)
    return _save_jpg(canvas, output_path)
