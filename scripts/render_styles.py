"""
Approved Flagship Social Media Post Renderers (1080x1350 4:5 sRGB JPEG) for @aiwithaftab.

Built directly from Aftab's 4 approved custom sample posters (style_reference/social_posts/samples/):
  1. dark_gold_executive     : Charcoal-navy obsidian + brushed-gold curves + Aftab real suit cutout
                               + 4 circular gold-ring vector icon rows + dark-glass gold CTA pill
  2. avatar_3d_royal_blue    : Deep royal-navy tech gradient + 3D Aftab blue-hoodie avatar sprite
                               + cyan-to-gold gradient title + 2x2 glowing icon grid + gradient CTA
  3. isometric_emerald_light : Bright studio white/emerald canvas + 3D Aftab climbing rising bars sprite
                               + bold charcoal/emerald headline + structured rows + emerald bottom bar
  4. electric_blue_hud       : Vivid electric royal-blue + 15% cyan grid + Aftab real suit cutout
                               + razor-sharp dark UI smartphone card + translucent HUD chip + white CTA
  5. breaking_news_text      : Clean white editorial AI News Brief card with CLEAN circular headshot
                               (paired with native Roman Urdu + English Facebook text post)

Pure Pillow + numpy (zero heavy ML/GPU deps — fast $0/month GitHub Actions execution!).
"""

from __future__ import annotations

import pathlib
from typing import List, Tuple

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
AVATARS_DIR = ASSETS_DIR / "avatars"
LOGO_PATH = ASSETS_DIR / "ai_with_aftab_logo.png"
PORTRAIT_PATH = ASSETS_DIR / "aftab_portrait.jpg"
CUTOUT_PATH = ASSETS_DIR / "aftab_portrait_cutout.png"
AVATAR_3D_BLUE = AVATARS_DIR / "avatar_3d_royal_blue.png"
AVATAR_3D_EMERALD = AVATARS_DIR / "avatar_3d_emerald_climb.png"

WIDTH = 1080
HEIGHT = 1350
EXPERTISE_SHORT = "AI Agent · Automation · Consultant"

WHITE = (255, 255, 255)
INK_DARK = (15, 23, 42)
SLATE = (71, 85, 105)
MUTED_LIGHT = (203, 213, 225)
CYAN = (41, 197, 230)
BLUE = (14, 158, 248)
ROYAL = (29, 78, 216)
GOLD_BRIGHT = (245, 213, 128)
GOLD_MID = (212, 175, 86)
GOLD_DEEP = (156, 122, 48)
EMERALD = (4, 120, 87)
EMERALD_DEEP = (6, 59, 44)
EMERALD_BRIGHT = (16, 185, 129)
YELLOW = (249, 223, 80)


# ==============================================================================
# FONT, TEXT & GRADIENT HELPERS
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


def _save_jpg(canvas: Image.Image, output_path: pathlib.Path) -> pathlib.Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(output_path, format="JPEG", quality=93, optimize=True, progressive=True)
    return output_path


def _vertical_gradient(w: int, h: int, c_top: Tuple[int, int, int], c_bot: Tuple[int, int, int]) -> Image.Image:
    t = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    rgb = (np.array(c_top, dtype=np.float32)[None, :] * (1.0 - t) + np.array(c_bot, dtype=np.float32)[None, :] * t)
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


def _draw_gradient_text(
    canvas: Image.Image,
    xy: Tuple[int, int],
    text: str,
    font: ImageFont.FreeTypeFont,
    c1: Tuple[int, int, int],
    c2: Tuple[int, int, int],
) -> Tuple[int, int]:
    """Render horizontal linear-gradient headline text cleanly via alpha mask."""
    tmp = ImageDraw.Draw(Image.new("RGBA", (16, 16)))
    bbox = tmp.textbbox((0, 0), text, font=font)
    tw = max(1, bbox[2] - bbox[0] + 8)
    th = max(1, bbox[3] - bbox[1] + 12)
    mask = Image.new("L", (tw, th), 0)
    ImageDraw.Draw(mask).text((4 - bbox[0], 4 - bbox[1]), text, font=font, fill=255)
    t = np.linspace(0.0, 1.0, tw, dtype=np.float32)[:, None]
    rgb = (np.array(c1, dtype=np.float32)[None, :] * (1.0 - t) + np.array(c2, dtype=np.float32)[None, :] * t)
    grad = np.broadcast_to(rgb[None, :, :], (th, tw, 3)).astype(np.uint8)
    grad_img = Image.fromarray(grad, mode="RGB").convert("RGBA")
    grad_img.putalpha(mask)
    canvas.alpha_composite(grad_img, (int(xy[0] - 4), int(xy[1] + bbox[1] - 4)))
    return bbox[2] - bbox[0], bbox[3] - bbox[1]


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
    bg = (10, 14, 17) if dark else (255, 255, 255)
    lg = _circular_logo(58, ring_rgb=ring_rgb, bg_rgb=bg, ring_w=3)
    canvas.alpha_composite(lg, (x, y))
    d = ImageDraw.Draw(canvas)
    tx = x + lg.width + 16
    d.text((tx, y + 4), "AI WITH AFTAB", font=_archivo(25), fill=WHITE if dark else INK_DARK)
    sub = sub_override if sub_override else handle
    d.text((tx, y + 36), sub, font=_mono(17, bold=False), fill=CYAN if dark else SLATE)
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


def _load_faded_cutout(target_h: int, left_fade: float = 0.22, right_fade: float = 0.08, bottom_start: float = 0.72) -> Image.Image:
    src_path = CUTOUT_PATH if CUTOUT_PATH.exists() else PORTRAIT_PATH
    if not src_path.exists():
        return Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    src = Image.open(src_path).convert("RGBA")
    scale = target_h / max(1, src.height)
    tw = max(1, int(round(src.width * scale)))
    resized = src.resize((tw, target_h), Image.Resampling.LANCZOS)
    m = np.ones((target_h, tw), dtype=np.float32)
    lf = int(tw * left_fade)
    if lf > 1:
        m[:, :lf] *= (np.linspace(0.0, 1.0, lf, dtype=np.float32) ** 1.5)[None, :]
    rf = int(tw * right_fade)
    if rf > 1:
        m[:, tw - rf:] *= (np.linspace(1.0, 0.0, rf, dtype=np.float32) ** 1.5)[None, :]
    bs = int(target_h * bottom_start)
    bl = max(1, target_h - bs)
    m[bs:, :] *= (1.0 - (np.linspace(0.0, 1.0, bl, dtype=np.float32) ** 1.35))[:, None]
    alpha = np.array(resized.getchannel("A"), dtype=np.float32) * m
    out = resized.copy()
    out.putalpha(Image.fromarray(np.clip(alpha, 0, 255).astype(np.uint8), mode="L"))
    return out


def _draw_vector_icon(draw: ImageDraw.ImageDraw, kind: str, cx: int, cy: int, size: int, color: Tuple[int, int, int]) -> None:
    r = size // 2
    lw = max(3, size // 11)
    if kind == "shield":
        draw.polygon([(cx, cy - r), (cx + r - 3, cy - r + 9), (cx + r - 5, cy + 4), (cx, cy + r), (cx - r + 5, cy + 4), (cx - r + 3, cy - r + 9)], outline=color, width=lw)
        draw.line([(cx - 8, cy + 1), (cx - 2, cy + 8), (cx + 10, cy - 7)], fill=color, width=lw)
    elif kind == "doc":
        draw.rounded_rectangle((cx - r + 4, cy - r + 2, cx + r - 4, cy + r - 2), radius=5, outline=color, width=lw)
        draw.line([(cx - 9, cy - 6), (cx + 9, cy - 6)], fill=color, width=lw)
        draw.line([(cx - 9, cy + 2), (cx + 7, cy + 2)], fill=color, width=lw)
        draw.line([(cx - 9, cy + 10), (cx + 3, cy + 10)], fill=color, width=lw)
    elif kind == "code":
        draw.line([(cx - 7, cy - 10), (cx - r + 2, cy), (cx - 7, cy + 10)], fill=color, width=lw)
        draw.line([(cx + 7, cy - 10), (cx + r - 2, cy), (cx + 7, cy + 10)], fill=color, width=lw)
        draw.line([(cx + 4, cy - 12), (cx - 4, cy + 12)], fill=color, width=lw)
    elif kind == "user":
        draw.ellipse((cx - 8, cy - r + 2, cx + 8, cy - r + 18), outline=color, width=lw)
        draw.arc((cx - r + 3, cy + 1, cx + r - 3, cy + r + 10), start=190, end=350, fill=color, width=lw)
    elif kind == "chart":
        draw.line([(cx - r + 3, cy + 8), (cx - 5, cy - 3), (cx + 3, cy + 3), (cx + r - 3, cy - 10)], fill=color, width=lw)
        draw.polygon([(cx + r - 2, cy - 12), (cx + r - 12, cy - 10), (cx + r - 3, cy - 2)], fill=color)
    elif kind == "chat":
        draw.rounded_rectangle((cx - r + 2, cy - r + 4, cx + r - 2, cy + r - 8), radius=8, outline=color, width=lw)
        draw.polygon([(cx - 6, cy + r - 8), (cx - 10, cy + r - 1), (cx + 2, cy + r - 8)], fill=color)
    elif kind == "play":
        draw.rounded_rectangle((cx - r + 2, cy - r + 5, cx + r - 2, cy + r - 5), radius=6, outline=color, width=lw)
        draw.polygon([(cx - 5, cy - 8), (cx - 5, cy + 8), (cx + 8, cy)], fill=color)
    else:
        draw.rounded_rectangle((cx - r + 4, cy - r + 4, cx + r - 4, cy + r - 4), radius=7, outline=color, width=lw)
        draw.line([(cx - 8, cy + 1), (cx - 2, cy + 7), (cx + 9, cy - 6)], fill=color, width=lw)


def _short_cta(raw: str, max_chars: int = 26, fallback: str = "FOLLOW @AIWITHAFTAB") -> str:
    """Keep CTA pill buttons punchy and NEVER cut a word in half."""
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


def _pill_cta(canvas: Image.Image, box: Tuple[int, int, int, int], text: str, font: ImageFont.FreeTypeFont, fill: Tuple[int, int, int, int], text_color: Tuple[int, int, int], outline: Tuple[int, int, int, int] | None = None, outline_w: int = 2) -> None:
    x1, y1, x2, y2 = box
    layer = Image.new("RGBA", (x2 - x1 + 4, y2 - y1 + 4), (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle((2, 2, x2 - x1 + 2, y2 - y1 + 2), radius=(y2 - y1) // 2, fill=fill, outline=outline, width=outline_w)
    canvas.alpha_composite(layer, (x1 - 2, y1 - 2))
    d = ImageDraw.Draw(canvas)
    tw, th = _text_size(d, text, font)
    d.text((x1 + ((x2 - x1) - tw) // 2, y1 + ((y2 - y1) - th) // 2 - 2), text, font=font, fill=text_color)


# ==============================================================================
# STYLE 1: DARK GOLD EXECUTIVE PORTRAIT (Approved Sample #1)
# ==============================================================================
def render_dark_gold_executive(post: dict, output_path: pathlib.Path, slot_num: int = 1, total_slots: int = 15, handle: str = "@aiwithaftab") -> pathlib.Path:
    canvas = _vertical_gradient(WIDTH, HEIGHT, (9, 14, 24), (5, 8, 14))
    canvas = Image.alpha_composite(canvas, _soft_glow(WIDTH, HEIGHT, 810, 480, 460, (*GOLD_MID, 46)))
    canvas = Image.alpha_composite(canvas, _soft_glow(WIDTH, HEIGHT, 240, 260, 380, (24, 52, 98, 52)))

    # Sweeping brushed-gold arcs behind right-side portrait
    arcs = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    ad = ImageDraw.Draw(arcs)
    ad.arc((540, 60, 1420, 1020), start=110, end=270, fill=(*GOLD_MID, 76), width=3)
    ad.arc((600, 160, 1480, 1140), start=125, end=260, fill=(*GOLD_BRIGHT, 52), width=2)
    ad.ellipse((620, 110, 1280, 820), outline=(*GOLD_MID, 32), width=2)
    canvas = Image.alpha_composite(canvas, arcs)

    # Large sharp waist-up portrait cutout of Aftab on right (clear gap from left text!)
    cutout = _load_faded_cutout(target_h=880, left_fade=0.20, right_fade=0.04, bottom_start=0.72)
    canvas.alpha_composite(cutout, (WIDTH - cutout.width + 108, HEIGHT - cutout.height + 16))

    # Top-left official logo lockup
    _draw_brand_lockup(canvas, 64, 62, handle=handle, dark=True, ring_rgb=GOLD_MID)

    d = ImageDraw.Draw(canvas)
    left_w = 530
    kicker = str(post.get("badge", "AI WITH AFTAB")).upper()[:26]
    d.text((64, 178), kicker, font=_mono(18, bold=True), fill=GOLD_BRIGHT)

    t1 = str(post.get("title", "")).upper().strip()
    t2 = str(post.get("highlight", "")).upper().strip()
    f_t1 = _fit(d, t1, _archivo, 62, 36, left_w)
    y = 218
    for ln in _wrap(d, t1, f_t1, left_w)[:2]:
        d.text((64, y), ln, font=f_t1, fill=WHITE)
        y += f_t1.size + 6
    f_t2 = _fit(d, t2, _archivo, 58, 34, left_w)
    for ln in _wrap(d, t2, f_t2, left_w)[:2]:
        _draw_gradient_text(canvas, (64, y), ln, f_t2, GOLD_BRIGHT, GOLD_DEEP)
        y += f_t2.size + 10

    d = ImageDraw.Draw(canvas)
    y += 8
    d.rectangle((64, y, 166, y + 4), fill=GOLD_MID)
    y += 22

    sub = str(post.get("subtitle", "")).strip()
    f_sub = _inter(24, "Medium")
    for ln in _wrap(d, sub, f_sub, left_w)[:3]:
        d.text((64, y), ln, font=f_sub, fill=MUTED_LIGHT)
        y += 32

    # 4 vertical circular dark-glass gold-ring icon rows
    items = _normalize_items(post)[:4]
    icons = ("shield", "doc", "code", "user")
    row_top = max(y + 38, 560)
    avail = 1150 - row_top
    step = min(142, avail // max(1, len(items)))
    ry = row_top
    for i, (lbl, desc) in enumerate(items):
        # Soft dark glass circular badge with gold ring
        badge = Image.new("RGBA", (88, 88), (0, 0, 0, 0))
        bd = ImageDraw.Draw(badge)
        bd.ellipse((2, 2, 85, 85), fill=(18, 22, 30, 235), outline=(*GOLD_MID, 175), width=2)
        bd.ellipse((8, 8, 79, 79), outline=(*GOLD_BRIGHT, 55), width=1)
        _draw_vector_icon(bd, icons[i % 4], 44, 44, 38, GOLD_BRIGHT)
        canvas.alpha_composite(badge, (64, ry))
        d = ImageDraw.Draw(canvas)
        tx = 174
        text_w = 336
        if lbl:
            d.text((tx, ry + 6), lbl.title()[:22], font=_inter(27, "Bold"), fill=WHITE)
            dy = ry + 42
            for ln in _wrap(d, desc, _inter(21, "Medium"), text_w)[:2]:
                d.text((tx, dy), ln, font=_inter(21, "Medium"), fill=MUTED_LIGHT)
                dy += 27
        else:
            dlines = _wrap(d, desc, _inter(24, "SemiBold"), text_w)[:3]
            dy = ry + max(6, (88 - len(dlines) * 30) // 2)
            for ln in dlines:
                d.text((tx, dy), ln, font=_inter(24, "SemiBold"), fill=WHITE)
                dy += 30
        ry += step

    # Bottom dark-glass gold-border CTA pill (never cuts words!)
    cta = _short_cta(str(post.get("cta", "")), max_chars=34, fallback="DM 'GUARDRAIL' FOR AN AUDIT")
    f_cta = _fit(d, cta, lambda s: _mono(s, bold=True), 19, 14, 470)
    _pill_cta(canvas, (64, 1212, 578, 1282), cta, f_cta, (12, 18, 28, 235), GOLD_BRIGHT, outline=(*GOLD_MID, 195), outline_w=2)
    return _save_jpg(canvas, output_path)


# ==============================================================================
# STYLE 2: 3D AVATAR ROYAL-BLUE TECH POSTER (Approved Sample #2)
# ==============================================================================
def render_avatar_3d_royal_blue(post: dict, output_path: pathlib.Path, slot_num: int = 1, total_slots: int = 15, handle: str = "@aiwithaftab") -> pathlib.Path:
    canvas = _vertical_gradient(WIDTH, HEIGHT, (6, 16, 43), (12, 30, 82))
    canvas = Image.alpha_composite(canvas, _soft_glow(WIDTH, HEIGHT, 780, 520, 460, (41, 197, 230, 62)))
    canvas = Image.alpha_composite(canvas, _soft_glow(WIDTH, HEIGHT, 240, 960, 400, (108, 43, 217, 46)))

    # Subtle 15% orbit rings behind character
    orbs = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    od = ImageDraw.Draw(orbs)
    od.ellipse((500, 220, 1140, 860), outline=(41, 197, 230, 44), width=2)
    od.ellipse((580, 300, 1060, 780), outline=(249, 223, 80, 36), width=2)
    canvas = Image.alpha_composite(canvas, orbs)

    # Composite pre-extracted 3D Aftab blue-hoodie avatar sprite on right
    if AVATAR_3D_BLUE.exists():
        sp = Image.open(AVATAR_3D_BLUE).convert("RGBA")
        th = 1040
        tw = int(sp.width * (th / max(1, sp.height)))
        sp_fit = sp.resize((tw, th), Image.Resampling.LANCZOS)
        canvas.alpha_composite(sp_fit, (WIDTH - tw + 8, 178))

    # Top-left official logo lockup
    _draw_brand_lockup(canvas, 60, 56, handle=handle, dark=True, ring_rgb=CYAN)

    d = ImageDraw.Draw(canvas)
    left_w = 535
    t1 = str(post.get("title", "")).upper().strip()
    t2 = str(post.get("highlight", "")).upper().strip()
    f_t1 = _fit(d, t1, _archivo, 66, 38, left_w)
    y = 186
    for ln in _wrap(d, t1, f_t1, left_w)[:2]:
        d.text((60, y), ln, font=f_t1, fill=WHITE)
        y += f_t1.size + 6
    f_t2 = _fit(d, t2, _archivo, 58, 34, left_w)
    for ln in _wrap(d, t2, f_t2, left_w)[:2]:
        _draw_gradient_text(canvas, (60, y), ln, f_t2, CYAN, YELLOW)
        y += f_t2.size + 10

    d = ImageDraw.Draw(canvas)
    y += 10
    sub = str(post.get("subtitle", "")).strip()
    f_sub = _inter(24, "Medium")
    for ln in _wrap(d, sub, f_sub, left_w)[:3]:
        d.text((60, y), ln, font=f_sub, fill=MUTED_LIGHT)
        y += 32

    # 2x2 glowing circular icon grid (clean cards!)
    items = _normalize_items(post)[:4]
    grid_top = max(y + 42, 620)
    col_w = 258
    row_h = 200
    cell_cols = [(14, 158, 248), (168, 85, 247), (16, 185, 129), (245, 180, 42)]
    icons = ("code", "chat", "play", "shield")
    for i, (lbl, desc) in enumerate(items):
        gx = 60 + (i % 2) * (col_w + 18)
        gy = grid_top + (i // 2) * row_h
        col = cell_cols[i % 4]
        circ = Image.new("RGBA", (66, 66), (0, 0, 0, 0))
        cd = ImageDraw.Draw(circ)
        cd.ellipse((2, 2, 63, 63), fill=(*col, 48), outline=(*col, 215), width=2)
        _draw_vector_icon(cd, icons[i % 4], 33, 33, 30, WHITE)
        canvas.alpha_composite(circ, (gx, gy))
        d = ImageDraw.Draw(canvas)
        head = (lbl or f"Point 0{i+1}").upper()[:18]
        d.text((gx, gy + 78), head, font=_inter(21, "Bold"), fill=WHITE)
        dy = gy + 108
        for ln in _wrap(d, desc, _inter(19, "Medium"), col_w - 8)[:3]:
            d.text((gx, dy), ln, font=_inter(19, "Medium"), fill=MUTED_LIGHT)
            dy += 24

    # Bright cyan-to-gold gradient CTA pill (never cuts words!)
    cta = _short_cta(str(post.get("cta", "")), max_chars=26, fallback="SAVE THIS GUIDE  ->")
    f_cta = _fit(d, cta, _archivo, 22, 16, 460)
    bx1, by1, bx2, by2 = 60, 1110, 560, 1184
    bw, bh = bx2 - bx1, by2 - by1
    t = np.linspace(0.0, 1.0, bw, dtype=np.float32)[:, None]
    rgb = (np.array(CYAN, dtype=np.float32)[None, :] * (1.0 - t) + np.array(YELLOW, dtype=np.float32)[None, :] * t)
    btn = Image.fromarray(np.broadcast_to(rgb[None, :, :], (bh, bw, 3)).astype(np.uint8), mode="RGB").convert("RGBA")
    mask = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, bw - 1, bh - 1), radius=bh // 2, fill=255)
    btn.putalpha(mask)
    canvas.alpha_composite(btn, (bx1, by1))
    tw, th = _text_size(d, cta, f_cta)
    d.text((bx1 + (bw - tw) // 2, by1 + (bh - th) // 2 - 2), cta, font=f_cta, fill=INK_DARK)

    # Clean bottom brand bar
    d.line([(60, 1246), (WIDTH - 60, 1246)], fill=(41, 197, 230, 68), width=1)
    foot = f"{EXPERTISE_SHORT}  ·  {handle}"
    fw, _ = _text_size(d, foot, _mono(19, bold=False))
    d.text(((WIDTH - fw) // 2, 1272), foot, font=_mono(19, bold=False), fill=MUTED_LIGHT)
    return _save_jpg(canvas, output_path)


# ==============================================================================
# STYLE 3: ISOMETRIC EMERALD LIGHT (Approved Sample #3)
# ==============================================================================
def render_isometric_emerald_light(post: dict, output_path: pathlib.Path, slot_num: int = 1, total_slots: int = 15, handle: str = "@aiwithaftab") -> pathlib.Path:
    canvas = _vertical_gradient(WIDTH, HEIGHT, (244, 250, 248), (233, 245, 241))
    canvas = Image.alpha_composite(canvas, _soft_glow(WIDTH, HEIGHT, 860, 320, 420, (16, 185, 129, 44)))
    canvas = Image.alpha_composite(canvas, _soft_glow(WIDTH, HEIGHT, 220, 1060, 360, (245, 213, 128, 42)))

    # Composite pre-extracted 3D climbing emerald/gold Aftab avatar sprite on right
    if AVATAR_3D_EMERALD.exists():
        sp = Image.open(AVATAR_3D_EMERALD).convert("RGBA")
        th = 1040
        tw = int(sp.width * (th / max(1, sp.height)))
        sp_fit = sp.resize((tw, th), Image.Resampling.LANCZOS)
        canvas.alpha_composite(sp_fit, (WIDTH - tw + 4, 178))

    # Top-left official logo lockup
    _draw_brand_lockup(canvas, 60, 56, handle=handle, dark=False, sub_override=EXPERTISE_SHORT, ring_rgb=EMERALD)

    d = ImageDraw.Draw(canvas)
    left_w = 520
    t1 = str(post.get("title", "")).strip().title()
    t2 = str(post.get("highlight", "")).strip().title()
    # Preserve short uppercase acronyms (AI, JSON, RAG, ROI, FAQ, SME, API)
    for acr in ("Ai ", "Json", "Rag", "Roi", "Faq", "Sme", "Api", "Pdf"):
        t1 = t1.replace(acr, acr.upper())
        t2 = t2.replace(acr, acr.upper())
    if t1.endswith(" Ai"):
        t1 = t1[:-3] + " AI"
    if t2.endswith(" Ai"):
        t2 = t2[:-3] + " AI"

    f_t1 = _fit(d, t1, _archivo, 60, 36, left_w)
    y = 188
    for ln in _wrap(d, t1, f_t1, left_w)[:2]:
        d.text((60, y), ln, font=f_t1, fill=INK_DARK)
        y += f_t1.size + 4
    f_t2 = _fit(d, t2, _archivo, 54, 32, left_w)
    for ln in _wrap(d, t2, f_t2, left_w)[:2]:
        d.text((60, y), ln, font=f_t2, fill=EMERALD)
        y += f_t2.size + 8

    # Emerald pill tag
    y += 12
    tag = "Practical Steps. Honest Path."
    f_tag = _inter(22, "Bold")
    tw_tag, _ = _text_size(d, tag, f_tag)
    d.rounded_rectangle((60, y, 60 + tw_tag + 40, y + 48), radius=24, fill=EMERALD)
    d.text((80, y + 10), tag, font=f_tag, fill=WHITE)
    y += 68

    sub = str(post.get("subtitle", "")).strip()
    f_sub = _inter(23, "Medium")
    for ln in _wrap(d, sub, f_sub, left_w)[:3]:
        d.text((60, y), ln, font=f_sub, fill=SLATE)
        y += 31

    # Clean white glass stacked rows on left
    items = _normalize_items(post)[:4]
    row_top = max(y + 32, 620)
    row_h = min(114, (1080 - row_top) // max(1, len(items)))
    gap = 14
    ry = row_top
    for i, (lbl, desc) in enumerate(items):
        card = Image.new("RGBA", (left_w, row_h), (0, 0, 0, 0))
        ImageDraw.Draw(card).rounded_rectangle((0, 0, left_w - 1, row_h - 1), radius=18, fill=(255, 255, 255, 248), outline=(209, 231, 221, 255), width=2)
        canvas.alpha_composite(card, (60, ry))
        d = ImageDraw.Draw(canvas)
        d.rounded_rectangle((76, ry + (row_h - 46) // 2, 122, ry + (row_h + 46) // 2), radius=12, fill=EMERALD if i == 0 else (15, 23, 42))
        n_s = f"0{i+1}"
        nw, nh = _text_size(d, n_s, _mono(19, bold=True))
        d.text((76 + (46 - nw) // 2, ry + (row_h - nh) // 2 - 2), n_s, font=_mono(19, bold=True), fill=GOLD_BRIGHT if i == 0 else WHITE)
        tx = 138
        tw_c = left_w - 94
        if lbl:
            d.text((tx, ry + 14), lbl.upper()[:22], font=_inter(19, "Bold"), fill=EMERALD)
            dy = ry + 42
            for ln in _wrap(d, desc, _inter(19, "SemiBold"), tw_c)[:2]:
                d.text((tx, dy), ln, font=_inter(19, "SemiBold"), fill=INK_DARK)
                dy += 24
        else:
            dlines = _wrap(d, desc, _inter(20, "SemiBold"), tw_c)[:2]
            dy = ry + (row_h - len(dlines) * 26) // 2 - 1
            for ln in dlines:
                d.text((tx, dy), ln, font=_inter(20, "SemiBold"), fill=INK_DARK)
                dy += 26
        ry += row_h + gap

    # Emerald pill CTA with gold arrow circle (never cuts or overlaps arrow!)
    cta_y = 1138
    cta = _short_cta(str(post.get("cta", "")), max_chars=20, fallback="DM 'ROADMAP'")
    f_cta = _fit(d, cta, _archivo, 22, 15, 290)
    d.rounded_rectangle((60, cta_y, 468, cta_y + 72), radius=36, fill=EMERALD)
    d.text((90, cta_y + 24), cta, font=f_cta, fill=WHITE)
    d.ellipse((404, cta_y + 8, 460, cta_y + 64), fill=YELLOW)
    d.line([(420, cta_y + 36), (442, cta_y + 36)], fill=EMERALD_DEEP, width=4)
    d.line([(433, cta_y + 27), (443, cta_y + 36), (433, cta_y + 45)], fill=EMERALD_DEEP, width=4)

    # Bottom deep emerald trust bar
    d.rectangle((0, 1252, WIDTH, HEIGHT), fill=EMERALD_DEEP)
    foot = f"{handle}   |   AI Guardrails · AI Income · Automation · 2027"
    fw, _ = _text_size(d, foot, _mono(20, bold=True))
    d.text(((WIDTH - fw) // 2, 1288), foot, font=_mono(20, bold=True), fill=WHITE)
    return _save_jpg(canvas, output_path)


# ==============================================================================
# STYLE 4: ELECTRIC-BLUE AI ACADEMY HUD HERO (Approved Sample #4)
# ==============================================================================
def render_electric_blue_hud(post: dict, output_path: pathlib.Path, slot_num: int = 1, total_slots: int = 15, handle: str = "@aiwithaftab") -> pathlib.Path:
    canvas = _vertical_gradient(WIDTH, HEIGHT, (7, 26, 82), (20, 80, 200))
    canvas = Image.alpha_composite(canvas, _soft_glow(WIDTH, HEIGHT, 780, 440, 480, (41, 197, 230, 84)))
    canvas = Image.alpha_composite(canvas, _soft_glow(WIDTH, HEIGHT, 180, 960, 420, (14, 158, 248, 56)))

    # True 15% alpha-composited subtle blueprint grid
    grid = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    for x in range(0, WIDTH, 64):
        gd.line([(x, 0), (x, HEIGHT)], fill=(255, 255, 255, 32), width=1)
    for y in range(0, HEIGHT, 64):
        gd.line([(0, y), (WIDTH, y)], fill=(255, 255, 255, 32), width=1)
    canvas = Image.alpha_composite(canvas, grid)

    # Real cutout of Aftab upper-right
    cutout = _load_faded_cutout(target_h=720, left_fade=0.18, right_fade=0.06, bottom_start=0.66)
    canvas.alpha_composite(cutout, (WIDTH - cutout.width + 24, 118))

    # Top-left official logo lockup + crisp top-right badge
    _draw_brand_lockup(canvas, 60, 54, handle=handle, dark=True, ring_rgb=CYAN)
    d = ImageDraw.Draw(canvas)
    top_pill = str(post.get("badge", "PRACTICAL GUIDE")).upper()[:18]
    tp_w = _text_size(d, top_pill, _mono(17, bold=True))[0] + 44
    _pill_cta(canvas, (WIDTH - 60 - tp_w, 64, WIDTH - 60, 112), top_pill, _mono(17, bold=True), (255, 255, 255, 248), ROYAL)

    # Left column stacked bold headline
    d = ImageDraw.Draw(canvas)
    left_w = 505
    t1 = str(post.get("title", "")).upper().strip()
    t2 = str(post.get("highlight", "")).upper().strip()
    f_t1 = _fit(d, t1, _archivo, 66, 38, left_w)
    y = 192
    for ln in _wrap(d, t1, f_t1, left_w)[:2]:
        d.text((60, y), ln, font=f_t1, fill=WHITE)
        y += f_t1.size + 4
    f_t2 = _fit(d, t2, _archivo, 58, 34, left_w)
    for ln in _wrap(d, t2, f_t2, left_w)[:2]:
        d.text((60, y), ln, font=f_t2, fill=CYAN)
        y += f_t2.size + 8
    y += 10
    sub = str(post.get("subtitle", "")).strip()
    f_sub = _inter(24, "Medium")
    for ln in _wrap(d, sub, f_sub, left_w)[:3]:
        d.text((60, y), ln, font=f_sub, fill=(224, 242, 254))
        y += 32

    # Subtle glowing translucent HUD code chip on right edge
    hud = Image.new("RGBA", (264, 108), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hud)
    hd.rounded_rectangle((0, 0, 263, 107), radius=16, fill=(10, 28, 72, 224), outline=(*CYAN, 175), width=2)
    hd.text((16, 14), "Guardrail Check", font=_mono(15, bold=True), fill=CYAN)
    hd.text((16, 44), '{"valid": true,', font=_mono(15, bold=False), fill=WHITE)
    hd.text((16, 68), ' "cited": true}', font=_mono(15, bold=False), fill=YELLOW)
    canvas.alpha_composite(hud, (WIDTH - 294, 492))

    # Crisp RAZOR-SHARP vector dark smartphone mockup card displaying the post's REAL items!
    items = _normalize_items(post)[:4]
    px1, py1, px2, py2 = 574, 638, WIDTH - 58, 1138
    phone = Image.new("RGBA", (px2 - px1, py2 - py1), (0, 0, 0, 0))
    pd = ImageDraw.Draw(phone)
    pw, ph = px2 - px1, py2 - py1
    pd.rounded_rectangle((0, 0, pw - 1, ph - 1), radius=38, fill=(9, 14, 24, 250), outline=(*CYAN, 200), width=4)
    pd.rounded_rectangle((pw // 2 - 52, 16, pw // 2 + 52, 26), radius=5, fill=(38, 49, 66))
    pd.text((28, 46), "AI PLAYBOOK", font=_mono(15, bold=True), fill=CYAN)
    pd.line([(28, 76), (pw - 28, 76)], fill=(41, 197, 230, 80), width=1)
    iy = 96
    row_slot = (ph - 122) // max(1, len(items))
    for i, (lbl, desc) in enumerate(items):
        pd.rounded_rectangle((24, iy, pw - 24, iy + row_slot - 14), radius=14, fill=(17, 28, 48, 255), outline=(41, 197, 230, 95), width=2)
        pd.ellipse((38, iy + (row_slot - 44) // 2, 68, iy + (row_slot + 16) // 2), fill=CYAN if i == 0 else ROYAL)
        pd.text((48, iy + (row_slot - 34) // 2), str(i + 1), font=_mono(15, bold=True), fill=INK_DARK if i == 0 else WHITE)
        line_txt = f"{lbl}: {desc}" if lbl else desc
        f_p = _inter(15, "SemiBold")
        lines_p = _wrap(pd, line_txt, f_p, pw - 114)[:3]
        ly = iy + max(8, (row_slot - 14 - len(lines_p) * 19) // 2)
        for ln in lines_p:
            pd.text((82, ly), ln, font=f_p, fill=WHITE)
            ly += 19
        iy += row_slot
    canvas.alpha_composite(phone, (px1, py1))

    # Left 2x2 circular white icon badges matching Sample #4!
    badge_top = max(y + 42, 646)
    icons = ("shield", "code", "chart", "play")
    for i, (lbl, desc) in enumerate(items[:4]):
        bx = 128 + (i % 2) * 228
        by = badge_top + (i // 2) * 204
        d = ImageDraw.Draw(canvas)
        d.ellipse((bx - 52, by - 52, bx + 52, by + 52), fill=WHITE)
        _draw_vector_icon(d, icons[i % 4], bx, by, 44, ROYAL)
        cap = (lbl or " ".join(desc.split()[:2])).title()[:18]
        clines = _wrap(d, cap, _inter(22, "Bold"), 190)[:2]
        cy_t = by + 64
        for ln in clines:
            lw, _ = _text_size(d, ln, _inter(22, "Bold"))
            d.text((bx - lw // 2, cy_t), ln, font=_inter(22, "Bold"), fill=WHITE)
            cy_t += 26

    # Crisp white CTA pill button (never cuts words!)
    cta = _short_cta(str(post.get("cta", "")), max_chars=24, fallback=f"FOLLOW {handle.upper()} ->")
    _pill_cta(canvas, (60, 1140, 536, 1212), cta, _fit(d, cta, _archivo, 22, 15, 420), (255, 255, 255, 255), ROYAL)

    # Bottom crisp tagline bar
    d = ImageDraw.Draw(canvas)
    d.line([(60, 1252), (WIDTH - 60, 1252)], fill=(255, 255, 255, 65), width=1)
    bar_txt = "LEARN   ·   BUILD   ·   PROTECT   ·   GROW"
    bw, _ = _text_size(d, bar_txt, _mono(21, bold=True))
    d.text(((WIDTH - bw) // 2, 1280), bar_txt, font=_mono(21, bold=True), fill=WHITE)
    return _save_jpg(canvas, output_path)


# ==============================================================================
# STYLE 5: BREAKING AI NEWS BRIEF (Clean white card + CLEAN circular headshot!)
# ==============================================================================
def render_breaking_news_card(post: dict, output_path: pathlib.Path, slot_num: int = 1, total_slots: int = 15, handle: str = "@aiwithaftab") -> pathlib.Path:
    canvas = Image.new("RGBA", (WIDTH, HEIGHT), (248, 250, 252, 255))
    d = ImageDraw.Draw(canvas)
    red = (200, 24, 48)
    blue = (18, 78, 184)
    d.rectangle((0, 0, WIDTH, 10), fill=red)

    source = str(post.get("news_source", "AI NEWS")).upper()
    d.ellipse((60, 54, 76, 70), fill=red)
    d.text((88, 50), f"AI NEWS BRIEF  ·  {source}", font=_mono(20, bold=True), fill=red)
    d.line([(60, 90), (WIDTH - 60, 90)], fill=INK_DARK, width=3)

    t1 = str(post.get("title", "")).upper().strip()
    f_t1 = _fit(d, t1, _archivo, 62, 36, WIDTH - 120)
    y = 122
    for ln in _wrap(d, t1, f_t1, WIDTH - 120)[:2]:
        d.text((60, y), ln, font=f_t1, fill=INK_DARK)
        y += f_t1.size + 8

    hl = str(post.get("highlight", "")).upper().strip()
    f_hl = _fit(d, hl, _archivo, 40, 26, WIDTH - 156)
    hb = d.textbbox((0, 0), hl, font=f_hl)
    hw = min(WIDTH - 120, (hb[2] - hb[0]) + 40)
    hh = (hb[3] - hb[1]) + 26
    y += 14
    d.rounded_rectangle((60, y, 60 + hw, y + hh), radius=8, fill=red)
    d.text((80, y + 12 - hb[1]), hl, font=f_hl, fill=WHITE)
    y += hh + 24

    sub = str(post.get("subtitle", "")).strip()
    f_sub = _inter(26, "SemiBold")
    for ln in _wrap(d, sub, f_sub, WIDTH - 120)[:3]:
        d.text((60, y), ln, font=f_sub, fill=SLATE)
        y += 36

    items = _normalize_items(post)[:3]
    area_top = max(y + 34, 520)
    row_h = min(186, (1160 - area_top - 36) // max(1, len(items)))
    cy = area_top
    for idx, (lbl, desc) in enumerate(items, start=1):
        d.rounded_rectangle((60, cy, WIDTH - 60, cy + row_h), radius=20, fill=WHITE, outline=(203, 213, 225), width=2)
        d.rounded_rectangle((86, cy + (row_h - 50) // 2, 136, cy + (row_h + 50) // 2), radius=12, fill=blue if idx == 1 else INK_DARK)
        nt = f"0{idx}"
        nw, nh = _text_size(d, nt, _mono(21, bold=True))
        d.text((86 + (50 - nw) // 2, cy + (row_h - nh) // 2 - 2), nt, font=_mono(21, bold=True), fill=WHITE if idx == 1 else YELLOW)
        f_d = _inter(27, "SemiBold")
        dlines = _wrap(d, f"{lbl}: {desc}" if lbl else desc, f_d, WIDTH - 250)[:3]
        ly = cy + (row_h - len(dlines) * 35) // 2 - 2
        for ln in dlines:
            d.text((160, ly), ln, font=f_d, fill=INK_DARK)
            ly += 35
        cy += row_h + 22

    # Clean circular headshot on white background (no rough cutout edges!)
    d.line([(60, 1216), (WIDTH - 60, 1216)], fill=INK_DARK, width=2)
    av = _circular_portrait(56, border_col=blue, border_w=3)
    canvas.alpha_composite(av, (60, 1244))
    d = ImageDraw.Draw(canvas)
    d.text((138, 1248), "Aftab Hussain", font=_archivo(23), fill=INK_DARK)
    d.text((138, 1278), EXPERTISE_SHORT, font=_mono(16, bold=False), fill=SLATE)
    hw_h, _ = _text_size(d, handle, _mono(19, bold=True))
    d.text((WIDTH - 60 - hw_h, 1264), handle, font=_mono(19, bold=True), fill=blue)
    return _save_jpg(canvas, output_path)


# Backward-compatible aliases so any existing caller maps straight to the 4 approved styles!
render_founder_portrait = render_dark_gold_executive
render_dark_grid_tech = render_avatar_3d_royal_blue
render_split_editorial = render_isometric_emerald_light
render_modern_guide = render_electric_blue_hud
