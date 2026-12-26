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
    "AI_GUARDRAILS": (
        "PRIMARY LEAD TOPIC — AI Guardrails. Write practical, crystal-clear plain-English guidance on "
        "keeping AI agents and business automations safe and reliable: input filters, PII/data privacy, "
        "prompt-injection defense, strict JSON schema validation, hallucination prevention ('say unknown "
        "if missing'), human-in-the-loop approvals, API spend caps, least-privilege permissions, audit logs, "
        "and testing on messy real inputs before launch. Rotate concrete angles so posts stay fresh. "
        "Optionally end with a calm DM 'GUARDRAIL' invite when natural."
    ),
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
        "Position Aftab Hussain calmly as a trusted AI Agent, Automation & Consultant specialist whom founders "
        "hire for AI audits, custom workflows, and automation builds. Include a natural, non-spammy "
        "soft CTA referencing a direct LinkedIn DM keyword (e.g. AUDIT, WORKFLOW, or BUILD). "
        "Do NOT mention Contra or external freelance marketplaces. Never sound salesy or desperate."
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
            '"items": [["OPTION (<= 14 chars)", "BEST FOR (<= 34 chars)", "WATCHOUT (<= 34 chars)"], ...] '
            '(EXACTLY 3, 4, or 5 triples), '
            '"table_headers": ["COL1", "COL2", "COL3"]'
        )
    elif card_style == "saas_framework":
        items_spec = (
            '"items": [["STEP LABEL (<= 14 chars)", "short plain-English line (<= 58 chars)"], ...] '
            '(EXACTLY 3 or 4 pairs)'
        )
    elif card_style == "text_only":
        items_spec = (
            '"items": [["POINT (<= 14 chars)", "short plain-English summary (<= 58 chars)"], ...] '
            '(EXACTLY 3 or 4 pairs)'
        )
    else:
        items_spec = (
            '"items": [["KEY LABEL (<= 14 chars)", "short plain-English point (<= 60 chars)"], ...] '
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

    format_note = (
        "This is a NATIVE TEXT-ONLY LinkedIn post (no image attached). Focus heavily on crystal-clear formatting: short lines, blank line between ideas, zero jargon, effortless phone reading."
        if card_style == "text_only"
        else "This post pairs a bold, mobile-first executive image card with concise plain-English post text. Keep card items VERY SHORT (<= 58 chars) so large bold fonts stay clean and readable!"
    )

    return f"""You are Aftab Hussain (@aiwithaftab), specializing in AI Agents, Automation, and Consulting, writing a clear, easy-to-read LinkedIn post for busy founders and small business owners.

Date: {date_str}, Daily Slot: {slot_index + 1}
Pillar: {meta['label']} — {guide}
Format: {card_style} — {format_note}{news_block}

Return ONLY a valid raw JSON object (no markdown fences, no commentary) with these exact keys:
- "badge": short uppercase pill label (<= 18 chars, ASCII only, e.g. "AI GUIDE", "SIMPLE SYSTEM", "AI CONSULTING")
- "title": bold uppercase headline (<= 20 chars, ASCII only, NO emojis)
- "highlight": bold uppercase second line (<= 22 chars, ASCII only, NO emojis)
- "subtitle": 1 simple, clear sentence (<= 78 chars, ASCII only, NO emojis)
- {items_spec}
- "cta": uppercase short footer CTA (<= 30 chars, ASCII only, e.g. "DM 'AUDIT' FOR HELP" or "SAVE THIS | @AIWITHAFTAB")
- "post_text": super clear, easy-to-understand LinkedIn post body (600-1200 chars, plain text, NO markdown '**' bold, NO hashtags — appended automatically):
    * Line 1: ONE simple, direct opening sentence everyone immediately gets (<= 95 chars).
    * 1-2 very short lines explaining why this matters in everyday business words (emails, leads, invoices, team time, mistakes, costs).
    * Numbered list (1., 2., 3.) matching the EXACT count of "items" — keep each point 1 simple, concrete sentence on consecutive lines (single newline ONLY, NO blank lines between 1., 2., 3.!).
    * Compact spacing: group related thoughts cleanly without spamming blank lines after every short sentence.
    * 1 short plain takeaway line.
    * Final line: 1 easy question to answer OR (for CONSULTING_POSITIONING) a calm soft CTA mentioning a direct LinkedIn DM keyword (AUDIT / WORKFLOW / BUILD). Do NOT mention Contra.

PLAIN-ENGLISH CLARITY RULES (MANDATORY):
1. Write at an 8th-grade reading level — short sentences (max 12-16 words). Clear beats clever.
2. AVOID heavy jargon & stiff corporate phrases: NEVER use "probabilistic engines", "deterministic execution", "high-latency bottlenecks", "operational leverage", "synthesis fatigue", "fundamental operational hazard", "rigorous sequencing", "enterprise deployment stack", or "cross-department handoffs".
3. BANNED clichés (zero tolerance): {banned_list}.
4. ZERO fake proof: NEVER claim you audited "dozens of companies", "hundreds of clients", or invent revenue numbers, percentages, or testimonials. Share frameworks and lessons honestly.
5. STRICT COUNT MATCH: any number word in title, highlight, subtitle, or opening lines (e.g. "3 steps", "4 rules") MUST EXACTLY equal len(items).
6. Keep ALL card fields (badge, title, highlight, subtitle, items, cta) strictly ASCII English punctuation.
"""


def _call_gemini(prompt: str) -> Optional[str]:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.62, "responseMimeType": "application/json"},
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


def _compact_post_spacing(text: str) -> str:
    """Remove excessive blank lines, especially between consecutive numbered list items."""
    text = text.replace("\r\n", "\n").strip()
    # Collapse 3+ newlines down to 2
    text = re.sub(r"\n{3,}", "\n\n", text)
    # Remove blank lines between numbered list items (e.g. "1. ...\n\n2. ..." -> "1. ...\n2. ...")
    text = re.sub(r"(?m)(^\s*\d+[.)]\s+[^\n]+)\n\n(?=\s*\d+[.)]\s+)", r"\1\n", text)
    return text.strip()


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
    post_text = _compact_post_spacing(str(raw.get("post_text", "")).replace("**", ""))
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
        "cta": fix_mismatched_counts(to_ascii_clean(raw.get("cta", "DM 'AUDIT' TO DISCUSS")).upper()[:38], count),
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
