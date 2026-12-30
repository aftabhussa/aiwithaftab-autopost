"""
High-CTR Editorial Tech Thumbnail Builder for AI With Aftab (@ai_with_aftab).

Matches Aftab's approved reference design (1080x1920 vertical Shorts + 1280x720 landscape):
  - Deep obsidian-to-emerald-teal dark gradient + fine blueprint grid + concentric radar rings
  - Hero 2-line tilted headline block:
      * Line 1: Bold condensed white uppercase (Bebas Neue / Archivo Black) + 3 sparkle burst rays
      * Line 2: Massive rounded highlighter-yellow banner with dark toggle icon chip + bold black text
  - Middle infographic stage (auto-extracted from every video's script JSON):
      * Left: Tilted dark smartphone/settings card with glowing emerald border & 4 ON/OFF toggle rows
      * Right: 4 slightly tilted color-coded callout cards linked by dashed leader lines
  - Lower-center: Aftab's navy-kurta arms-crossed studio cutout (assets/aftab_kurta_cutout.png)
    with soft diffused emerald-teal rim glow
  - Bottom-right: Sleek dark channel pill (logo + AI With Aftab + @ai_with_aftab)

Pure Pillow ($0/month, GitHub Actions ready, JPEG < 2 MB for YouTube thumbnails.set).
"""

from __future__ import annotations

import math
import pathlib
import re
from typing import List, Optional, Tuple

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
KURTA_CUTOUT_PATH = ASSETS_DIR / "aftab_kurta_cutout.png"
FALLBACK_CUTOUT_PATH = ASSETS_DIR / "aftab_portrait_cutout.png"
LOGO_PATH = ASSETS_DIR / "ai_with_aftab_logo.png"

BG_DARK = (3, 9, 12)
PANEL_DARK = (10, 17, 22)
WHITE = (255, 255, 255)
INK = (8, 10, 12)
YELLOW = (249, 223, 80)
YELLOW_DEEP = (232, 192, 42)
EMERALD = (0, 230, 118)
BLUE = (41, 182, 246)
CRIMSON = (239, 83, 80)
MUTED = (165, 190, 196)

ROW_PALETTE = [
    (EMERALD, True, "check"),   # Row 1: Green ON + checkmark
    (BLUE,    True, "check"),   # Row 2: Blue ON + checkmark
    (CRIMSON, False, "cross"),  # Row 3: Red OFF + X
    (YELLOW,  True, "star"),    # Row 4: Yellow ON + star
]


# ==============================================================================
# FONT & TEXT HELPERS
# ==============================================================================
def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    for cand in (name, "BebasNeue-Regular.ttf", "ArchivoBlack-Regular.ttf", "Poppins-Bold.ttf"):
        p = FONTS_DIR / cand
        if p.exists():
            return ImageFont.truetype(str(p), size=size)
    return ImageFont.load_default()  # type: ignore[return-value]


def _inter(size: int, weight: str = "Bold") -> ImageFont.FreeTypeFont:
    p = FONTS_DIR / "Inter.ttf"
    if p.exists():
        f = ImageFont.truetype(str(p), size=size)
        if hasattr(f, "set_variation_by_name"):
            try:
                f.set_variation_by_name(weight)
            except Exception:
                pass
        return f
    return _font("Poppins-Bold.ttf", size)


def _tsize(font: ImageFont.FreeTypeFont, text: str) -> Tuple[int, int, int, int]:
    d = ImageDraw.Draw(Image.new("L", (4, 4)))
    return d.textbbox((0, 0), text, font=font)


def _clean_ascii(text: str) -> str:
    text = re.sub(r"[^A-Za-z0-9 &%$+\-!?:'/.]", " ", str(text or ""))
    return " ".join(text.split()).strip()


_TRAILING_STOP = {"&", "AND", "OR", "TO", "FROM", "THE", "A", "AN", "IN", "ON", "OF", "WITH", "BY", "FOR", "AS", "AT", "-"}
_KEEP_UPPER = {"AI", "API", "APIS", "LLM", "LLMS", "GPT", "RAG", "PDF", "PDFS", "UI", "UX", "SEO", "TTS", "CRM", "ROI", "JSON", "SME", "FAQ", "ID", "VS", "DM", "FB", "IG", "YT", "HD"}


def _smart_title(text: str) -> str:
    out: List[str] = []
    for w in _clean_ascii(text).split():
        core = re.sub(r"[^A-Za-z0-9]", "", w).upper()
        if core in _KEEP_UPPER:
            out.append(w.upper())
        else:
            out.append(w.capitalize())
    return " ".join(out)


def _shorten(text: str, max_chars: int, strip_trailing: bool = True) -> str:
    t = _clean_ascii(text)
    if len(t) <= max_chars:
        words = t.split()
    else:
        words = []
        cur = ""
        for w in t.split():
            cand = f"{cur} {w}".strip()
            if len(cand) <= max_chars:
                cur = cand
                words.append(w)
            else:
                break
        if not words:
            return t[:max_chars]
    if strip_trailing:
        while len(words) > 1 and words[-1].upper().strip(".,:") in _TRAILING_STOP:
            words.pop()
    return " ".join(words)


def _split_headline(script: dict, headline_override: Optional[str] = None) -> Tuple[str, str]:
    """Return (top_white_line, yellow_banner_line) in punchy uppercase."""
    if headline_override:
        words = _clean_ascii(headline_override).upper().split()
        if len(words) <= 2:
            return (" ".join(words[:1]) or "AI GUIDE"), (" ".join(words[1:]) or "EXPLAINED")
        return " ".join(words[:2]), " ".join(words[2:5])

    title = _clean_ascii(script.get("title", "")).upper()
    highlight = _clean_ascii(script.get("highlight", "")).upper()
    if title and highlight and title != highlight:
        return _shorten(title, 22), _shorten(highlight, 24)

    words = (title or _clean_ascii(script.get("topic", "AI GUIDE")).upper()).split()
    if len(words) >= 4:
        return " ".join(words[:2]), " ".join(words[2:4])
    if len(words) == 3:
        return " ".join(words[:2]), words[2]
    return (words[0] if words else "AI"), ("GUIDE" if len(words) < 2 else words[1])


def _extract_rows(script: dict) -> List[Tuple[str, str, str]]:
    """Extract 4 crisp (title, short_sub, row_mode) tuples from script JSON."""
    rows: List[Tuple[str, str, str]] = []
    scenes = script.get("scenes", []) or []

    # 1) Pull flow_diagram / bar_chart items first
    for sc in scenes:
        cd = sc.get("chart_data")
        if isinstance(cd, list):
            for item in cd:
                if isinstance(item, dict):
                    lbl = _shorten(_smart_title(str(item.get("label", ""))), 18)
                    det = _shorten(str(item.get("detail", item.get("note", ""))).upper(), 24)
                    if lbl:
                        rows.append((lbl, det or "KEY STEP", "on"))
        elif isinstance(cd, dict) and cd.get("left_title"):
            lp = cd.get("left_points") or [""]
            rp = cd.get("right_points") or [""]
            rows.append((_shorten(_smart_title(str(cd.get("left_title", "Avoid This"))), 18),
                         _shorten(str(lp[0] if lp else "STOP DOING").upper(), 24), "off"))
            rows.append((_shorten(_smart_title(str(cd.get("right_title", "Smart Move"))), 18),
                         _shorten(str(rp[0] if rp else "BEST PRACTICE").upper(), 24), "on"))

    # 2) Fill remaining slots from scene bullets / headings
    for sc in scenes[1:-1]:
        if len(rows) >= 4:
            break
        for b in sc.get("bullets", []) or []:
            if len(rows) >= 4:
                break
            b_clean = _shorten(str(b), 24)
            if b_clean and all(b_clean.lower() not in r[0].lower() for r in rows):
                rows.append((_shorten(b_clean.title(), 18), "RECOMMENDED", "on"))

    # 3) Clean fallback if a minimal dict was passed
    defaults = [
        ("Clear Rules", "SET STRICT LIMITS", "on"),
        ("Cite Sources", "VERIFY OUTPUTS", "on"),
        ("Blind Guessing", "KEEP TURNED OFF", "off"),
        ("Human Check", "FINAL APPROVAL", "on"),
    ]
    for d in defaults:
        if len(rows) >= 4:
            break
        rows.append(d)

    # Place any "off" row at index 2 (matches the crimson row in reference!)
    off_rows = [r for r in rows[:4] if r[2] == "off"]
    on_rows = [r for r in rows[:4] if r[2] != "off"]
    if off_rows and len(on_rows) >= 3:
        ordered = [on_rows[0], on_rows[1], off_rows[0], on_rows[2]]
    else:
        ordered = rows[:4]
    return ordered[:4]


# ==============================================================================
# BACKGROUND (Obsidian -> Emerald-Teal Glow + Grid + Concentric Radar Rings)
# ==============================================================================
def _radial_glow(size: Tuple[int, int], center: Tuple[int, int], radius: int, color: Tuple[int, int, int], alpha: int) -> Image.Image:
    w, h = size
    small = Image.new("RGBA", (max(8, w // 8), max(8, h // 8)), (0, 0, 0, 0))
    d = ImageDraw.Draw(small)
    cx, cy, r = center[0] // 8, center[1] // 8, max(2, radius // 8)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(*color, alpha))
    small = small.filter(ImageFilter.GaussianBlur(radius=max(2, r * 0.58)))
    return small.resize((w, h), Image.Resampling.BILINEAR)


def _build_background(w: int, h: int, is_news: bool = False) -> Image.Image:
    img = Image.new("RGBA", (w, h), (*BG_DARK, 255))
    glow_main = (16, 130, 108) if not is_news else (18, 108, 132)
    glow_soft = (0, 210, 145) if not is_news else (41, 182, 246)
    img.alpha_composite(_radial_glow((w, h), (int(w * 0.50), int(h * 0.70)), int(max(w, h) * 0.56), glow_main, 210))
    img.alpha_composite(_radial_glow((w, h), (int(w * 0.45), int(h * 0.44)), int(max(w, h) * 0.42), glow_soft, 68))
    img.alpha_composite(_radial_glow((w, h), (int(w * 0.85), int(h * 0.16)), int(max(w, h) * 0.28), (249, 223, 80), 42))

    # Subtle blueprint grid
    grid = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    step = max(46, w // 19)
    for x in range(0, w, step):
        gd.line([(x, 0), (x, h)], fill=(120, 230, 210, 16), width=1)
    for y in range(0, h, step):
        gd.line([(0, y), (w, y)], fill=(120, 230, 210, 16), width=1)

    # Concentric radar rings behind subject
    rcx, rcy = int(w * 0.48), int(h * 0.74)
    for rad, a in ((int(w * 0.24), 52), (int(w * 0.40), 40), (int(w * 0.56), 28)):
        gd.ellipse((rcx - rad, rcy - rad, rcx + rad, rcy + rad), outline=(*glow_soft, a), width=2)
    img.alpha_composite(grid)

    # Soft vignette around extreme top/bottom edges
    vig = Image.new("L", (w, h), 0)
    vd = ImageDraw.Draw(vig)
    vd.rectangle((0, 0, w, h), fill=135)
    vd.ellipse((-int(w * 0.20), -int(h * 0.05), int(w * 1.20), int(h * 1.05)), fill=0)
    vig = vig.filter(ImageFilter.GaussianBlur(max(w, h) // 10))
    dark = Image.new("RGBA", (w, h), (0, 0, 0, 255))
    dark.putalpha(vig)
    img.alpha_composite(dark)
    return img


# ==============================================================================
# HERO HEADLINE (White Condensed Line 1 + Giant Rounded Yellow Banner Line 2)
# ==============================================================================
def _fit_font(font_name: str, text: str, max_w: int, start: int, minimum: int) -> ImageFont.FreeTypeFont:
    s = start
    while s >= minimum:
        f = _font(font_name, s)
        bb = _tsize(f, text)
        if (bb[2] - bb[0]) <= max_w:
            return f
        s -= 4
    return _font(font_name, minimum)


def _draw_toggle_chip(draw: ImageDraw.ImageDraw, box: Tuple[int, int, int, int], on: bool = True, accent: Tuple[int, int, int] = EMERALD) -> None:
    x1, y1, x2, y2 = box
    h = y2 - y1
    draw.rounded_rectangle(box, radius=h // 2, fill=(14, 24, 28, 255) if not on else (*accent, 255),
                           outline=(255, 255, 255, 80) if not on else None, width=2)
    pad = max(4, h // 9)
    knob_d = h - pad * 2
    kx = (x2 - pad - knob_d) if on else (x1 + pad)
    draw.ellipse((kx, y1 + pad, kx + knob_d, y1 + pad + knob_d), fill=(255, 255, 255, 255))


def _render_headline_block(top_line: str, banner_line: str, max_w: int = 960) -> Image.Image:
    W, H = 1040, 420
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    # Line 1: Bold condensed white uppercase
    f_top = _fit_font("BebasNeue-Regular.ttf", top_line, max_w - 80, 182, 86)
    tb = _tsize(f_top, top_line)
    tw = tb[2] - tb[0]
    tx = (W - tw) // 2 - tb[0]
    ty = 34 - tb[1]
    # Hard shadow behind white text
    d.text((tx + 5, ty + 7), top_line, font=f_top, fill=(0, 0, 0, 195))
    d.text((tx, ty), top_line, font=f_top, fill=WHITE)

    # 3 comic sparkle burst rays on top-right
    sx = (W + tw) // 2 + 12
    sy = 46
    d.line([(sx, sy + 18), (sx + 28, sy - 2)], fill=YELLOW, width=9)
    d.line([(sx + 8, sy + 36), (sx + 44, sy + 32)], fill=BLUE, width=8)
    d.line([(sx - 2, sy + 6), (sx + 10, sy - 22)], fill=YELLOW, width=7)

    # Line 2: Massive rounded yellow banner + dark toggle icon chip + bold black text
    f_ban = _fit_font("BebasNeue-Regular.ttf", banner_line, max_w - 190, 162, 74)
    bb = _tsize(f_ban, banner_line)
    bw_txt, bh_txt = bb[2] - bb[0], bb[3] - bb[1]
    icon_sz = 102
    inner_w = icon_sz + 24 + bw_txt
    pill_w = min(max_w, max(680, inner_w + 96))
    pill_h = 166
    px1 = (W - pill_w) // 2
    py1 = 210
    px2, py2 = px1 + pill_w, py1 + pill_h

    # Golden outer ambient glow
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle((px1 - 6, py1 - 6, px2 + 6, py2 + 6), radius=38, fill=(*YELLOW, 120))
    glow = glow.filter(ImageFilter.GaussianBlur(22))
    layer.alpha_composite(glow)

    # Drop shadow + yellow vertical gradient pill
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle((px1, py1 + 10, px2, py2 + 10), radius=34, fill=(0, 0, 0, 210))
    grad = Image.new("RGBA", (pill_w, pill_h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for yy in range(pill_h):
        t = yy / max(1, pill_h - 1)
        col = (
            int(YELLOW[0] * (1 - t) + YELLOW_DEEP[0] * t),
            int(YELLOW[1] * (1 - t) + YELLOW_DEEP[1] * t),
            int(YELLOW[2] * (1 - t) + YELLOW_DEEP[2] * t),
            255,
        )
        gd.line([(0, yy), (pill_w, yy)], fill=col)
    mask = Image.new("L", (pill_w, pill_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, pill_w - 1, pill_h - 1), radius=32, fill=255)
    grad.putalpha(mask)
    layer.alpha_composite(grad, (px1, py1))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle((px1, py1, px2, py2), radius=32, outline=(12, 14, 16, 255), width=6)

    # Dark rounded icon badge + mini toggle on left side of yellow banner
    start_x = (W - inner_w) // 2
    ix1 = start_x
    iy1 = py1 + (pill_h - icon_sz) // 2
    d.rounded_rectangle((ix1, iy1, ix1 + icon_sz, iy1 + icon_sz), radius=22, fill=(10, 14, 18, 255))
    d.rounded_rectangle((ix1 + 15, iy1 + 29, ix1 + icon_sz - 15, iy1 + 73), radius=22, fill=YELLOW)
    # Green check dot inside toggle knob
    d.ellipse((ix1 + icon_sz - 53, iy1 + 35, ix1 + icon_sz - 21, iy1 + 67), fill=INK)
    d.line([(ix1 + icon_sz - 43, iy1 + 51), (ix1 + icon_sz - 37, iy1 + 57), (ix1 + icon_sz - 28, iy1 + 44)],
           fill=EMERALD, width=5)

    # Banner bold black text
    bx = ix1 + icon_sz + 24 - bb[0]
    by = py1 + (pill_h - bh_txt) // 2 - bb[1] - 2
    d.text((bx, by), banner_line, font=f_ban, fill=INK)

    # Subtle energetic tilt (-2.6 deg)
    return layer.rotate(2.6, resample=Image.Resampling.BICUBIC, expand=True)


# ==============================================================================
# MIDDLE INFOGRAPHIC (Left Tilted Phone Card + Right 4 Callout Cards + Dashes)
# ==============================================================================
def _draw_icon_glyph(draw: ImageDraw.ImageDraw, cx: int, cy: int, kind: str, color: Tuple[int, int, int]) -> None:
    if kind == "check":
        draw.line([(cx - 12, cy + 1), (cx - 3, cy + 10), (cx + 13, cy - 10)], fill=color, width=6)
    elif kind == "cross":
        draw.line([(cx - 10, cy - 10), (cx + 10, cy + 10)], fill=color, width=6)
        draw.line([(cx + 10, cy - 10), (cx - 10, cy + 10)], fill=color, width=6)
    else:  # star
        pts = []
        for i in range(10):
            r = 14 if i % 2 == 0 else 6
            ang = math.radians(i * 36 - 90)
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
        draw.polygon(pts, fill=color)


def _draw_dashed_line(draw: ImageDraw.ImageDraw, p0: Tuple[float, float], p1: Tuple[float, float], color: Tuple[int, int, int], width: int = 5) -> None:
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    dist = math.hypot(dx, dy)
    if dist < 1:
        return
    ux, uy = dx / dist, dy / dist
    pos = 0.0
    while pos < dist:
        end = min(dist, pos + 14)
        draw.line([(p0[0] + ux * pos, p0[1] + uy * pos), (p0[0] + ux * end, p0[1] + uy * end)], fill=(*color, 220), width=width)
        pos += 26


def _render_infographic(topic: str, rows: List[Tuple[str, str, str]]) -> Image.Image:
    W, H = 1080, 620
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    # --- LEFT: Tilted smartphone/settings card ---
    pw, ph = 468, 520
    phone = Image.new("RGBA", (pw + 40, ph + 40), (0, 0, 0, 0))
    px0, py0 = 20, 20
    # Soft emerald border glow
    pg = Image.new("RGBA", phone.size, (0, 0, 0, 0))
    ImageDraw.Draw(pg).rounded_rectangle((px0 - 4, py0 - 4, px0 + pw + 4, py0 + ph + 4), radius=46, outline=(*EMERALD, 150), width=10)
    phone.alpha_composite(pg.filter(ImageFilter.GaussianBlur(12)))
    pd = ImageDraw.Draw(phone)
    pd.rounded_rectangle((px0, py0, px0 + pw, py0 + ph), radius=42, fill=(*PANEL_DARK, 248), outline=(*EMERALD, 255), width=6)

    # Phone header
    pd.rounded_rectangle((px0 + 28, py0 + 30, px0 + 82, py0 + 84), radius=14, fill=(10, 42, 36), outline=EMERALD, width=3)
    pd.ellipse((px0 + 44, py0 + 46, px0 + 66, py0 + 68), outline=EMERALD, width=4)
    hdr_txt = _shorten(_smart_title(topic), 20)
    f_hdr = _fit_font("Poppins-Bold.ttf", hdr_txt, pw - 130, 29, 20)
    pd.text((px0 + 98, py0 + 31), hdr_txt, font=f_hdr, fill=WHITE)
    pd.ellipse((px0 + 98, py0 + 70, px0 + 109, py0 + 81), fill=EMERALD)
    pd.text((px0 + 116, py0 + 66), "OPTIMIZED WORKFLOW", font=_font("JetBrainsMono-Bold.ttf", 14), fill=EMERALD)

    # 4 toggle rows inside phone
    ry = py0 + 116
    row_h = 84
    gap = 14
    phone_anchor_pts_local: List[Tuple[int, int]] = []
    for idx, (rt, rs, _) in enumerate(rows[:4]):
        col, is_on, _ = ROW_PALETTE[idx % 4]
        bg_row = (col[0] // 8 + 6, col[1] // 8 + 8, col[2] // 8 + 10, 235)
        pd.rounded_rectangle((px0 + 24, ry, px0 + pw - 24, ry + row_h), radius=16, fill=bg_row, outline=(*col, 155), width=2)
        pd.text((px0 + 42, ry + 16), _shorten(rt, 16), font=_inter(23, "Bold"), fill=WHITE)
        pd.text((px0 + 42, ry + 48), _shorten(rs, 22), font=_font("JetBrainsMono-Bold.ttf", 13), fill=MUTED)
        _draw_toggle_chip(pd, (px0 + pw - 114, ry + 22, px0 + pw - 40, ry + 62), on=is_on, accent=col)
        phone_anchor_pts_local.append((px0 + pw - 12, ry + row_h // 2))
        ry += row_h + gap

    phone_rot = phone.rotate(4.0, resample=Image.Resampling.BICUBIC, expand=True)
    p_paste_x, p_paste_y = 18, 22
    canvas.alpha_composite(phone_rot, (p_paste_x, p_paste_y))

    # --- RIGHT: 4 stacked callout cards ---
    right_x = 560
    cw, ch = 482, 102
    card_ys = [36, 162, 288, 414]
    leader_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(leader_layer)

    for idx, (rt, rs, _) in enumerate(rows[:4]):
        col, _, icon_kind = ROW_PALETTE[idx % 4]
        cy = card_ys[idx]
        # Dashed connector line from left phone edge to card left edge
        p0 = (496, 195 + idx * 96)
        p1 = (right_x + 4, cy + ch // 2)
        _draw_dashed_line(ld, p0, p1, col, width=5)

        card = Image.new("RGBA", (cw + 24, ch + 24), (0, 0, 0, 0))
        cg = Image.new("RGBA", card.size, (0, 0, 0, 0))
        ImageDraw.Draw(cg).rounded_rectangle((10, 10, 14 + cw, 14 + ch), radius=24, outline=(*col, 140), width=6)
        card.alpha_composite(cg.filter(ImageFilter.GaussianBlur(7)))
        cd = ImageDraw.Draw(card)
        cd.rounded_rectangle((12, 12, 12 + cw, 12 + ch), radius=22, fill=(*PANEL_DARK, 246), outline=(*col, 245), width=4)

        # Icon chip on left
        cd.rounded_rectangle((28, 26, 28 + 74, 26 + 74), radius=16, fill=col)
        _draw_icon_glyph(cd, 28 + 37, 26 + 37, icon_kind, WHITE if icon_kind != "star" and col != YELLOW else INK)

        cd.text((120, 26), _shorten(rt, 18), font=_inter(31, "Bold"), fill=WHITE)
        cd.text((120, 68), _shorten(rs, 25), font=_font("JetBrainsMono-Bold.ttf", 18), fill=col)

        card_rot = card.rotate(2.2, resample=Image.Resampling.BICUBIC, expand=True)
        canvas.alpha_composite(card_rot, (right_x - 8, cy - 12))

    # Draw connectors behind cards cleanly by compositing behind cards
    final = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    final.alpha_composite(leader_layer)
    final.alpha_composite(canvas)
    return final


# ==============================================================================
# HERO KURTA CUTOUT + SOFT EMERALD-TEAL RIM GLOW
# ==============================================================================
def _hero_portrait(target_h: int = 890) -> Optional[Image.Image]:
    src_path = KURTA_CUTOUT_PATH if KURTA_CUTOUT_PATH.exists() else FALLBACK_CUTOUT_PATH
    if not src_path.exists():
        return None
    src = Image.open(src_path).convert("RGBA")
    bbox = src.getchannel("A").getbbox()
    if bbox:
        src = src.crop(bbox)
    scale = target_h / src.height
    person = src.resize((int(src.width * scale), target_h), Image.Resampling.LANCZOS)

    # Light clarity sharpen so eyes/face stay super crisp on mobile
    rgb = person.convert("RGB")
    rgb = Image.blend(rgb, rgb.filter(ImageFilter.UnsharpMask(radius=2.5, percent=80, threshold=2)), 0.75)
    person = Image.merge("RGBA", (*rgb.split(), person.getchannel("A")))

    pad = 48
    out = Image.new("RGBA", (person.width + pad * 2, person.height + pad), (0, 0, 0, 0))
    alpha = Image.new("L", out.size, 0)
    alpha.paste(person.getchannel("A"), (pad, pad))

    # Soft diffused emerald-teal halo (sleek studio rim light — no harsh white sticker!)
    glow_a = alpha.filter(ImageFilter.MaxFilter(25)).filter(ImageFilter.GaussianBlur(30))
    glow = Image.new("RGBA", out.size, (*EMERALD, 0))
    glow.putalpha(glow_a.point(lambda v: int(v * 0.55)))
    out.alpha_composite(glow)
    out.alpha_composite(person, (pad, pad))
    return out


# ==============================================================================
# BOTTOM-RIGHT CHANNEL PILL
# ==============================================================================
def _draw_channel_pill(img: Image.Image, handle: str = "@ai_with_aftab") -> None:
    pw, ph = 338, 86
    x1, y1 = img.width - pw - 40, img.height - ph - 36
    pill = Image.new("RGBA", (pw + 24, ph + 24), (0, 0, 0, 0))
    pg = Image.new("RGBA", pill.size, (0, 0, 0, 0))
    ImageDraw.Draw(pg).rounded_rectangle((10, 10, 14 + pw, 14 + ph), radius=46, outline=(*BLUE, 145), width=6)
    pill.alpha_composite(pg.filter(ImageFilter.GaussianBlur(8)))
    d = ImageDraw.Draw(pill)
    d.rounded_rectangle((12, 12, 12 + pw, 12 + ph), radius=43, fill=(8, 16, 22, 240), outline=(*BLUE, 220), width=3)

    if LOGO_PATH.exists():
        lg = Image.open(LOGO_PATH).convert("RGBA")
        lg.thumbnail((58, 58), Image.Resampling.LANCZOS)
        # Circular frame behind logo
        d.ellipse((24, 24, 86, 86), fill=(10, 14, 17, 255), outline=BLUE, width=2)
        pill.alpha_composite(lg, (55 - lg.width // 2, 55 - lg.height // 2))
        d = ImageDraw.Draw(pill)

    d.text((100, 25), "AI With Aftab", font=_inter(26, "Bold"), fill=WHITE)
    d.text((100, 58), handle, font=_font("JetBrainsMono-Bold.ttf", 19), fill=BLUE)
    img.alpha_composite(pill, (x1 - 12, y1 - 12))


# ==============================================================================
# PUBLIC ENTRYPOINT
# ==============================================================================
def render_thumbnail(
    script: dict,
    out_path: pathlib.Path,
    orientation: str = "vertical",
    headline: Optional[str] = None,
    highlight: Optional[str] = None,
    use_ai: bool = True,
    is_news: Optional[bool] = None,
) -> pathlib.Path:
    """Render Aftab's reference-style tech thumbnail JPEG (< 2 MB, YouTube ready)."""
    if is_news is None:
        is_news = bool(script.get("is_news"))
    topic = _clean_ascii(script.get("topic", "AI GUIDE")).upper()[:20] or "AI GUIDE"
    if headline:
        top_line, banner_line = _split_headline(script, headline_override=headline)
        if highlight:
            banner_line = _shorten(_clean_ascii(highlight).upper(), 20)
    else:
        top_line, banner_line = _split_headline(script)
    rows = _extract_rows(script)

    if orientation == "landscape":
        W, H = 1280, 720
        img = _build_background(W, H, is_news=is_news)
        portrait = _hero_portrait(target_h=690)
        if portrait is not None:
            img.alpha_composite(portrait, (W - portrait.width + 60, H - portrait.height + 15))
        head = _render_headline_block(top_line, banner_line, max_w=760)
        head.thumbnail((760, 320), Image.Resampling.LANCZOS)
        img.alpha_composite(head, (10, 110))
        _draw_channel_pill(img, "@ai_with_aftab")
    else:
        W, H = 1080, 1920
        img = _build_background(W, H, is_news=is_news)

        # 1) Top tilted headline block + yellow pill banner
        head = _render_headline_block(top_line, banner_line, max_w=960)
        img.alpha_composite(head, ((W - head.width) // 2, 16))

        # 2) Middle infographic (left tilted phone + right 4 callout cards)
        info = _render_infographic(topic, rows)
        img.alpha_composite(info, (0, 456))

        # 3) Lower-center navy-kurta studio cutout with emerald rim glow
        portrait = _hero_portrait(target_h=910)
        if portrait is not None:
            img.alpha_composite(portrait, ((W - portrait.width) // 2, H - portrait.height + 18))

        # 4) Bottom-right channel badge
        _draw_channel_pill(img, "@ai_with_aftab")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    rgb = img.convert("RGB")
    quality = 92
    rgb.save(out_path, "JPEG", quality=quality, optimize=True, progressive=True)
    while out_path.stat().st_size > 1_950_000 and quality > 60:
        quality -= 8
        rgb.save(out_path, "JPEG", quality=quality, optimize=True, progressive=True)
    print(f"[thumbnail] {orientation} -> {out_path.name} ({out_path.stat().st_size // 1024} KB) '{top_line}' / '{banner_line}'")
    return out_path


if __name__ == "__main__":
    import argparse
    import json

    ap = argparse.ArgumentParser(description="Render AI With Aftab reference-style thumbnail")
    ap.add_argument("--script-file", type=str, default="")
    ap.add_argument("--text", type=str, default="")
    ap.add_argument("--highlight", type=str, default="")
    ap.add_argument("--topic", type=str, default="AI AGENTS")
    ap.add_argument("--news", action="store_true")
    ap.add_argument("--orientation", choices=["vertical", "landscape"], default="vertical")
    ap.add_argument("--out", type=str, default=str(ROOT / "docs" / "youtube" / "thumb_preview.jpg"))
    ap.add_argument("--no-ai", action="store_true")
    a = ap.parse_args()
    scr = (
        json.loads(pathlib.Path(a.script_file).read_text(encoding="utf-8"))
        if a.script_file
        else {"title": a.text or "AI Agents", "highlight": a.highlight or "Safe Loop", "topic": a.topic}
    )
    if a.news:
        scr["is_news"] = True
    render_thumbnail(
        scr, pathlib.Path(a.out), orientation=a.orientation,
        headline=a.text or None, highlight=a.highlight or None, use_ai=not a.no_ai,
    )
