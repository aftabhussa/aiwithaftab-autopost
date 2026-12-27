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
GROWTH_ANGLES = [
    ("SAVE_MAGNET", "Give a concrete, step-by-step blueprint people immediately bookmark to use later. End caption with a Save reminder + 1 specific question."),
    ("AUTHORITY_TAKE", "Share a sharp, grounded consultant opinion on a common mistake businesses or learners make with AI. No hype — clear practical judgment. End with a real debate question."),
    ("COST_REALITY", "Break down what is genuinely FREE vs worth paying for so founders avoid wasted subscriptions. End asking what AI tool eats their budget or time."),
    ("CLIENT_BLUEPRINT", "Show a practical workflow an AI Consultant builds for small businesses (leads, support, SOPs, content, reporting). Do NOT invent fake client names or fake revenue numbers. End inviting viewers to comment their #1 bottleneck."),
    ("SHARE_WORTHY_INSIGHT", "Explain a complex AI concept (agents, RAG, webhooks, evals, models) in plain, crisp founder language so readers share it with a teammate or student friend."),
    ("DEBATE_HOOK", "Compare two approaches honestly (free vs paid, simple workflow vs overbuilt agent, manual vs automated) and take a clear stance. End with a sharp A-vs-B comment prompt."),
]


def _pick_growth_angle(slot_index: int, date_str: str) -> tuple[str, str]:
    import datetime as _dt
    try:
        day_num = _dt.date.fromisoformat(date_str).toordinal()
    except ValueError:
        day_num = 1
    return GROWTH_ANGLES[(day_num + slot_index) % len(GROWTH_ANGLES)]


def _build_prompt(pillar: str, slot_index: int, date_str: str) -> str:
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
    return f"""You are Aftab Hussain (@aiwithaftab), an AI Agent, Automation & Consultant educator and entrepreneur.
Write ONE high-authority, high-engagement educational social media post designed to grow real followers, saves, comments, and shares.
Date: {date_str}, Slot: {slot_index + 1}
Pillar: {meta['label']} (core focus: AI Guardrails + How to Make Money with AI / 2027 Roadmap; plus AI tools, AI learning, AI for businesses, AI automation skills).{guardrail_hint}
Strategic Growth Angle: {angle_name} — {angle_rule}
Layout: {layout}

Return ONLY a valid raw JSON object (NO markdown fences, NO commentary) with these exact keys:
- "title": sharp uppercase headline (<= 22 chars, authority/benefit-driven, NO emojis)
- "highlight": punchy uppercase second line (<= 24 chars, NO emojis)
- "badge": short uppercase topic key (<= 18 chars, NO emojis, internal metadata only)
- "subtitle": 1 concise sharp sentence (<= 88 chars, NO emojis)
- {layout_spec}
- "cta": uppercase bottom CTA (<= 36 chars, NO emojis — e.g. "DM 'AUDIT' FOR WORKFLOW HELP")
- "caption": scroll-stopping Facebook/Instagram caption (450-750 chars, natural English with occasional subtle Roman Urdu connector ONLY where it feels authentic):
    * Line 1: bold, specific thumb-stopping hook (no fluff!)
    * Short 1-2 line paragraphs; use single newlines between numbered list items (no blank lines between 1., 2., 3.)
    * Clear consultant-level takeaway (show real judgment, NOT generic textbook definitions)
    * Final line: 1 specific question or A-vs-B prompt to spark real comments (NO hashtags — appended automatically).

STRICT ANTI-GENERIC RULES:
- BANNED cliché words/phrases: "In today's fast-paced world", "game-changer", "revolutionize", "unlock the power", "unleash", "delve", "let's dive in", "skyrocket", "secret hack".
- Do NOT mention Contra or external freelancer marketplaces.
- Do NOT invent fake revenue figures, fake client counts, fake testimonials, or unverified prices.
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
        "caption": str(data["caption"]).strip(),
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


def generate_live_post(pillar: str, slot_index: int, date_str: str) -> Optional[dict]:
    """Try Gemini free tier, then Groq free tier. Returns None if unavailable."""
    prompt = _build_prompt(pillar, slot_index, date_str)
    for caller in (_call_gemini, _call_groq):
        raw = caller(prompt)
        if not raw:
            continue
        parsed = _extract_json(raw)
        if not parsed:
            continue
        post = _normalize_post(parsed, pillar, slot_index, date_str)
        if post:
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
        text_post = str(data["text_post"]).strip()
        if link and link not in text_post:
            text_post = f"{text_post}\n\nRead more: {link}"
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
        f"Read more: {link}\n\n"
        f"How do you think this impacts creators and small businesses? Drop your take below! 👇"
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
    """Generate a professional 30-50 second (6-scene) educational Pakistani Urdu Reel script."""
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
Write a PROFESSIONAL, informative vertical Reel script (32 to 48 SECONDS spoken — roughly 90 to 118 simple Urdu words TOTAL!).
Date: {date_str}, Slot: {slot_index + 1}
{news_ctx}

Return ONLY a valid raw JSON object (NO markdown fences) with these exact keys:
- "topic": short uppercase category label (<= 18 chars, e.g. "{topic_label}", ASCII only, NO emojis)
- "title": clear informative title (<= 26 chars, ASCII only, NO emojis, NO clickbait like "WAIT! 3-SEC HOOK")
- "highlight": concise subtitle (<= 30 chars, ASCII only, NO emojis)
- "caption": helpful FB/IG Reel caption (Roman Urdu + English mix, 350-600 chars, 2-3 tasteful emojis, ends with a practical question). No hashtags.
- "scenes": EXACTLY 6 scene objects in this exact order (vary "visual" across scenes so the Reel looks professionally edited with charts, graphs, arrows, and comparisons — NEVER repeat the same visual twice in a row!):
    1) {{"role": "intro", "label": "{topic_label}", "heading": "strong, direct 5-8 word opening statement (NO 'WAIT' or '3-SEC HOOK'!)", "highlight_word": "1 key word from heading", "bullets": ["concise context line <= 38 chars", "who this helps <= 38 chars"], "urdu_voice": "natural conversational Pakistani Urdu opening (14-18 words) that states the exact problem or update immediately"}}
    2) {{"role": "point", "visual": "flow_diagram", "label": "HOW IT WORKS", "heading": "informative heading <= 28 chars", "highlight_word": "1 key word", "chart_data": [{{"label": "TRIGGER", "detail": "short step <= 34 chars"}}, {{"label": "AI MODEL", "detail": "short step <= 34 chars"}}, {{"label": "CHECK", "detail": "short step <= 34 chars"}}], "bullets": ["fallback tip <= 42 chars", "practical detail <= 42 chars"], "urdu_voice": "smooth, clear spoken Urdu explanation (18-24 words)"}}
    3) {{"role": "point", "visual": "bar_chart", "label": "MODEL / TOOL FIT", "heading": "informative heading <= 28 chars", "highlight_word": "1 key word", "chart_data": [{{"label": "Option A", "value": 90, "note": "short reason <= 22 chars"}}, {{"label": "Option B", "value": 72, "note": "short reason <= 22 chars"}}, {{"label": "Option C", "value": 54, "note": "short reason <= 22 chars"}}], "chart_note": "ILLUSTRATIVE COMPARISON INDEX", "bullets": ["concrete tip/tool <= 42 chars"], "urdu_voice": "smooth, clear spoken Urdu explanation (18-24 words)"}}
    4) {{"role": "point", "visual": "comparison", "label": "OLD VS SMART WAY", "heading": "informative heading <= 28 chars", "highlight_word": "1 key word", "chart_data": {{"left_title": "OLD / MANUAL", "left_points": ["specific pain <= 46 chars"], "right_title": "AI WORKFLOW", "right_points": ["specific fix <= 46 chars"]}}, "bullets": ["old way <= 42 chars", "smart way <= 42 chars"], "urdu_voice": "smooth, clear spoken Urdu explanation (18-24 words)"}}
    5) {{"role": "point", "visual": "line_trend", "label": "KEY TAKEAWAY", "heading": "concise summary <= 28 chars", "highlight_word": "1 key word", "chart_data": {{"x_labels": ["DAY 1", "WK 1", "WK 2", "MO 1"], "values": [20, 45, 72, 90], "note": "CONCEPTUAL TREND"}}, "bullets": ["exact action to try today <= 42 chars", "cost/time reality <= 42 chars"], "urdu_voice": "practical summary in natural Urdu (15-20 words)"}}
    6) {{"role": "outro", "label": "AI WITH AFTAB", "heading": "FOLLOW FOR DAILY AI GUIDES", "bullets": ["Tools · Models · Automation · Business"], "urdu_voice": "اگر یہ معلومات مفید لگی تو پیج فالو کر لیں اور اگلا موضوع کمنٹ میں ضرور بتائیں۔"}}

STRICT PRONUNCIATION & VISUAL RULES:
- Every "label", "heading", "highlight_word", "chart_data", and "bullets" entry MUST be plain ASCII English (NO Urdu script on screen, NO emojis, NO hype words like "WAIT!", "STOP!", "3-SEC HOOK", or "SECRET!").
- Every bar_chart/line_trend MUST be clearly marked as "ILLUSTRATIVE COMPARISON INDEX" or "CONCEPTUAL TREND" — never invent fake revenue numbers or unverified stats!
- Every "urdu_voice" MUST be written in CLEAN, NATURAL, EVERYDAY PAKISTANI URDU SCRIPT (اردو) — transliterate common tech words phonetically into Urdu script so the voice pronounces EVERY word accurately and smoothly with zero glitches (examples: اے آئی, چیٹ جی پی ٹی, جیمنی, کلاڈ, آٹومیشن, ای کامرس, ویڈیو ایڈیٹنگ, ایجنٹ, ویب سائٹ, اسٹوڈنٹس, فری, ٹولز, ماڈل, بزنس). Do NOT mix raw Latin words inside "urdu_voice"!
- Avoid stiff literal translations or robotic filler. Write how a knowledgeable Pakistani teacher actually talks calmly and clearly.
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
        if isinstance(scenes, list) and len(scenes) >= 5 and all(
            isinstance(s, dict) and s.get("heading") and s.get("urdu_voice") for s in scenes
        ):
            scenes[0]["role"] = "intro"
            for i in range(1, len(scenes) - 1):
                scenes[i]["role"] = "point"
            scenes[-1]["role"] = "outro"
            link = (news_article or {}).get("link", "")
            caption = str(data.get("caption", "")).strip()
            if link and link not in caption:
                caption = f"{caption}\n\nSource: {link}"
            return {
                "id": f"reel_{date_str}_{slot_index + 1:02d}_{pillar.lower()}",
                "pillar": pillar,
                "topic": str(data.get("topic", topic_label)).upper()[:20],
                "is_news": bool(news_article),
                "news_url": link,
                "series_label": f"{str(data.get('topic', topic_label)).upper()[:20]} · @AIWITHAFTAB",
                "title": str(data.get("title", topic_label)).upper()[:28],
                "highlight": str(data.get("highlight", "PRACTICAL GUIDE")).upper()[:30],
                "caption": caption,
                "scenes": scenes[:6],
                "source": "live_ai_reel",
            }

    # Professional Urdu fallback Reel script (clean Urdu phonetics, ~36s!)
    return {
        "id": f"reel_{date_str}_{slot_index + 1:02d}_guide_fb",
        "pillar": pillar,
        "topic": "MODEL GUIDE",
        "is_news": bool(news_article),
        "news_url": (news_article or {}).get("link", ""),
        "series_label": "MODEL GUIDE · @AIWITHAFTAB",
        "title": "WHICH AI MODEL TO USE",
        "highlight": "AND WHEN TO SWITCH",
        "caption": "Har kaam ke liye ek hi AI model use karne se behtar hai sahi model pick karein. Save karein aur comment karein aapko kis topic par agla guide chahiye!",
        "scenes": [
            {
                "role": "intro",
                "label": "MODEL GUIDE",
                "heading": "Which AI Model Should You Use?",
                "highlight_word": "Model",
                "bullets": ["Match the model to the exact task", "Save time & avoid wasted plans"],
                "urdu_voice": "ہر کام کے لیے ایک ہی اے آئی ماڈل استعمال کرنا ضروری نہیں ہوتا۔ آئیے جانتے ہیں کون سا ماڈل کس کام کے لیے بہتر ہے۔",
            },
            {
                "role": "point",
                "visual": "bar_chart",
                "label": "TASK FIT INDEX",
                "heading": "Strengths by Core Task",
                "highlight_word": "Strengths",
                "chart_data": [
                    {"label": "Claude", "value": 92, "note": "Writing & coding"},
                    {"label": "Gemini", "value": 84, "note": "Docs & Workspace"},
                    {"label": "Perplexity", "value": 78, "note": "Cited research"},
                ],
                "chart_note": "ILLUSTRATIVE COMPARISON INDEX",
                "bullets": ["Claude: clean writing & code editing", "Test free tier before upgrading"],
                "urdu_voice": "صاف ستھری تحریر اور کوڈنگ کے لیے کلاڈ بہترین سمجھا جاتا ہے، خاص طور پر لمبے اور پیچیدہ ڈرافٹس کے لیے۔",
            },
            {
                "role": "point",
                "visual": "flow_diagram",
                "label": "DECISION FLOW",
                "heading": "Pick the Right Tool Fast",
                "highlight_word": "Right",
                "chart_data": [
                    {"label": "RESEARCH", "detail": "Perplexity for cited live answers"},
                    {"label": "LONG FILES", "detail": "Gemini for PDFs & Workspace"},
                    {"label": "DRAFTING", "detail": "Claude or ChatGPT for clean polish"},
                ],
                "bullets": ["Perplexity: cited web sources", "Gemini: Google docs & long context"],
                "urdu_voice": "مستند تحقیق اور تازہ معلومات کے لیے پرپلیکسٹی استعمال کریں، جبکہ لمبی فائلز اور گوگل ورک اسپیس کے لیے جیمنی بہت مددگار ہے۔",
            },
            {
                "role": "point",
                "visual": "comparison",
                "label": "OLD VS SMART WAY",
                "heading": "Stop Paying for Overlap",
                "highlight_word": "Overlap",
                "chart_data": {
                    "left_title": "RANDOM SUBSCRIPTIONS",
                    "left_points": ["Using one tool for everything & paying extra"],
                    "right_title": "FOCUSED STACK",
                    "right_points": ["Master 2 free tiers, upgrade only 1 bottleneck"],
                },
                "bullets": ["Random plans waste money", "Focused stack saves hours"],
                "urdu_voice": "روزمرہ پلاننگ، آئیڈیاز اور عام سوالات کے لیے چیٹ جی پی ٹی ایک متوازن اور آسان آپشن رہتا ہے۔",
            },
            {
                "role": "point",
                "visual": "line_trend",
                "label": "KEY TAKEAWAY",
                "heading": "Start Free, Scale With ROI",
                "highlight_word": "ROI",
                "chart_data": {
                    "x_labels": ["DAY 1", "WK 1", "WK 2", "MO 1"],
                    "values": [20, 44, 70, 90],
                    "note": "CONCEPTUAL PRODUCTIVITY TREND",
                },
                "bullets": ["Master 2 free tools first", "Upgrade only your main bottleneck"],
                "urdu_voice": "پہلے دو مفت ٹولز اچھی طرح سیکھیں۔ پیسے صرف اسی وقت خرچ کریں جب کوئی ٹول واقعی آپ کا وقت یا کاروبار بچا رہا ہو۔",
            },
            {
                "role": "outro",
                "label": "AI WITH AFTAB",
                "heading": "Follow for Daily AI Guides",
                "bullets": ["Tools · Models · Automation · Business"],
                "urdu_voice": "اگر یہ رہنمائی مفید لگی تو پیج فالو کر لیں اور کمنٹ میں بتائیں اگلی ویڈیو کس موضوع پر بنائی جائے۔",
            },
        ],
        "source": "fallback_guide_reel",
    }
