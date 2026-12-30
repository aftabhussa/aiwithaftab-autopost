"""
Official Meta Graph API Publisher (100% Free — no Zapier / Buffer / paid middleman).
Publishes a JPEG post to:
  1. Facebook Page (`POST /{FB_PAGE_ID}/photos`)
  2. Instagram Business / Creator (`POST /{IG_USER_ID}/media` -> poll -> `media_publish`)

Requires GitHub Secrets (or local `.env`):
  - META_ACCESS_TOKEN  (Page Access Token or System User Token with pages_manage_posts,
                        pages_read_engagement, instagram_basic, instagram_content_publish)
  - FB_PAGE_ID         (Facebook Page ID for aiwithaftab)
  - IG_USER_ID         (Linked Instagram Professional / Business Account ID)
"""

from __future__ import annotations

import os
import time
from typing import Dict, Optional

import requests

DEFAULT_GRAPH_VERSION = "v21.0"


def _graph_base() -> str:
    version = os.getenv("META_GRAPH_VERSION", DEFAULT_GRAPH_VERSION).strip() or DEFAULT_GRAPH_VERSION
    return f"https://graph.facebook.com/{version}"


def _format_error(resp: requests.Response) -> str:
    try:
        err = resp.json().get("error", {})
        msg = err.get("message", resp.text)
        code = err.get("code", resp.status_code)
        sub = err.get("error_subcode", "")
        return f"Meta API error {code}{'/' + str(sub) if sub else ''}: {msg}"
    except Exception:
        return f"HTTP {resp.status_code}: {resp.text[:300]}"


def wait_for_public_image(image_url: str, timeout_seconds: int = 150, interval: int = 6) -> bool:
    """Poll the GitHub Pages HTTPS URL until it returns HTTP 200 image/* or video/*."""
    deadline = time.time() + timeout_seconds
    attempt = 0
    while time.time() < deadline:
        attempt += 1
        try:
            resp = requests.head(image_url, allow_redirects=True, timeout=15)
            ctype = resp.headers.get("Content-Type", "").lower()
            if resp.status_code == 200 and ("image/" in ctype or "video/" in ctype):
                print(f"[meta] Public media live after {attempt} check(s): {image_url} ({ctype})")
                return True
            print(f"[meta] Waiting for GitHub Pages (attempt {attempt}): HTTP {resp.status_code}, {ctype}")
        except requests.RequestException as exc:
            print(f"[meta] Waiting for GitHub Pages (attempt {attempt}): {exc}")
        time.sleep(interval)
    return False


def get_instagram_quota(ig_user_id: str, access_token: str) -> Optional[Dict[str, int]]:
    """Read live Instagram rolling 24h content publishing quota."""
    url = f"{_graph_base()}/{ig_user_id}/content_publishing_limit"
    params = {"fields": "quota_usage,config", "access_token": access_token}
    try:
        resp = requests.get(url, params=params, timeout=20)
        if resp.status_code != 200:
            print(f"[meta] Quota check warning: {_format_error(resp)}")
            return None
        data = resp.json().get("data", [{}])[0]
        usage = int(data.get("quota_usage", 0))
        total = int(data.get("config", {}).get("quota_total", 100))
        return {"usage": usage, "total": total}
    except Exception as exc:
        print(f"[meta] Quota check skipped: {exc}")
        return None


def _resolve_page_access_token(fb_page_id: str, access_token: str) -> str:
    """Resolve a Page Access Token if a User Token was provided in META_ACCESS_TOKEN."""
    base = _graph_base()
    # If caller is already the target Page, use the token directly.
    try:
        me = requests.get(f"{base}/me", params={"fields": "id,name", "access_token": access_token}, timeout=20).json()
        caller_id = str(me.get("id", ""))
        print(f"[meta] FB caller id={caller_id} target_page={fb_page_id}")
        if caller_id == str(fb_page_id):
            return access_token
    except Exception as exc:
        print(f"[meta] FB caller check skipped: {exc}")

    # Otherwise exchange User/System token for the target Page Access Token.
    try:
        resp = requests.get(
            f"{base}/{fb_page_id}",
            params={"fields": "access_token", "access_token": access_token},
            timeout=20,
        )
        if resp.status_code == 200:
            page_tok = resp.json().get("access_token")
            if page_tok:
                print("[meta] Resolved Page Access Token for Facebook publishing.")
                return page_tok
        else:
            print(f"[meta] Page token lookup warning: {_format_error(resp)}")
    except Exception as exc:
        print(f"[meta] Page token lookup skipped: {exc}")

    # Fallback: check /me/accounts
    try:
        accs = requests.get(
            f"{base}/me/accounts",
            params={"fields": "id,access_token", "access_token": access_token},
            timeout=20,
        ).json()
        for page in accs.get("data", []):
            if str(page.get("id")) == str(fb_page_id) and page.get("access_token"):
                print("[meta] Resolved Page Access Token via /me/accounts.")
                return page["access_token"]
    except Exception:
        pass
    return access_token


def publish_facebook_photo(fb_page_id: str, access_token: str, image_url: str, caption: str) -> dict:
    """Publish a photo post to the Facebook Page using a public HTTPS URL."""
    page_token = _resolve_page_access_token(fb_page_id, access_token)
    url = f"{_graph_base()}/{fb_page_id}/photos"
    payload = {
        "url": image_url,
        "caption": caption,
        "published": "true",
        "access_token": page_token,
    }
    resp = requests.post(url, data=payload, timeout=45)
    if resp.status_code != 200:
        raise RuntimeError(f"Facebook publish failed: {_format_error(resp)}")
    data = resp.json()
    return {"platform": "facebook", "post_id": data.get("post_id") or data.get("id"), "raw": data}


def publish_facebook_text(fb_page_id: str, access_token: str, message: str) -> dict:
    """Publish a native TEXT-ONLY status post to the Facebook Page (used for latest AI news!)."""
    page_token = _resolve_page_access_token(fb_page_id, access_token)
    url = f"{_graph_base()}/{fb_page_id}/feed"
    payload = {
        "message": message,
        "published": "true",
        "access_token": page_token,
    }
    resp = requests.post(url, data=payload, timeout=45)
    if resp.status_code != 200:
        raise RuntimeError(f"Facebook text post failed: {_format_error(resp)}")
    data = resp.json()
    return {"platform": "facebook", "mode": "text", "post_id": data.get("id"), "raw": data}


def publish_facebook_video(fb_page_id: str, access_token: str, video_url: str, title: str, description: str) -> dict:
    """Publish an animated MP4 Reel/Video to the Facebook Page using a public HTTPS URL."""
    page_token = _resolve_page_access_token(fb_page_id, access_token)
    url = f"{_graph_base()}/{fb_page_id}/videos"
    payload = {
        "file_url": video_url,
        "title": title[:120],
        "description": description,
        "published": "true",
        "access_token": page_token,
    }
    resp = requests.post(url, data=payload, timeout=120)
    if resp.status_code != 200:
        raise RuntimeError(f"Facebook video publish failed: {_format_error(resp)}")
    data = resp.json()
    return {"platform": "facebook", "mode": "video", "post_id": data.get("id"), "raw": data}


def post_facebook_comment(fb_page_id: str, access_token: str, post_id: str, message: str) -> Optional[dict]:
    """Post a clean first comment (e.g. source URL) on a published Facebook post/video to avoid caption link penalties."""
    msg = message.strip()
    if not (post_id and msg):
        return None
    page_token = _resolve_page_access_token(fb_page_id, access_token)
    url = f"{_graph_base()}/{post_id}/comments"
    try:
        resp = requests.post(url, data={"message": msg, "access_token": page_token}, timeout=30)
        if resp.status_code != 200:
            print(f"[meta] First-comment warning on {post_id}: {_format_error(resp)}")
            return None
        return resp.json()
    except Exception as exc:
        print(f"[meta] First-comment skipped on {post_id}: {exc}")
        return None


def upload_facebook_video_thumbnail(
    fb_page_id: str,
    access_token: str,
    video_id: str,
    thumb_path: str,
    attempts: int = 3,
) -> Optional[dict]:
    """Attach a custom preferred cover thumbnail to a published Facebook video/Reel."""
    import pathlib

    p = pathlib.Path(thumb_path)
    if not (video_id and p.exists()):
        return None
    page_token = _resolve_page_access_token(fb_page_id, access_token)
    url = f"{_graph_base()}/{video_id}/thumbnails"
    last_err = ""
    for attempt in range(1, attempts + 1):
        try:
            with p.open("rb") as fh:
                mime = "image/png" if p.suffix.lower() == ".png" else "image/jpeg"
                resp = requests.post(
                    url,
                    data={"is_preferred": "true", "access_token": page_token},
                    files={"source": (p.name, fh, mime)},
                    timeout=60,
                )
            if resp.status_code == 200:
                print(f"[meta] FB Reel thumbnail attached -> video_id={video_id} ({p.name})")
                return resp.json()
            last_err = _format_error(resp)
            print(f"[meta] FB thumbnail attempt {attempt}/{attempts} warning: {last_err}")
        except Exception as exc:
            last_err = str(exc)
            print(f"[meta] FB thumbnail attempt {attempt}/{attempts} error: {exc}")
        if attempt < attempts:
            time.sleep(4)
    print(f"[meta] FB thumbnail skipped after {attempts} attempts on {video_id}: {last_err}")
    return None


def publish_instagram_reel(
    ig_user_id: str,
    access_token: str,
    video_url: str,
    caption: str,
    max_poll_seconds: int = 180,
    cover_url: Optional[str] = None,
) -> dict:
    """Two-step Instagram Graph API REELS publish (create REELS container -> poll -> publish)."""
    base = _graph_base()
    quota = get_instagram_quota(ig_user_id, access_token)
    if quota and quota["usage"] >= quota["total"]:
        raise RuntimeError(
            f"Instagram 24h publishing quota reached ({quota['usage']}/{quota['total']}). Skipping safely."
        )

    payload = {
        "media_type": "REELS",
        "video_url": video_url,
        "caption": caption,
        "share_to_feed": "true",
        "access_token": access_token,
    }
    if cover_url:
        payload["cover_url"] = cover_url
        print(f"[meta] IG Reel using custom cover_url: {cover_url}")

    create_resp = requests.post(
        f"{base}/{ig_user_id}/media",
        data=payload,
        timeout=60,
    )
    if create_resp.status_code != 200:
        raise RuntimeError(f"Instagram Reel container failed: {_format_error(create_resp)}")

    creation_id = create_resp.json().get("id")
    if not creation_id:
        raise RuntimeError(f"Instagram Reel container ID missing: {create_resp.text}")

    status_url = f"{base}/{creation_id}"
    deadline = time.time() + max_poll_seconds
    status_code = "IN_PROGRESS"
    while time.time() < deadline:
        st_resp = requests.get(
            status_url,
            params={"fields": "status_code,status", "access_token": access_token},
            timeout=20,
        )
        if st_resp.status_code == 200:
            st_data = st_resp.json()
            status_code = st_data.get("status_code", "")
            print(f"[meta] IG Reel status: {status_code}")
            if status_code == "FINISHED":
                break
            if status_code in ("ERROR", "EXPIRED"):
                raise RuntimeError(f"Instagram Reel container failed ({status_code}): {st_data}")
        time.sleep(5)
    else:
        raise RuntimeError(f"Instagram Reel container timed out in status={status_code}")

    pub_resp = requests.post(
        f"{base}/{ig_user_id}/media_publish",
        data={"creation_id": creation_id, "access_token": access_token},
        timeout=60,
    )
    if pub_resp.status_code != 200:
        raise RuntimeError(f"Instagram Reel publish failed: {_format_error(pub_resp)}")

    data = pub_resp.json()
    return {"platform": "instagram", "mode": "reel", "post_id": data.get("id"), "creation_id": creation_id, "quota": quota}


def publish_instagram_photo(
    ig_user_id: str,
    access_token: str,
    image_url: str,
    caption: str,
    max_poll_seconds: int = 90,
) -> dict:
    """Two-step Instagram Graph API publish (create container -> poll -> publish)."""
    base = _graph_base()

    # Optional live quota safety check
    quota = get_instagram_quota(ig_user_id, access_token)
    if quota and quota["usage"] >= quota["total"]:
        raise RuntimeError(
            f"Instagram 24h publishing quota reached ({quota['usage']}/{quota['total']}). Skipping safely."
        )

    # Step 1: Create container
    create_url = f"{base}/{ig_user_id}/media"
    create_resp = requests.post(
        create_url,
        data={
            "image_url": image_url,
            "caption": caption,
            "access_token": access_token,
        },
        timeout=45,
    )
    if create_resp.status_code != 200:
        raise RuntimeError(f"Instagram container creation failed: {_format_error(create_resp)}")

    creation_id = create_resp.json().get("id")
    if not creation_id:
        raise RuntimeError(f"Instagram container ID missing: {create_resp.text}")

    # Step 2: Poll container status until FINISHED
    status_url = f"{base}/{creation_id}"
    deadline = time.time() + max_poll_seconds
    status_code = "IN_PROGRESS"
    while time.time() < deadline:
        st_resp = requests.get(
            status_url,
            params={"fields": "status_code,status", "access_token": access_token},
            timeout=20,
        )
        if st_resp.status_code == 200:
            st_data = st_resp.json()
            status_code = st_data.get("status_code", "")
            if status_code == "FINISHED":
                break
            if status_code in ("ERROR", "EXPIRED"):
                raise RuntimeError(f"Instagram media container failed ({status_code}): {st_data}")
        time.sleep(3)
    else:
        raise RuntimeError(f"Instagram media container timed out in status={status_code}")

    # Step 3: Publish container
    pub_url = f"{base}/{ig_user_id}/media_publish"
    pub_resp = requests.post(
        pub_url,
        data={"creation_id": creation_id, "access_token": access_token},
        timeout=45,
    )
    if pub_resp.status_code != 200:
        raise RuntimeError(f"Instagram publish failed: {_format_error(pub_resp)}")

    data = pub_resp.json()
    return {"platform": "instagram", "post_id": data.get("id"), "creation_id": creation_id, "quota": quota}
