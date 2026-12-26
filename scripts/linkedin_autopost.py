"""
Dedicated Executive LinkedIn Autopost Orchestrator for Aftab Hussain (@aiwithaftab).

Completely isolated from the FB/IG pipeline:
  - State file:      state/linkedin_history.json
  - Previews/output: docs/linkedin/
  - Cadence:         2-3 prime executive posts/day (default 3 -> 09:30, 14:30, 19:30 PKT)
  - Guardrail:       120-minute minimum gap between live posts to protect LinkedIn reach

Usage:
  python scripts/linkedin_autopost.py --validate
  python scripts/linkedin_autopost.py --dry-run --count 3
  python scripts/linkedin_autopost.py --dry-run --count 3 --no-ai
  python scripts/linkedin_autopost.py --publish-next
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import pathlib
import sys
from typing import List, Tuple
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from linkedin_content_bank import (  # noqa: E402
    EXECUTIVE_CONTENT_BANK,
    LINKEDIN_PILLARS,
    get_pillar_balanced_bank,
    validate_linkedin_post,
)
from linkedin_generator import generate_executive_post  # noqa: E402
from linkedin_publisher import publish_post  # noqa: E402
from linkedin_renderer import render_linkedin_card  # noqa: E402
from news_fetcher import fetch_latest_ai_news  # noqa: E402

STATE_DIR = ROOT / "state"
HISTORY_FILE = STATE_DIR / "linkedin_history.json"
LINKEDIN_DOCS_DIR = ROOT / "docs" / "linkedin"
INDEX_HTML = LINKEDIN_DOCS_DIR / "index.html"

# Prime executive daily schedule: EVERY DAY = EXACTLY 2 IMAGE POSTS + 1 TEXT POST
# Majority topic: AI_GUARDRAILS (7 of 12 slots = ~58%), while keeping ALL 5 saved topics rotating!
# Tuple: (pillar, live_card_style, allow_rss_news)
DAY_SCHEDULES: List[List[Tuple[str, str, bool]]] = [
    # Day 0: 2x AI_GUARDRAILS + CONSULTING_POSITIONING
    [
        ("AI_GUARDRAILS", "saas_framework", True),           # Slot 1 (09:30 AM PKT) — IMAGE #1
        ("AI_GUARDRAILS", "text_only", False),               # Slot 2 (02:30 PM PKT) — TEXT POST
        ("CONSULTING_POSITIONING", "portrait_brief", False), # Slot 3 (07:30 PM PKT) — IMAGE #2
    ],
    # Day 1: 2x AI_GUARDRAILS + MODEL_GUIDANCE
    [
        ("MODEL_GUIDANCE", "model_comparison", True),        # Slot 1 (09:30 AM PKT) — IMAGE #1 (3-col table)
        ("AI_GUARDRAILS", "text_only", False),               # Slot 2 (02:30 PM PKT) — TEXT POST
        ("AI_GUARDRAILS", "portrait_brief", False),          # Slot 3 (07:30 PM PKT) — IMAGE #2
    ],
    # Day 2: 2x AI_GUARDRAILS + BUILD_FOR_BUSINESS
    [
        ("BUILD_FOR_BUSINESS", "saas_framework", False),     # Slot 1 (09:30 AM PKT) — IMAGE #1
        ("AI_GUARDRAILS", "text_only", True),                # Slot 2 (02:30 PM PKT) — TEXT POST
        ("AI_GUARDRAILS", "portrait_brief", False),          # Slot 3 (07:30 PM PKT) — IMAGE #2
    ],
    # Day 3: 1x AI_GUARDRAILS (comparison table) + AUTOMATION_GUIDE + PERSONAL_BRAND
    [
        ("AI_GUARDRAILS", "model_comparison", False),        # Slot 1 (09:30 AM PKT) — IMAGE #1 (3-col table)
        ("AUTOMATION_GUIDE", "text_only", False),            # Slot 2 (02:30 PM PKT) — TEXT POST
        ("PERSONAL_BRAND", "portrait_brief", False),         # Slot 3 (07:30 PM PKT) — IMAGE #2
    ],
]

MIN_SPACING_MINUTES = 120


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


def _minutes_since_last_post(history: dict, now: dt.datetime) -> float:
    posted = history.get("posted", [])
    if not posted:
        return 9999.0
    last_ts = posted[-1].get("published_at", "")
    if not last_ts:
        return 9999.0
    try:
        last_dt = dt.datetime.fromisoformat(last_ts)
        if last_dt.tzinfo is None:
            last_dt = last_dt.replace(tzinfo=now.tzinfo)
        return (now - last_dt).total_seconds() / 60.0
    except Exception:
        return 9999.0


def _pick_slot_spec(date_str: str, slot_index: int) -> Tuple[str, str, bool]:
    try:
        day_ord = dt.date.fromisoformat(date_str).toordinal()
    except ValueError:
        day_ord = 0
    schedule = DAY_SCHEDULES[day_ord % len(DAY_SCHEDULES)]
    return schedule[slot_index % len(schedule)]


def _pick_post_from_bank(history: dict, pillar: str, preferred_style: str) -> dict:
    bank = get_pillar_balanced_bank()
    cursor = int(history.get("bank_cursor", 0))
    # For model_comparison cards, prefer bank entries with true 3-column comparison rows
    if preferred_style == "model_comparison":
        for offset in range(len(bank)):
            cand = bank[(cursor + offset) % len(bank)]
            has_triples = all(isinstance(x, (list, tuple)) and len(x) >= 3 for x in cand.get("items", []))
            if cand["pillar"] == pillar and has_triples:
                chosen = cand.copy()
                chosen["card_style"] = preferred_style
                chosen["source"] = "content_bank"
                history["bank_cursor"] = (cursor + offset + 1) % len(bank)
                return chosen
        for offset in range(len(bank)):
            cand = bank[(cursor + offset) % len(bank)]
            has_triples = all(isinstance(x, (list, tuple)) and len(x) >= 3 for x in cand.get("items", []))
            if has_triples:
                chosen = cand.copy()
                chosen["card_style"] = preferred_style
                chosen["source"] = "content_bank"
                history["bank_cursor"] = (cursor + offset + 1) % len(bank)
                return chosen
    # First try matching pillar starting from cursor so topics stay balanced and fresh
    for offset in range(len(bank)):
        cand = bank[(cursor + offset) % len(bank)]
        if cand["pillar"] == pillar:
            chosen = cand.copy()
            chosen["card_style"] = preferred_style
            chosen["source"] = "content_bank"
            history["bank_cursor"] = (cursor + offset + 1) % len(bank)
            return chosen
    chosen = bank[cursor % len(bank)].copy()
    chosen["card_style"] = preferred_style
    chosen["source"] = "content_bank"
    history["bank_cursor"] = (cursor + 1) % len(bank)
    return chosen


def _build_next_post(
    history: dict,
    date_str: str,
    slot_index: int,
    allow_ai: bool = True,
    force_visual: bool = False,
) -> dict:
    pillar, card_style, allow_rss = _pick_slot_spec(date_str, slot_index)
    if force_visual and card_style == "text_only":
        card_style = ("saas_framework", "model_comparison", "portrait_brief")[slot_index % 3]

    news_article = None
    if allow_ai and allow_rss:
        used_urls = set(history.get("news_urls", []))
        news_article = fetch_latest_ai_news(used_urls)

    if allow_ai:
        live = generate_executive_post(pillar, card_style, slot_index, date_str, news_article=news_article)
        if live:
            if news_article and news_article.get("link"):
                history.setdefault("news_urls", []).append(news_article["link"])
                history["news_urls"] = history["news_urls"][-100:]
            return live

    return _pick_post_from_bank(history, pillar, card_style)


def _format_preview_text(post: dict) -> str:
    hashtags = LINKEDIN_PILLARS[post["pillar"]]["hashtags"]
    return f"{post['post_text'].strip()}\n\n{hashtags}"


def _build_gallery_html(date_str: str, items: List[dict], handle: str) -> None:
    cards_html = []
    for item in items:
        pillar_lbl = html.escape(LINKEDIN_PILLARS[item["pillar"]]["label"])
        accent = LINKEDIN_PILLARS[item["pillar"]]["accent"]
        style = html.escape(item.get("card_style", "text_only"))
        status = html.escape(item.get("status", "DRY-RUN"))
        source = html.escape(item.get("source", "content_bank"))
        title = html.escape(f"{item['title']} — {item['highlight']}")
        text_preview = html.escape(item["full_text"])
        slot = item["slot"]

        rel_img = item.get("rel_image", "")
        if rel_img:
            media_block = f'<img src="{html.escape(rel_img)}" alt="{title}" loading="lazy" />'
        else:
            media_block = '<div class="text-only-badge">NATIVE TEXT-FIRST THOUGHT LEADERSHIP POST (no image attached)</div>'

        cards_html.append(
            f"""
        <article class="card" style="border-top: 4px solid {accent};">
          <div class="meta">
            <span class="pill" style="color:{accent};border-color:{accent};">{pillar_lbl}</span>
            <span class="slot">SLOT {slot:02d} · {style} · {status}</span>
          </div>
          {media_block}
          <h3>{title}</h3>
          <div class="src">source: {source} · {len(item['full_text'])} chars</div>
          <pre class="body">{text_preview}</pre>
        </article>"""
        )

    page = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <title>Aftab Hussain ({html.escape(handle)}) — Executive LinkedIn Preview ({html.escape(date_str)})</title>
  <style>
    body {{
      margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: #0b1220; color: #f8fafc; padding: 32px 20px 64px;
    }}
    header {{ max-width: 1280px; margin: 0 auto 28px; border-bottom: 1px solid #24324b; padding-bottom: 18px; }}
    h1 {{ margin: 0; font-size: 24px; letter-spacing: 0.2px; }}
    .gold {{ color: #d9a441; }}
    .sub {{ color: #9fb0c8; font-size: 13px; margin-top: 6px; }}
    .grid {{ max-width: 1280px; margin: 0 auto; display: grid; grid-template-columns: repeat(auto-fill, minmax(360px, 1fr)); gap: 24px; }}
    .card {{ background: #131e32; border: 1px solid #283a56; border-radius: 10px; padding: 16px; display: flex; flex-direction: column; gap: 12px; }}
    .meta {{ display: flex; justify-content: space-between; align-items: center; gap: 8px; font-size: 11px; flex-wrap: wrap; }}
    .pill {{ border: 1px solid; padding: 3px 8px; border-radius: 4px; font-weight: 700; background: #0f172a; }}
    .slot {{ color: #9fb0c8; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }}
    img {{ width: 100%; height: auto; display: block; border-radius: 6px; border: 1px solid #283a56; }}
    .text-only-badge {{ background: #0f172a; border: 1px dashed #3b82f6; color: #bfdbfe; padding: 36px 20px; text-align: center; border-radius: 6px; font-size: 12px; font-weight: 600; }}
    h3 {{ margin: 0; font-size: 15px; color: #f8fafc; }}
    .src {{ font-size: 11px; color: #8da2be; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }}
    .body {{ white-space: pre-wrap; font-family: inherit; font-size: 13px; line-height: 1.5; color: #d8e1ed; margin: 0; background: #0b1220; border: 1px solid #223049; border-radius: 6px; padding: 12px; max-height: 260px; overflow: auto; }}
  </style>
</head>
<body>
  <header>
    <h1><span class="gold">Aftab Hussain</span> — Executive LinkedIn Automation ({html.escape(handle)})</h1>
    <div class="sub">Batch Date: {html.escape(date_str)} · {len(items)} posts · $0/month stack (Official LinkedIn Posts API + GitHub Actions)</div>
  </header>
  <main class="grid">
    {"".join(cards_html)}
  </main>
</body>
</html>
"""
    LINKEDIN_DOCS_DIR.mkdir(parents=True, exist_ok=True)
    INDEX_HTML.write_text(page, encoding="utf-8")


def cmd_validate() -> None:
    print(f"Validating {len(EXECUTIVE_CONTENT_BANK)} handcrafted executive LinkedIn posts...")
    failures = 0
    for post in EXECUTIVE_CONTENT_BANK:
        errs = validate_linkedin_post(post)
        if errs:
            failures += 1
            print(f"  [FAIL] {post.get('id')}: {' | '.join(errs)}")
        else:
            print(f"  [OK]   {post['id']} ({post['pillar']} / {post['card_style']} / items={len(post['items'])})")
    if failures:
        sys.exit(1)
    print(f"\nAll {len(EXECUTIVE_CONTENT_BANK)} posts passed every quality gate.")


def cmd_dry_run(count: int, allow_ai: bool) -> None:
    now = _now_local()
    date_str = now.strftime("%Y-%m-%d")
    handle = os.getenv("BRAND_HANDLE", "@aiwithaftab").strip() or "@aiwithaftab"
    history = _load_history()
    temp_history = json.loads(json.dumps(history))

    day_dir = LINKEDIN_DOCS_DIR / date_str
    day_dir.mkdir(parents=True, exist_ok=True)

    # Mirror the real daily mix in dry-run: AI_GUARDRAILS majority + images & text-only
    dry_run_plan = (
        ("AI_GUARDRAILS", "saas_framework"),
        ("AI_GUARDRAILS", "text_only"),
        ("AI_GUARDRAILS", "portrait_brief"),
        ("AI_GUARDRAILS", "model_comparison"),
    )
    items_out: List[dict] = []

    for i in range(count):
        slot = i + 1
        pillar, card_style = dry_run_plan[i % len(dry_run_plan)]

        post = None
        if allow_ai:
            news_article = None
            if pillar == "MODEL_GUIDANCE":
                news_article = fetch_latest_ai_news(set(temp_history.get("news_urls", [])))
            post = generate_executive_post(pillar, card_style, i, date_str, news_article=news_article)
            if post and news_article and news_article.get("link"):
                temp_history.setdefault("news_urls", []).append(news_article["link"])

        if not post:
            post = _pick_post_from_bank(temp_history, pillar, card_style)

        errs = validate_linkedin_post(post)
        if errs:
            raise RuntimeError(f"Dry-run post {post.get('id')} failed validation: {' | '.join(errs)}")

        rel_image = ""
        if card_style != "text_only":
            filename = f"li_slot_{slot:02d}_{card_style}.jpg"
            out_img = day_dir / filename
            render_linkedin_card(post, out_img, slot_num=slot, total_slots=count, handle=handle)
            rel_image = f"{date_str}/{filename}"

        hashtags = LINKEDIN_PILLARS[post["pillar"]]["hashtags"]
        full_text = f"{post['post_text'].strip()}\n\n{hashtags}"
        items_out.append({
            "slot": slot,
            "id": post["id"],
            "pillar": post["pillar"],
            "card_style": card_style,
            "title": post["title"],
            "highlight": post["highlight"],
            "rel_image": rel_image,
            "full_text": full_text,
            "source": post.get("source", "content_bank"),
            "status": "DRY-RUN",
            "validated": True,
        })
        label_out = pathlib.Path(rel_image).name if rel_image else "TEXT_ONLY"
        print(f"[linkedin-dry-run] {slot:02d}/{count:02d} -> {label_out} | {post['pillar']} | {post['source']} | VALID")

    manifest_path = day_dir / "manifest.json"
    manifest_path.write_text(json.dumps(items_out, indent=2, ensure_ascii=False), encoding="utf-8")
    _build_gallery_html(date_str, items_out, handle)
    print(f"\n[linkedin-dry-run] Done! Gallery: {INDEX_HTML}")
    print(f"[linkedin-dry-run] Manifest: {manifest_path}")


def cmd_publish_next() -> None:
    now = _now_local()
    date_str = now.strftime("%Y-%m-%d")
    posts_per_day = int(os.getenv("LINKEDIN_POSTS_PER_DAY", "3"))
    handle = os.getenv("BRAND_HANDLE", "@aiwithaftab").strip() or "@aiwithaftab"
    token = os.getenv("LINKEDIN_ACCESS_TOKEN", "").strip()
    person_urn = os.getenv("LINKEDIN_PERSON_URN", "").strip()

    if not token or not person_urn:
        raise RuntimeError(
            "Missing required GitHub Secrets: LINKEDIN_ACCESS_TOKEN and LINKEDIN_PERSON_URN. "
            "Follow Step 1-5 in LINKEDIN_STRATEGY.md (never paste tokens in chat)."
        )

    history = _load_history()
    posted_today = _today_posted_count(history, date_str)
    if posted_today >= posts_per_day:
        print(f"[linkedin] Daily target already reached ({posted_today}/{posts_per_day}) for {date_str}. Skipping.")
        return

    elapsed = _minutes_since_last_post(history, now)
    if elapsed < MIN_SPACING_MINUTES:
        print(f"[linkedin] Guardrail active: only {elapsed:.0f} min since last post (min {MIN_SPACING_MINUTES} min). Skipping.")
        return

    slot = posted_today + 1
    post = _build_next_post(history, date_str, posted_today, allow_ai=True, force_visual=False)
    errs = validate_linkedin_post(post)
    if errs:
        raise RuntimeError(f"Generated post failed validation: {' | '.join(errs)}")

    card_style = post.get("card_style", "text_only")
    image_path = None
    rel_image = ""
    if card_style != "text_only":
        day_dir = LINKEDIN_DOCS_DIR / date_str
        day_dir.mkdir(parents=True, exist_ok=True)
        filename = f"li_slot_{slot:02d}_{post['id']}.jpg"
        image_path = day_dir / filename
        render_linkedin_card(post, image_path, slot_num=slot, total_slots=posts_per_day, handle=handle)
        rel_image = f"{date_str}/{filename}"

    hashtags = LINKEDIN_PILLARS[post["pillar"]]["hashtags"]
    alt_text = f"{post['title']} - {post['highlight']}. {post['subtitle']}" if image_path else None
    result = publish_post(
        access_token=token,
        person_urn=person_urn,
        body_text=post["post_text"],
        hashtags_line=hashtags,
        image_path=image_path,
        alt_text=alt_text,
    )

    record = {
        "date": date_str,
        "slot": slot,
        "id": post["id"],
        "pillar": post["pillar"],
        "card_style": card_style,
        "title": post["title"],
        "highlight": post["highlight"],
        "rel_image": rel_image,
        "full_text": _format_preview_text(post),
        "post_urn": result.get("post_urn", ""),
        "image_urn": result.get("image_urn", ""),
        "api_version": result.get("api_version", ""),
        "source": post.get("source", "content_bank"),
        "status": "LIVE",
        "published_at": now.isoformat(),
    }
    history.setdefault("posted", []).append(record)
    history["posted"] = history["posted"][-200:]
    _save_history(history)

    latest = list(reversed(history["posted"][-30:]))
    _build_gallery_html(date_str, latest, handle)
    print(f"[linkedin] LIVE slot {slot:02d}/{posts_per_day:02d} -> post_urn={record['post_urn']} ({card_style} / {post['pillar']})")


def main() -> None:
    _load_dotenv()
    parser = argparse.ArgumentParser(description="100% Free Executive LinkedIn Autoposter for @aiwithaftab")
    parser.add_argument("--validate", action="store_true", help="Run quality validation on the entire content bank")
    parser.add_argument("--dry-run", action="store_true", help="Generate preview posts + 1080x1350 cards + HTML gallery")
    parser.add_argument("--count", type=int, default=3, help="Number of preview posts for --dry-run")
    parser.add_argument("--no-ai", action="store_true", help="Use handcrafted executive bank only during --dry-run")
    parser.add_argument("--publish-next", action="store_true", help="Publish next scheduled LinkedIn post via official API")
    args = parser.parse_args()

    if args.validate:
        cmd_validate()
    elif args.dry_run:
        cmd_dry_run(count=max(1, min(args.count, 10)), allow_ai=not args.no_ai)
    elif args.publish_next:
        cmd_publish_next()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
