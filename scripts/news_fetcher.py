"""
100% FREE Latest AI News Fetcher (RSS feeds — zero API keys, zero paid subscriptions).
Deduplicates against already-posted URLs in state/history.json.
"""

from __future__ import annotations

import html
import re
import xml.etree.ElementTree as ET
from typing import List, Optional, Set

import requests

RSS_FEEDS = [
    ("TechCrunch AI", "https://techcrunch.com/category/artificial-intelligence/feed/"),
    ("The Verge AI", "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml"),
    ("AI News", "https://www.artificialintelligence-news.com/feed/"),
    ("VentureBeat AI", "https://venturebeat.com/category/ai/feed/"),
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; aiwithaftab-newsbot/1.0; +https://github.com/aftabhussa/aiwithaftab-autopost)"
}


def _strip_html(text: str) -> str:
    if not text:
        return ""
    cleaned = re.sub(r"<[^>]+>", " ", text)
    cleaned = html.unescape(cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def _parse_feed(source: str, xml_bytes: bytes) -> List[dict]:
    items: List[dict] = []
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        return items

    # RSS 2.0 (<item>)
    for node in root.findall(".//item")[:10]:
        title = _strip_html(node.findtext("title") or "")
        link = (node.findtext("link") or "").strip()
        desc = _strip_html(node.findtext("description") or "")
        pub = (node.findtext("pubDate") or "").strip()
        if title and link:
            items.append({
                "source": source,
                "title": title,
                "link": link,
                "summary": desc[:420],
                "published": pub,
            })

    if items:
        return items

    # Atom (<entry>)
    ns = {"a": "http://www.w3.org/2005/Atom"}
    for entry in root.findall(".//a:entry", ns)[:10]:
        title = _strip_html(entry.findtext("a:title", default="", namespaces=ns))
        link_el = entry.find("a:link", ns)
        link = (link_el.attrib.get("href", "") if link_el is not None else "").strip()
        summary = _strip_html(
            entry.findtext("a:summary", default="", namespaces=ns)
            or entry.findtext("a:content", default="", namespaces=ns)
        )
        pub = (
            entry.findtext("a:updated", default="", namespaces=ns)
            or entry.findtext("a:published", default="", namespaces=ns)
        ).strip()
        if title and link:
            items.append({
                "source": source,
                "title": title,
                "link": link,
                "summary": summary[:420],
                "published": pub,
            })
    return items


def fetch_latest_ai_news(used_urls: Set[str]) -> Optional[dict]:
    """Return the freshest unseen AI news article across free RSS feeds."""
    for source, url in RSS_FEEDS:
        try:
            resp = requests.get(url, headers=HEADERS, timeout=15)
            if resp.status_code != 200:
                continue
            entries = _parse_feed(source, resp.content)
            for item in entries:
                if item["link"] not in used_urls:
                    return item
        except Exception as exc:
            print(f"[news_fetcher] {source} skipped: {exc}")
            continue
    return None
