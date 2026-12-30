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
    "ENG_GUARDRAILS": (
        "SLOT 1 — ENGINEERING & GUARDRAILS (Target: CTOs, founders, technical buyers). "
        "Focus strictly on technical reliability: Guardrails, Prompt Injection (direct or indirect), "
        "Middleware Hooks, Pydantic Validation, LangSmith Evals/Tracing, or Deterministic Code vs AI. "
        "Use a sharp concrete failure mode (e.g. untrusted invoice PDF, unvalidated tool argument, missing retry cap). "
        "Pure engineering authority — end with 1 soft technical question, ZERO sales pitch."
    ),
    "LOCAL_BIZ_ROI": (
        "SLOT 2 — BUSINESS PAIN & ROI (Target: High-ticket local service businesses & clinics — "
        "HVAC, roofing, plumbing, dental, med spas + B2B ops leaders). "
        "Write in PLAIN BUSINESS ENGLISH (zero heavy jargon like LangGraph, Pydantic, MCP, or JSON). "
        "Show a concrete before/after scenario: Speed-to-Lead (<60s), Missed Calls, Fake Pricing Quotes, "
        "Double-Booking, Emergency Escalation, Human-in-the-Loop Approvals, or Document Intake. "
        "End with EXACTLY 1 calm soft CTA line like: "
        "'If slow follow-up or manual intake is leaking jobs, happy to share the architecture.' "
        "Never sound desperate or salesy."
    ),
    "DEEP_STACK": (
        "SLOT 3 — DEEP STACK AUTHORITY (Text-Only, Target: both founders & senior engineers). "
        "Cover ONE deep engineering track clearly: "
        "(1) LangChain create_agent vs LangGraph stateful graphs vs Deep Agents (AGENTS.md / SKILL.md), "
        "(2) Production Loop: LangSmith Traces -> Datasets -> Repeated Experiments -> Code vs LLM-as-a-Judge, "
        "(3) Tool Safety: MCP read/write separation, least-privilege RBAC, cost/loop circuit breakers, or "
        "(4) Architecture Myth-Busting: why you don't need 5 autonomous agents, never use an LLM for math or dates, "
        "or keyword blocks don't stop prompt injection. "
        "Include the signature rule: 70% deterministic code + 20% scoped agent + 10% human approval + LangSmith evals. "
        "End with 1 genuine discussion question, ZERO sales pitch."
    ),
    "WEEKLY_OFFER": (
        "WEEKLY AVAILABILITY POST (published ONCE per week on Thursdays, replacing Slot 3). "
        "Calm, authoritative, zero desperation, zero fake scarcity (do NOT claim fake 'only 1 spot left' "
        "or invented client counts/revenue). Clearly state the 3 ways founders, local service businesses, "
        "clinics, and B2B ops leaders can work with Aftab: (1) AI Guardrails & Audits, (2) Lead & Intake "
        "Workflows (HVAC, roofing, plumbing, dental, med spas), (3) Custom Agent Systems (Python, Pydantic, "
        "n8n, LangGraph, MCP, LangSmith). Point calmly to Services on profile or DM 'WORKFLOW' / 'GUARDRAIL'."
    ),
    "AI_GUARDRAILS": (
        "AI Guardrails & production reliability: input filters, indirect prompt injection defense, "
        "Pydantic schema checks, human-in-the-loop approvals, API spend caps, least-privilege tools, "
        "and LangSmith evals. End with a calm question (no heavy sales pitch)."
    ),
    "BUILD_FOR_BUSINESS": (
        "Show how Aftab architects reliable AI workflows for real businesses: "
        "input triggers, structured outputs, deterministic validation, fallback routing, "
        "ROI-first decisions. Zero fake revenue claims or invented client names."
    ),
    "AUTOMATION_GUIDE": (
        "Deliver a crisp, practical playbook for SMEs, clinics, or local service operators: "
        "what to automate first, data privacy rules, human-in-the-loop guardrails, or team SOPs."
    ),
    "MODEL_GUIDANCE": (
        "Give sharp executive guidance on choosing AI models (ChatGPT vs Claude vs Gemini vs "
        "Perplexity vs local/open-weight models), evaluation habits, reliability tradeoffs, and "
        "free-vs-paid cost reality. Never invent unverified pricing numbers."
    ),
    "CONSULTING_POSITIONING": (
        "Position Aftab Hussain calmly as a trusted AI Systems & Automation Engineer whom founders "
        "hire for AI audits, custom workflows, and automation builds. Include 1 natural, non-spammy "
        "soft CTA referencing Services on profile or a direct LinkedIn DM keyword (AUDIT, WORKFLOW, or GUARDRAIL). "
        "Do NOT mention Contra or external freelance marketplaces."
    ),
    "PERSONAL_BRAND": (
        "Write a grounded practitioner POV on reliability, engineering judgment, and building in public. "
        "Concrete judgment over motivational fluff. Zero student language."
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
    focus_topic: str = "",
    avoid_topics: Optional[list[str]] = None,
) -> str:
    meta = LINKEDIN_PILLARS[pillar]
    guide = PILLAR_GUIDANCE[pillar]
    banned_list = ", ".join(f'"{c}"' for c in BANNED_CLICHES[:18])

    if card_style == "model_comparison":
        items_spec = (
            '"items": [["OPTION (<= 14 chars)", "BEST FOR / OWNS (<= 38 chars)", "WATCHOUT / RISK (<= 38 chars)"], ...] '
            '(EXACTLY 3, 4, or 5 triples), '
            '"table_headers": ["COL1", "COL2", "COL3"]'
        )
    elif card_style == "saas_framework":
        items_spec = (
            '"items": [["STEP LABEL (<= 14 chars)", "short crisp line (<= 66 chars)"], ...] '
            '(EXACTLY 3 or 4 pairs)'
        )
    elif card_style == "text_only":
        items_spec = (
            '"items": [["POINT (<= 14 chars)", "short crisp summary (<= 66 chars)"], ...] '
            '(EXACTLY 3 or 4 pairs)'
        )
    else:
        items_spec = (
            '"items": [["KEY LABEL (<= 14 chars)", "short plain-English point (<= 66 chars)"], ...] '
            '(EXACTLY 3 or 4 pairs)'
        )

    focus_block = f"\nSPECIFIC FOCUS TOPIC TODAY (stay tightly on this angle — no drift): {focus_topic}\n" if focus_topic else ""
    avoid_block = ""
    if avoid_topics:
        cleaned_avoid = "; ".join(t for t in avoid_topics[:8] if t)
        if cleaned_avoid:
            avoid_block = f"\nTOPICS POSTED RECENTLY (do NOT repeat the same angle or hook): {cleaned_avoid}\n"

    news_block = ""
    if news_article:
        news_block = (
            f"\nOptional verified AI news context (stick strictly to facts, only reference if natural):\n"
            f"- Source: {news_article.get('source', '')}\n"
            f"- Headline: {news_article.get('title', '')}\n"
            f"- Summary: {news_article.get('summary', '')}\n"
            f"- URL: {news_article.get('link', '')}\n"
        )

    if card_style == "text_only":
        format_note = (
            "NATIVE TEXT-ONLY LinkedIn post (no image attached). Target 140-210 words (~900-1450 chars). "
            "Punchy 1-line hook, crisp 1-2 line paragraphs, numbered breakdown, concrete engineering rule, "
            "1 genuine question (or calm profile/DM invite ONLY if pillar is WEEKLY_OFFER)."
        )
    elif pillar == "LOCAL_BIZ_ROI":
        format_note = (
            "Image design card + plain-English caption (80-130 words, ~550-950 chars). "
            "ZERO heavy jargon (no LangGraph/Pydantic/MCP/JSON). Concrete before/after scenario, "
            "1 calm soft CTA line at the end."
        )
    else:
        format_note = (
            "Image design card + practitioner caption (80-130 words, ~550-950 chars). "
            "Sharp failure-mode hook, crisp scannable lines, 1 calm takeaway, 1 soft question. NO sales pitch."
        )

    cta_default = (
        "SEE SERVICES ON PROFILE" if pillar in ("LOCAL_BIZ_ROI", "WEEKLY_OFFER")
        else "DISCUSS @AIWITHAFTAB"
    )

    return f"""You are the Daily LinkedIn Content Engine for Aftab Hussain (@aiwithaftab), an AI Systems & Agent Engineer building reliable, guardrailed production systems.

BRAND POSITIONING:
- Role: AI Systems & Agent Engineer (Python, Pydantic, n8n, LangChain, LangGraph, Deep Agents, LangSmith, MCP, RAG, Middleware Guardrails).
- Target Buyers: High-ticket local service businesses & clinics (HVAC, roofing, plumbing, dental, med spas) + B2B ops leaders.
- Signature Thesis: "Fragile prompt wrappers fail in production. Reliable AI = 70% deterministic code + 20% scoped agent + 10% human approval + continuous LangSmith evals."
- NEVER sound like a student or mention "learning", "Day X of 30", "studying", "courses", or "transitioning". Write with calm practitioner authority.
- NEVER fabricate named clients, testimonials, fake slot scarcity, or fake earned revenue. Use concrete system scenarios, failure modes, and architecture patterns instead.

Date: {date_str}, Daily Slot: {slot_index + 1}
Pillar: {meta['label']} — {guide}
Format: {card_style} — {format_note}{focus_block}{avoid_block}{news_block}

Return ONLY a valid raw JSON object (no markdown fences, no commentary) with these exact keys:
- "badge": short uppercase label (<= 18 chars, ASCII only)
- "title": bold uppercase headline (<= 22 chars, ASCII only, NO emojis — 3-5 punchy words)
- "highlight": bold uppercase second line (<= 24 chars, ASCII only, NO emojis)
- "subtitle": 1 crisp supporting line (<= 82 chars, ASCII only, NO emojis; for LOCAL_BIZ_ROI use Problem -> System fix format)
- {items_spec}
- "cta": uppercase short footer CTA (<= 30 chars, ASCII only, e.g. "{cta_default}")
- "post_text": plain-text LinkedIn post body (NO markdown '**' bold, NO hashtags — hashtags appended automatically):
    * Line 1: ONE distinct, punchy hook (<= 95 chars). Never start with generic fluff.
    * Compact readable spacing: numbered items (1., 2., 3.) on consecutive single newlines (NO blank lines between 1., 2., 3.!).
    * Number of items in numbered list MUST EXACTLY match len(items).
    * Emojis: 0 to max 2 total (prefer 0 for executive authority).
    * Final line: follow the exact CTA rule for this pillar (only LOCAL_BIZ_ROI and WEEKLY_OFFER carry a calm soft CTA; ENG_GUARDRAILS and DEEP_STACK end with a genuine question).

STRICT STYLE & QUALITY RULES:
1. BANNED words/phrases (zero tolerance): {banned_list}.
2. Do NOT mention Contra or external freelance marketplaces.
3. ZERO fake proof or invented stats/revenue/clients.
4. ZERO outbound URLs (no http:// or https:// links) inside post_text — LinkedIn throttles posts with external links.
5. NEVER write literal ".md" filenames (like AGENTS.md or SKILL.md) because LinkedIn auto-links ".md" as a website domain. Write "AGENTS markdown spec" or "SKILL markdown spec" instead.
6. EXACT COPY/IMAGE ALIGNMENT: if post_text mentions heating, AC, dental, roofing, or plumbing, the image card title, highlight, and subtitle MUST reference the exact same service.
7. STRICT COUNT MATCH: any number word in title, highlight, subtitle, or opening lines (e.g. "3 checks", "4 layers") MUST EXACTLY equal len(items).
8. Keep ALL card fields (badge, title, highlight, subtitle, items, cta) strictly ASCII English punctuation.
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


def _sanitize_linkedin_autolinks(text: str) -> str:
    """Prevent LinkedIn from turning '.md' filenames into clickable Moldova (.md) links
    and strip any stray raw URLs from post bodies to protect organic reach."""
    # Rewrite e.g. AGENTS.md / SKILL.md -> AGENTS markdown spec / SKILL markdown spec
    text = re.sub(r"\b([A-Za-z][A-Za-z0-9_-]*)\.md\b", r"\1 markdown spec", text)
    # Remove any stray http/https URLs appended by the model
    text = re.sub(r"\s*\(?https?://\S+\)?", "", text)
    return text.strip()


def _compact_post_spacing(text: str) -> str:
    """Remove excessive blank lines, especially between consecutive numbered list items."""
    text = text.replace("\r\n", "\n").strip()
    text = _sanitize_linkedin_autolinks(text)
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
    # Intentionally do NOT append outbound news URLs inside post bodies — keeps LinkedIn reach healthy.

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
    focus_topic: str = "",
    avoid_topics: Optional[list[str]] = None,
) -> Optional[dict]:
    """Try Gemini free tier, then Groq free tier. Returns None if unavailable or fails validation."""
    prompt = _build_prompt(
        pillar,
        card_style,
        slot_index,
        date_str,
        news_article=news_article,
        focus_topic=focus_topic,
        avoid_topics=avoid_topics,
    )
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
