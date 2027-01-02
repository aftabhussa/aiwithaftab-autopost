"""
Dedicated Executive LinkedIn Autopost Orchestrator for Aftab Hussain (@aiwithaftab).

Completely isolated from the FB/IG pipeline:
  - State file:      state/linkedin_history.json
  - Previews/output: docs/linkedin/
  - Cadence:         1 high-impact post/day (default 1 -> 18:30 PKT / 13:30 UTC global overlap)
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

# Option A — 1 high-impact post/day (4 Image Designs + 3 Text-Only posts/week)
# Maximizes reach per post (zero feed cannibalization) + 30-day duplicate block +
# zero outbound links inside post bodies + zero '.md' auto-linking.
#
#   Mon (0): Text-Only     — DEEP_STACK      (LangGraph / MCP / LangSmith / myth-busting)
#   Tue (1): Image Design  — ENG_GUARDRAILS  (saas_framework — architecture / guardrails)
#   Wed (2): Image Design  — LOCAL_BIZ_ROI   (portrait_brief — HVAC / plumbing / roofing + 1 soft CTA)
#   Thu (3): Text-Only     — WEEKLY_OFFER    (calm "How I Can Help" availability summary)
#   Fri (4): Image Design  — ENG_GUARDRAILS  (model_comparison — 3-col matrix card)
#   Sat (5): Text-Only     — PERSONAL_BRAND  (Build-in-Public / honest practitioner lesson)
#   Sun (6): Image Design  — LOCAL_BIZ_ROI   (portrait_brief — dental / med spa / B2B ops + 1 soft CTA)
WEEKLY_PLAN: List[Tuple[str, str]] = [
    ("DEEP_STACK", "text_only"),             # Mon
    ("ENG_GUARDRAILS", "saas_framework"),    # Tue
    ("LOCAL_BIZ_ROI", "portrait_brief"),     # Wed
    ("WEEKLY_OFFER", "text_only"),           # Thu
    ("ENG_GUARDRAILS", "model_comparison"),  # Fri
    ("PERSONAL_BRAND", "text_only"),         # Sat
    ("LOCAL_BIZ_ROI", "portrait_brief"),     # Sun
]

SLOT1_ENG_TOPICS: List[Tuple[str, str]] = [
    ("Why legacy AgentExecutor is dead and middleware hooks replaced scattered guardrails (pre-model, tool, and post-model hooks)", "saas_framework"),
    ("Why single-model agents burn budget: smart routing by task complexity (fast/cheap vs balanced vs reasoning model)", "model_comparison"),
    ("Indirect Prompt Injection in PDFs, emails, and scraped pages + middleware defense", "saas_framework"),
    ("Deterministic Code vs AI: the 70% code / 20% agent / 10% human approval split", "model_comparison"),
    ("Pydantic Schema Validation and typed tool-call guardrails before execution", "saas_framework"),
    ("Middleware Hooks: input stripping, output checks, retry limits, and fallbacks", "saas_framework"),
    ("LangSmith Evals and Tracing: catching silent regressions before shipping changes", "model_comparison"),
    ("Direct Prompt Injection defense beyond useless keyword blocklists", "saas_framework"),
]

SLOT2_LOCAL_BIZ_TOPICS: List[Tuple[str, str]] = [
    ("HVAC — Speed-to-Lead under 60 seconds for after-hours AC or heating repair requests (match headline & copy to same service!)", "portrait_brief"),
    ("Dental clinics — Preventing double-bookings and manual patient intake copy-paste", "portrait_brief"),
    ("Plumbing — Emergency leak escalation routing straight to on-call tech while filtering spam", "portrait_brief"),
    ("Roofing — Stopping fake or guessed pricing quotes with human-in-the-loop approvals", "portrait_brief"),
    ("Med spas — Missed calls converted into structured intake and front-desk review", "portrait_brief"),
    ("B2B operations — Turning messy PDF/email document intake into clean CRM checklists", "portrait_brief"),
]

SLOT3_DEEP_STACK_TOPICS: List[str] = [
    "LangChain State of Agent Engineering report: ~89% (nearly 90%) of teams trace agents, yet only 52% run offline evaluations (traces -> datasets -> repeated experiments -> code vs LLM-as-a-Judge)",
    "Why legacy AgentExecutor is dead and middleware hooks replaced scattered guardrails in production agents",
    "Why single-model agents burn budget: smart routing by task complexity (deterministic router + cheap fast model + reasoning escalation)",
    "LangChain create_agent vs LangGraph stateful graphs vs Deep Agents (AGENTS and SKILL markdown specs — do NOT write .md!)",
    "Production Loop: LangSmith Traces -> Datasets -> Repeated Experiments -> Code vs LLM-as-a-Judge",
    "Tool Safety: MCP read/write separation, least-privilege RBAC, and cost/loop circuit breakers",
    "Architecture Myth-Busting: why you do not need 5 autonomous agents when a router works",
    "Architecture Myth-Busting: never use an LLM for math, dates, or strict billing rules",
    "Architecture Myth-Busting: why keyword blocks fail against indirect prompt injection",
]

PERSONAL_BRAND_TOPICS: List[str] = [
    "Build in public: sharing one concrete failure mode beats polished AI hype posts",
    "Why boring engineering judgment outlasts every new model release",
    "What changes when you design automations for real customers instead of demos",
    "Plain English beats buzzwords: how technical founders earn buyer trust on LinkedIn",
]

DAY_SCHEDULES: List[List[Tuple[str, str, bool]]] = [
    [(p, s, False)] for p, s in WEEKLY_PLAN
]

# One-off pinned queue dates (guarantees requested bonus posts publish on exact matching slots)
PINNED_DATE_POST_IDS: dict[str, str] = {
    "2027-01-01": "li_bonus_03",  # Fri (model_comparison): Smart model routing by task complexity
    "2027-01-04": "li_bonus_01",  # Mon (text_only): ~89% trace vs 52% evaluate (LangChain report)
    "2027-01-05": "li_bonus_02",  # Tue (saas_framework): Why AgentExecutor is dead + middleware hooks
}

WEEKLY_OFFER_WEEKDAY = 3  # Thursday (Monday=0 ... Sunday=6) — 1 calm availability post/week
MIN_SPACING_MINUTES = 720  # 12h guard prevents accidental double-posts on the same day
DUPLICATE_COOLDOWN_DAYS = 30  # Hard 30-day block against reusing any content-bank post ID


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


def _pick_slot_spec(date_str: str, slot_index: int) -> Tuple[str, str, bool, str]:
    try:
        d_obj = dt.date.fromisoformat(date_str)
        day_ord = d_obj.toordinal()
        weekday = d_obj.weekday()
        week_num = day_ord // 7
    except ValueError:
        day_ord = 0
        weekday = 0
        week_num = 0

    # Option A (1 post/day): rotate cleanly through the 7-day weekly mix.
    # If slot_index > 0 (e.g. --dry-run --count 3), offset forward by day cleanly.
    eff_weekday = (weekday + slot_index) % 7
    pillar, style = WEEKLY_PLAN[eff_weekday]

    if pillar == "DEEP_STACK":
        return (pillar, style, False, SLOT3_DEEP_STACK_TOPICS[(week_num + 1) % len(SLOT3_DEEP_STACK_TOPICS)])
    if pillar == "ENG_GUARDRAILS":
        matching = [t for t, st in SLOT1_ENG_TOPICS if st == style] or [t for t, _ in SLOT1_ENG_TOPICS]
        return (pillar, style, False, matching[week_num % len(matching)])
    if pillar == "LOCAL_BIZ_ROI":
        # Wed & Sun get distinct niches automatically (even/odd index offset)
        offset = 0 if eff_weekday == 2 else 1
        topic, _ = SLOT2_LOCAL_BIZ_TOPICS[(week_num * 2 + offset) % len(SLOT2_LOCAL_BIZ_TOPICS)]
        return (pillar, style, False, topic)
    if pillar == "WEEKLY_OFFER":
        return (
            pillar,
            style,
            False,
            "Weekly calm summary: AI guardrails audits, local service speed-to-lead/intake workflows, and custom LangGraph/MCP builds",
        )
    return (pillar, style, False, PERSONAL_BRAND_TOPICS[week_num % len(PERSONAL_BRAND_TOPICS)])


def _recent_posted_ids(history: dict, date_str: str, cooldown_days: int = DUPLICATE_COOLDOWN_DAYS) -> set:
    try:
        ref = dt.date.fromisoformat(date_str)
    except ValueError:
        return set()
    recent: set = set()
    for it in history.get("posted", []):
        p_date = str(it.get("date", ""))
        pid = str(it.get("id", "")).strip()
        if not pid or not p_date:
            continue
        try:
            age = (ref - dt.date.fromisoformat(p_date)).days
        except ValueError:
            continue
        if 0 <= age < cooldown_days:
            recent.add(pid)
    return recent


def _recent_topics(history: dict, limit: int = 8) -> List[str]:
    items = history.get("posted", [])[-limit:]
    out: List[str] = []
    for it in items:
        t = f"{it.get('title', '')} - {it.get('highlight', '')}".strip(" -")
        if t:
            out.append(t)
    return out


def _pick_post_from_bank(history: dict, pillar: str, preferred_style: str, date_str: str = "") -> dict:
    bank = get_pillar_balanced_bank()
    cursor = int(history.get("bank_cursor", 0))
    blocked_ids = _recent_posted_ids(history, date_str) if date_str else set()

    # Prefer items matching the target layout shape (triples for tables, pairs for card stacks)
    def _matches_shape(cand: dict, style: str) -> bool:
        items = cand.get("items", [])
        if not items:
            return False
        has_triples = all(isinstance(x, (list, tuple)) and len(x) >= 3 for x in items)
        return has_triples if style == "model_comparison" else (not has_triples)

    def _select(require_pillar: bool, require_shape: bool, respect_cooldown: bool):
        for offset in range(len(bank)):
            cand = bank[(cursor + offset) % len(bank)]
            if respect_cooldown and cand["id"] in blocked_ids:
                continue
            if require_pillar and cand["pillar"] != pillar:
                continue
            if require_shape and not _matches_shape(cand, preferred_style):
                continue
            return offset, cand
        return None

    # Try strictest match first, relaxing only if exhausted (hard 30-day cooldown takes top priority!)
    pick = (
        _select(True, True, True)
        or _select(True, False, True)
        or _select(False, True, True)
        or _select(False, False, True)
        or _select(True, True, False)
        or _select(True, False, False)
        or _select(False, False, False)
    )
    offset, cand = pick  # type: ignore[misc]
    chosen = cand.copy()
    chosen["card_style"] = preferred_style
    chosen["source"] = "content_bank"
    history["bank_cursor"] = (cursor + offset + 1) % len(bank)
    return chosen


def _build_next_post(
    history: dict,
    date_str: str,
    slot_index: int,
    allow_ai: bool = True,
    force_visual: bool = False,
) -> dict:
    # Honor explicit pinned bonus-topic dates first (exact verified copy & matching card style)
    pinned_id = PINNED_DATE_POST_IDS.get(date_str)
    if pinned_id and slot_index == 0:
        for cand in EXECUTIVE_CONTENT_BANK:
            if cand.get("id") == pinned_id:
                chosen = cand.copy()
                chosen["source"] = "pinned_schedule"
                return chosen

    pillar, card_style, allow_rss, focus_topic = _pick_slot_spec(date_str, slot_index)
    if force_visual and card_style == "text_only":
        card_style = ("saas_framework", "portrait_brief", "model_comparison")[slot_index % 3]

    news_article = None
    if allow_ai and allow_rss:
        used_urls = set(history.get("news_urls", []))
        news_article = fetch_latest_ai_news(used_urls)

    if allow_ai:
        live = generate_executive_post(
            pillar,
            card_style,
            slot_index,
            date_str,
            news_article=news_article,
            focus_topic=focus_topic,
            avoid_topics=_recent_topics(history),
        )
        if live:
            if news_article and news_article.get("link"):
                history.setdefault("news_urls", []).append(news_article["link"])
                history["news_urls"] = history["news_urls"][-100:]
            return live

    return _pick_post_from_bank(history, pillar, card_style, date_str=date_str)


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

    items_out: List[dict] = []

    for i in range(count):
        slot = i + 1
        pillar, card_style, allow_rss, focus_topic = _pick_slot_spec(date_str, i)

        post = None
        if allow_ai:
            news_article = None
            if allow_rss:
                news_article = fetch_latest_ai_news(set(temp_history.get("news_urls", [])))
            post = generate_executive_post(
                pillar,
                card_style,
                i,
                date_str,
                news_article=news_article,
                focus_topic=focus_topic,
                avoid_topics=_recent_topics(temp_history),
            )
            if post and news_article and news_article.get("link"):
                temp_history.setdefault("news_urls", []).append(news_article["link"])

        if not post:
            post = _pick_post_from_bank(temp_history, pillar, card_style, date_str=date_str)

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
    posts_per_day = int(os.getenv("LINKEDIN_POSTS_PER_DAY", "1"))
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
