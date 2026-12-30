"""
Dedicated Voice-Queue Reel Uploader for @aiwithaftab (Facebook Page + Instagram Reels).

Behavior:
  - Strictly consumes ONLY unused cloned/recorded audio files inside `assets/voice_queue/`.
  - Uploads at most `REELS_PER_DAY` (default: 2) Reels/day at peak PKT windows (1:43 PM & 8:43 PM PKT).
  - ZERO REPEATS guaranteed via 3 independent checks:
      1) Filename (`used_voice_files` across both `voice_queue_fb_ig_history.json` & `history.json`)
      2) SHA-256 audio bytes hash (`used_audio_hashes`)
      3) Cloned-Reel title/topic dedupe (`used_titles` / `_is_too_similar_title`)
  - Automatically ignores reference audio clips (`*_ref*`, `voice_clone*`, `README*`).
  - AUTO-STOPS cleanly (exit 0, NO render, NO synthetic TTS fallback) when all queued
    voiceovers have been edited & uploaded — resumes automatically when new files are added!
  - Completely isolated state (`state/voice_queue_fb_ig_history.json`) so it never collides
    with the daily 4-post Image/Motion pipeline (`daily_autopost.yml`) or YouTube Shorts.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import pathlib
import re
import sys
from typing import Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from ai_generator import _is_too_similar_title, generate_urdu_reel_script  # noqa: E402
from meta_publisher import (  # noqa: E402
    post_facebook_comment,
    publish_facebook_video,
    publish_instagram_reel,
    upload_facebook_video_thumbnail,
    wait_for_public_image,
)
from reel_builder import render_urdu_reel_mp4  # noqa: E402
from thumbnail_builder import render_thumbnail  # noqa: E402
from run_autopost import (  # noqa: E402
    HASHTAG_POOLS,
    _pick_hashtags,
    _sanitize_handle_and_links,
)

VOICE_QUEUE_DIR = ROOT / "assets" / "voice_queue"
POSTS_DIR = ROOT / "docs" / "posts"
STATE_DIR = ROOT / "state"
QUEUE_HISTORY_FILE = STATE_DIR / "voice_queue_fb_ig_history.json"
MAIN_HISTORY_FILE = STATE_DIR / "history.json"
PENDING_FILE = STATE_DIR / "pending_voice_reel.json"
AUDIO_EXTS = (".wav", ".mp3", ".m4a", ".ogg", ".flac")
IGNORED_SUBSTRINGS = ("_ref", "voice_clone", "sample_ref", "reference")


def _now_local() -> dt.datetime:
    tz_name = os.getenv("TIMEZONE", "Asia/Karachi").strip() or "Asia/Karachi"
    try:
        return dt.datetime.now(ZoneInfo(tz_name))
    except Exception:
        return dt.datetime.now(dt.timezone(dt.timedelta(hours=5)))


def _sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_json(path: pathlib.Path, default: dict) -> dict:
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except json.JSONDecodeError:
            pass
    return dict(default)


def _load_queue_history() -> dict:
    hist = _load_json(
        QUEUE_HISTORY_FILE,
        {"posted": [], "used_voice_files": [], "used_audio_hashes": [], "used_titles": []},
    )
    hist.setdefault("posted", [])
    hist.setdefault("used_voice_files", [])
    hist.setdefault("used_audio_hashes", [])
    hist.setdefault("used_titles", [])
    return hist


def _save_queue_history(hist: dict) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    QUEUE_HISTORY_FILE.write_text(json.dumps(hist, indent=2, ensure_ascii=False), encoding="utf-8")


def _get_prior_used_sets(queue_hist: dict) -> Tuple[set[str], set[str], List[str]]:
    """Combine queue history with previously uploaded voice_queue items in state/history.json."""
    main_hist = _load_json(MAIN_HISTORY_FILE, {})
    used_files = set(queue_hist.get("used_voice_files", [])) | set(main_hist.get("used_voice_files", []))
    used_hashes = set(queue_hist.get("used_audio_hashes", []))
    used_titles = list(queue_hist.get("used_titles", []))
    # Include only real prior voice_queue Reel titles (e.g. reel_01 & reel_02) from main history
    for rec in main_hist.get("posted", []):
        src = str(rec.get("source", ""))
        rec_id = str(rec.get("id", ""))
        if src.startswith("voice_queue:") or rec_id.startswith("cloned_"):
            t = str(rec.get("title", "")).strip()
            if t and t not in used_titles:
                used_titles.append(t)
    return used_files, used_hashes, used_titles


def _is_reference_audio(path: pathlib.Path) -> bool:
    stem = path.stem.lower()
    return any(tok in stem for tok in IGNORED_SUBSTRINGS)


def _infer_pillar(script_data: Optional[dict], filename: str) -> str:
    if script_data and script_data.get("pillar") in HASHTAG_POOLS:
        return str(script_data["pillar"])
    low = (filename + " " + str((script_data or {}).get("topic", ""))).lower()
    if any(k in low for k in ("income", "2027", "offer", "freelance", "money", "earn")):
        return "AI_CAREER_INCOME"
    if any(k in low for k in ("inject", "guardrail", "rag", "hallucinat", "cost", "privacy", "safety")):
        return "AI_GUARDRAILS"
    if any(k in low for k in ("ecom", "store", "shop", "business")):
        return "AI_BUSINESS"
    if any(k in low for k in ("model", "tool")):
        return "AI_TOOLS"
    return "AI_AUTOMATION"


def pick_next_voice_item(
    queue_hist: dict,
    date_str: str,
    slot_num: int,
) -> Optional[Tuple[pathlib.Path, str, Optional[dict]]]:
    """Return (audio_path, sha256_hex, script_dict_or_none) for next unused non-duplicate voiceover."""
    if not VOICE_QUEUE_DIR.exists():
        return None
    used_files, used_hashes, used_titles = _get_prior_used_sets(queue_hist)

    candidates = sorted(
        p for p in VOICE_QUEUE_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in AUDIO_EXTS and not _is_reference_audio(p)
    )
    if not candidates:
        return None

    exact_prefix = f"{date_str}_slot_{slot_num:02d}"
    ordered = sorted(candidates, key=lambda p: (0 if p.stem.startswith(exact_prefix) else 1, p.name))

    for chosen in ordered:
        if chosen.name in used_files:
            continue
        digest = _sha256_file(chosen)
        if digest in used_hashes:
            print(f"[voice_queue_reels] SKIP duplicate audio bytes (already uploaded): {chosen.name}")
            continue
        sidecar = chosen.with_suffix(".json")
        script_data = None
        if sidecar.exists():
            try:
                loaded = json.loads(sidecar.read_text(encoding="utf-8"))
                if isinstance(loaded, dict) and isinstance(loaded.get("scenes"), list) and len(loaded["scenes"]) >= 3:
                    script_data = loaded
            except Exception as exc:
                print(f"[voice_queue_reels] Ignoring invalid sidecar {sidecar.name}: {exc}")
        if script_data and not script_data.get("allow_repeat"):
            cand_title = str(script_data.get("title", "")).strip()
            if cand_title and _is_too_similar_title(cand_title, used_titles):
                print(f"[voice_queue_reels] SKIP duplicate Reel topic '{cand_title}' in {chosen.name}")
                continue
        return chosen, digest, script_data
    return None


def _today_reel_count(queue_hist: dict, date_str: str) -> int:
    return sum(1 for item in queue_hist.get("posted", []) if item.get("date") == date_str)


def cmd_prepare() -> None:
    now = _now_local()
    date_str = now.strftime("%Y-%m-%d")
    reels_per_day = int(os.getenv("REELS_PER_DAY", "2"))
    handle = os.getenv("BRAND_HANDLE", "@aiwithaftab").strip() or "@aiwithaftab"

    queue_hist = _load_queue_history()
    done_today = _today_reel_count(queue_hist, date_str)
    if done_today >= reels_per_day:
        print(f"[voice_queue_reels] Daily cap reached ({done_today}/{reels_per_day}) for {date_str}. Skipping.")
        PENDING_FILE.unlink(missing_ok=True)
        return

    slot_num = done_today + 1
    picked = pick_next_voice_item(queue_hist, date_str, slot_num)
    if picked is None:
        PENDING_FILE.unlink(missing_ok=True)
        print(
            "[voice_queue_reels] QUEUE COMPLETE — 0 unused voiceovers remaining in assets/voice_queue/. "
            "Stopping cleanly until new voiceovers are added!"
        )
        return

    voice_path, audio_hash, script_data = picked
    pillar = _infer_pillar(script_data, voice_path.name)
    if script_data is None:
        print(f"[voice_queue_reels] No JSON sidecar for {voice_path.name}; generating visual script.")
        script = generate_urdu_reel_script(pillar, slot_num - 1, date_str)
    else:
        script = dict(script_data)
    script.setdefault("id", f"vq_{voice_path.stem}")
    script["pillar"] = pillar
    script["source"] = f"voice_queue:{voice_path.name}"

    day_dir = POSTS_DIR / date_str
    day_dir.mkdir(parents=True, exist_ok=True)
    filename = f"vq_reel_{slot_num:02d}_{voice_path.stem}.mp4"
    out_path = day_dir / filename
    _, duration = render_urdu_reel_mp4(script, out_path, handle=handle, voice_audio_path=voice_path)

    thumb_filename = f"vq_reel_{slot_num:02d}_{voice_path.stem}_thumb.jpg"
    thumb_path = day_dir / thumb_filename
    rel_thumb = ""
    try:
        render_thumbnail(script, thumb_path, orientation="vertical", use_ai=False, handle=handle)
        rel_thumb = f"posts/{date_str}/{thumb_filename}"
    except Exception as exc:
        print(f"[voice_queue_reels] Thumbnail render warning ({exc}); continuing without custom cover.")

    clean_cap = _sanitize_handle_and_links(str(script.get("caption", "")).strip(), handle)
    tags = _pick_hashtags(pillar, date_str, slot_num + 10)
    full_caption = f"{clean_cap}\n\n{tags} #UrduAI"

    pending = {
        "date": date_str,
        "slot": slot_num,
        "reels_per_day": reels_per_day,
        "id": script["id"],
        "pillar": pillar,
        "title": str(script.get("title", voice_path.stem)).upper()[:40],
        "highlight": str(script.get("highlight", ""))[:40],
        "news_url": str(script.get("news_url", "")).strip(),
        "voice_file": voice_path.name,
        "audio_hash": audio_hash,
        "duration_sec": round(duration, 2),
        "rel_video": f"posts/{date_str}/{filename}",
        "rel_thumb": rel_thumb,
        "full_caption": full_caption,
        "prepared_at": now.isoformat(),
    }
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    PENDING_FILE.write_text(json.dumps(pending, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[voice_queue_reels] Prepared Reel {slot_num}/{reels_per_day}: {pending['rel_video']} ({duration:.1f}s, voice={voice_path.name})")


def cmd_publish() -> None:
    if not PENDING_FILE.exists():
        print("[voice_queue_reels] No pending_voice_reel.json (queue empty or daily cap reached). Done.")
        return

    pending = json.loads(PENDING_FILE.read_text(encoding="utf-8"))
    token = os.getenv("META_ACCESS_TOKEN", "").strip()
    fb_page_id = os.getenv("FB_PAGE_ID", "").strip()
    ig_user_id = os.getenv("IG_USER_ID", "").strip()
    base_url = os.getenv("PUBLIC_BASE_URL", "").strip().rstrip("/")
    handle = os.getenv("BRAND_HANDLE", "@aiwithaftab").strip() or "@aiwithaftab"

    if not (token and base_url and (fb_page_id or ig_user_id)):
        raise RuntimeError("Missing required Meta secrets for voice-queue Reel publishing.")

    video_url = f"{base_url}/{pending['rel_video']}"
    if not wait_for_public_image(video_url):
        raise RuntimeError(f"Reel MP4 did not become reachable via HTTPS in time: {video_url}")

    rel_thumb = str(pending.get("rel_thumb", "")).strip()
    thumb_url: Optional[str] = None
    thumb_local = ROOT / "docs" / rel_thumb if rel_thumb else None
    if rel_thumb:
        cand_url = f"{base_url}/{rel_thumb}"
        if wait_for_public_image(cand_url, timeout_seconds=90, interval=5):
            thumb_url = cand_url
        else:
            print(f"[voice_queue_reels] Cover thumbnail URL not reachable yet: {cand_url}")

    results: Dict[str, dict] = {}
    errors: List[str] = []
    thumb_status: Dict[str, str] = {}

    if fb_page_id:
        try:
            fb_cap = _sanitize_handle_and_links(pending["full_caption"], handle)
            results["facebook"] = publish_facebook_video(fb_page_id, token, video_url, pending["title"], fb_cap)
            fb_post_id = str(results["facebook"].get("post_id", ""))
            print(f"[voice_queue_reels] Facebook Reel OK -> {fb_post_id}")
            if fb_post_id and thumb_local and thumb_local.exists():
                t_res = upload_facebook_video_thumbnail(fb_page_id, token, fb_post_id, str(thumb_local))
                thumb_status["facebook"] = "custom" if t_res else "failed"
            else:
                thumb_status["facebook"] = "none"
            news_url = str(pending.get("news_url", "")).strip()
            if news_url and fb_post_id:
                post_facebook_comment(fb_page_id, token, fb_post_id, f"Source: {news_url}")
        except Exception as exc:
            errors.append(str(exc))
            print(f"[voice_queue_reels] FB ERROR {exc}")

    if ig_user_id:
        try:
            results["instagram"] = publish_instagram_reel(
                ig_user_id, token, video_url, pending["full_caption"], cover_url=thumb_url
            )
            thumb_status["instagram"] = "cover_url" if thumb_url else "none"
            print(f"[voice_queue_reels] Instagram Reel OK -> {results['instagram']['post_id']} (cover={thumb_status['instagram']})")
        except Exception as exc:
            errors.append(str(exc))
            print(f"[voice_queue_reels] IG ERROR {exc}")

    if not results:
        raise RuntimeError("Both platforms failed: " + " | ".join(errors))

    queue_hist = _load_queue_history()
    vf = pending["voice_file"]
    ah = pending["audio_hash"]
    ttl = pending["title"]
    if vf not in queue_hist["used_voice_files"]:
        queue_hist["used_voice_files"].append(vf)
    if ah and ah not in queue_hist["used_audio_hashes"]:
        queue_hist["used_audio_hashes"].append(ah)
    if ttl and ttl not in queue_hist["used_titles"]:
        queue_hist["used_titles"].append(ttl)

    queue_hist["posted"].append({
        "date": pending["date"],
        "slot": pending["slot"],
        "id": pending["id"],
        "pillar": pending["pillar"],
        "title": ttl,
        "voice_file": vf,
        "audio_hash": ah,
        "duration_sec": pending["duration_sec"],
        "rel_video": pending["rel_video"],
        "rel_thumb": rel_thumb,
        "thumbnail_status": thumb_status,
        "video_url": video_url,
        "results": {k: v.get("post_id") for k, v in results.items()},
        "errors": errors,
        "status": "LIVE" if not errors else "PARTIAL",
        "published_at": _now_local().isoformat(),
    })
    _save_queue_history(queue_hist)
    PENDING_FILE.unlink(missing_ok=True)
    if errors:
        raise RuntimeError("Published Reel with partial errors: " + " | ".join(errors))


def cmd_status() -> None:
    queue_hist = _load_queue_history()
    used_files, used_hashes, used_titles = _get_prior_used_sets(queue_hist)
    print(f"Already used voice files ({len(used_files)}): {sorted(used_files)}")
    print(f"Already used cloned titles ({len(used_titles)}): {used_titles}")
    remaining = []
    if VOICE_QUEUE_DIR.exists():
        for p in sorted(VOICE_QUEUE_DIR.iterdir()):
            if not (p.is_file() and p.suffix.lower() in AUDIO_EXTS) or _is_reference_audio(p):
                continue
            if p.name in used_files or _sha256_file(p) in used_hashes:
                continue
            sc = p.with_suffix(".json")
            title = ""
            if sc.exists():
                title = str(json.loads(sc.read_text(encoding="utf-8")).get("title", "")).strip()
            if title and _is_too_similar_title(title, used_titles):
                continue
            remaining.append((p.name, title))
    print(f"Pending unused Reels ({len(remaining)}):")
    for name, ttl in remaining:
        print(f"  - {name} -> {ttl}")
    if not remaining:
        print("  (QUEUE EMPTY — workflow will auto-stop cleanly until new voiceovers are added!)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Daily 2-Reel voice_queue uploader (auto-stops when done, zero repeats)")
    parser.add_argument("--status", action="store_true", help="Print remaining unused voiceovers in queue")
    parser.add_argument("--prepare", action="store_true", help="Render next unused voiceover into a Reel MP4")
    parser.add_argument("--publish", action="store_true", help="Publish pending Reel MP4 to Facebook + Instagram")
    args = parser.parse_args()

    if args.status:
        cmd_status()
    elif args.prepare:
        cmd_prepare()
    elif args.publish:
        cmd_publish()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
