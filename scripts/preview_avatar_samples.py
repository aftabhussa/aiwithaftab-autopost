"""
Generate 4 approval sample cards showcasing Aftab's 4 newly uploaded RGBA avatars
merged seamlessly into the locked 1080x1080+ STYLE_GUIDE.md obsidian design with
smooth shoulder/side/bottom fades and cyan + warm gold rim glows.

Does NOT modify live scheduled rendering until Aftab approves the samples.
Outputs under: docs/linkedin/samples_avatars/
"""

from __future__ import annotations

import pathlib
import sys
from typing import Tuple

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import linkedin_renderer as lr  # noqa: E402
from linkedin_content_bank import EXECUTIVE_CONTENT_BANK  # noqa: E402

AVATAR_DIR = ROOT / "assets" / "avatars"
OUT_DIR = ROOT / "docs" / "linkedin" / "samples_avatars"


def _prep_avatar_merged(
    avatar_path: pathlib.Path,
    target_h: int,
    crop_bottom_ratio: float = 1.0,
    side_fade_ratio: float = 0.22,
    bottom_start_ratio: float = 0.58,
    brightness: float = 0.94,
    contrast: float = 1.06,
    warm_cool_tint: Tuple[int, int, int] | None = None,
) -> Image.Image:
    """
    Load an RGBA avatar, optionally crop lower torso so face stays prominent,
    apply gentle dark-canvas harmonization + smooth side & lower fade into obsidian.
    """
    src = Image.open(avatar_path).convert("RGBA")
    if crop_bottom_ratio < 1.0:
        src = src.crop((0, 0, src.width, int(src.height * crop_bottom_ratio)))

    scale = target_h / max(src.height, 1)
    tw = int(src.width * scale)
    resized = src.resize((tw, target_h), Image.Resampling.LANCZOS)

    # Harmonize slightly with #050507 obsidian so subject never looks harshly pasted
    alpha = resized.getchannel("A")
    rgb = resized.convert("RGB")
    rgb = ImageEnhance.Brightness(rgb).enhance(brightness)
    rgb = ImageEnhance.Contrast(rgb).enhance(contrast)
    rgb = ImageEnhance.Color(rgb).enhance(0.94)
    harmonized = rgb.convert("RGBA")

    # Gentle bottom obsidian mist gradient on RGB (only darkens lower fade zone smoothly)
    mist = Image.new("RGBA", (tw, target_h), (0, 0, 0, 0))
    md = ImageDraw.Draw(mist)
    mist_start = int(target_h * max(0.35, bottom_start_ratio - 0.14))
    for y in range(mist_start, target_h):
        t = (y - mist_start) / max(target_h - mist_start, 1)
        # Soft obsidian shade ramps smoothly to blend garment right into #050507
        md.line([(0, y), (tw, y)], fill=(5, 5, 7, int(155 * (t ** 1.6))))
    harmonized = Image.alpha_composite(harmonized, mist)

    # Optional subtle cyan/gold ambient wash along edges for cinematic cohesion
    if warm_cool_tint:
        tint_layer = Image.new("RGBA", (tw, target_h), (*warm_cool_tint, 18))
        harmonized = Image.alpha_composite(harmonized, tint_layer)

    # Smooth alpha mask: soft fade on left & right shoulders + deep bottom fade
    fade_x = Image.new("L", (tw, target_h), 255)
    fx = ImageDraw.Draw(fade_x)
    sf = int(tw * side_fade_ratio)
    for x in range(sf):
        t = (x / max(sf, 1)) ** 1.5
        val = int(255 * t)
        fx.line([(x, 0), (x, target_h)], fill=val)
        fx.line([(tw - 1 - x, 0), (tw - 1 - x, target_h)], fill=val)

    fade_y = Image.new("L", (tw, target_h), 255)
    fy = ImageDraw.Draw(fade_y)
    bs = int(target_h * bottom_start_ratio)
    for y in range(bs, target_h):
        t = (y - bs) / max(target_h - bs, 1)
        val = int(255 * (1.0 - (t ** 1.25)))
        fy.line([(0, y), (tw, y)], fill=val)

    combined = ImageChops.multiply(alpha, ImageChops.multiply(fade_x, fade_y))
    harmonized.putalpha(combined)
    return harmonized


def _get_post(post_id: str) -> dict:
    for p in EXECUTIVE_CONTENT_BANK:
        if p["id"] == post_id:
            return p.copy()
    raise KeyError(post_id)


def _render_with_custom_avatar(
    post: dict,
    out_path: pathlib.Path,
    avatar_file: str,
    card_style: str,
    crop_bottom_ratio: float,
    side_fade_ratio: float,
    bottom_start_ratio: float,
    hero_h_override: int | None = None,
    right_margin: int = 12,
    brightness: float = 0.94,
) -> pathlib.Path:
    """Temporarily swap lr._load_hero_cutout to preview each avatar cleanly."""
    av_path = AVATAR_DIR / avatar_file
    post["card_style"] = card_style

    orig_loader = lr._load_hero_cutout
    orig_composite = lr._composite_header_portrait

    def _custom_loader(target_h: int = 420, side_fade_ratio: float = 0.22, bottom_start_ratio: float = 0.65) -> Image.Image:
        return _prep_avatar_merged(
            av_path,
            target_h=hero_h_override or target_h,
            crop_bottom_ratio=crop_bottom_ratio,
            side_fade_ratio=0.16 if card_style == "portrait_brief" else 0.22,
            bottom_start_ratio=0.60,
            brightness=brightness,
        )

    def _custom_composite(canvas: Image.Image, target_h: int = 264, right_margin: int = 18, top_y: int = 8) -> Image.Image:
        w, h = canvas.size
        use_h = hero_h_override or target_h
        hero = _prep_avatar_merged(
            av_path,
            target_h=use_h,
            crop_bottom_ratio=crop_bottom_ratio,
            side_fade_ratio=0.18,
            bottom_start_ratio=0.58,
            brightness=brightness,
        )
        hero_x = w - 12 - hero.width
        cx = hero_x + hero.width // 2
        rim_cyan = lr._radial_glow_layer(w, h, cx - int(hero.width * 0.20), top_y + int(use_h * 0.42), int(use_h * 0.52), (*lr.RIM_CYAN, 74))
        rim_gold = lr._radial_glow_layer(w, h, cx + int(hero.width * 0.24), top_y + int(use_h * 0.46), int(use_h * 0.48), (*lr.RIM_GOLD, 62))
        canvas = Image.alpha_composite(canvas, rim_cyan)
        canvas = Image.alpha_composite(canvas, rim_gold)
        canvas.alpha_composite(hero, (hero_x, top_y))
        return canvas

    try:
        lr._load_hero_cutout = _custom_loader
        lr._composite_header_portrait = _custom_composite
        # Call renderer directly
        if card_style == "portrait_brief":
            # For full-fade lower chest pill harmony, keep exact 420px hero scale
            return lr.render_portrait_brief(post, out_path)
        elif card_style == "saas_framework":
            return lr.render_saas_framework(post, out_path)
        else:
            return lr.render_model_comparison(post, out_path)
    finally:
        lr._load_hero_cutout = orig_loader
        lr._composite_header_portrait = orig_composite


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    samples = [
        (
            "sample_01_kurta_standing.jpg",
            "li_guard_02",
            "aftab_avatar_01_kurta_standing.png",
            "portrait_brief",
            0.58, 0.18, 0.62, 420, 0.96,
        ),
        (
            "sample_02_laptop_notes.jpg",
            "li_guard_01",
            "aftab_avatar_02_laptop_notes.png",
            "saas_framework",
            0.94, 0.20, 0.58, 290, 0.90,
        ),
        (
            "sample_03_polo_thinking.jpg",
            "li_guard_04",
            "aftab_avatar_03_polo_thinking.png",
            "model_comparison",
            0.70, 0.20, 0.60, 290, 0.93,
        ),
        (
            "sample_04_kurta_confident.jpg",
            "li_guard_06",
            "aftab_avatar_04_kurta_confident.png",
            "portrait_brief",
            0.96, 0.18, 0.60, 420, 0.96,
        ),
    ]
    for fname, pid, av, style, crop_b, sf, bs, hh, br in samples:
        p = _get_post(pid)
        out = _render_with_custom_avatar(
            p, OUT_DIR / fname, av, style, crop_b, sf, bs, hero_h_override=hh, brightness=br
        )
        im = Image.open(out)
        print(f"Rendered {out.name}: {im.size} ({out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
