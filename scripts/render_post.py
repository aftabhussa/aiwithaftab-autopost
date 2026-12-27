"""
Approved 4-Style + News Card 1080x1350 (4:5 sRGB JPEG) dispatcher for @aiwithaftab:
  1. "dark_gold_executive"     -> Obsidian charcoal-navy + brushed gold + real Aftab cutout
  2. "avatar_3d_royal_blue"    -> Deep royal-blue + 3D Aftab blue-hoodie avatar + 2x2 glowing grid
  3. "isometric_emerald_light" -> Clean white/emerald studio + 3D climbing Aftab avatar
  4. "electric_blue_hud"       -> Vivid electric-blue + Aftab portrait + sharp vector phone HUD
  5. "breaking_news_text"      -> Clean white editorial AI News Brief (circular headshot on white)
"""

from __future__ import annotations

import pathlib

from render_styles import (  # noqa: F401
    render_avatar_3d_royal_blue,
    render_breaking_news_card,
    render_dark_gold_executive,
    render_electric_blue_hud,
    render_isometric_emerald_light,
)


def render_post_jpeg(
    post: dict,
    output_path: pathlib.Path,
    slot_num: int = 1,
    total_slots: int = 15,
    handle: str = "@aiwithaftab",
) -> pathlib.Path:
    """Dispatch each slot to its approved flagship visual style and save RGB JPEG."""
    style = post.get("style", "electric_blue_hud")
    if style in ("dark_gold_executive", "founder_portrait"):
        return render_dark_gold_executive(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    if style in ("avatar_3d_royal_blue", "dark_grid_tech", "pastel_mascot"):
        return render_avatar_3d_royal_blue(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    if style in ("isometric_emerald_light", "split_editorial"):
        return render_isometric_emerald_light(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    if style == "breaking_news_text":
        return render_breaking_news_card(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    return render_electric_blue_hud(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
