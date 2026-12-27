"""
Flagship 4-Theme + 2 Hero-Avatar + News Card dispatcher (1080x1350 sRGB JPEG) for @aiwithaftab.
Avatar appears on ONLY 2 daily hero slots (exact saved user portraits — NEVER generates new ones!):
  - dark_gold_executive_hero  -> Exact arms-crossed dark-suit portrait
  - avatar_3d_royal_blue_hero -> Exact 3D blue-hoodie avatar
All other image slots use full-width, big-font, tight-spacing cards in the exact same 4 themes.
"""

from __future__ import annotations

import pathlib

from render_styles import (  # noqa: F401
    render_avatar_3d_royal_blue_hero,
    render_breaking_news_card,
    render_dark_gold_executive,
    render_dark_gold_executive_hero,
    render_electric_blue_hud,
    render_isometric_emerald_light,
    render_royal_blue_tech,
)


def render_post_jpeg(
    post: dict,
    output_path: pathlib.Path,
    slot_num: int = 1,
    total_slots: int = 15,
    handle: str = "@aiwithaftab",
) -> pathlib.Path:
    """Dispatch each slot to its matching flagship visual theme."""
    style = post.get("style", "electric_blue_hud")
    if style == "dark_gold_executive_hero":
        return render_dark_gold_executive_hero(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    if style in ("avatar_3d_royal_blue_hero", "avatar_3d_royal_blue"):
        return render_avatar_3d_royal_blue_hero(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    if style in ("dark_gold_executive", "founder_portrait"):
        return render_dark_gold_executive(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    if style in ("royal_blue_tech", "dark_grid_tech", "pastel_mascot"):
        return render_royal_blue_tech(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    if style in ("isometric_emerald_light", "split_editorial"):
        return render_isometric_emerald_light(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    if style == "breaking_news_text":
        return render_breaking_news_card(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    return render_electric_blue_hud(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
