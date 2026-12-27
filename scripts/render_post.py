"""
Flagship 4-Theme + 4 Approved Fade-Photo Slots + News Card dispatcher (1080x1350 sRGB JPEG) for @aiwithaftab.
Shows Aftab's 4 real transparent portraits faded into their matching theme on 4 slots/day (1 unique photo per theme):
  - electric_blue_hud_photo  -> Slot 01 (polo arms crossed)
  - dark_gold_executive_hero -> Slot 02 (dark navy kurta & watch)
  - isometric_emerald_photo  -> Slot 05 (mustard shirt at laptop)
  - royal_blue_tech_photo    -> Slot 09 (black kurta, hands folded)
All other 6 image slots use full-width, big-font, tight-spacing cards in the exact same 4 themes (3D hoodie retired!).
"""

from __future__ import annotations

import pathlib

from render_styles import (  # noqa: F401
    render_breaking_news_card,
    render_dark_gold_executive,
    render_dark_gold_executive_hero,
    render_electric_blue_hud,
    render_electric_blue_hud_photo,
    render_isometric_emerald_light,
    render_isometric_emerald_photo,
    render_royal_blue_tech,
    render_royal_blue_tech_photo,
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
    if style == "royal_blue_tech_photo":
        return render_royal_blue_tech_photo(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    if style == "isometric_emerald_photo":
        return render_isometric_emerald_photo(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    if style == "electric_blue_hud_photo":
        return render_electric_blue_hud_photo(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    if style in ("dark_gold_executive", "founder_portrait"):
        return render_dark_gold_executive(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    if style in ("royal_blue_tech", "dark_grid_tech", "pastel_mascot", "avatar_3d_royal_blue_hero", "avatar_3d_royal_blue"):
        return render_royal_blue_tech(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    if style in ("isometric_emerald_light", "split_editorial"):
        return render_isometric_emerald_light(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    if style == "breaking_news_text":
        return render_breaking_news_card(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    return render_electric_blue_hud(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
