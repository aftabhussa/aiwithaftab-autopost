"""
Flagship Hiring Cyan+Gold & Electric-Blue HUD Dispatcher (1080x1350 sRGB JPEG) for @aiwithaftab.
Uses ONLY exact user-uploaded real portraits (NEVER generates any new avatar; 3D blue hoodie retired!):
  - hiring_cyan_gold_hero  -> Exact Hiring Post portrait (`assets/avatars/aftab_hiring_suit.png`)
  - electric_blue_hud_hero -> Exact smiling blazer+phone HUD portrait (`assets/avatars/aftab_hud_phone.png`)
  - hiring_cyan_gold / electric_blue_hud / dark_gold_executive / isometric_emerald_light -> No-avatar big-font cards
"""

from __future__ import annotations

import pathlib

from render_styles import (  # noqa: F401
    render_breaking_news_card,
    render_dark_gold_executive,
    render_dark_gold_executive_hero,
    render_electric_blue_hud,
    render_electric_blue_hud_hero,
    render_hiring_cyan_gold,
    render_hiring_cyan_gold_hero,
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
    style = post.get("style", "hiring_cyan_gold")
    if style == "hiring_cyan_gold_hero":
        return render_hiring_cyan_gold_hero(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    if style == "hiring_cyan_gold":
        return render_hiring_cyan_gold(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    if style == "electric_blue_hud_hero":
        return render_electric_blue_hud_hero(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    if style == "dark_gold_executive_hero":
        return render_dark_gold_executive_hero(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    if style in ("dark_gold_executive", "founder_portrait"):
        return render_dark_gold_executive(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    if style in ("royal_blue_tech", "dark_grid_tech", "pastel_mascot", "avatar_3d_royal_blue_hero", "avatar_3d_royal_blue"):
        return render_royal_blue_tech(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    if style in ("isometric_emerald_light", "split_editorial"):
        return render_isometric_emerald_light(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    if style == "breaking_news_text":
        return render_breaking_news_card(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    return render_electric_blue_hud(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
