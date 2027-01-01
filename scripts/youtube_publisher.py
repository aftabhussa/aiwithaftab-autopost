"""
Official YouTube Data API v3 Shorts Publisher for AI With Aftab (@aiwithaftab).

Uses OAuth 2.0 refresh token credentials stored exclusively in environment variables
(or GitHub Actions Secrets — never hardcoded or committed):
  - YOUTUBE_CLIENT_ID
  - YOUTUBE_CLIENT_SECRET
  - YOUTUBE_REFRESH_TOKEN
  - YOUTUBE_PRIVACY_STATUS (optional: unlisted | private | public; default: unlisted)
"""

from __future__ import annotations

import os
import pathlib
import random
import time
from typing import Dict, List, Optional

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

YOUTUBE_SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]
TOKEN_URI = "https://oauth2.googleapis.com/token"
RETRIABLE_STATUS_CODES = {500, 502, 503, 504}
VALID_PRIVACY = ("unlisted", "private", "public")


def _get_youtube_service():
    client_id = os.getenv("YOUTUBE_CLIENT_ID", "").strip()
    client_secret = os.getenv("YOUTUBE_CLIENT_SECRET", "").strip()
    refresh_token = os.getenv("YOUTUBE_REFRESH_TOKEN", "").strip()
    if not (client_id and client_secret and refresh_token):
        raise RuntimeError(
            "Missing YouTube OAuth secrets: YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET, "
            "and YOUTUBE_REFRESH_TOKEN. Run scripts/setup_youtube_oauth.py locally once "
            "and follow YOUTUBE_SETUP.md."
        )

    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri=TOKEN_URI,
        client_id=client_id,
        client_secret=client_secret,
        scopes=YOUTUBE_SCOPES,
    )
    creds.refresh(Request())
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def verify_youtube_auth() -> Dict[str, str]:
    """Verify OAuth refresh token and return the connected YouTube channel details."""
    yt = _get_youtube_service()
    resp = yt.channels().list(part="snippet,statistics", mine=True).execute()
    items = resp.get("items", [])
    if not items:
        raise RuntimeError("No YouTube channel found on the authenticated Google account.")
    ch = items[0]
    snippet = ch.get("snippet", {})
    stats = ch.get("statistics", {})
    return {
        "channel_id": str(ch.get("id", "")),
        "title": str(snippet.get("title", "")),
        "custom_url": str(snippet.get("customUrl", "")),
        "subscribers": str(stats.get("subscriberCount", "hidden")),
        "videos": str(stats.get("videoCount", "0")),
    }


def _sanitize_title(title: str) -> str:
    cleaned = " ".join(title.replace("<", "").replace(">", "").split()).strip()
    if not cleaned:
        cleaned = "AI Update — AI With Aftab"
    # Strip trailing #Shorts from title so grids don't truncate real hook words (#Shorts stays in description)
    cleaned = cleaned.replace("#Shorts", "").replace("#shorts", "").strip(" :-|")
    return " ".join(cleaned.split())[:100]


def _sanitize_tags(tags: Optional[List[str]]) -> List[str]:
    base = tags or [
        "AI",
        "AI With Aftab",
        "AI Tools",
        "AI News",
        "AI Automation",
        "Urdu AI",
        "Shorts",
    ]
    out: List[str] = []
    total_len = 0
    seen = set()
    for raw in base:
        t = " ".join(str(raw).replace("<", "").replace(">", "").replace("#", "").split()).strip()
        if not t or t.lower() in seen:
            continue
        # YouTube counts comma-separated tag characters toward the 500-char limit
        add_len = len(t) + (1 if out else 0)
        if total_len + add_len > 460:
            break
        seen.add(t.lower())
        out.append(t)
        total_len += add_len
    return out


def set_youtube_thumbnail(video_id: str, image_path: pathlib.Path) -> Dict[str, str]:
    """Attach a custom thumbnail (JPEG/PNG < 2 MB) via thumbnails.set.

    Requires the channel to be phone-verified for custom thumbnails
    (https://www.youtube.com/verify). Raises RuntimeError with guidance otherwise.
    """
    if not image_path.exists():
        raise FileNotFoundError(f"Thumbnail not found: {image_path}")
    if image_path.stat().st_size > 2 * 1024 * 1024:
        raise ValueError(f"Thumbnail exceeds 2 MB YouTube limit: {image_path}")
    mime = "image/png" if image_path.suffix.lower() == ".png" else "image/jpeg"
    yt = _get_youtube_service()
    last_exc: Optional[Exception] = None
    for attempt in range(4):
        try:
            resp = yt.thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(str(image_path), mimetype=mime, resumable=False),
            ).execute()
            items = resp.get("items", [{}])
            best = items[0].get("maxres") or items[0].get("high") or items[0].get("default") or {}
            return {"video_id": video_id, "thumbnail_url": str(best.get("url", ""))}
        except HttpError as exc:
            last_exc = exc
            status = exc.resp.status
            body = exc.content.decode("utf-8", errors="replace") if hasattr(exc, "content") else str(exc)
            if status == 403:
                raise RuntimeError(
                    "YouTube refused the custom thumbnail (403). Verify your channel once at "
                    "https://www.youtube.com/verify to unlock custom thumbnails. Details: " + body[:300]
                ) from exc
            if status in RETRIABLE_STATUS_CODES or status == 404:
                # 404 can happen for a few seconds right after upload while the video registers
                time.sleep(5 * (attempt + 1))
                continue
            raise
    raise RuntimeError(f"thumbnails.set failed after retries: {last_exc}")


def upload_youtube_short(
    video_path: pathlib.Path,
    title: str,
    description: str,
    tags: Optional[List[str]] = None,
    privacy_status: str = "unlisted",
    category_id: str = "28",  # Science & Technology
    default_language: str = "ur",
) -> Dict[str, str]:
    """Upload a vertical 9:16 MP4 Short via official resumable YouTube Data API v3."""
    if not video_path.exists() or video_path.stat().st_size < 16384:
        raise FileNotFoundError(f"Short video missing or empty: {video_path}")

    privacy = (privacy_status or "unlisted").strip().lower()
    if privacy not in VALID_PRIVACY:
        privacy = "unlisted"

    safe_title = _sanitize_title(title)
    safe_desc = description.replace("<", "").replace(">", "").strip()[:4900]
    if "#shorts" not in safe_desc.lower():
        safe_desc = f"{safe_desc}\n\n#Shorts".strip()[:4900]

    body = {
        "snippet": {
            "title": safe_title,
            "description": safe_desc,
            "tags": _sanitize_tags(tags),
            "categoryId": category_id,
            "defaultLanguage": default_language,
            "defaultAudioLanguage": default_language,
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
            "embeddable": True,
            "publicStatsViewable": True,
        },
    }

    yt = _get_youtube_service()
    media = MediaFileUpload(
        str(video_path),
        mimetype="video/mp4",
        chunksize=4 * 1024 * 1024,
        resumable=True,
    )
    request = yt.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media,
    )

    response = None
    retry = 0
    while response is None:
        try:
            status, response = request.next_chunk()
            if status:
                pct = int(status.progress() * 100)
                print(f"[youtube_upload] Uploading... {pct}%")
        except HttpError as exc:
            if exc.resp.status in RETRIABLE_STATUS_CODES and retry < 5:
                retry += 1
                sleep_s = (2 ** retry) + random.random()
                print(f"[youtube_upload] Transient HTTP {exc.resp.status}; retrying in {sleep_s:.1f}s...")
                time.sleep(sleep_s)
                continue
            raise
        except OSError as exc:
            if retry < 5:
                retry += 1
                sleep_s = (2 ** retry) + random.random()
                print(f"[youtube_upload] Network error ({exc}); retrying in {sleep_s:.1f}s...")
                time.sleep(sleep_s)
                continue
            raise

    video_id = str(response.get("id", ""))
    if not video_id:
        raise RuntimeError(f"YouTube upload returned no video ID: {response}")

    return {
        "video_id": video_id,
        "url": f"https://youtube.com/shorts/{video_id}",
        "studio_url": f"https://studio.youtube.com/video/{video_id}/edit",
        "title": safe_title,
        "privacy": privacy,
    }
