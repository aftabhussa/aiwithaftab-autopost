"""
Silent Animated Motion-Post Builder (1080x1350 4:5 looping MP4, 6.0s @ 25fps) for @aiwithaftab.

Built for $0/month GitHub Actions (pure Pillow + numpy + FFmpeg — NO GPU, NO voiceover, NO Reels!).
Uses Aftab's exact 4 approved themes & real transparent faded photos with agency-grade motion:
  - Subtle looping ambient glow drift & gentle portrait micro-parallax float
  - Smooth ease-out kinetic headline, subtitle & staggered card entrances
  - Diagonal light-sweep shimmer gliding cleanly across the card borders & CTA pill
  - Gently pulsing vector arrow & top progress bar
  - Silent stereo AAC track included so Meta Graph API (FB & IG) accepts every 4:5 MP4 smoothly
"""

from __future__ import annotations

import math
import pathlib
import subprocess
import tempfile
from typing import List, Tuple

import numpy as np
from PIL import Image, ImageDraw

import render_styles as rs

WIDTH, HEIGHT = rs.WIDTH, rs.HEIGHT  # 1080 x 1350 (4:5 feed perfect!)
FPS = 25
DURATION_SEC = 6.0
TOTAL_FRAMES = int(FPS * DURATION_SEC)  # 150 frames


def _ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def _paste_fade(dst: Image.Image, src: Image.Image, x: int, y: int, alpha_mul: float) -> None:
    if alpha_mul <= 0.01:
        return
    if alpha_mul >= 0.995:
        dst.alpha_composite(src, (int(x), int(y)))
        return
    faded = src.copy()
    r, g, b, a = faded.split()
    faded.putalpha(a.point(lambda v: int(v * alpha_mul)))
    dst.alpha_composite(faded, (int(x), int(y)))


def _make_shimmer_strip(w: int, h: int, angle_w: int = 120, peak_alpha: int = 85) -> Image.Image:
    """Create a sleek soft diagonal light-sweep RGBA strip."""
    arr = np.zeros((h, w, 4), dtype=np.uint8)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    diag = (xx - yy * 0.45) / max(1.0, angle_w)
    band = np.exp(-0.5 * (diag - 0.5) ** 2 / 0.16)
    arr[:, :, :3] = 255
    arr[:, :, 3] = np.clip(band * peak_alpha, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, mode="RGBA")


def _apply_pill_shimmer(canvas: Image.Image, box: Tuple[int, int, int, int], progress: float, strip: Image.Image) -> None:
    x1, y1, x2, y2 = box
    bw, bh = x2 - x1, y2 - y1
    mask = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, bw - 1, bh - 1), radius=bh // 2, fill=255)
    sweep_x = int(-strip.width + (bw + strip.width * 2) * progress)
    overlay = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    overlay.alpha_composite(strip, (sweep_x, 0))
    a = np.minimum(np.array(overlay.split()[3]), np.array(mask))
    overlay.putalpha(Image.fromarray(a, mode="L"))
    canvas.alpha_composite(overlay, (x1, y1))


def _render_motion_hud_layers(post: dict, handle: str) -> dict:
    """Pre-render layers for Electric-Blue HUD Motion Post (polo arms crossed fade)."""
    bg = rs._vertical_gradient(WIDTH, HEIGHT, (7, 26, 82), (20, 82, 204))
    grid = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    for x in range(0, WIDTH, 64):
        gd.line([(x, 0), (x, HEIGHT)], fill=(255, 255, 255, 34), width=1)
    for y in range(0, HEIGHT, 64):
        gd.line([(0, y), (WIDTH, y)], fill=(255, 255, 255, 34), width=1)
    bg = Image.alpha_composite(bg, grid)

    glow_a = rs._soft_glow(WIDTH, HEIGHT, 790, 290, 480, (*rs.CYAN, 92))
    glow_b = rs._soft_glow(WIDTH, HEIGHT, 200, 1000, 420, (*rs.BLUE, 64))

    # Portrait layer (pre-faded transparent cutout!)
    portrait = None
    if rs.POLO_HUD.exists():
        raw_p = rs._load_cutout(rs.POLO_HUD, dark_theme=True)
        portrait = rs._apply_fade_blend(
            Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0)),
            raw_p, pos_x=538, pos_y=112, target_h=625,
            fade_left=0.18, fade_bottom=0.34, opacity=0.94,
            tint_rgb=rs.CYAN, tint_strength=0.06,
        )

    # Readability veil behind left text column
    vx = np.linspace(0.60, 0.0, 620, dtype=np.float32)[None, :]
    va = np.clip(vx * np.ones((HEIGHT, 1), dtype=np.float32) * 255.0, 0, 255).astype(np.uint8)
    veil = Image.fromarray(np.concatenate([np.full((HEIGHT, 620, 3), (8, 30, 92), dtype=np.uint8), va[:, :, None]], axis=2), mode="RGBA")

    # Header layer (brand lockup + top-right white badge)
    header = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    rs._draw_brand_lockup(header, rs.PAD_X, 46, handle=handle, dark=True, ring_rgb=rs.CYAN)
    d_h = ImageDraw.Draw(header)
    top_pill = str(post.get("badge", "PRACTICAL GUIDE")).upper()[:18]
    tp_w = rs._text_size(d_h, top_pill, rs._mono(19, bold=True))[0] + 44
    rs._pill_cta(header, (WIDTH - rs.PAD_X - tp_w, 52, WIDTH - rs.PAD_X, 104), top_pill, rs._mono(19, bold=True), (255, 255, 255, 250), rs.ROYAL)

    # Headline & subtitle layer
    headline = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    d = ImageDraw.Draw(headline)
    lw = 515
    t1 = str(post.get("title", "")).upper().strip()
    t2 = str(post.get("highlight", "")).upper().strip()
    f_t1 = rs._fit(d, t1, rs._archivo, 72, 44, lw)
    y = 148
    for ln in rs._wrap(d, t1, f_t1, lw)[:2]:
        d.text((rs.PAD_X, y), ln, font=f_t1, fill=rs.WHITE)
        y += f_t1.size + 4
    f_t2 = rs._fit(d, t2, rs._archivo, 62, 38, lw)
    for ln in rs._wrap(d, t2, f_t2, lw)[:2]:
        d.text((rs.PAD_X, y), ln, font=f_t2, fill=rs.CYAN)
        y += f_t2.size + 6
    y += 10
    for ln in rs._wrap(d, str(post.get("subtitle", "")).strip(), rs._inter(28, "Medium"), lw)[:3]:
        d.text((rs.PAD_X, y), ln, font=rs._inter(28, "Medium"), fill=(224, 242, 254))
        y += 35

    # macOS HUD window frame layer
    win_y1 = max(y + 24, 526)
    win_y2 = 1152
    window = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    rs._draw_rounded_card(window, (rs.PAD_X, win_y1, WIDTH - rs.PAD_X, win_y2), 28, (9, 14, 24, 244), (*rs.CYAN, 225), 3)
    dw = ImageDraw.Draw(window)
    for di, dc in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))):
        dw.ellipse((rs.PAD_X + 26 + di * 26, win_y1 + 22, rs.PAD_X + 42 + di * 26, win_y1 + 38), fill=dc)
    dw.text((rs.PAD_X + 116, win_y1 + 19), "AI PLAYBOOK  ·  @AIWITHAFTAB", font=rs._mono(18, bold=True), fill=rs.CYAN)
    dw.line([(rs.PAD_X + 2, win_y1 + 58), (WIDTH - rs.PAD_X - 2, win_y1 + 58)], fill=(*rs.CYAN, 110), width=2)

    # Individual animated card layers!
    items = rs._normalize_items(post)[:4]
    inner_top, inner_bot = win_y1 + 78, win_y2 - 22
    icons = ("shield", "code", "chart", "doc")
    row_h, gap, specs = rs._fit_big_rows(dw, items, rs.CW - 196, inner_top, inner_bot, gap=14)
    cards: List[Image.Image] = []
    cy = inner_top
    for i, (lbl, lns, fl, fd) in enumerate(specs):
        cl = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
        rs._draw_rounded_card(cl, (rs.PAD_X + 22, cy, WIDTH - rs.PAD_X - 22, cy + row_h), 20, (17, 29, 52, 255), (*rs.YELLOW, 205) if i == 0 else (*rs.CYAN, 140), 3 if i == 0 else 2)
        dc = ImageDraw.Draw(cl)
        bx, by = rs.PAD_X + 82, cy + row_h // 2
        dc.ellipse((bx - 38, by - 38, bx + 38, by + 38), fill=rs.WHITE)
        rs._draw_vector_icon(dc, icons[i % 4], bx, by, 38, rs.ROYAL)
        tx = rs.PAD_X + 142
        lh = fd.size + 8
        bh = (fl.size + 12 if lbl else 0) + len(lns) * lh
        ty = cy + (row_h - bh) // 2 - 2
        if lbl:
            dc.text((tx, ty), lbl.upper()[:26], font=fl, fill=rs.YELLOW if i == 0 else rs.CYAN)
            ty += fl.size + 12
        for ln in lns:
            dc.text((tx, ty), ln, font=fd, fill=rs.WHITE)
            ty += lh
        cards.append(cl)
        cy += row_h + gap

    # CTA pill layer
    cta = rs._short_cta(str(post.get("cta", "")), max_chars=30, fallback=f"FOLLOW {handle.upper()}").rstrip("->").strip()
    cta_box = (rs.PAD_X, 1176, WIDTH - rs.PAD_X, 1252)
    cta_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    f_cta = rs._fit(dw, cta, rs._archivo, 28, 18, rs.CW - 90)
    rs._pill_cta(cta_layer, cta_box, cta, f_cta, (255, 255, 255, 255), rs.ROYAL)
    dc_f = ImageDraw.Draw(cta_layer)
    tw_h, _ = rs._text_size(dc_f, cta, f_cta)
    bar_txt = "LEARN   ·   BUILD   ·   PROTECT   ·   GROW"
    bw_t, _ = rs._text_size(dc_f, bar_txt, rs._mono(21, bold=True))
    dc_f.text(((WIDTH - bw_t) // 2, 1280), bar_txt, font=rs._mono(21, bold=True), fill=rs.WHITE)

    return {
        "bg": bg, "glow_a": glow_a, "glow_b": glow_b, "portrait": portrait,
        "veil": veil, "header": header, "headline": headline, "window": window,
        "cards": cards, "cta": cta_layer, "cta_box": cta_box,
        "arrow_xy": (rs.PAD_X + (rs.CW + tw_h) // 2 + 16, 1214),
        "arrow_rgb": rs.ROYAL, "accent_rgb": rs.CYAN,
    }


def _render_motion_emerald_layers(post: dict, handle: str) -> dict:
    """Pre-render layers for Emerald Studio Light Motion Post (mustard shirt + laptop fade)."""
    bg = rs._vertical_gradient(WIDTH, HEIGHT, (246, 251, 248), (226, 242, 234))
    glow_a = rs._soft_glow(WIDTH, HEIGHT, 780, 320, 460, (245, 200, 72, 76))
    glow_b = rs._soft_glow(WIDTH, HEIGHT, 200, 1080, 400, (16, 185, 129, 58))

    portrait = None
    if rs.MUSTARD_LAPTOP.exists():
        raw_p = rs._load_cutout(rs.MUSTARD_LAPTOP, dark_theme=False)
        portrait = rs._apply_fade_blend(
            Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0)),
            raw_p, pos_x=418, pos_y=130, target_h=640,
            fade_left=0.24, fade_bottom=0.30, fade_top=0.0, opacity=0.94,
            tint_rgb=(235, 248, 242), tint_strength=0.05,
        )

    vx = np.linspace(0.86, 0.0, 560, dtype=np.float32)[None, :]
    va = np.clip(vx * np.ones((HEIGHT, 1), dtype=np.float32) * 255.0, 0, 255).astype(np.uint8)
    veil = Image.fromarray(np.concatenate([np.full((HEIGHT, 560, 3), (244, 250, 247), dtype=np.uint8), va[:, :, None]], axis=2), mode="RGBA")

    header = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    rs._draw_brand_lockup(header, rs.PAD_X, 44, handle=handle, dark=False, sub_override=rs.EXPERTISE_SHORT, ring_rgb=rs.EMERALD)

    headline = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    d = ImageDraw.Draw(headline)
    t1 = str(post.get("title", "")).strip().title()
    t2 = str(post.get("highlight", "")).strip().title()
    for acr in ("Ai ", "Json", "Rag", "Roi", "Faq", "Sme", "Api", "Pdf"):
        t1 = t1.replace(acr, acr.upper())
        t2 = t2.replace(acr, acr.upper())
    if t1.endswith(" Ai"):
        t1 = t1[:-3] + " AI"
    if t2.endswith(" Ai"):
        t2 = t2[:-3] + " AI"

    f_t1 = rs._fit(d, t1, rs._archivo, 66, 40, 440)
    y = 142
    for ln in rs._wrap(d, t1, f_t1, 440)[:2]:
        d.text((rs.PAD_X, y), ln, font=f_t1, fill=rs.INK_DARK)
        y += f_t1.size + 4
    f_t2 = rs._fit(d, t2, rs._archivo, 62, 38, 440)
    for ln in rs._wrap(d, t2, f_t2, 440)[:2]:
        d.text((rs.PAD_X, y), ln, font=f_t2, fill=rs.EMERALD)
        y += f_t2.size + 6
    y += 12
    tag = "Practical Skills. Honest Path."
    f_tag = rs._inter(23, "Bold")
    tw_tag, _ = rs._text_size(d, tag, f_tag)
    d.rounded_rectangle((rs.PAD_X, y, rs.PAD_X + tw_tag + 40, y + 48), radius=24, fill=rs.EMERALD)
    d.text((rs.PAD_X + 20, y + 10), tag, font=f_tag, fill=rs.WHITE)
    y += 66
    for ln in rs._wrap(d, str(post.get("subtitle", "")).strip(), rs._inter(27, "SemiBold"), 415)[:4]:
        d.text((rs.PAD_X, y), ln, font=rs._inter(27, "SemiBold"), fill=rs.SLATE)
        y += 35

    items = rs._normalize_items(post)[:4]
    area_top, area_bot = max(y + 24, 628), 1142
    row_h, gap, specs = rs._fit_big_rows(d, items, rs.CW - 134, area_top, area_bot, gap=16)
    cards: List[Image.Image] = []
    cy = area_top
    for i, (lbl, lns, fl, fd) in enumerate(specs):
        cl = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
        rs._draw_rounded_card(cl, (rs.PAD_X, cy, WIDTH - rs.PAD_X, cy + row_h), 22, (255, 255, 255, 248), (*rs.EMERALD, 255) if i == 0 else (*rs.EMERALD_BORDER, 255), 3)
        dc = ImageDraw.Draw(cl)
        chip_sz = 64
        cx0, cy0 = rs.PAD_X + 24, cy + (row_h - chip_sz) // 2
        dc.rounded_rectangle((cx0, cy0, cx0 + chip_sz, cy0 + chip_sz), radius=16, fill=rs.EMERALD if i == 0 else rs.INK_DARK)
        ns = f"0{i+1}"
        nw, nh = rs._text_size(dc, ns, rs._mono(27, bold=True))
        dc.text((cx0 + (chip_sz - nw) // 2, cy0 + (chip_sz - nh) // 2 - 2), ns, font=rs._mono(27, bold=True), fill=rs.YELLOW if i == 0 else rs.WHITE)
        tx = cx0 + chip_sz + 24
        lh = fd.size + 8
        bh = (fl.size + 12 if lbl else 0) + len(lns) * lh
        ty = cy + (row_h - bh) // 2 - 2
        if lbl:
            dc.text((tx, ty), lbl.upper()[:28], font=fl, fill=rs.EMERALD if i == 0 else rs.INK_DARK)
            ty += fl.size + 12
        for ln in lns:
            dc.text((tx, ty), ln, font=fd, fill=rs.INK_DARK)
            ty += lh
        cards.append(cl)
        cy += row_h + gap

    cta_y = 1168
    cta = rs._short_cta(str(post.get("cta", "")), max_chars=26, fallback="DM 'ROADMAP'")
    cta_box = (rs.PAD_X, cta_y, 600, cta_y + 72)
    cta_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    dc = ImageDraw.Draw(cta_layer)
    f_cta = rs._fit(dc, cta, rs._archivo, 28, 18, 430)
    dc.rounded_rectangle(cta_box, radius=36, fill=rs.EMERALD)
    tw_c, th_c = rs._text_size(dc, cta, f_cta)
    dc.text((rs.PAD_X + (484 - tw_c) // 2, cta_y + (72 - th_c) // 2 - 2), cta, font=f_cta, fill=rs.WHITE)
    dc.ellipse((536, cta_y + 8, 592, cta_y + 64), fill=rs.YELLOW)
    dc.rectangle((0, 1262, WIDTH, HEIGHT), fill=rs.EMERALD_DEEP)
    foot = f"{handle}   |   AI Guardrails · AI Income · Automation · 2027"
    fw, _ = rs._text_size(dc, foot, rs._mono(21, bold=True))
    dc.text(((WIDTH - fw) // 2, 1294), foot, font=rs._mono(21, bold=True), fill=rs.WHITE)

    return {
        "bg": bg, "glow_a": glow_a, "glow_b": glow_b, "portrait": portrait,
        "veil": veil, "header": header, "headline": headline, "window": None,
        "cards": cards, "cta": cta_layer, "cta_box": cta_box,
        "arrow_xy": (552, cta_y + 36), "arrow_rgb": rs.EMERALD_DEEP, "accent_rgb": rs.EMERALD,
    }


def render_motion_post_mp4(
    post: dict,
    output_path: pathlib.Path,
    theme: str = "electric_blue_hud",
    handle: str = "@aiwithaftab",
) -> Tuple[pathlib.Path, float]:
    """Render a sleek 6.0s looping 1080x1350 (4:5) silent motion post MP4 for FB & IG."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    layers = _render_motion_emerald_layers(post, handle) if "emerald" in theme else _render_motion_hud_layers(post, handle)
    cta_h = layers["cta_box"][3] - layers["cta_box"][1]
    shimmer = _make_shimmer_strip(160, cta_h, angle_w=110, peak_alpha=95)

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{WIDTH}x{HEIGHT}", "-pix_fmt", "rgb24", "-r", str(FPS),
        "-i", "-",
        # Tiny silent stereo track ensures universal Meta FB/IG Graph API video compatibility
        "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
        "-t", str(DURATION_SEC),
        "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "64k",
        "-movflags", "+faststart",
        str(output_path),
    ]
    log_file = tempfile.NamedTemporaryFile(suffix=".log", delete=False)
    log_path = pathlib.Path(log_file.name)
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=log_file)
    assert proc.stdin is not None

    try:
        for f_idx in range(TOTAL_FRAMES):
            t = f_idx / FPS
            phase = (t / DURATION_SEC) * 2.0 * math.pi

            frame = layers["bg"].copy()
            # Gently drifting ambient glows
            ga_x = int(math.sin(phase) * 26)
            ga_y = int(math.cos(phase) * 18)
            frame.alpha_composite(layers["glow_a"], (ga_x, ga_y))
            frame.alpha_composite(layers["glow_b"], (-ga_x, -ga_y))

            # Gentle portrait breathing float (smooth loop!)
            if layers["portrait"] is not None:
                p_alpha = _ease_out_cubic(t / 0.55)
                py_float = int(math.sin(phase) * 7)
                _paste_fade(frame, layers["portrait"], 0, py_float, p_alpha)

            frame.alpha_composite(layers["veil"])
            frame.alpha_composite(layers["header"])

            # Kinetic headline slide-up
            hp = _ease_out_cubic(t / 0.65)
            _paste_fade(frame, layers["headline"], 0, int((1.0 - hp) * 28), hp)

            # Optional dark HUD window frame
            if layers["window"] is not None:
                wp = _ease_out_cubic((t - 0.15) / 0.45)
                _paste_fade(frame, layers["window"], 0, int((1.0 - wp) * 22), wp)

            # Staggered kinetic card entrances
            for ci, card in enumerate(layers["cards"]):
                cp = _ease_out_cubic((t - (0.30 + ci * 0.16)) / 0.48)
                _paste_fade(frame, card, int((1.0 - cp) * -36), 0, cp)

            # CTA pill + sleek shimmer sweep (runs twice cleanly across 6.0s!)
            ctap = _ease_out_cubic((t - 0.72) / 0.42)
            _paste_fade(frame, layers["cta"], 0, int((1.0 - ctap) * 18), ctap)
            if t >= 1.1:
                sweep_prog = ((t - 1.1) % 2.4) / 1.15
                if 0.0 <= sweep_prog <= 1.0:
                    _apply_pill_shimmer(frame, layers["cta_box"], sweep_prog, shimmer)

            # Gently pulsing vector arrow on CTA pill
            d = ImageDraw.Draw(frame)
            if ctap > 0.5:
                pulse_x = int(math.sin(phase * 2.0) * 4)
                ax, ay = layers["arrow_xy"][0] + pulse_x, layers["arrow_xy"][1]
                col = layers["arrow_rgb"]
                d.line([(ax, ay), (ax + 18, ay)], fill=col, width=4)
                d.line([(ax + 10, ay - 8), (ax + 19, ay), (ax + 10, ay + 8)], fill=col, width=4)

            # Subtle sleek top loop progress bar (4px)
            bar_w = int(WIDTH * (f_idx / max(1, TOTAL_FRAMES - 1)))
            if bar_w > 0:
                d.rectangle((0, 0, bar_w, 5), fill=layers["accent_rgb"])

            proc.stdin.write(frame.convert("RGB").tobytes())
    finally:
        proc.stdin.close()
        ret = proc.wait()
        log_file.close()
        stderr = log_path.read_text(encoding="utf-8", errors="replace") if log_path.exists() else ""
        log_path.unlink(missing_ok=True)
        if ret != 0:
            raise RuntimeError(f"FFmpeg motion post failed ({ret}): {stderr[-500:]}")

    print(f"[motion_post] Rendered {output_path.name} ({DURATION_SEC:.1f}s, {output_path.stat().st_size // 1024} KB, theme={theme})")
    return output_path, DURATION_SEC
