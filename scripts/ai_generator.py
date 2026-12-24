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


def _build_prompt(pillar: str, slot_index: int, date_str: str) -> str:
    meta = PILLAR_META[pillar]
    layout = VALID_LAYOUTS[slot_index % len(VALID_LAYOUTS)]
    layout_spec = {
        "checklist": '"items": ["short line 1", "short line 2", "short line 3", "short line 4"] (4 strings, <= 65 chars each)',
        "tool_card": '"items": [["LABEL 1", "short desc"], ["LABEL 2", "short desc"], ["LABEL 3", "short desc"]] (3 pairs, desc <= 80 chars)',
        "myth_fact": '"items": [["MYTH / OLD WAY", "short text <= 90 chars"], ["REALITY / SMART WAY", "short text <= 90 chars"]] (2 pairs)',
        "prompt_box": '"items": ["line 1", "line 2", "line 3", "line 4"] (4 prompt lines, <= 52 chars each)',
        "stat_tip": '"items": ["point 1 <= 75 chars", "point 2 <= 75 chars", "point 3 <= 75 chars"] (3 strings)',
    }[layout]

    return f"""Create ONE crisp, high-value educational social media post for the Facebook & Instagram page @aiwithaftab.
Date: {date_str}, Slot: {slot_index + 1}
Pillar: {meta['label']} (educate beginners, students, creators, and small business owners about AI tools, AI learning, AI for businesses, and AI automation skills).
Layout: {layout}

Return ONLY a valid raw JSON object (NO markdown fences, NO commentary) with these exact keys:
- "title": uppercase headline (<= 18 chars, punchy, NO emojis)
- "highlight": uppercase highlighter line (<= 22 chars, punchy, NO emojis)
- "badge": short uppercase pill label (<= 18 chars, NO emojis)
- "subtitle": 1 concise sentence (<= 85 chars, NO emojis)
- {layout_spec}
- "cta": uppercase bottom CTA (<= 34 chars, NO emojis)
- "caption": engaging Facebook/Instagram caption (350-650 chars, short lines, 2-4 tasteful emojis, ends with a question for comments). Do NOT include hashtags (they are appended automatically).

Rules:
- Avoid hype, clickbait, or fake stats. Teach something genuinely useful and specific.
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
        items = normalized_items[:3 if layout == "tool_card" else 2]
    else:
        items = [str(x)[:90] for x in items[:4]]

    return {
        "id": f"ai_{date_str}_{slot_index + 1:02d}_{pillar.lower()}",
        "pillar": pillar,
        "layout": layout,
        "badge": str(data["badge"]).upper()[:22],
        "title": str(data["title"]).upper()[:24],
        "highlight": str(data["highlight"]).upper()[:26],
        "subtitle": str(data["subtitle"])[:110],
        "items": items,
        "cta": str(data["cta"]).upper()[:42],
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
