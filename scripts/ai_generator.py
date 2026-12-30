"""
Optional 100% FREE live AI post generator for @aiwithaftab.
Supports:
  - Google AI Studio free tier (`GEMINI_API_KEY`) — no credit card required
  - Groq Cloud free tier (`GROQ_API_KEY`) — no credit card required

If neither key is set (or if a free-tier rate limit occurs), returns None so the
pipeline falls back cleanly to the built-in 60-post educational content bank.
"""

from __future__ import annotations

import json
import os
import re
from typing import Optional

import requests

from content_bank import PILLAR_META

VALID_LAYOUTS = ("checklist", "tool_card", "myth_fact", "prompt_box", "stat_tip")

# Rotating growth angles so every post earns a specific algorithm signal (Saves, Shares, Comments, Follows)
# Audience-first viral hooks & follow-conversion angles matching @aiwithaftab's real winners!
GROWTH_ANGLES = [
    ("VIDEO_EDITING_AI", "Show how to edit videos/Reels faster using Antigravity, Claude, ChatGPT, auto-captions, pause cutting, or FFmpeg workflows. Hook with hours saved (e.g. '2 ghante ki editing ab 5 minute mein'). End with Save reminder + easy A-vs-B comment prompt."),
    ("GITHUB_REPOS", "Highlight real, useful, FREE open-source GitHub repos/categories (video editing, voice, automation, PDFs, agents, coding) — NEVER invent fake repo URLs or fake star counts! Hook with 'Yeh free GitHub tools paid apps ka kaam kar rahe hain.' End with 'Comment REPO' or Save trigger."),
    ("DAILY_OFFICE_AI", "Show practical daily routine & office work wins (Excel/Sheets formulas, email triage, meeting notes, reports, slide outlines, WhatsApp drafts). Hook with a specific relatable office pain. End asking which office task wastes the most time."),
    ("TRENDING_TOOLS", "Spotlight fast-growing AI tools people are actually adopting right now — honest free vs paid reality. Hook with curiosity + practical payoff. End asking which tool they use daily."),
    ("HOW_AGENTS_WORK", "Explain how AI agents actually work (Trigger -> Plan/Tool -> Check -> Action) in plain, everyday Urdu/English — zero intimidating jargon! Make it shareable for beginners and builders. End with a 1-word question."),
    ("AI_INCOME_STREAMS", "Give step-by-step realistic AI income paths for 2027 (workflow setups, video editing ops, grounded FAQ bots, small business automation). NO 100% guaranteed income claims or fake dollar amounts! End with 'Comment 2027' or A-vs-B poll."),
    ("NEW_MODEL_LAUNCHES", "Explain how to test and actually use new AI model features (ChatGPT, Claude, Gemini, Antigravity) inside real workflows instead of just reading hype headlines. End asking which model is #1 for them right now."),
    ("SAFE_WORKFLOW_TIP", "Share 1 practical safety/guardrail habit (privacy, citations, human approval, cost caps) folded naturally into a daily tool/agent workflow — crisp & practical, never dry corporate jargon."),
]


def _sanitize_brand_handle(text: str) -> str:
    """Enforce exact @aiwithaftab handle everywhere (never @ai_with_aftab)."""
    return re.sub(r"@?ai_with_aftab\b", "@aiwithaftab", text, flags=re.IGNORECASE)


def _strip_raw_urls(text: str) -> str:
    """Remove raw http/https URLs from captions (links move to first FB comment)."""
    cleaned = re.sub(r"(?im)^(?:read more|source|link)\s*:\s*https?://\S+\s*$", "", text)
    cleaned = re.sub(r"https?://\S+", "", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    return cleaned


def _pick_growth_angle(slot_index: int, date_str: str) -> tuple[str, str]:
    import datetime as _dt
    try:
        day_num = _dt.date.fromisoformat(date_str).toordinal()
    except ValueError:
        day_num = 1
    return GROWTH_ANGLES[(day_num + slot_index) % len(GROWTH_ANGLES)]


def _is_too_similar_title(candidate: str, recent_titles: list[str]) -> bool:
    """Reject exact or near-duplicate headlines (e.g. '2027 AI ROADMAP' vs '4 STEP 2027 AI ROADMAP')."""
    if not candidate or not recent_titles:
        return False
    stop = {"THE", "AND", "FOR", "WITH", "HOW", "WHY", "YOUR", "THIS", "THAT", "STEP", "STEPS", "IN", "TO", "OF", "A", "AN"}
    def toks(s: str) -> set[str]:
        return {w for w in re.findall(r"[A-Z0-9]+", s.upper()) if w not in stop and len(w) > 1}
    ct = toks(candidate)
    c_norm = re.sub(r"\W+", "", candidate.upper())
    for prev in recent_titles:
        p_norm = re.sub(r"\W+", "", str(prev).upper())
        if not p_norm:
            continue
        if c_norm == p_norm:
            return True
        pt = toks(str(prev))
        if ct and pt:
            overlap = len(ct & pt) / max(1, min(len(ct), len(pt)))
            if overlap >= 0.75 and len(ct & pt) >= 2:
                return True
    return False


def _build_prompt(pillar: str, slot_index: int, date_str: str, recent_titles: Optional[list[str]] = None) -> str:
    meta = PILLAR_META[pillar]
    layout = VALID_LAYOUTS[slot_index % len(VALID_LAYOUTS)]
    angle_name, angle_rule = _pick_growth_angle(slot_index, date_str)
    layout_spec = {
        "checklist": '"items": ["short line 1", "short line 2", "short line 3", "short line 4"] (4 strings, <= 65 chars each)',
        "tool_card": '"items": [["LABEL 1", "short desc"], ["LABEL 2", "short desc"], ["LABEL 3", "short desc"]] (3 pairs, desc <= 80 chars)',
        "myth_fact": '"items": [["MYTH / OLD WAY", "short text <= 90 chars"], ["REALITY / SMART WAY", "short text <= 90 chars"]] (2 pairs)',
        "prompt_box": '"items": ["line 1", "line 2", "line 3", "line 4"] (4 prompt lines, <= 52 chars each)',
        "stat_tip": '"items": ["point 1 <= 75 chars", "point 2 <= 75 chars", "point 3 <= 75 chars"] (3 strings)',
    }[layout]

    guardrail_hint = ""
    if pillar == "AI_GUARDRAILS":
        guardrail_hint = (
            "\nPRIMARY TOPIC LENS (AI GUARDRAILS): Focus deeply on practical AI safety, reliability, hallucinations/RAG citations, prompt injection defense, data privacy/PII redaction, human-in-the-loop approvals, strict JSON/output validation, cost/step caps, shadow AI policies, audit logs, or eval loops."
        )
    elif pillar == "AI_CAREER_INCOME":
        guardrail_hint = (
            "\nPRIMARY TOPIC LENS (HOW TO MAKE MONEY WITH AI / 2027 ROADMAP / EARNING POTENTIAL): Give concrete, step-by-step realistic paths (automation setups, FAQ assistants, content ops, consulting, freelancing, student starter paths, value-ladder earning potential).\n"
            "CRITICAL HONESTY RULE: NEVER claim 100% guaranteed income, overnight passive riches, or fabricated dollar amounts! Explicitly frame as realistic earning potential that depends on skill, niche, execution, and market demand."
        )
    avoid_block = ""
    if recent_titles:
        sample = [t.strip() for t in recent_titles if str(t).strip()][-20:]
        if sample:
            avoid_block = "\nDO NOT REPEAT OR CLOSELY PARAPHRASE ANY RECENT HEADLINE:\n- " + "\n- ".join(sample) + "\n"
    return f"""You are Aftab Hussain (@aiwithaftab), Pakistan's sharpest practical AI educator (AI Agents, Video Editing with Antigravity/Claude/ChatGPT, Useful Free GitHub Repos, Daily Office Work, Trending AI Tools, AI Income Streams, New Model Features).
Write ONE highly SAVEABLE, SHAREABLE, COMMENT-WORTHY post built to turn viewers into loyal followers.
Date: {date_str}, Slot: {slot_index + 1}
Pillar: {meta['label']}.{guardrail_hint}{avoid_block}
Primary Topic & Hook Angle: {angle_name} — {angle_rule}
Layout: {layout}

Return ONLY a valid raw JSON object (NO markdown fences, NO commentary) with these exact keys:
- "title": sharp, curiosity/benefit uppercase headline (<= 22 chars, NO emojis, NO dry jargon)
- "highlight": punchy uppercase second line (<= 24 chars, NO emojis)
- "badge": short uppercase topic key (<= 18 chars, NO emojis)
- "subtitle": 1 crisp relatable line (<= 88 chars, NO emojis)
- {layout_spec}
- "cta": uppercase bottom CTA (<= 34 chars, NO emojis — e.g. "SAVE THIS & FOLLOW @AIWITHAFTAB")
- "caption": scroll-stopping Facebook/Instagram caption (420-680 chars, NATURAL Pakistani Roman Urdu + clean English tech terms!):
    * Line 1 (HOOK — critical!): Specific pain, surprising contrast, or time-saving outcome. NEVER start with "Most people...", "Most small business owners...", "Let's be honest...", or "In today's fast-paced world"!
    * Body: Tight 1-2 line paragraphs + single-spaced numbered steps (1., 2., 3.) so readers immediately SAVE it or SEND it to a friend/colleague.
    * Follow Trigger (1 short natural line): Tie following to value, NOT begging — e.g. "Roz 1 real AI workflow, GitHub repo ya editing trick seekhna ho to @aiwithaftab follow kar lo."
    * Final Line (COMMENT MAGNET): Easy 1-word keyword OR crisp A-vs-B question people love answering (NO hashtags — appended automatically).

STRICT ANTI-GENERIC & HONESTY RULES:
- BANNED openers/clichés: "Most people", "Most small business owners", "Let's be honest", "In today's fast-paced world", "game-changer", "revolutionize", "unlock the power", "unleash", "delve", "let's dive in", "skyrocket", "secret hack", "Consultant reality:", "blind agents", "autonomy needs".
- Do NOT invent fake GitHub URLs, fake star counts, fake revenue figures, or fake client names.
- Do NOT write "@ai_with_aftab" — ALWAYS write "@aiwithaftab" (no underscores).
- Do NOT include external http/https URLs inside "caption" (links go in the first comment).
- Do NOT mention Contra or external freelancer marketplaces.
- EXACT COUNT RULE: If "title", "highlight", or "subtitle" mentions ANY count (e.g. "3-part", "4 tips", "5 steps"), it MUST EXACTLY match the exact number of items in "items". Never write "4-part" when returning 3 items!
- ASCII punctuation only on image fields (title, highlight, badge, subtitle, items, cta) so fonts render cleanly.
"""


def _extract_json(raw_text: str) -> Optional[dict]:
    cleaned = raw_text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        data = json.loads(cleaned)
        if isinstance(data, dict):
            return data
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if match:
            try:
                data = json.loads(match.group(0))
                if isinstance(data, dict):
                    return data
            except json.JSONDecodeError:
                return None
    return None


def _fix_mismatched_counts(text: str, actual_count: int) -> str:
    """Replace mismatched item-count claims like '4-part framework' or '5 free AI tools' with len(items)."""
    if actual_count <= 0:
        return text
    pattern = re.compile(
        r"\b([2-9]|1[0-5])(\s*[-]?\s*(?:[a-z]+\s+){0,2})(part|step|tip|tool|rule|way|habit|point|secret|hack|pillar|mistake|reason|lesson|prompt|item|thing|strategy|strategies|method|key|win|card|idea|trick|check|sign|skill)s?\b",
        flags=re.IGNORECASE,
    )

    def _repl(match: re.Match) -> str:
        claimed = int(match.group(1))
        if claimed == actual_count:
            return match.group(0)
        suffix = match.group(0)[len(match.group(1)):]
        return f"{actual_count}{suffix}"

    return pattern.sub(_repl, text)


def _normalize_post(data: dict, pillar: str, slot_index: int, date_str: str) -> Optional[dict]:
    layout = VALID_LAYOUTS[slot_index % len(VALID_LAYOUTS)]
    required = ("title", "highlight", "badge", "subtitle", "items", "cta", "caption")
    if not all(k in data and data[k] for k in required):
        return None

    items = data["items"]
    if not isinstance(items, list) or len(items) < 2:
        return None

    if layout in ("tool_card", "myth_fact"):
        normalized_items = []
        for entry in items:
            if isinstance(entry, list) and len(entry) >= 2:
                normalized_items.append((str(entry[0])[:24], str(entry[1])[:120]))
            elif isinstance(entry, dict):
                k = str(entry.get("label", "TIP"))[:24]
                v = str(entry.get("text", entry.get("value", "")))[:120]
                normalized_items.append((k, v))
        if len(normalized_items) < 2:
            return None
        items = normalized_items[:4 if layout == "tool_card" else 2]
    else:
        items = [str(x)[:90] for x in items[:4]]

    count = len(items)
    return {
        "id": f"ai_{date_str}_{slot_index + 1:02d}_{pillar.lower()}",
        "pillar": pillar,
        "layout": layout,
        "badge": str(data["badge"]).upper()[:22],
        "title": _fix_mismatched_counts(str(data["title"]).upper()[:24], count),
        "highlight": _fix_mismatched_counts(str(data["highlight"]).upper()[:26], count),
        "subtitle": _fix_mismatched_counts(str(data["subtitle"])[:110], count),
        "items": items,
        "cta": _fix_mismatched_counts(str(data["cta"]).upper()[:42], count),
        "caption": _strip_raw_urls(_sanitize_brand_handle(str(data["caption"]).strip())),
        "source": "live_ai",
    }


def _call_gemini(prompt: str) -> Optional[str]:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.8, "responseMimeType": "application/json"},
    }
    try:
        resp = requests.post(url, params={"key": api_key}, json=payload, timeout=30)
        resp.raise_for_status()
        body = resp.json()
        return body["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as exc:
        print(f"[ai_generator] Gemini free-tier skipped ({exc}); using fallback.")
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
            {"role": "system", "content": "You output only valid raw JSON objects."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.8,
        "response_format": {"type": "json_object"},
    }
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=30)
        resp.raise_for_status()
        body = resp.json()
        return body["choices"][0]["message"]["content"]
    except Exception as exc:
        print(f"[ai_generator] Groq free-tier skipped ({exc}); using fallback.")
        return None


def generate_live_post(
    pillar: str,
    slot_index: int,
    date_str: str,
    recent_titles: Optional[list[str]] = None,
) -> Optional[dict]:
    """Try Gemini free tier, then Groq free tier. Returns None if unavailable."""
    prompt = _build_prompt(pillar, slot_index, date_str, recent_titles=recent_titles)
    for caller in (_call_gemini, _call_groq):
        raw = caller(prompt)
        if not raw:
            continue
        parsed = _extract_json(raw)
        if not parsed:
            continue
        post = _normalize_post(parsed, pillar, slot_index, date_str)
        if post:
            if recent_titles and _is_too_similar_title(post["title"], recent_titles):
                print(f"[ai_generator] Skipping near-duplicate title: {post['title']}")
                continue
            return post
    return None


def generate_news_post(article: dict, slot_index: int, date_str: str, pillar: str = "AI_GUARDRAILS") -> dict:
    """Turn a real RSS AI news article into a crisp text-post + Instagram news card."""
    source = str(article.get("source", "AI News"))
    headline = str(article.get("title", "")).strip()
    summary = str(article.get("summary", "")).strip()
    link = str(article.get("link", "")).strip()
    lens = (
        "Highlight the practical AI GUARDRAILS angle (privacy, safety, hallucinations, governance, human oversight, reliability, or risk controls) honestly tied to this story."
        if pillar == "AI_GUARDRAILS"
        else f"Connect the practical takeaway clearly to {PILLAR_META.get(pillar, PILLAR_META['AI_TOOLS'])['label']}."
    )

    prompt = f"""You are Aftab Hussain (@aiwithaftab), a credible Pakistani AI Agent, Automation & Consultant educator summarizing a REAL latest AI news story.
Source: {source}
Headline: {headline}
Summary: {summary}
Editorial Lens: {lens}

Return ONLY a valid raw JSON object (NO markdown fences) with these exact keys:
- "title": short uppercase card headline (<= 28 chars, punchy, NO emojis, ASCII only)
- "highlight": short uppercase takeaway line (<= 26 chars, NO emojis, ASCII only)
- "subtitle": 1 crisp English sentence explaining what happened (<= 95 chars, NO emojis, ASCII only)
- "bullets": list of 3 very short plain-English takeaway strings (<= 72 chars each, NO emojis, ASCII only)
- "text_post": a strong, high-engagement Facebook native TEXT post (550-850 chars) written in NATURAL ROMAN URDU + clean English tech terms (like a smart Pakistani AI Consultant speaking directly to founders, freelancers, and students!):
    * Line 1: bold, clear news hook (no fake hype, 1-2 tasteful emojis)
    * 2 short lines: exact facts of what happened (NEVER invent fake numbers or claims!)
    * "Iska aap ke kaam / business par asar:" with 3 crisp short bullet lines
    * Ends with a sharp opinion/debate question + "Source: {source}"
    Do NOT include hashtags (appended automatically).

BANNED clichés: "game-changer", "revolutionize", "unlock the power", "In today's fast-paced world".
"""

    for caller in (_call_gemini, _call_groq):
        raw = caller(prompt)
        if not raw:
            continue
        data = _extract_json(raw)
        if not data:
            continue
        bullets = data.get("bullets")
        if not isinstance(bullets, list) or len(bullets) < 2:
            continue
        if not all(data.get(k) for k in ("title", "highlight", "subtitle", "text_post")):
            continue
        text_post = _strip_raw_urls(_sanitize_brand_handle(str(data["text_post"]).strip()))
        return {
            "id": f"news_{date_str}_{slot_index + 1:02d}",
            "pillar": pillar,
            "layout": "stat_tip",
            "style": "breaking_news_text",
            "fb_mode": "text",
            "badge": f"LIVE NEWS · {source.upper()}",
            "news_source": source,
            "news_url": link,
            "title": str(data["title"]).upper()[:32],
            "highlight": str(data["highlight"]).upper()[:30],
            "subtitle": str(data["subtitle"])[:115],
            "items": [str(b)[:88] for b in bullets[:3]],
            "cta": "FOLLOW @AIWITHAFTAB FOR DAILY AI NEWS",
            "caption": text_post,
            "source": "live_rss_ai",
        }

    # Safe fallback (no AI key or rate-limited — still posts REAL fresh news!)
    short_title = " ".join(headline.upper().split()[:5])[:30]
    fallback_body = (
        f"Latest AI Update ({source}) 📰\n\n"
        f"{headline}\n\n"
        f"{summary[:280]}{'...' if len(summary) > 280 else ''}\n\n"
        f"Iska aap ke kaam par kya asar paray ga? Comment mein apni raaye batayein! 👇"
    )
    return {
        "id": f"news_{date_str}_{slot_index + 1:02d}",
        "pillar": "AI_TOOLS",
        "layout": "stat_tip",
        "style": "breaking_news_text",
        "fb_mode": "text",
        "badge": f"LIVE NEWS · {source.upper()}",
        "news_source": source,
        "news_url": link,
        "title": short_title or "LATEST AI NEWS",
        "highlight": "WHAT JUST HAPPENED",
        "subtitle": headline[:105],
        "items": [
            f"Reported by {source}",
            summary[:78] or "Check the full story linked in the caption",
            "Follow @aiwithaftab for plain-English AI updates",
        ],
        "cta": "FOLLOW @AIWITHAFTAB FOR DAILY AI NEWS",
        "caption": fallback_body,
        "source": "live_rss_fallback",
    }


REEL_TOPICS = [
    ("AI GUARDRAILS", "The 4 practical AI guardrails every business needs: input privacy checks, grounded citations, output validation, and human approval gates."),
    ("PROMPT INJECTION", "How prompt injection attacks trick naive AI bots and 3 simple code-level defenses to protect workflows."),
    ("STOP HALLUCINATIONS", "How to cut AI hallucinations in business docs using RAG citations, similarity thresholds, and honest 'I don't know' fallbacks."),
    ("DATA PRIVACY & AI", "Protecting client data and secrets from accidental leaks: PII redaction, retention settings, and safe shadow-AI policies."),
    ("SAFE AI AGENTS", "Why AI agents need human-in-the-loop gates, max step caps, audit logs, and shadow-mode rollouts before going live."),
    ("AI EVALS & TESTING", "How to red-team and test AI workflows weekly so model updates never break your customer replies or JSON outputs."),
    ("VIDEO EDITING", "AI video editing workflows: auto-captions, pause cutting, B-roll tools, and fast Reel production."),
    ("ECOMMERCE AI", "E-commerce automation: instant order/WhatsApp replies, product descriptions, and inventory or review alerts."),
    ("LEARNING AUTOMATION", "Automating learning: turning long PDFs, lectures, and notes into summaries, flashcards, and active-recall quizzes."),
    ("ONLINE BUSINESS", "Growing an online business with AI: lead capture, fast proposals, follow-ups, and content repurposing."),
    ("AI FOR STUDENTS", "Practical AI for students: research citations, exam prep, coding help, and responsible learning workflows."),
    ("MODEL GUIDE", "Which AI model should you use and when (ChatGPT vs Claude vs Gemini vs Perplexity vs local models)."),
    ("AI PRICING", "Real cost of AI: what is genuinely free, when a $20 plan is worth it, and how to set hard API budget caps."),
    ("AI AGENTS", "What AI agents actually are and step-by-step how to build a reliable one (Trigger -> Tool -> Check -> Action)."),
]


INCOME_REEL_TOPICS = [
    ("AI INCOME GUIDE", "Step-by-step realistic ways to make money with AI: workflow automation setups, grounded FAQ assistants, content pipelines, and team workshops. NEVER claim 100% guaranteed income!"),
    ("AI IN 2027", "How to get into AI in 2027 without a CS degree: Month 1 basics (prompting & JSON), Month 2 building 3 working demos, Month 3 picking 1 niche and pitching."),
    ("EARNING POTENTIAL", "Honest AI earning potential ladder: Level 1 individual tasks, Level 2 complete automation setups, Level 3 retainers/guardrails/consulting. Zero fake dollar guarantees!"),
    ("FIRST AI OFFER", "How to turn an AI skill into a practical freelance offer: pick 1 niche, solve 1 slow task, record a 60-second demo with human-in-the-loop guardrails, offer a small pilot."),
]


def _pick_reel_topic(date_str: str, slot_index: int, pillar: str = "") -> tuple[str, str]:
    import datetime as _dt
    try:
        day_num = _dt.date.fromisoformat(date_str).toordinal()
    except ValueError:
        day_num = 1
    if pillar == "AI_CAREER_INCOME":
        return INCOME_REEL_TOPICS[(day_num + slot_index) % len(INCOME_REEL_TOPICS)]
    idx = (day_num * 2 + slot_index) % len(REEL_TOPICS)
    return REEL_TOPICS[idx]


def generate_urdu_reel_script(
    pillar: str,
    slot_index: int,
    date_str: str,
    news_article: Optional[dict] = None,
) -> dict:
    """Generate a sharp, high-retention 18-28 second (4-scene) Pakistani Urdu Reel script."""
    meta = PILLAR_META[pillar]
    topic_label, topic_desc = _pick_reel_topic(date_str, slot_index, pillar=pillar)

    if news_article:
        topic_label = "AI NEWS UPDATE"
        news_ctx = (
            f"Base this practical educational Reel on this REAL latest AI news story:\n"
            f"Source: {news_article.get('source')}\n"
            f"Headline: {news_article.get('title')}\n"
            f"Summary: {news_article.get('summary')}\n"
            "Explain clearly what happened, why it matters for students/businesses, and what to do next.\n"
        )
    else:
        news_ctx = f"Focus topic: {topic_label} — {topic_desc}\n"

    prompt = f"""You are Aftab Hussain (@aiwithaftab), a calm, credible Pakistani AI educator.
Write a PUNCHY, high-retention vertical Reel script (18 to 28 SECONDS spoken — roughly 48 to 68 simple Urdu words TOTAL!).
Facebook data proves 15-30s Reels massively outperform longer videos — zero slow intro, straight to value!
Date: {date_str}, Slot: {slot_index + 1}
{news_ctx}

Return ONLY a valid raw JSON object (NO markdown fences) with these exact keys:
- "topic": short uppercase category label (<= 18 chars, e.g. "{topic_label}", ASCII only, NO emojis)
- "title": clear informative title (<= 26 chars, ASCII only, NO emojis, NO clickbait like "WAIT! 3-SEC HOOK")
- "highlight": concise subtitle (<= 30 chars, ASCII only, NO emojis)
- "caption": short FB/IG Reel caption in natural ROMAN URDU + English tech terms (220-420 chars, 1-2 tasteful emojis, ends with a practical question). NO hashtags and NO http/https URLs. ALWAYS use "@aiwithaftab" (never underscores!).
- "scenes": EXACTLY 4 crisp scene objects in this exact order:
    1) {{"role": "intro", "label": "{topic_label}", "heading": "sharp, direct 4-7 word opening hook (NO 'WAIT' or '3-SEC HOOK'!)", "highlight_word": "1 key word from heading", "bullets": ["why this matters right now <= 36 chars"], "urdu_voice": "direct punchy Pakistani Urdu hook (11-15 words) that opens with the exact problem or update"}}
    2) {{"role": "point", "visual": "flow_diagram", "label": "KEY STEPS", "heading": "actionable heading <= 26 chars", "highlight_word": "1 key word", "chart_data": [{{"label": "STEP 1", "detail": "short step <= 32 chars"}}, {{"label": "STEP 2", "detail": "short step <= 32 chars"}}, {{"label": "STEP 3", "detail": "short step <= 32 chars"}}], "bullets": ["exact tool/rule <= 40 chars"], "urdu_voice": "tight, natural spoken Urdu explanation (14-18 words)"}}
    3) {{"role": "point", "visual": "comparison", "label": "AVOID VS DO", "heading": "clear takeaway <= 26 chars", "highlight_word": "1 key word", "chart_data": {{"left_title": "OLD WAY", "left_points": ["common mistake <= 42 chars"], "right_title": "SMART WAY", "right_points": ["exact fix <= 42 chars"]}}, "bullets": ["avoid mistake <= 38 chars", "do this instead <= 38 chars"], "urdu_voice": "crisp practical Urdu tip (14-18 words)"}}
    4) {{"role": "outro", "label": "AI WITH AFTAB", "heading": "FOLLOW @AIWITHAFTAB", "bullets": ["Daily AI Tools · Guardrails · Automation"], "urdu_voice": "مزید ایسے ہی پریکٹیکل اے آئی گائیڈز کے لیے @aiwithaftab فالو کریں اور اپنا سوال کمنٹ کریں۔"}}

STRICT PRONUNCIATION & VISUAL RULES:
- Every "label", "heading", "highlight_word", "chart_data", and "bullets" entry MUST be plain ASCII English (NO Urdu script on screen, NO emojis, NO hype words like "WAIT!", "STOP!", "3-SEC HOOK", or "SECRET!").
- Every "urdu_voice" MUST be written in CLEAN, NATURAL, EVERYDAY PAKISTANI URDU SCRIPT (اردو) — transliterate common tech words phonetically into Urdu script (examples: اے آئی, چیٹ جی پی ٹی, جیمنی, کلاڈ, آٹومیشن, ای کامرس, ویڈیو ایڈیٹنگ, ایجنٹ, ویب سائٹ, اسٹوڈنٹس, فری, ٹولز, ماڈل, بزنس). Also spell handle cleanly as "اے آئی ود آفتاب" in urdu_voice!
- Stick strictly to real facts for news stories — never invent fake prices or numbers.
"""

    for caller in (_call_gemini, _call_groq):
        raw = caller(prompt)
        if not raw:
            continue
        data = _extract_json(raw)
        if not data:
            continue
        scenes = data.get("scenes")
        if isinstance(scenes, list) and len(scenes) >= 4 and all(
            isinstance(s, dict) and s.get("heading") and s.get("urdu_voice") for s in scenes
        ):
            scenes = scenes[:4]
            scenes[0]["role"] = "intro"
            for i in range(1, len(scenes) - 1):
                scenes[i]["role"] = "point"
            scenes[-1]["role"] = "outro"
            for sc in scenes:
                if "heading" in sc:
                    sc["heading"] = _sanitize_brand_handle(str(sc["heading"]))
                if "urdu_voice" in sc:
                    sc["urdu_voice"] = _sanitize_brand_handle(str(sc["urdu_voice"])).replace("@aiwithaftab", "اے آئی ود آفتاب")
            link = (news_article or {}).get("link", "")
            caption = _strip_raw_urls(_sanitize_brand_handle(str(data.get("caption", "")).strip()))
            return {
                "id": f"reel_{date_str}_{slot_index + 1:02d}_{pillar.lower()}",
                "pillar": pillar,
                "topic": str(data.get("topic", topic_label)).upper()[:20],
                "is_news": bool(news_article),
                "news_url": link,
                "series_label": f"{str(data.get('topic', topic_label)).upper()[:20]} · @AIWITHAFTAB",
                "title": _sanitize_brand_handle(str(data.get("title", topic_label)).upper()[:28]),
                "highlight": _sanitize_brand_handle(str(data.get("highlight", "PRACTICAL GUIDE")).upper()[:30]),
                "caption": caption,
                "scenes": scenes,
                "source": "live_ai_reel",
            }

    # Short 22-26s Pakistani Urdu fallback Reel script (4 crisp scenes!)
    return {
        "id": f"reel_{date_str}_{slot_index + 1:02d}_guide_fb",
        "pillar": pillar,
        "topic": "MODEL GUIDE",
        "is_news": bool(news_article),
        "news_url": (news_article or {}).get("link", ""),
        "series_label": "MODEL GUIDE · @AIWITHAFTAB",
        "title": "WHICH AI MODEL TO USE",
        "highlight": "PICK RIGHT IN 20 SECONDS",
        "caption": "Har kaam ke liye ek hi AI model mat use karein — sahi model select karein aur time bachayein. Aap sab se zyada konsa model use karte hain? Comment karein!",
        "scenes": [
            {
                "role": "intro",
                "label": "MODEL GUIDE",
                "heading": "Which AI Model Should You Use?",
                "highlight_word": "Model",
                "bullets": ["Match the tool to the exact task"],
                "urdu_voice": "ہر کام کے لیے ایک ہی اے آئی ماڈل استعمال کرنا بند کریں۔ بیس سیکنڈ میں صحیح انتخاب سیکھیں۔",
            },
            {
                "role": "point",
                "visual": "flow_diagram",
                "label": "TASK FLOW",
                "heading": "Pick the Right Tool Fast",
                "highlight_word": "Right",
                "chart_data": [
                    {"label": "RESEARCH", "detail": "Perplexity for cited answers"},
                    {"label": "LONG FILES", "detail": "Gemini for PDFs & Docs"},
                    {"label": "WRITING", "detail": "Claude or ChatGPT for drafts"},
                ],
                "bullets": ["Start free before upgrading"],
                "urdu_voice": "تحقیق کے لیے پرپلیکسٹی، لمبی فائلز کے لیے جیمنی، اور لکھائی یا کوڈ کے لیے کلاڈ یا چیٹ جی پی ٹی بہترین ہیں۔",
            },
            {
                "role": "point",
                "visual": "comparison",
                "label": "AVOID VS DO",
                "heading": "Stop Paying for Overlap",
                "highlight_word": "Overlap",
                "chart_data": {
                    "left_title": "OLD WAY",
                    "left_points": ["Buying 3 paid tools blindly"],
                    "right_title": "SMART WAY",
                    "right_points": ["Master 2 free tiers first"],
                },
                "bullets": ["Free tiers cover most needs"],
                "urdu_voice": "تین پیڈ پلانز لینے کے بجائے پہلے دو فری ٹولز اچھی طرح سیکھیں۔",
            },
            {
                "role": "outro",
                "label": "AI WITH AFTAB",
                "heading": "Follow @aiwithaftab",
                "bullets": ["Daily AI Tools · Guardrails · Automation"],
                "urdu_voice": "مزید ایسے ہی پریکٹیکل اے آئی گائیڈز کے لیے اے آئی ود آفتاب فالو کریں اور کمنٹ میں سوال پوچھیں۔",
            },
        ],
        "source": "fallback_guide_reel",
    }
