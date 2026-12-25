"""
Multi-style 1080x1350 (4:5 sRGB JPEG) renderer for @aiwithaftab.
Supports 5 genuinely distinct visual styles rotated daily so the feed NEVER looks generic:
  1. "pastel_mascot"      -> Bright pastel graph-grid + 3D plush AI mascot + glossy 3D app tiles
  2. "founder_portrait"   -> Executive Royal-Blue & White card featuring Aftab's REAL headshot portrait
  3. "breaking_news_text" -> Clean editorial white-paper AI NEWS BRIEF card (for IG while FB posts native text!)
  4. "dark_grid_tech"     -> Obsidian #050507 grid + #F9DF50 highlighter-yellow + terminal card (newstyle DNA)
  5. "split_editorial"    -> Warm cream paper-grid (#F7F6F2) notebook card with #D96B43 coral accent
"""

from __future__ import annotations

import pathlib

from render_pastel import render_pastel_mascot  # noqa: F401
from render_styles import (  # noqa: F401
    render_breaking_news_card,
    render_dark_grid_tech,
    render_founder_portrait,
    render_modern_guide,
    render_split_editorial,
)


def render_post_jpeg(
    post: dict,
    output_path: pathlib.Path,
    slot_num: int = 1,
    total_slots: int = 15,
    handle: str = "@aiwithaftab",
) -> pathlib.Path:
    """Dispatch each slot to its assigned visual style and save RGB JPEG."""
    style = post.get("style", "modern_guide")
    if style == "founder_portrait":
        return render_founder_portrait(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    if style == "breaking_news_text":
        return render_breaking_news_card(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    if style == "dark_grid_tech":
        return render_dark_grid_tech(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    if style == "split_editorial":
        return render_split_editorial(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    if style == "pastel_mascot":
        return render_pastel_mascot(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
    return render_modern_guide(post, output_path, slot_num=slot_num, total_slots=total_slots, handle=handle)
