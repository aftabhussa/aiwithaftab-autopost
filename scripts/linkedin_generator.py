"""
Live AI Executive LinkedIn Post Generator for Aftab Hussain (@aiwithaftab).

Reuses the existing free-tier GEMINI_API_KEY (and optional GROQ_API_KEY backup) + free RSS news
fetcher (`scripts/news_fetcher.py`). Never calls paid APIs.

Every generated post is strictly validated against:
  - Banned AI cliches ('game-changer', 'revolutionize', 'unlock the power', 'delve', etc.)
  - Suspicious unverified revenue/client claims
  - Strict count-match integrity (e.g. '3-step playbook' MUST have exactly 3 items)
  - Raw markdown '**' artifacts
  - LinkedIn length bounds & ASCII image field cleanliness
"""

from __future__ import annotations

import json
import os
import re
from typing import Optional

import requests

from linkedin_content_bank import (
    BANNED_CLICHES,
    LINKEDIN_PILLARS,
    fix_mismatched_counts,
    to_ascii_clean,
    validate_linkedin_post,
)

PILLAR_GUIDANCE = {
    "BUILD_FOR_BUSINESS": (
        "Show how Aftab architects reliable AI workflows for real businesses: "
        "input triggers, structured JSON outputs, deterministic validation, fallback routing, "
        "ROI-first decisions. Zero fake revenue claims or invented client names."
    ),
    "AUTOMATION_GUIDE": (
        "Deliver a crisp, practical playbook for SMEs, agencies, or e-commerce operators: "
        "what to automate first, data privacy rules, human-in-the-loop guardrails, or team SOPs."
    ),
    "MODEL_GUIDANCE": (
        "Give sharp executive guidance on choosing AI models (ChatGPT vs Claude vs Gemini vs "
        "Perplexity vs local/open-weight models), evaluation habits, reliability tradeoffs, and "
        "free-vs-paid cost reality. Never invent unverified pricing numbers."
    ),
    "CONSULTING_POSITIONING": (
        "Position Aftab Hussain calmly as a trusted AI Consultant & Entrepreneur whom founders "
        "hire for AI audits, custom workflows, and automation builds. Include a natural, non-spammy "
        "soft CTA referencing either a DM keyword (e.g. AUDIT or WORKFLOW) or his Contra profile "
        "in his Featured section. Never sound salesy or desperate."
    ),
    "PERSONAL_BRAND": (
        "Write a grounded founder POV on personal branding, career leverage, leadership, "
        "and building in public in the AI era. Concrete judgment over motivational fluff."
    ),
}


def _extract_json(raw_text: str) -> Optional[dict]:
    cleaned = raw_text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        obj = json.loads(cleaned)
        if isinstance(obj, dict):
            return obj
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if m:
            try:
                obj = json.loads(m.group(0))
                if isinstance(obj, dict):
                    return obj
            except json.JSONDecodeError:
                return None
    return None


def _build_prompt(
    pillar: str,
    card_style: str,
    slot_index: int,
    date_str: str,
    news_article: Optional[dict] = None,
) -> str:
    meta = LINKEDIN_PILLARS[pillar]
    guide = PILLAR_GUIDANCE[pillar]
    banned_list = ", ".join(f'"{c}"' for c in BANNED_CLICHES[:12])

    if card_style == "model_comparison":
        items_spec = (
            '"items": [["OPTION", "BEST WORKLOAD (<= 48 chars)", "WATCHOUT (<= 48 chars)"], ...] '
            '(EXACTLY 3, 4, or 5 triples), '
            '"table_headers": ["COL1", "COL2", "COL3"]'
        )
    elif card_style == "saas_framework":
        items_spec = (
            '"items": [["STEP LABEL (<= 16 chars)", "concise execution point (<= 78 chars)"], ...] '
            '(EXACTLY 3 or 4 pairs)'
        )
    else:
        items_spec = (
            '"items": [["KEY LABEL (<= 16 chars)", "concise executive takeaway (<= 82 chars)"], ...] '
            '(EXACTLY 3 or 4 pairs)'
        )

    news_block = ""
    if news_article:
        news_block = (
            f"\nAnchor this executive commentary in this REAL latest AI news item (stick strictly to verified facts):\n"
            f"- Source: {news_article.get('source', '')}\n"
            f"- Headline: {news_article.get('title', '')}\n"
            f"- Summary: {news_article.get('summary', '')}\n"
            f"- URL: {news_article.get('link', '')}\n"
        )

    return f"""You are Aftab Hussain (@aiwithaftab), a credible AI Expert, AI Consultant, and Entrepreneur writing an executive LinkedIn post aimed at founders, SME operators, agency owners, and product leaders.

Date: {date_str}, Daily Slot: {slot_index + 1}
Pillar: {meta['label']} — {guide}
Visual Card Archetype: {card_style}{news_block}

Return ONLY a valid raw JSON object (no markdown fences, no commentary) with these exact keys:
- "badge": short uppercase pill label (<= 20 chars, ASCII only, e.g. "EXECUTIVE BRIEF", "SME PLAYBOOK", "AI CONSULTING")
- "title": sharp uppercase card headline (<= 22 chars, ASCII only, NO emojis)
- "highlight": punchy uppercase second line (<= 24 chars, ASCII only, NO emojis)
- "subtitle": 1 crisp authoritative sentence (<= 96 chars, ASCII only, NO emojis)
- {items_spec}
- "cta": uppercase subtle footer CTA (<= 34 chars, ASCII only, e.g. "DM 'AUDIT' OR VISIT CONTRA" or "SAVE THIS BRIEF | @AIWITHAFTAB")
- "post_text": executive LinkedIn post body (750-1500 chars, plain text, NO markdown '**' bold, NO hashtags — appended automatically):
    * Opening line: crisp, specific insight or contrarian practitioner hook (<= 120 chars).
    * Short 1-2 line paragraphs with blank lines between them (easy executive scanning).
    * Numbered list matching the EXACT item count of "items" (e.g., 1., 2., 3.).
    * Calm, authoritative consultant voice — practical tradeoffs, zero hype.
    * Final line: either 1 sharp founder question OR (for CONSULTING_POSITIONING) a non-spammy soft CTA mentioning DM keyword or Contra profile.

HARD RULES:
1. BANNED clichés (zero tolerance): {banned_list}.
2. ZERO fabricated proof: never invent client names, revenue numbers, unverified ROI percentages, or testimonials.
3. STRICT COUNT MATCH: any count word in title, highlight, subtitle, or opening hook (e.g. "3-step", "4 rules", "5 options") MUST EXACTLY equal len(items).
4. Keep ALL card fields (badge, title, highlight, subtitle, items, cta) strictly ASCII English punctuation.
"""


def _call_gemini(prompt: str) -> Optional[str]:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.72, "responseMimeType": "application/json"},
    }
    try:
        resp = requests.post(url, params={"key": api_key}, json=payload, timeout=30)
        resp.raise_for_status()
        return resp.json()["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as exc:
        print(f"[linkedin_generator] Gemini skipped ({exc}).")
        return None


def _call_groq(prompt: str) -> Optional[str]:
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        return None
    model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip() or "llama-3.3-70b-versatile"
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "You return only valid raw JSON objects with zero clichés."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.72,
        "response_format": {"type": "json_object"},
    }
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=30)
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]
    except Exception as exc:
        print(f"[linkedin_generator] Groq skipped ({exc}).")
        return None


def _normalize(
    raw: dict,
    pillar: str,
    card_style: str,
    slot_index: int,
    date_str: str,
    news_article: Optional[dict] = None,
) -> Optional[dict]:
    items_raw = raw.get("items")
    if not isinstance(items_raw, list) or len(items_raw) < 2:
        return None

    normalized_items = []
    max_items = 5 if card_style == "model_comparison" else 4
    for entry in items_raw[:max_items]:
        if card_style == "model_comparison":
            if isinstance(entry, (list, tuple)) and len(entry) >= 3:
                normalized_items.append((
                    to_ascii_clean(entry[0])[:18],
                    to_ascii_clean(entry[1])[:68],
                    to_ascii_clean(entry[2])[:68],
                ))
            elif isinstance(entry, (list, tuple)) and len(entry) == 2:
                normalized_items.append((
                    to_ascii_clean(entry[0])[:18],
                    to_ascii_clean(entry[1])[:68],
                    "Test on real inputs",
                ))
        else:
            if isinstance(entry, (list, tuple)) and len(entry) >= 2:
                normalized_items.append((
                    to_ascii_clean(entry[0])[:22],
                    to_ascii_clean(entry[1])[:100],
                ))
            elif isinstance(entry, dict):
                normalized_items.append((
                    to_ascii_clean(entry.get("label", "POINT"))[:22],
                    to_ascii_clean(entry.get("text", entry.get("value", "")))[:100],
                ))
            elif isinstance(entry, str):
                normalized_items.append(("", to_ascii_clean(entry)[:100]))

    if len(normalized_items) < 2:
        return None

    count = len(normalized_items)
    post_text = str(raw.get("post_text", "")).replace("**", "").strip()
    if news_article and news_article.get("link") and news_article["link"] not in post_text:
        source_name = news_article.get("source", "Source")
        post_text = f"{post_text}\n\nSource ({source_name}): {news_article['link']}"

    post = {
        "id": f"li_ai_{date_str}_{slot_index + 1:02d}_{pillar.lower()[:10]}",
        "pillar": pillar,
        "card_style": card_style,
        "badge": to_ascii_clean(raw.get("badge", LINKEDIN_PILLARS[pillar]["label"])).upper()[:24],
        "title": fix_mismatched_counts(to_ascii_clean(raw.get("title", "")).upper()[:24], count),
        "highlight": fix_mismatched_counts(to_ascii_clean(raw.get("highlight", "")).upper()[:26], count),
        "subtitle": fix_mismatched_counts(to_ascii_clean(raw.get("subtitle", ""))[:110], count),
        "items": normalized_items,
        "cta": fix_mismatched_counts(to_ascii_clean(raw.get("cta", "AI CONSULTANT | @AIWITHAFTAB")).upper()[:38], count),
        "post_text": post_text,
        "source": "live_ai",
        "news_url": (news_article or {}).get("link", ""),
    }

    if card_style == "model_comparison":
        hdr = raw.get("table_headers")
        if isinstance(hdr, list) and len(hdr) >= 3:
            post["table_headers"] = tuple(to_ascii_clean(x).upper()[:20] for x in hdr[:3])
        else:
            post["table_headers"] = ("MODEL", "BEST WORKLOAD", "EXECUTIVE WATCHOUT")

    errors = validate_linkedin_post(post)
    if errors:
        print(f"[linkedin_generator] Rejected draft due to quality gate: {' | '.join(errors)}")
        return None
    return post


def generate_executive_post(
    pillar: str,
    card_style: str,
    slot_index: int,
    date_str: str,
    news_article: Optional[dict] = None,
) -> Optional[dict]:
    """Try Gemini free tier, then Groq free tier. Returns None if unavailable or fails validation."""
    prompt = _build_prompt(pillar, card_style, slot_index, date_str, news_article=news_article)
    for caller in (_call_gemini, _call_groq):
        raw_text = caller(prompt)
        if not raw_text:
            continue
        parsed = _extract_json(raw_text)
        if not parsed:
            continue
        post = _normalize(parsed, pillar, card_style, slot_index, date_str, news_article=news_article)
        if post:
            return post
    return None
