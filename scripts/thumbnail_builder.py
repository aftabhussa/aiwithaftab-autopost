"""
Bold Tech Thumbnail Builder for AI With Aftab (@aiwithaftab) YouTube Shorts.

Renders a high-CTR thumbnail for every video:
  - Aftab Hussain's reference portrait (assets/aftab_portrait_cutout.png, cut out from
    assets/aftab_thumbnail_ref.jpg) with a glowing cyan sticker outline + rim light
  - HUGE bold headline (Archivo Black) with technology effects:
      thick black stroke, neon cyan glow, RGB chromatic split, glitch slices,
      yellow highlighter block on the keyword, scanlines
  - Dark obsidian grid, perspective floor grid, circuit traces, glow orbs
  - Topic badge + channel logo + optional "AI NEWS" alert tag

Outputs:
  vertical  : 1080x1920 (Shorts)          -> render_thumbnail(..., orientation="vertical")
  landscape : 1280x720  (long videos)     -> render_thumbnail(..., orientation="landscape")

Pure Pillow + numpy ($0, GitHub Actions ready).
"""

from __future__ import annotations

import math
import pathlib
import random
import re
from typing import List, Optional, Tuple

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
CUTOUT_PATH = ASSETS_DIR / "aftab_portrait_cutout.png"
LOGO_PATH = ASSETS_DIR / "ai_with_aftab_logo.png"

BG = (5, 5, 7)
CYAN = (41, 197, 230)
BLUE = (14, 158, 248)
ROYAL = (29, 78, 216)
YELLOW = (249, 223, 80)
CRIMSON = (229, 57, 53)
WHITE = (255, 255, 255)
INK = (5, 5, 7)

_STOP = {"THE", "A", "AN", "TO", "OF", "FOR", "AND", "IN", "ON", "WITH", "YOUR", "IS", "ARE", "HOW", "WHY", "WHAT", "YOU", "BY", "AT", "FROM", "THIS", "THAT"}


# ==============================================================================
# FONT HELPERS
# ==============================================================================
def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    p = FONTS_DIR / name
    if p.exists():
        return ImageFont.truetype(str(p), size=size)
    return ImageFont.load_default()  # type: ignore[return-value]


def _tsize(font: ImageFont.FreeTypeFont, text: str) -> Tuple[int, int, int, int]:
    d = ImageDraw.Draw(Image.new("L", (4, 4)))
    return d.textbbox((0, 0), text, font=font)


# ==============================================================================
# THUMBNAIL COPY (short punchy hook text)
# ==============================================================================
def _clean_ascii(text: str) -> str:
    text = re.sub(r"[^A-Za-z0-9 &%$+\-!?:'/.]", " ", str(text or ""))
    return " ".join(text.split()).strip()


def _fallback_copy(script: dict) -> Tuple[str, str]:
    title = _clean_ascii(script.get("title", "")).upper()
    words = [w for w in title.replace(":", " ").split() if w]
    # Drop leading filler ("HOW", "WHY") only if headline stays >= 2 words
    while len(words) > 2 and words[0] in {"HOW", "WHY", "WHAT"}:
        words = words[1:]
    words = words[:4] or ["AI", "UPDATE"]
    text = " ".join(words)
    hw = _clean_ascii((script.get("scenes") or [{}])[0].get("highlight_word", "")).upper()
    if not hw or hw not in words:
        cands = [w for w in words if w not in _STOP]
        hw = max(cands or words, key=len)
    return text, hw


def generate_thumbnail_copy(script: dict, use_ai: bool = True) -> Tuple[str, str]:
    """Return (headline_text, highlight_word) — 2-4 ALL CAPS words, <= 26 chars."""
    if use_ai:
        try:
            from ai_generator import _call_gemini, _extract_json  # noqa: WPS433

            prompt = (
                "You write YouTube Shorts THUMBNAIL text for 'AI With Aftab' (Pakistani AI educator).\n"
                f"Video title: {script.get('title', '')}\n"
                f"Subtitle: {script.get('highlight', '')}\n"
                f"Topic: {script.get('topic', '')}\n"
                f"Opening line: {(script.get('scenes') or [{}])[0].get('heading', '')}\n\n"
                "Return ONLY raw JSON: {\"text\": \"...\", \"highlight\": \"...\"}\n"
                "- text: 2 to 4 punchy ALL CAPS English words, max 24 characters, ASCII only, "
                "curiosity/benefit driven, readable at tiny phone size (e.g. \"AI AGENTS EXPLAINED\", "
                "\"STOP PAYING FOR AI\", \"GEMINI JUST CHANGED\"). No emojis, no hashtags, no fake numbers.\n"
                "- highlight: exactly ONE word copied from text (the most clickable keyword)."
            )
            raw = _call_gemini(prompt)
            data = _extract_json(raw) if raw else None
            if data:
                text = _clean_ascii(data.get("text", "")).upper()
                hw = _clean_ascii(data.get("highlight", "")).upper()
                words = text.split()
                if 2 <= len(words) <= 5 and len(text) <= 30:
                    if hw not in words:
                        hw = max([w for w in words if w not in _STOP] or words, key=len)
                    return text, hw
        except Exception as exc:  # pragma: no cover - network/free-tier issues
            print(f"[thumbnail] AI copy skipped ({exc}); using title fallback.")
    return _fallback_copy(script)


# ==============================================================================
# BACKGROUND
# ==============================================================================
def _radial_glow(size: Tuple[int, int], center: Tuple[int, int], radius: int, color: Tuple[int, int, int], alpha: int) -> Image.Image:
    w, h = size
    small = Image.new("RGBA", (max(8, w // 8), max(8, h // 8)), (0, 0, 0, 0))
    d = ImageDraw.Draw(small)
    cx, cy, r = center[0] // 8, center[1] // 8, max(2, radius // 8)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(*color, alpha))
    small = small.filter(ImageFilter.GaussianBlur(radius=max(2, r * 0.55)))
    return small.resize((w, h), Image.Resampling.BILINEAR)


def _build_background(w: int, h: int, rng: random.Random, accent: Tuple[int, int, int]) -> Image.Image:
    img = Image.new("RGBA", (w, h), (*BG, 255))
    img.alpha_composite(_radial_glow((w, h), (int(w * 0.78), int(h * 0.30)), int(max(w, h) * 0.55), ROYAL, 170))
    img.alpha_composite(_radial_glow((w, h), (int(w * 0.10), int(h * 0.85)), int(max(w, h) * 0.45), accent, 90))
    img.alpha_composite(_radial_glow((w, h), (int(w * 0.50), int(h * 0.55)), int(max(w, h) * 0.30), BLUE, 60))

    grid = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    step = max(48, w // 18)
    for x in range(0, w, step):
        gd.line([(x, 0), (x, h)], fill=(255, 255, 255, 22), width=1)
    for y in range(0, h, step):
        gd.line([(0, y), (w, y)], fill=(255, 255, 255, 22), width=1)

    # Perspective floor grid (bottom third)
    horizon = int(h * 0.70)
    vx = w // 2
    for i in range(-14, 15):
        gd.line([(vx, horizon), (vx + i * w // 7, h)], fill=(*CYAN, 46), width=2)
    for k in range(1, 9):
        t = (k / 9.0) ** 1.9
        y = int(horizon + (h - horizon) * t)
        gd.line([(0, y), (w, y)], fill=(*CYAN, int(25 + 40 * t)), width=2)
    img.alpha_composite(grid)

    # Circuit traces with glowing node dots
    circ = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    cd = ImageDraw.Draw(circ)
    for _ in range(14):
        x = rng.randint(0, w)
        y = rng.randint(0, int(h * 0.68))
        pts = [(x, y)]
        for _ in range(rng.randint(2, 4)):
            if rng.random() < 0.5:
                x += rng.choice([-1, 1]) * rng.randint(40, w // 5)
            else:
                y += rng.choice([-1, 1]) * rng.randint(40, h // 8)
            pts.append((x, y))
        col = (*rng.choice([CYAN, BLUE, YELLOW]), 70)
        cd.line(pts, fill=col, width=3)
        ex, ey = pts[-1]
        cd.ellipse((ex - 7, ey - 7, ex + 7, ey + 7), outline=col, width=3)
    glow = circ.filter(ImageFilter.GaussianBlur(6))
    img.alpha_composite(glow)
    img.alpha_composite(circ)

    # Vignette for focus (soft, keeps center bright)
    vig = Image.new("L", (w, h), 0)
    vd = ImageDraw.Draw(vig)
    vd.rectangle((0, 0, w, h), fill=150)
    vd.ellipse((-int(w * 0.25), -int(h * 0.15), int(w * 1.25), int(h * 1.15)), fill=0)
    vig = vig.filter(ImageFilter.GaussianBlur(max(w, h) // 10))
    dark = Image.new("RGBA", (w, h), (0, 0, 0, 255))
    dark.putalpha(vig)
    img.alpha_composite(dark)
    return img


# ==============================================================================
# PORTRAIT (reference image) WITH STICKER OUTLINE + RIM GLOW
# ==============================================================================
def _portrait_layer(target_h: int) -> Optional[Image.Image]:
    if not CUTOUT_PATH.exists():
        return None
    src = Image.open(CUTOUT_PATH).convert("RGBA")
    bbox = src.getchannel("A").getbbox()
    if bbox:
        src = src.crop(bbox)
    scale = target_h / src.height
    person = src.resize((int(src.width * scale), target_h), Image.Resampling.LANCZOS)

    # Slight contrast/brightness punch on the face for thumbnail pop
    rgb = person.convert("RGB")
    rgb = Image.blend(rgb, rgb.filter(ImageFilter.UnsharpMask(radius=3, percent=90, threshold=2)), 0.8)
    person = Image.merge("RGBA", (*rgb.split(), person.getchannel("A")))

    pad = 60
    canvas = Image.new("RGBA", (person.width + pad * 2, person.height + pad), (0, 0, 0, 0))
    alpha = Image.new("L", canvas.size, 0)
    alpha.paste(person.getchannel("A"), (pad, pad))

    # Big soft cyan glow
    glow_a = alpha.filter(ImageFilter.MaxFilter(31)).filter(ImageFilter.GaussianBlur(28))
    glow = Image.new("RGBA", canvas.size, (*CYAN, 0))
    glow.putalpha(glow_a.point(lambda v: int(v * 0.85)))
    canvas.alpha_composite(glow)

    # Crisp white sticker stroke + thin cyan outer line
    outer = alpha.filter(ImageFilter.MaxFilter(21))
    cyan_line = Image.new("RGBA", canvas.size, (*CYAN, 255))
    cyan_line.putalpha(outer)
    canvas.alpha_composite(cyan_line)
    inner = alpha.filter(ImageFilter.MaxFilter(13))
    white_line = Image.new("RGBA", canvas.size, (*WHITE, 255))
    white_line.putalpha(inner)
    canvas.alpha_composite(white_line)

    canvas.alpha_composite(person, (pad, pad))

    # Fade the very bottom so the body melts into the floor grid
    fade = Image.new("L", canvas.size, 255)
    fd = ImageDraw.Draw(fade)
    start = int(canvas.height * 0.86)
    for y in range(start, canvas.height):
        t = (y - start) / max(1, canvas.height - start)
        fd.line([(0, y), (canvas.width, y)], fill=int(255 * (1 - t)))
    canvas.putalpha(ImageChops.multiply(canvas.getchannel("A"), fade))
    return canvas


# ==============================================================================
# TECH HEADLINE TEXT
# ==============================================================================
def _layout_lines(words: List[str], font_name: str, max_w: int, max_lines: int, start: int, minimum: int) -> Tuple[ImageFont.FreeTypeFont, List[str]]:
    size = start
    while size >= minimum:
        f = _font(font_name, size)
        lines: List[str] = []
        cur = ""
        for w in words:
            cand = f"{cur} {w}".strip()
            if _tsize(f, cand)[2] <= max_w:
                cur = cand
            else:
                if cur:
                    lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        if len(lines) <= max_lines and all(_tsize(f, ln)[2] <= max_w for ln in lines):
            return f, lines
        size -= 6
    f = _font(font_name, minimum)
    return f, [" ".join(words)]


def _render_headline(
    text: str,
    highlight: str,
    max_w: int,
    max_lines: int,
    start_size: int,
    min_size: int,
    rng: random.Random,
    align: str = "center",
) -> Image.Image:
    words = text.split()
    font, lines = _layout_lines(words, "ArchivoBlack-Regular.ttf", max_w, max_lines, start_size, min_size)
    asc, desc = font.getmetrics()
    line_h = int((asc + desc) * 1.04)
    pad = 70
    block_w = max(_tsize(font, ln)[2] for ln in lines)
    W = block_w + pad * 2 + 40
    H = line_h * len(lines) + pad * 2

    fill_l = Image.new("L", (W, H), 0)       # white letters mask
    hl_l = Image.new("L", (W, H), 0)          # highlighted letters mask (dark ink on yellow)
    box_l = Image.new("L", (W, H), 0)         # yellow highlighter boxes
    fd, hd, bd = ImageDraw.Draw(fill_l), ImageDraw.Draw(hl_l), ImageDraw.Draw(box_l)
    space_w = _tsize(font, " ")[2] or int(font.size * 0.3)

    y = pad
    for ln in lines:
        lw = _tsize(font, ln)[2]
        x = pad + 20 + ((block_w - lw) // 2 if align == "center" else 0)
        for wi, w in enumerate(ln.split()):
            bb = _tsize(font, w)
            ww = bb[2]
            if w == highlight:
                bx0, by0 = x - int(font.size * 0.10), y + int(bb[1] - font.size * 0.08)
                bx1, by1 = x + ww + int(font.size * 0.10), y + bb[3] + int(font.size * 0.10)
                bd.rectangle((bx0, by0, bx1, by1), fill=255)
                hd.text((x, y), w, font=font, fill=255)
            else:
                fd.text((x, y), w, font=font, fill=255)
            x += ww + space_w
        y += line_h

    all_text = ImageChops.lighter(fill_l, hl_l)
    stroke_r = max(9, font.size // 11)
    stroke = ImageChops.lighter(all_text.filter(ImageFilter.MaxFilter(stroke_r * 2 + 1)), box_l.filter(ImageFilter.MaxFilter(11)))

    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    # 1) Neon cyan outer glow
    glow_a = stroke.filter(ImageFilter.GaussianBlur(26)).point(lambda v: min(255, int(v * 1.4)))
    glow = Image.new("RGBA", (W, H), (*CYAN, 0))
    glow.putalpha(glow_a)
    layer.alpha_composite(glow)

    # 2) Extruded royal-blue 3D depth
    depth = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for k in range(1, 13):
        piece = Image.new("RGBA", (W, H), (*ROYAL, 255))
        piece.putalpha(stroke)
        depth.alpha_composite(piece, (k, k))
    layer.alpha_composite(depth)

    # 3) Black stroke
    blk = Image.new("RGBA", (W, H), (*INK, 255))
    blk.putalpha(stroke)
    layer.alpha_composite(blk)

    # 4) Yellow highlighter boxes
    box = Image.new("RGBA", (W, H), (*YELLOW, 255))
    box.putalpha(box_l)
    layer.alpha_composite(box)

    # 5) RGB chromatic split behind white letters (tech/glitch feel)
    off = max(5, font.size // 28)
    red = Image.new("RGBA", (W, H), (255, 40, 90, 255))
    red.putalpha(fill_l.point(lambda v: int(v * 0.85)))
    cyn = Image.new("RGBA", (W, H), (0, 230, 255, 255))
    cyn.putalpha(fill_l.point(lambda v: int(v * 0.85)))
    layer.alpha_composite(red, (-off, 0))
    layer.alpha_composite(cyn, (off, 0))

    # 6) Main letters: white -> ice-blue vertical gradient
    grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gdr = ImageDraw.Draw(grad)
    for yy in range(H):
        t = yy / max(1, H - 1)
        c = (int(255 - 40 * t), int(255 - 20 * t), 255, 255)
        gdr.line([(0, yy), (W, yy)], fill=c)
    grad.putalpha(fill_l)
    layer.alpha_composite(grad)

    ink = Image.new("RGBA", (W, H), (*INK, 255))
    ink.putalpha(hl_l)
    layer.alpha_composite(ink)

    # 7) Subtle scanlines over letters
    scan = Image.new("L", (W, H), 0)
    sd = ImageDraw.Draw(scan)
    for yy in range(0, H, 6):
        sd.line([(0, yy), (W, yy)], fill=20)
    scan = ImageChops.multiply(scan, fill_l)
    scan_rgba = Image.new("RGBA", (W, H), (20, 60, 120, 255))
    scan_rgba.putalpha(scan)
    layer.alpha_composite(scan_rgba)

    # 8) Subtle glitch slice (1 thin band nudged sideways — keeps words fully readable)
    band_h = max(5, font.size // 22)
    by = pad + int(line_h * rng.uniform(0.55, 0.75))
    dx = rng.choice([-1, 1]) * max(6, font.size // 22)
    band = layer.crop((0, by, W, by + band_h))
    shifted = Image.new("RGBA", band.size, (0, 0, 0, 0))
    shifted.paste(band, (dx, 0))
    layer.paste(shifted, (0, by))
    return layer


# ==============================================================================
# SMALL UI ELEMENTS
# ==============================================================================
def _pill(img: Image.Image, xy: Tuple[int, int], text: str, size: int, fg, bg, outline=None, anchor_right: bool = False) -> Tuple[int, int, int, int]:
    f = _font("JetBrainsMono-Bold.ttf", size)
    bb = _tsize(f, text)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    px, py = int(size * 0.9), int(size * 0.55)
    w, h = tw + px * 2, th + py * 2 + 4
    x, y = xy
    if anchor_right:
        x -= w
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((x, y, x + w, y + h), radius=h // 2, fill=bg, outline=outline, width=4 if outline else 0)
    d.text((x + px - bb[0], y + py - bb[1] + 2), text, font=f, fill=fg)
    return (x, y, x + w, y + h)


def _logo_badge(size: int) -> Optional[Image.Image]:
    if not LOGO_PATH.exists():
        return None
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    d.ellipse((0, 0, size - 1, size - 1), fill=(*BLUE, 255))
    d.ellipse((6, 6, size - 7, size - 7), fill=(10, 14, 17, 255))
    lg = Image.open(LOGO_PATH).convert("RGBA")
    lg.thumbnail((int(size * 0.80), int(size * 0.80)), Image.Resampling.LANCZOS)
    out.alpha_composite(lg, ((size - lg.width) // 2, (size - lg.height) // 2))
    return out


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
    """Render a bold tech thumbnail JPEG (< 2 MB, YouTube thumbnails.set ready)."""
    if headline is None:
        headline, auto_hw = generate_thumbnail_copy(script, use_ai=use_ai)
        highlight = highlight or auto_hw
    headline = _clean_ascii(headline).upper() or "AI UPDATE"
    highlight = (_clean_ascii(highlight or "").upper()) or headline.split()[-1]
    if is_news is None:
        is_news = bool(script.get("is_news"))
    topic = _clean_ascii(script.get("topic", "AI GUIDE")).upper()[:18] or "AI GUIDE"

    seed = sum(ord(c) for c in headline) + len(topic) * 31
    rng = random.Random(seed)
    accent = CRIMSON if is_news else CYAN

    if orientation == "landscape":
        W, H = 1280, 720
    else:
        W, H = 1080, 1920
    img = _build_background(W, H, rng, accent)

    if orientation == "landscape":
        portrait = _portrait_layer(int(H * 0.98))
        if portrait is not None:
            img.alpha_composite(portrait, (W - portrait.width + 70, H - portrait.height + 10))
        head = _render_headline(headline, highlight, int(W * 0.56), 3, 150, 70, rng, align="left")
        img.alpha_composite(head, (-10, max(40, (H - head.height) // 2 + 10)))
        _pill(img, (40, 34), topic, 30, fg=CYAN, bg=(10, 18, 32), outline=CYAN)
        if is_news:
            _pill(img, (40, H - 96), "AI NEWS", 30, fg=WHITE, bg=CRIMSON)
        lg = _logo_badge(110)
        if lg is not None:
            img.alpha_composite(lg, (W - 140, 28))
    else:
        # Portrait sits in the lower ~58% with a slight push-in, text stacks above it
        portrait = _portrait_layer(int(H * 0.60))
        if portrait is not None:
            px = (W - portrait.width) // 2
            py = H - portrait.height + 30
            img.alpha_composite(portrait, (px, py))

        head = _render_headline(headline, highlight, int(W * 0.90), 3, 210, 110, rng, align="center")
        # Slight -4 deg energetic tilt
        head = head.rotate(4, resample=Image.Resampling.BICUBIC, expand=True)
        hx = (W - head.width) // 2
        hy = 250
        img.alpha_composite(head, (hx, hy))

        # Top badges (inside Shorts safe zone)
        _pill(img, (60, 90), topic, 40, fg=CYAN, bg=(10, 18, 32), outline=CYAN)
        lg = _logo_badge(150)
        if lg is not None:
            img.alpha_composite(lg, (W - 60 - 150, 70))
        if is_news:
            d = ImageDraw.Draw(img)
            bx = _pill(img, (60, 190), "  AI NEWS", 40, fg=WHITE, bg=CRIMSON)
            d.ellipse((bx[0] + 26, (bx[1] + bx[3]) // 2 - 10, bx[0] + 46, (bx[1] + bx[3]) // 2 + 10), fill=WHITE)

        # Bottom "URDU" + handle strip above YouTube title overlay area
        _pill(img, (W // 2 - 10, H - 330), "@AIWITHAFTAB", 34, fg=INK, bg=YELLOW, anchor_right=False)
        _pill(img, (W // 2 - 30, H - 330), "URDU", 34, fg=WHITE, bg=ROYAL, outline=CYAN, anchor_right=True)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    rgb = img.convert("RGB")
    quality = 92
    rgb.save(out_path, "JPEG", quality=quality, optimize=True, progressive=True)
    while out_path.stat().st_size > 1_950_000 and quality > 60:
        quality -= 8
        rgb.save(out_path, "JPEG", quality=quality, optimize=True, progressive=True)
    print(f"[thumbnail] {orientation} -> {out_path.name} ({out_path.stat().st_size // 1024} KB) text='{headline}' hl='{highlight}'")
    return out_path


if __name__ == "__main__":
    import argparse
    import json

    ap = argparse.ArgumentParser(description="Render AI With Aftab bold tech thumbnail")
    ap.add_argument("--script-file", type=str, default="")
    ap.add_argument("--text", type=str, default="")
    ap.add_argument("--highlight", type=str, default="")
    ap.add_argument("--topic", type=str, default="AI AGENTS")
    ap.add_argument("--news", action="store_true")
    ap.add_argument("--orientation", choices=["vertical", "landscape"], default="vertical")
    ap.add_argument("--out", type=str, default=str(ROOT / "docs" / "youtube" / "thumb_preview.jpg"))
    ap.add_argument("--no-ai", action="store_true")
    a = ap.parse_args()
    scr = json.loads(pathlib.Path(a.script_file).read_text(encoding="utf-8")) if a.script_file else {"title": a.text or "AI Agents Explained", "topic": a.topic}
    if a.news:
        scr["is_news"] = True
    render_thumbnail(
        scr, pathlib.Path(a.out), orientation=a.orientation,
        headline=a.text or None, highlight=a.highlight or None, use_ai=not a.no_ai,
    )
