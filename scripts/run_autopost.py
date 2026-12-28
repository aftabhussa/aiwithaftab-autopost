"""
Main automated daily posting orchestrator for @aiwithaftab (100% Free Stack).

Modes:
  1) Local dry-run preview (zero credentials needed!):
     python scripts/run_autopost.py --dry-run --count 15

  2) GitHub Actions Step A (render next slot image + save pending_post.json):
     python scripts/run_autopost.py --prepare-slot

  3) GitHub Actions Step C (wait for GitHub Pages HTTPS URL -> publish FB + IG -> update history):
     python scripts/run_autopost.py --publish-pending

  4) Single local live run (when PUBLIC_BASE_URL is already serving the image):
     python scripts/run_autopost.py --dry-run --count 1
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import pathlib
import re
import sys
from typing import Dict, List
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from ai_generator import (  # noqa: E402
    _is_too_similar_title,
    generate_live_post,
    generate_news_post,
    generate_urdu_reel_script,
)
from content_bank import PILLAR_META, PILLAR_ORDER, get_pillar_balanced_order  # noqa: E402
from meta_publisher import (  # noqa: E402
    post_facebook_comment,
    publish_facebook_photo,
    publish_facebook_text,
    publish_facebook_video,
    publish_instagram_photo,
    publish_instagram_reel,
    wait_for_public_image,
)
from news_fetcher import fetch_latest_ai_news  # noqa: E402
from reel_builder import render_urdu_reel_mp4  # noqa: E402
from render_post import render_post_jpeg  # noqa: E402

# HIGH-RETENTION 4-POST/DAY GROWTH SCHEDULE (Peak PKT hours: 11:23, 14:23, 18:23, 21:23):
#   - Cuts spammy 15/day hourly cadence that destroyed per-post reach (0-3 views/post)
#   - Prioritizes 15-30s Roman-Urdu/Urdu Reels (Meta insight: +166% format, +485% length!)
#   - STRICT CLONED VOICE GATE: When REQUIRE_CLONED_VOICE=true and assets/voice_queue/ is empty,
#     Reel slots gracefully swap to your approved real-photo fade cards (ZERO fake/stock voice!).
#   - Rotating unique hashtag pools (4-5 crisp tags/post — zero duplicate hashtag blocks!).
#   - External URLs stripped from FB captions & posted in the FIRST COMMENT automatically!
SLOT_SCHEDULE = [
    ("reel_urdu_tip",             "AI_CAREER_INCOME"),  # 01 · 11:23 PKT ★ 15-30s Cloned-Voice Reel #1 (fallback: electric_blue_hud_photo)
    ("dark_gold_executive_hero",  "AI_GUARDRAILS"),     # 02 · 14:23 PKT ★ Approved Navy Kurta & Watch fade
    ("isometric_emerald_photo",   "AI_CAREER_INCOME"),  # 03 · 18:23 PKT ★ Approved Mustard Shirt + Laptop fade
    ("reel_urdu_news",            "AI_GUARDRAILS"),     # 04 · 21:23 PKT ★ 15-30s Cloned-Voice Reel #2 (fallback: royal_blue_tech_photo)
]

REEL_FALLBACK_STYLES = {
    "reel_urdu_tip": "electric_blue_hud_photo",
    "reel_urdu_news": "royal_blue_tech_photo",
}

# 4-5 crisp rotating niche hashtags per pillar (prevents Meta duplicate-hashtag spam suppression!)
HASHTAG_POOLS: Dict[str, List[str]] = {
    "AI_GUARDRAILS": [
        "#AIGuardrails #AIAgents #AIwithAftab #TechPakistan",
        "#AISafety #ProductionAI #AIwithAftab #Automation",
        "#ResponsibleAI #LLMWorkflow #AIwithAftab #UrduTech",
        "#AIGovernance #BusinessAI #AIwithAftab #AIBuilder",
    ],
    "AI_CAREER_INCOME": [
        "#AISkills #Career2027 #AIwithAftab #PakistanTech",
        "#FreelanceWithAI #AIAutomation #AIwithAftab #FutureSkills",
        "#BuildWithAI #TechCareers #AIwithAftab #UrduAI",
        "#AIIncomePath #DigitalSkills #AIwithAftab #LearnAI",
    ],
    "AI_TOOLS": [
        "#AITools #Productivity #AIwithAftab #FreeAITools",
        "#AIWorkflow #TechTips #AIwithAftab #UrduTech",
    ],
    "AI_LEARNING": [
        "#LearnAI #PromptEngineering #AIwithAftab #StudentsPK",
        "#AIEducation #FutureOfWork #AIwithAftab #UrduAI",
    ],
    "AI_BUSINESS": [
        "#AIForBusiness #SMEAutomation #AIwithAftab #StartupPK",
        "#BusinessGrowth #WorkSmarter #AIwithAftab #AIAdvisor",
    ],
    "AI_AUTOMATION": [
        "#AIAutomation #NoCode #AIwithAftab #AIAgents",
        "#WorkflowAutomation #BuildWithAI #AIwithAftab #UrduTech",
    ],
}

DOCS_DIR = ROOT / "docs"
POSTS_DIR = DOCS_DIR / "posts"
STATE_DIR = ROOT / "state"
HISTORY_FILE = STATE_DIR / "history.json"
PENDING_FILE = STATE_DIR / "pending_post.json"
INDEX_HTML = DOCS_DIR / "index.html"
VOICE_QUEUE_DIR = ROOT / "assets" / "voice_queue"
AUDIO_EXTS = (".wav", ".mp3", ".m4a", ".ogg", ".flac")


def _pick_queued_voice(history: dict, date_str: str, slot: int) -> tuple[pathlib.Path | None, dict | None]:
    """Find next unused Colab/OmniVoice (or real recorded) voiceover in assets/voice_queue/."""
    if not VOICE_QUEUE_DIR.exists():
        return None, None
    used = set(history.get("used_voice_files", []))
    recent_reel_titles = [
        str(p.get("title", ""))
        for p in history.get("posted", [])[-40:]
        if p.get("layout") == "reel" or str(p.get("style", "")).startswith("reel_")
    ]
    candidates = sorted(
        p for p in VOICE_QUEUE_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in AUDIO_EXTS and p.name not in used
    )
    if not candidates:
        return None, None
    # Prefer exact date+slot match first, otherwise first unused non-duplicate file
    exact_prefix = f"{date_str}_slot_{slot:02d}"
    ordered = sorted(candidates, key=lambda p: (0 if p.stem.startswith(exact_prefix) else 1, p.name))
    for chosen in ordered:
        sidecar = chosen.with_suffix(".json")
        script_data = None
        if sidecar.exists():
            try:
                loaded = json.loads(sidecar.read_text(encoding="utf-8"))
                if isinstance(loaded, dict) and isinstance(loaded.get("scenes"), list) and len(loaded["scenes"]) >= 3:
                    script_data = loaded
            except Exception as exc:
                print(f"[voice_queue] Ignoring invalid script sidecar {sidecar.name}: {exc}")
        # Prevent re-posting the SAME Reel script/topic under a new filename!
        if script_data and not script_data.get("allow_repeat"):
            cand_title = str(script_data.get("title", "")).strip()
            if cand_title and _is_too_similar_title(cand_title, recent_reel_titles):
                print(
                    f"[voice_queue] SKIPPING duplicate Reel topic '{cand_title}' in {chosen.name} "
                    f"(already published recently! Set allow_repeat=true in JSON to override.)"
                )
                continue
        return chosen, script_data
    return None, None


def _load_dotenv() -> None:
    env_path = ROOT / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def _now_local() -> dt.datetime:
    tz_name = os.getenv("TIMEZONE", "Asia/Karachi").strip() or "Asia/Karachi"
    try:
        return dt.datetime.now(ZoneInfo(tz_name))
    except Exception:
        return dt.datetime.now(dt.timezone(dt.timedelta(hours=5)))


def _load_history() -> dict:
    if HISTORY_FILE.exists():
        try:
            data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
            data.setdefault("posted", [])
            data.setdefault("bank_cursor", 0)
            data.setdefault("news_urls", [])
            return data
        except json.JSONDecodeError:
            pass
    return {"posted": [], "bank_cursor": 0, "news_urls": []}


def _save_history(history: dict) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    HISTORY_FILE.write_text(json.dumps(history, indent=2, ensure_ascii=False), encoding="utf-8")


def _today_posted_count(history: dict, date_str: str) -> int:
    return sum(1 for item in history.get("posted", []) if item.get("date") == date_str)


def _clean_caption_spacing(text: str) -> str:
    """Collapse excessive blank lines and tighten consecutive numbered list items."""
    text = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    text = re.sub(r"\n{3,}", "\n\n", text)
    # Remove blank lines between consecutive numbered list items (1. ... \n\n 2. ...)
    prev = None
    while prev != text:
        prev = text
        text = re.sub(r"(?m)^(\d+[.)]\s+.*)\n{2,}(?=\d+[.)]\s+)", r"\1\n", text)
    return text


def _sanitize_handle_and_links(text: str, handle: str) -> str:
    """Force exact @aiwithaftab handle and strip raw URLs (posted in first FB comment)."""
    text = re.sub(r"@?ai_with_aftab\b", handle, text, flags=re.IGNORECASE)
    text = text.replace("@aiwithaftab", handle)
    text = re.sub(r"(?im)^(?:read more|source|link)\s*:\s*https?://\S+\s*$", "", text)
    text = re.sub(r"https?://\S+", "", text)
    return _clean_caption_spacing(text)


def _pick_hashtags(pillar: str, date_str: str, slot_index: int) -> str:
    pool = HASHTAG_POOLS.get(pillar) or [PILLAR_META[pillar]["hashtags"]]
    try:
        day_num = dt.date.fromisoformat(date_str).toordinal()
    except ValueError:
        day_num = 1
    return pool[(day_num + slot_index) % len(pool)]


def _format_caption(post: dict, handle: str, date_str: str = "", slot_index: int = 0) -> str:
    caption = _sanitize_handle_and_links(post["caption"].strip(), handle)
    tags = _pick_hashtags(post["pillar"], date_str, slot_index)
    return f"{caption}\n\n{tags}"


def _pick_next_post(history: dict, date_str: str, slot_index: int, allow_ai: bool = True, override_style: str | None = None) -> dict:
    style, pillar = SLOT_SCHEDULE[slot_index % len(SLOT_SCHEDULE)]
    if override_style:
        style = override_style

    # Live AI News slot (fetches REAL fresh RSS news — posts native TEXT on FB + News Card on IG!)
    if style == "breaking_news_text" and allow_ai:
        used_urls = set(history.get("news_urls", []))
        article = fetch_latest_ai_news(used_urls)
        if article:
            news_post = generate_news_post(article, slot_index, date_str, pillar=pillar)
            news_post["pillar"] = pillar
            history.setdefault("news_urls", []).append(article["link"])
            history["news_urls"] = history["news_urls"][-120:]
            return news_post
        # Fallback if RSS temporarily unreachable
        style = "dark_grid_tech"

    recent_titles = [str(x.get("title", "")) for x in history.get("posted", [])[-16:] if x.get("title")]

    if allow_ai:
        live = generate_live_post(pillar, slot_index, date_str, recent_titles=recent_titles)
        if live:
            live["style"] = style
            live["fb_mode"] = "photo"
            return live

    bank = get_pillar_balanced_order()
    cursor = int(history.get("bank_cursor", 0))
    chosen = None
    for offset in range(len(bank)):
        cand = bank[(cursor + offset) % len(bank)]
        if not _is_too_similar_title(str(cand.get("title", "")), recent_titles):
            chosen = cand.copy()
            history["bank_cursor"] = (cursor + offset + 1) % len(bank)
            break
    if chosen is None:
        chosen = bank[cursor % len(bank)].copy()
        history["bank_cursor"] = (cursor + 1) % len(bank)
    chosen["source"] = "content_bank"
    chosen["style"] = style
    chosen["fb_mode"] = "text" if style == "breaking_news_text" else "photo"
    if style == "breaking_news_text":
        chosen["news_source"] = "AI INSIGHT"
    return chosen


def _build_gallery_html(date_str: str, items: List[dict], handle: str) -> None:
    cards = []
    for item in items:
        rel_img = html.escape(item["rel_image"])
        pillar_lbl = html.escape(PILLAR_META[item["pillar"]]["label"])
        accent = PILLAR_META[item["pillar"]]["accent"]
        title = html.escape(f"{item['title']} — {item['highlight']}")
        caption = html.escape(item["full_caption"])
        status = html.escape(item.get("status", "PREVIEW"))
        slot = item["slot"]
        cards.append(
            f"""
        <article class="card" style="border-top: 4px solid {accent};">
          <div class="meta">
            <span class="pill" style="color:{accent};border-color:{accent};">{pillar_lbl}</span>
            <span class="slot">SLOT {slot:02d} · {status}</span>
          </div>
          <img src="{rel_img}" alt="{title}" loading="lazy" />
          <h3>{title}</h3>
          <pre class="cap">{caption}</pre>
        </article>"""
        )

    page = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <title>{html.escape(handle)} — Automated Daily Posts ({html.escape(date_str)})</title>
  <style>
    :root {{ color-scheme: dark; }}
    body {{
      margin: 0; font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      background: #050507; color: #f8f9fc; padding: 28px 20px 60px;
      background-image: linear-gradient(#1b1d2438 1px, transparent 1px),
                        linear-gradient(90deg, #1b1d2438 1px, transparent 1px);
      background-size: 48px 48px;
    }}
    header {{ max-width: 1320px; margin: 0 auto 28px; display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:12px; }}
    h1 {{ margin: 0; font-size: 26px; letter-spacing: .5px; }}
    .hl {{ background: #F9DF50; color: #050507; padding: 4px 10px; font-weight: 800; }}
    .sub {{ color: #a8b0c0; font-size: 13px; margin-top: 6px; }}
    .grid {{ max-width: 1320px; margin: 0 auto; display: grid; grid-template-columns: repeat(auto-fill, minmax(310px, 1fr)); gap: 22px; }}
    .card {{ background: #0e1016; border: 1px solid #242834; padding: 14px; display:flex; flex-direction:column; gap:10px; }}
    .meta {{ display:flex; justify-content:space-between; align-items:center; font-size: 11px; }}
    .pill {{ border: 1px solid; padding: 3px 8px; font-weight: 700; }}
    .slot {{ color: #a8b0c0; }}
    img {{ width: 100%; height: auto; display:block; border: 1px solid #1b1d24; }}
    h3 {{ margin: 4px 0 0; font-size: 14px; color: #F9DF50; }}
    .cap {{ white-space: pre-wrap; font-family: system-ui, sans-serif; font-size: 12px; line-height: 1.45; color: #cfd6e3; margin: 0; max-height: 180px; overflow:auto; }}
  </style>
</head>
<body>
  <header>
    <div>
      <h1><span class="hl">{html.escape(handle)}</span> Daily AI Autopost Gallery</h1>
      <div class="sub">Batch Date: {html.escape(date_str)} · {len(items)} posts · 100% Free Stack (Python + GitHub Pages + GitHub Actions + Meta Graph API)</div>
    </div>
  </header>
  <main class="grid">
    {"".join(cards)}
  </main>
</body>
</html>
"""
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    INDEX_HTML.write_text(page, encoding="utf-8")


def cmd_dry_run(count: int, allow_ai: bool) -> None:
    now = _now_local()
    date_str = now.strftime("%Y-%m-%d")
    handle = os.getenv("BRAND_HANDLE", "@aiwithaftab").strip() or "@aiwithaftab"
    history = _load_history()
    total_slots = max(count, int(os.getenv("POSTS_PER_DAY", "15")))

    day_dir = POSTS_DIR / date_str
    day_dir.mkdir(parents=True, exist_ok=True)

    rendered_items: List[dict] = []
    temp_history = json.loads(json.dumps(history))
    for i in range(count):
        slot = i + 1
        post = _pick_next_post(temp_history, date_str, i, allow_ai=allow_ai)
        filename = f"slot_{slot:02d}_{post['id']}.jpg"
        out_path = day_dir / filename
        render_post_jpeg(post, out_path, slot_num=slot, total_slots=total_slots, handle=handle)
        full_caption = _format_caption(post, handle)
        rendered_items.append(
            {
                "slot": slot,
                "id": post["id"],
                "pillar": post["pillar"],
                "layout": post["layout"],
                "style": post.get("style", "pastel_mascot"),
                "fb_mode": post.get("fb_mode", "photo"),
                "title": post["title"],
                "highlight": post["highlight"],
                "rel_image": f"posts/{date_str}/{filename}",
                "full_caption": full_caption,
                "status": "DRY-RUN",
                "source": post.get("source", "content_bank"),
            }
        )
        print(f"[dry-run] Rendered {slot:02d}/{count:02d}: {out_path.name} ({post['pillar']} / {post['layout']})")

    manifest = day_dir / "manifest.json"
    manifest.write_text(json.dumps(rendered_items, indent=2, ensure_ascii=False), encoding="utf-8")
    _build_gallery_html(date_str, rendered_items, handle)
    print(f"\n[dry-run] Done! Preview gallery: {INDEX_HTML}")
    print(f"[dry-run] Manifest JSON: {manifest}")


def cmd_prepare_slot() -> None:
    now = _now_local()
    date_str = now.strftime("%Y-%m-%d")
    posts_per_day = int(os.getenv("POSTS_PER_DAY", "4"))
    require_cloned = os.getenv("REQUIRE_CLONED_VOICE", "true").strip().lower() in ("1", "true", "yes")
    handle = os.getenv("BRAND_HANDLE", "@aiwithaftab").strip() or "@aiwithaftab"

    history = _load_history()
    posted_today = _today_posted_count(history, date_str)
    if posted_today >= posts_per_day:
        print(f"[prepare] Daily target reached ({posted_today}/{posts_per_day}) for {date_str}. Skipping.")
        if PENDING_FILE.exists():
            PENDING_FILE.unlink()
        return

    slot = posted_today + 1
    style, pillar = SLOT_SCHEDULE[posted_today % len(SLOT_SCHEDULE)]
    day_dir = POSTS_DIR / date_str
    day_dir.mkdir(parents=True, exist_ok=True)
    override_style: str | None = None

    # DAILY 15-30s ANIMATED URDU REEL (STRICT CLONED VOICE WHEN REQUIRE_CLONED_VOICE=true!)
    if style in ("reel_urdu_news", "reel_urdu_tip"):
        queued_voice, queued_script = _pick_queued_voice(history, date_str, slot)
        if queued_voice is None and require_cloned:
            override_style = REEL_FALLBACK_STYLES.get(style, "electric_blue_hud_photo")
            print(
                f"[voice_queue] EMPTY — REQUIRE_CLONED_VOICE=true prevents synthetic voice Reels! "
                f"Upload OmniVoice WAVs to assets/voice_queue/ for cloned-voice Reels. "
                f"Swapping slot {slot:02d} cleanly to approved fade-photo card: {override_style}."
            )
        else:
            used_voice_files = list(history.get("used_voice_files", []))
            if queued_voice is not None and queued_script is not None:
                script = queued_script
                script.setdefault("id", f"cloned_{date_str}_{slot:02d}")
                script.setdefault("source", f"voice_queue:{queued_voice.name}")
                print(f"[voice_queue] Using queued CLONED voice + script: {queued_voice.name}")
            else:
                article = None
                if style == "reel_urdu_news":
                    article = fetch_latest_ai_news(set(history.get("news_urls", [])))
                    if article:
                        history.setdefault("news_urls", []).append(article["link"])
                        history["news_urls"] = history["news_urls"][-120:]
                script = generate_urdu_reel_script(pillar, posted_today, date_str, news_article=article)
                if queued_voice is not None:
                    print(f"[voice_queue] Using queued CLONED voice with generated script: {queued_voice.name}")
            if queued_voice is not None:
                used_voice_files.append(queued_voice.name)
                used_voice_files = used_voice_files[-200:]
            filename = f"slot_{slot:02d}_{script['id']}.mp4"
            out_path = day_dir / filename
            _, duration = render_urdu_reel_mp4(script, out_path, handle=handle, voice_audio_path=queued_voice)
            clean_cap = _sanitize_handle_and_links(script["caption"].strip(), handle)
            tags = _pick_hashtags(pillar, date_str, posted_today)
            full_caption = f"{clean_cap}\n\n{tags} #UrduAI"
            pending = {
                "date": date_str,
                "slot": slot,
                "posts_per_day": posts_per_day,
                "id": script["id"],
                "pillar": pillar,
                "layout": "reel",
                "style": style,
                "media_type": "reel",
                "fb_mode": "video",
                "duration_sec": round(duration, 2),
                "news_url": script.get("news_url", ""),
                "title": script["title"],
                "highlight": script["highlight"],
                "rel_image": f"posts/{date_str}/{filename}",
                "full_caption": full_caption,
                "source": script.get("source", "live_ai_reel"),
                "next_bank_cursor": history["bank_cursor"],
                "news_urls": history.get("news_urls", []),
                "used_voice_files": used_voice_files,
                "prepared_at": now.isoformat(),
            }
            STATE_DIR.mkdir(parents=True, exist_ok=True)
            PENDING_FILE.write_text(json.dumps(pending, indent=2, ensure_ascii=False), encoding="utf-8")
            print(f"[prepare] Ready REEL slot {slot:02d}/{posts_per_day:02d}: {pending['rel_image']} ({duration:.1f}s / {script['source']})")
            return

    post = _pick_next_post(history, date_str, posted_today, allow_ai=True, override_style=override_style)
    filename = f"slot_{slot:02d}_{post['id']}.jpg"
    out_path = day_dir / filename
    render_post_jpeg(post, out_path, slot_num=slot, total_slots=posts_per_day, handle=handle)

    pending = {
        "date": date_str,
        "slot": slot,
        "posts_per_day": posts_per_day,
        "id": post["id"],
        "pillar": post["pillar"],
        "layout": post["layout"],
        "style": post.get("style", "pastel_mascot"),
        "fb_mode": post.get("fb_mode", "photo"),
        "news_url": post.get("news_url", ""),
        "title": post["title"],
        "highlight": post["highlight"],
        "rel_image": f"posts/{date_str}/{filename}",
        "full_caption": _format_caption(post, handle, date_str=date_str, slot_index=posted_today),
        "source": post.get("source", "content_bank"),
        "next_bank_cursor": history["bank_cursor"],
        "news_urls": history.get("news_urls", []),
        "prepared_at": now.isoformat(),
    }
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    PENDING_FILE.write_text(json.dumps(pending, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[prepare] Ready slot {slot:02d}/{posts_per_day:02d}: {pending['rel_image']} ({pending['style']} / fb={pending['fb_mode']} / {post['source']})")


def cmd_publish_pending() -> None:
    if not PENDING_FILE.exists():
        print("[publish] No pending_post.json found (likely daily quota already reached).")
        return

    pending = json.loads(PENDING_FILE.read_text(encoding="utf-8"))
    token = os.getenv("META_ACCESS_TOKEN", "").strip()
    fb_page_id = os.getenv("FB_PAGE_ID", "").strip()
    ig_user_id = os.getenv("IG_USER_ID", "").strip()
    base_url = os.getenv("PUBLIC_BASE_URL", "").strip().rstrip("/")
    handle = os.getenv("BRAND_HANDLE", "@aiwithaftab").strip() or "@aiwithaftab"

    if not (token and base_url and (fb_page_id or ig_user_id)):
        raise RuntimeError(
            "Missing required secrets: META_ACCESS_TOKEN, PUBLIC_BASE_URL, and FB_PAGE_ID/IG_USER_ID. "
            "See SETUP_FREE_GITHUB.md."
        )

    image_url = f"{base_url}/{pending['rel_image']}"
    if not wait_for_public_image(image_url):
        raise RuntimeError(f"Image did not become reachable via HTTPS in time: {image_url}")

    results: Dict[str, dict] = {}
    errors: List[str] = []

    is_reel = pending.get("media_type") == "reel"
    if fb_page_id:
        try:
            fb_cap = _sanitize_handle_and_links(pending["full_caption"], handle)
            if is_reel:
                results["facebook"] = publish_facebook_video(
                    fb_page_id, token, image_url, pending["title"], fb_cap
                )
                print(f"[publish] Facebook REEL/VIDEO OK -> {results['facebook']['post_id']}")
            elif pending.get("fb_mode") == "text":
                results["facebook"] = publish_facebook_text(fb_page_id, token, fb_cap)
                print(f"[publish] Facebook TEXT OK -> {results['facebook']['post_id']}")
            else:
                results["facebook"] = publish_facebook_photo(fb_page_id, token, image_url, fb_cap)
                print(f"[publish] Facebook OK -> {results['facebook']['post_id']}")
            # Put any source URL in the FIRST COMMENT so Facebook doesn't suppress post reach!
            news_url = str(pending.get("news_url", "")).strip()
            fb_post_id = str(results["facebook"].get("post_id", ""))
            if news_url and fb_post_id:
                cm = post_facebook_comment(fb_page_id, token, fb_post_id, f"Source: {news_url}")
                if cm:
                    print(f"[publish] Facebook first comment added with source URL on {fb_post_id}")
        except Exception as exc:
            errors.append(str(exc))
            print(f"[publish] ERROR {exc}")

    if ig_user_id:
        try:
            if is_reel:
                results["instagram"] = publish_instagram_reel(ig_user_id, token, image_url, pending["full_caption"])
                print(f"[publish] Instagram REEL OK -> {results['instagram']['post_id']}")
            else:
                results["instagram"] = publish_instagram_photo(ig_user_id, token, image_url, pending["full_caption"])
                print(f"[publish] Instagram OK -> {results['instagram']['post_id']}")
        except Exception as exc:
            errors.append(str(exc))
            print(f"[publish] ERROR {exc}")

    if not results:
        raise RuntimeError("Both platforms failed: " + " | ".join(errors))

    history = _load_history()
    history["bank_cursor"] = pending.get("next_bank_cursor", history.get("bank_cursor", 0))
    if pending.get("news_urls"):
        history["news_urls"] = pending["news_urls"][-120:]
    if pending.get("used_voice_files"):
        history["used_voice_files"] = pending["used_voice_files"][-200:]
    record = {
        "date": pending["date"],
        "slot": pending["slot"],
        "id": pending["id"],
        "pillar": pending["pillar"],
        "layout": pending["layout"],
        "style": pending.get("style", "pastel_mascot"),
        "fb_mode": pending.get("fb_mode", "photo"),
        "news_url": pending.get("news_url", ""),
        "title": pending["title"],
        "highlight": pending["highlight"],
        "rel_image": pending["rel_image"],
        "image_url": image_url,
        "full_caption": pending["full_caption"],
        "results": {k: v.get("post_id") for k, v in results.items()},
        "errors": errors,
        "status": "LIVE" if not errors else "PARTIAL",
        "published_at": _now_local().isoformat(),
    }
    history.setdefault("posted", []).append(record)
    # Keep last 200 entries so history.json stays tiny
    history["posted"] = history["posted"][-200:]
    _save_history(history)
    PENDING_FILE.unlink(missing_ok=True)

    # Refresh public gallery with latest 30 live posts
    latest = list(reversed(history["posted"][-30:]))
    _build_gallery_html(pending["date"], latest, handle)
    if errors:
        raise RuntimeError("Published with partial errors: " + " | ".join(errors))


def main() -> None:
    _load_dotenv()
    parser = argparse.ArgumentParser(description="100% Free FB+IG Daily Autoposter for @aiwithaftab")
    parser.add_argument("--dry-run", action="store_true", help="Render sample posts + HTML gallery locally (no API needed)")
    parser.add_argument("--count", type=int, default=15, help="Number of posts to render in --dry-run")
    parser.add_argument("--no-ai", action="store_true", help="Force built-in content bank during --dry-run")
    parser.add_argument("--prepare-slot", action="store_true", help="Render next daily slot JPEG/MP4 for GitHub Pages")
    parser.add_argument("--publish-pending", action="store_true", help="Publish pending slot to FB + IG via Meta Graph API")
    parser.add_argument("--test-reel", action="store_true", help="Render one sample 30-50s Urdu voiceover animated Reel locally")
    parser.add_argument("--voice-file", type=str, default="", help="Optional WAV/MP3/M4A voiceover file (OmniVoice cloned or recorded) for --test-reel")
    parser.add_argument("--script-file", type=str, default="", help="Optional JSON Reel script sidecar for --test-reel")
    args = parser.parse_args()

    if args.test_reel:
        now = _now_local()
        date_str = now.strftime("%Y-%m-%d")
        handle = os.getenv("BRAND_HANDLE", "@aiwithaftab").strip() or "@aiwithaftab"
        if args.script_file:
            script = json.loads(pathlib.Path(args.script_file).read_text(encoding="utf-8"))
            script.setdefault("source", f"script_file:{pathlib.Path(args.script_file).name}")
        else:
            script = generate_urdu_reel_script("AI_AUTOMATION", 10, date_str, news_article=None)
        voice_path = pathlib.Path(args.voice_file) if args.voice_file else None
        out = POSTS_DIR / date_str / "sample_pro_urdu_reel.mp4"
        mp4, dur = render_urdu_reel_mp4(script, out, handle=handle, voice_audio_path=voice_path)
        print(f"[test-reel] Rendered {mp4} | topic={script.get('topic')} | duration={dur:.2f}s | size={mp4.stat().st_size // 1024} KB | source={script['source']}")
    elif args.dry_run:
        cmd_dry_run(count=args.count, allow_ai=not args.no_ai)
    elif args.prepare_slot:
        cmd_prepare_slot()
    elif args.publish_pending:
        cmd_publish_pending()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
