"""
Official LinkedIn Posts API & Images API client (100% Free self-serve tier).

Uses ONLY official LinkedIn REST endpoints (no paid tools, no Zapier, no scraping):
  - GET  https://api.linkedin.com/v2/userinfo                     (openid + profile -> person URN)
  - POST https://api.linkedin.com/rest/images?action=initializeUpload
  - PUT  <uploadUrl>                                               (direct JPEG binary upload)
  - POST https://api.linkedin.com/rest/posts                       (w_member_social)

Security:
  - Never prints or leaks LINKEDIN_ACCESS_TOKEN in logs or exception messages.
  - Properly escapes all 15 LinkedIn 'little' text format reserved characters so posts
    with parentheses, brackets, @handles, or symbols are never silently truncated.
"""

from __future__ import annotations

import os
import pathlib
import re
from typing import Optional, Tuple

import requests

DEFAULT_LINKEDIN_API_VERSION = "202611"
USERINFO_URL = "https://api.linkedin.com/v2/userinfo"
IMAGES_INIT_URL = "https://api.linkedin.com/rest/images?action=initializeUpload"
POSTS_URL = "https://api.linkedin.com/rest/posts"

# All 15 reserved characters in LinkedIn's little text format (must be backslash-escaped)
_LITTLE_RESERVED_RE = re.compile(r"([\\|{}@\[\]()<>#*_~])")
# Trailing hashtag matcher (simple ASCII hashtags at end of post, e.g. #AIAutomation)
_HASHTAG_RE = re.compile(r"^#([A-Za-z][A-Za-z0-9_]{1,49})$")


def get_api_version() -> str:
    return os.getenv("LINKEDIN_API_VERSION", DEFAULT_LINKEDIN_API_VERSION).strip() or DEFAULT_LINKEDIN_API_VERSION


def _redact_secret(text: str, secret: str) -> str:
    if not text:
        return ""
    if secret and len(secret) >= 6:
        return text.replace(secret, "[REDACTED]")
    return text


def _rest_headers(access_token: str, json_content: bool = True) -> dict:
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Linkedin-Version": get_api_version(),
        "X-Restli-Protocol-Version": "2.0.0",
    }
    if json_content:
        headers["Content-Type"] = "application/json"
    return headers


def escape_little_text(text: str) -> str:
    """Escape all 15 reserved LinkedIn little-text characters so API never truncates commentary."""
    if not text:
        return ""
    return _LITTLE_RESERVED_RE.sub(r"\\\1", text)


def format_commentary_for_api(body_text: str, hashtags_line: str = "") -> str:
    """
    Build LinkedIn-safe commentary using little-text escaping for body copy
    and clean plain inline #Hashtag tokens (avoiding literal '{hashtag|#|...}'
    rendering on LinkedIn's /rest/posts personal profile feed).
    """
    clean_body = str(body_text or "").strip()
    escaped_body = escape_little_text(clean_body)

    tag_tokens: list[str] = []
    for raw in str(hashtags_line or "").split():
        m = _HASHTAG_RE.match(raw.strip())
        if m:
            tag_tokens.append(f"#{m.group(1)}")
        elif raw.strip():
            tag_tokens.append(escape_little_text(raw.strip()))

    if tag_tokens:
        # Keep trailing hashtag line concise (max 5 tags on LinkedIn)
        return f"{escaped_body}\n\n{' '.join(tag_tokens[:5])}"
    return escaped_body


def _raise_api_error(context: str, resp: requests.Response, token: str) -> None:
    status = resp.status_code
    body = _redact_secret((resp.text or "")[:400], token)
    hint = ""
    if status == 401:
        hint = " (Token invalid or expired — LinkedIn OAuth tokens expire ~60 days; regenerate and update GitHub Secret LINKEDIN_ACCESS_TOKEN.)"
    elif status == 403:
        hint = " (Permission denied — confirm 'Share on LinkedIn' and 'Sign In with LinkedIn using OpenID Connect' products are added and scopes include openid, profile, w_member_social.)"
    elif status == 426:
        hint = f" (LinkedIn-Version '{get_api_version()}' deprecated — update LINKEDIN_API_VERSION to a current YYYYMM release.)"
    raise RuntimeError(f"LinkedIn API {context} failed [{status}]: {body}{hint}")


def get_userinfo(access_token: str) -> dict:
    """Fetch authenticated member info via OpenID Connect userinfo endpoint."""
    if not access_token:
        raise ValueError("Missing LINKEDIN_ACCESS_TOKEN")
    resp = requests.get(
        USERINFO_URL,
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=20,
    )
    if resp.status_code != 200:
        _raise_api_error("userinfo", resp, access_token)
    data = resp.json()
    sub = str(data.get("sub", "")).strip()
    if not sub:
        raise RuntimeError("LinkedIn userinfo response did not include 'sub' identifier.")
    data["person_urn"] = f"urn:li:person:{sub}"
    return data


def initialize_image_upload(access_token: str, person_urn: str) -> Tuple[str, str]:
    """Initialize a LinkedIn Images API upload and return (upload_url, image_urn)."""
    if not person_urn.startswith("urn:li:person:"):
        raise ValueError(f"LINKEDIN_PERSON_URN must start with 'urn:li:person:' (got invalid format).")
    payload = {
        "initializeUploadRequest": {
            "owner": person_urn,
        }
    }
    resp = requests.post(
        IMAGES_INIT_URL,
        headers=_rest_headers(access_token, json_content=True),
        json=payload,
        timeout=30,
    )
    if resp.status_code not in (200, 201):
        _raise_api_error("images initializeUpload", resp, access_token)
    val = resp.json().get("value") or {}
    upload_url = str(val.get("uploadUrl", "")).strip()
    image_urn = str(val.get("image", "")).strip()
    if not upload_url or not image_urn:
        raise RuntimeError("LinkedIn initializeUpload response missing uploadUrl or image URN.")
    return upload_url, image_urn


def upload_image_bytes(upload_url: str, access_token: str, image_path: pathlib.Path) -> None:
    """PUT binary JPEG image directly to LinkedIn's uploadUrl."""
    path = pathlib.Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Image file not found: {path}")
    data = path.read_bytes()
    content_type = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    resp = requests.put(
        upload_url,
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": content_type,
        },
        data=data,
        timeout=60,
    )
    if resp.status_code not in (200, 201, 202):
        _raise_api_error("image binary upload", resp, access_token)


def publish_post(
    access_token: str,
    person_urn: str,
    body_text: str,
    hashtags_line: str = "",
    image_path: Optional[pathlib.Path] = None,
    alt_text: Optional[str] = None,
    visibility: str = "PUBLIC",
) -> dict:
    """
    Publish an organic post (text-only OR single image) to a personal LinkedIn profile.
    Returns {"post_urn": ..., "image_urn": ..., "status_code": ...}.
    """
    if not access_token:
        raise ValueError("Missing LINKEDIN_ACCESS_TOKEN")
    if not person_urn.startswith("urn:li:person:"):
        raise ValueError("LINKEDIN_PERSON_URN must be in format 'urn:li:person:<ID>'")

    image_urn: Optional[str] = None
    if image_path is not None:
        upload_url, image_urn = initialize_image_upload(access_token, person_urn)
        upload_image_bytes(upload_url, access_token, image_path)

    commentary = format_commentary_for_api(body_text, hashtags_line)
    # LinkedIn Posts API hard cap: 3000 characters
    if len(commentary) > 2990:
        commentary = commentary[:2985].rstrip() + "..."

    payload: dict = {
        "author": person_urn,
        "commentary": commentary,
        "visibility": visibility,
        "distribution": {
            "feedDistribution": "MAIN_FEED",
            "targetEntities": [],
            "thirdPartyDistributionChannels": [],
        },
        "lifecycleState": "PUBLISHED",
        "isReshareDisabledByAuthor": False,
    }

    if image_urn:
        media: dict = {"id": image_urn}
        if alt_text:
            media["altText"] = str(alt_text)[:300]
        payload["content"] = {"media": media}

    resp = requests.post(
        POSTS_URL,
        headers=_rest_headers(access_token, json_content=True),
        json=payload,
        timeout=30,
    )
    if resp.status_code not in (200, 201):
        _raise_api_error("create post", resp, access_token)

    post_urn = resp.headers.get("x-restli-id") or resp.headers.get("X-RestLi-Id") or ""
    return {
        "post_urn": post_urn,
        "image_urn": image_urn,
        "status_code": resp.status_code,
        "api_version": get_api_version(),
    }
