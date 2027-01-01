"""
Dedicated Daily YouTube Shorts Autopost Orchestrator for AI With Aftab (@aiwithaftab).

Completely isolated from the FB/IG and LinkedIn pipelines:
  - State file:      state/youtube_history.json
  - Previews/output: docs/youtube/ (dry-run only; live GitHub Actions uploads from temp dir!)
  - Cadence:         2 Shorts/day (default: ~02:33 PM & ~07:33 PM Asia/Karachi PKT)
                       * Slot 1 = Latest AI News Short (RSS -> Urdu VO + Avatar Presenter)
                       * Slot 2 = Practical AI Guide / Tool / Automation Short (rotating 10 topics)
  - Guardrail:       180-minute minimum gap between live uploads + daily cap (YOUTUBE_MAX_PER_DAY=2)
  - Avatar Mode:     Animated studio cutout presenter of Aftab Hussain on every scene ($0/mo),
                     automatically upgraded to true lip-sync talking-head video whenever a clip
                     is dropped into assets/avatar_queue/!
  - Privacy Default: unlisted (review in YouTube Studio before flipping public; set
                     YOUTUBE_PRIVACY_STATUS=public when ready for 100% hands-free publishing).

Usage:
  python scripts/youtube_autopost.py --verify-auth
  python scripts/youtube_autopost.py --dry-run --slot 1
  python scripts/youtube_autopost.py --dry-run --slot 2 --voice-file assets/voice_queue/reel_01_ai_agents.wav --script-file assets/voice_queue/reel_01_ai_agents.json
  python scripts/youtube_autopost.py --publish-next
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import pathlib
import re
import shutil
import sys
import tempfile
from typing import Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from ai_generator import generate_urdu_reel_script  # noqa: E402
from news_fetcher import fetch_latest_ai_news  # noqa: E402
from reel_builder import render_urdu_reel_mp4  # noqa: E402
from thumbnail_builder import render_thumbnail  # noqa: E402
from youtube_publisher import set_youtube_thumbnail, upload_youtube_short, verify_youtube_auth  # noqa: E402

STATE_DIR = ROOT / "state"
HISTORY_FILE = STATE_DIR / "youtube_history.json"
YT_DOCS_DIR = ROOT / "docs" / "youtube"
INDEX_HTML = YT_DOCS_DIR / "index.html"
VOICE_QUEUE_DIR = ROOT / "assets" / "voice_queue"
AVATAR_QUEUE_DIR = ROOT / "assets" / "avatar_queue"

AUDIO_EXTS = (".wav", ".mp3", ".m4a", ".ogg", ".flac")
VIDEO_EXTS = (".mp4", ".mov", ".webm", ".mkv")

YOUTUBE_SLOTS: List[Tuple[str, str]] = [
    ("youtube_urdu_news", "AI_TOOLS"),       # Slot 1 (~02:33 PM PKT) — AI News Short
    ("youtube_urdu_tip", "AI_AUTOMATION"),   # Slot 2 (~07:33 PM PKT) — Practical AI Guide Short
]


def _load_dotenv() -> None:
    env_path = ROOT / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def _now_local() -> dt.datetime:
    tz_name = os.getenv("TIMEZONE", "Asia/Karachi").strip() or "Asia/Karachi"
    try:
        return dt.datetime.now(ZoneInfo(tz_name))
    except Exception:
        return dt.datetime.now(dt.timezone(dt.timedelta(hours=5)))


def _load_history() -> dict:
    if HISTORY_FILE.exists():
        try:
            data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
            data.setdefault("uploaded", [])
            data.setdefault("news_urls", [])
            data.setdefault("used_voice_files", [])
            data.setdefault("used_avatar_files", [])
            return data
        except json.JSONDecodeError:
            pass
    return {"uploaded": [], "news_urls": [], "used_voice_files": [], "used_avatar_files": []}


def _save_history(history: dict) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    HISTORY_FILE.write_text(json.dumps(history, indent=2, ensure_ascii=False), encoding="utf-8")


def _today_uploads(history: dict, date_str: str) -> List[dict]:
    return [item for item in history.get("uploaded", []) if item.get("date") == date_str]


def _minutes_since_last_upload(history: dict, now: dt.datetime) -> float:
    uploaded = history.get("uploaded", [])
    if not uploaded:
        return 99999.0
    last_iso = str(uploaded[-1].get("uploaded_at", "")).strip()
    if not last_iso:
        return 99999.0
    try:
        last_dt = dt.datetime.fromisoformat(last_iso)
        if last_dt.tzinfo is None:
            last_dt = last_dt.replace(tzinfo=now.tzinfo)
        return max(0.0, (now - last_dt).total_seconds() / 60.0)
    except ValueError:
        return 99999.0


def _pick_queued_file(
    folder: pathlib.Path,
    exts: Tuple[str, ...],
    used_names: List[str],
    date_str: str,
    slot_num: int,
    used_titles: Optional[set[str]] = None,
) -> Optional[pathlib.Path]:
    if not folder.exists():
        return None
    used = set(used_names)
    candidates = sorted(
        p for p in folder.iterdir()
        if p.is_file()
        and p.suffix.lower() in exts
        and p.name not in used
        and not re.search(r"(^voice_clone|_ref\b|_ref$)", p.stem, re.IGNORECASE)
    )
    if not candidates:
        return None
    exact_prefix = f"{date_str}_yt_slot_{slot_num:02d}"
    ordered = sorted(candidates, key=lambda p: (0 if p.stem.startswith(exact_prefix) else 1, p.name))
    for cand in ordered:
        if used_titles:
            sidecar = _load_sidecar_script(cand)
            if sidecar and not sidecar.get("allow_repeat"):
                cand_title = " ".join(str(sidecar.get("title", "")).upper().split())
                if cand_title and cand_title in used_titles:
                    print(f"[voice_queue] Skipping duplicate '{cand_title}' ({cand.name}); checking next queued file.")
                    continue
        return cand
    return None


def _load_sidecar_script(media_path: Optional[pathlib.Path]) -> Optional[dict]:
    if media_path is None:
        return None
    sidecar = media_path.with_suffix(".json")
    if not sidecar.exists():
        return None
    try:
        loaded = json.loads(sidecar.read_text(encoding="utf-8"))
        if isinstance(loaded, dict) and isinstance(loaded.get("scenes"), list) and len(loaded["scenes"]) >= 3:
            return loaded
    except Exception as exc:
        print(f"[youtube_queue] Ignoring invalid script sidecar {sidecar.name}: {exc}")
    return None


def _clean_text(text: str) -> str:
    return re.sub(r"\n{3,}", "\n\n", text.replace("\r\n", "\n").strip())


_KEEP_UPPER = {"AI", "API", "APIS", "LLM", "LLMS", "GPT", "RAG", "PDF", "PDFS", "UI", "UX", "SEO", "TTS", "CRM", "ROI", "JSON", "VS", "DM", "FB", "IG", "YT"}
_BRAND_WORDS = {
    "CHATGPT": "ChatGPT",
    "FFMPEG": "FFmpeg",
    "GITHUB": "GitHub",
    "YOUTUBE": "YouTube",
    "TIKTOK": "TikTok",
    "WHATSAPP": "WhatsApp",
    "NOTEBOOKLM": "NotebookLM",
    "OPENAI": "OpenAI",
    "LINKEDIN": "LinkedIn",
    "CAPCUT": "CapCut",
}


def _smart_title(text: str) -> str:
    words = str(text or "").strip().split()
    out: List[str] = []
    for w in words:
        core = re.sub(r"[^A-Za-z0-9]", "", w).upper()
        if core in _BRAND_WORDS:
            out.append(re.sub(r"[A-Za-z0-9]+", _BRAND_WORDS[core], w, count=1))
        elif core in _KEEP_UPPER:
            out.append(w.upper())
        elif w.isupper() and len(w) > 1:
            out.append(w.capitalize())
        else:
            out.append(w)
    return " ".join(out)


def _build_youtube_metadata(script: dict, handle: str) -> Tuple[str, str, List[str]]:
    raw_title = _smart_title(str(script.get("title", "AI Guide")))
    highlight = _smart_title(str(script.get("highlight", "")))
    topic = _smart_title(str(script.get("topic", "AI Tools")))

    # Keep title crisp (< 56 chars) with ZERO #Shorts suffix so titles never truncate
    # awkwardly in the Shorts grid (#Shorts stays in the description where YouTube indexes it!).
    if highlight and len(f"{raw_title}: {highlight}") <= 56:
        yt_title = f"{raw_title}: {highlight}"
    elif len(raw_title) >= 18:
        yt_title = raw_title
    elif highlight:
        yt_title = f"{raw_title} — {highlight}"[:56].rstrip()
    else:
        yt_title = f"{raw_title} | {topic}"[:56].rstrip()
    yt_title = yt_title[:68].rstrip(" :-|")

    summary = _clean_text(str(script.get("caption", "")))
    takeaways: List[str] = []
    for sc in script.get("scenes", [])[1:-1]:
        h = str(sc.get("heading", "")).strip()
        if h:
            takeaways.append(f"• {h}")
    takeaway_block = "\n".join(takeaways[:4])
    source_line = f"\nSource: {script['news_url']}" if script.get("news_url") else ""

    description = _clean_text(
        f"{summary}\n\n"
        f"{'Key Takeaways:' + chr(10) + takeaway_block if takeaway_block else ''}"
        f"{source_line}\n\n"
        f"Subscribe to AI With Aftab ({handle}) for daily AI news, tools, automation workflows, and practical tutorials in Urdu.\n\n"
        f"#Shorts #AIWithAftab #AI #UrduAI #AITools #AIAutomation #ArtificialIntelligence"
    )

    tags = [
        "AI With Aftab",
        topic,
        "AI Tools",
        "AI News",
        "AI Automation",
        "Urdu AI",
        "AI Pakistan",
        "Tech Urdu",
        "Shorts",
        "YouTube Shorts",
    ]
    return yt_title, description, tags


def _build_dashboard_html(items: List[dict], handle: str) -> None:
    cards: List[str] = []
    for item in items:
        title = html.escape(item.get("yt_title", item.get("title", "")))
        status = html.escape(item.get("status", "PREVIEW"))
        slot = item.get("slot", 0)
        date_str = html.escape(item.get("date", ""))
        dur = item.get("duration_sec", 0)
        privacy = html.escape(item.get("privacy", "unlisted"))
        avatar_mode = html.escape(item.get("avatar_mode", "animated_cutout"))
        url = html.escape(item.get("url", ""))
        rel_video = html.escape(item.get("rel_video", ""))
        rel_thumb = html.escape(item.get("rel_thumb", ""))
        desc = html.escape(item.get("description", ""))

        poster = f' poster="{rel_thumb}"' if rel_thumb else ""
        media_html = (
            f'<video controls preload="metadata"{poster} src="{rel_video}"></video>'
            if rel_video
            else (f'<a class="btn" href="{url}" target="_blank" rel="noopener">Open on YouTube ↗</a>' if url else "")
        )
        cards.append(
            f"""
        <article class="card">
          <div class="meta">
            <span class="pill">{status} · {privacy.upper()}</span>
            <span class="slot">{date_str} · SLOT {slot:02d} · {dur}s</span>
          </div>
          {media_html}
          <h3>{title}</h3>
          <div class="submeta">Avatar: {avatar_mode}</div>
          <pre class="cap">{desc}</pre>
        </article>"""
        )

    page = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <title>AI With Aftab ({html.escape(handle)}) — YouTube Shorts Autopost</title>
  <style>
    :root {{ color-scheme: dark; }}
    body {{
      margin: 0; font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      background: #050507; color: #f8f9fc; padding: 28px 20px 60px;
      background-image: linear-gradient(#1b1d2438 1px, transparent 1px),
                        linear-gradient(90deg, #1b1d2438 1px, transparent 1px);
      background-size: 48px 48px;
    }}
    header {{ max-width: 1200px; margin: 0 auto 28px; }}
    h1 {{ margin: 0; font-size: 26px; }}
    .hl {{ background: #F9DF50; color: #050507; padding: 4px 10px; font-weight: 800; }}
    .sub {{ color: #a8b0c0; font-size: 13px; margin-top: 8px; }}
    .grid {{ max-width: 1200px; margin: 0 auto; display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 22px; }}
    .card {{ background: #0e1016; border: 1px solid #242834; border-top: 4px solid #29C5E6; padding: 14px; display:flex; flex-direction:column; gap:10px; }}
    .meta {{ display:flex; justify-content:space-between; align-items:center; font-size: 11px; gap: 8px; }}
    .pill {{ border: 1px solid #F9DF50; color: #F9DF50; padding: 3px 8px; font-weight: 700; }}
    .slot {{ color: #a8b0c0; }}
    .submeta {{ font-size: 11px; color: #29C5E6; }}
    video {{ width: 100%; aspect-ratio: 9/16; background: #000; border: 1px solid #1b1d24; }}
    h3 {{ margin: 4px 0 0; font-size: 14px; color: #F9DF50; }}
    .cap {{ white-space: pre-wrap; font-family: system-ui, sans-serif; font-size: 12px; line-height: 1.45; color: #cfd6e3; margin: 0; max-height: 180px; overflow:auto; }}
    .btn {{ display:inline-block; background:#0E9EF8; color:#fff; text-decoration:none; padding:10px 14px; font-weight:700; text-align:center; }}
  </style>
</head>
<body>
  <header>
    <h1><span class="hl">AI WITH AFTAB</span> YouTube Shorts Autopost</h1>
    <div class="sub">2 Daily Shorts (2:33 PM &amp; 7:33 PM PKT) · Studio Avatar Presenter · Urdu VO + English Motion Graphics · YouTube Data API v3</div>
  </header>
  <main class="grid">
    {"".join(cards)}
  </main>
</body>
</html>
"""
    YT_DOCS_DIR.mkdir(parents=True, exist_ok=True)
    INDEX_HTML.write_text(page, encoding="utf-8")


def _prepare_short(
    history: dict,
    date_str: str,
    slot_num: int,
    output_mp4: pathlib.Path,
    handle: str,
    explicit_voice: Optional[pathlib.Path] = None,
    explicit_script: Optional[pathlib.Path] = None,
    explicit_avatar: Optional[pathlib.Path] = None,
    allow_queue: bool = True,
) -> dict:
    style, pillar = YOUTUBE_SLOTS[(slot_num - 1) % len(YOUTUBE_SLOTS)]

    # Check optional queued lip-sync avatar video & optional queued cloned voiceover
    used_titles = {
        " ".join(str(r.get("title", "")).upper().split())
        for r in history.get("uploaded", [])
        if r.get("title")
    }
    avatar_file = explicit_avatar
    if avatar_file is None and allow_queue:
        avatar_file = _pick_queued_file(
            AVATAR_QUEUE_DIR, VIDEO_EXTS, history.get("used_avatar_files", []), date_str, slot_num, used_titles=used_titles
        )
    voice_file = explicit_voice
    if voice_file is None and allow_queue:
        voice_file = _pick_queued_file(
            VOICE_QUEUE_DIR, AUDIO_EXTS, history.get("used_voice_files", []), date_str, slot_num, used_titles=used_titles
        )

    require_cloned = os.getenv("REQUIRE_CLONED_VOICE", "true").strip().lower() in ("1", "true", "yes")
    if voice_file is None and require_cloned:
        print(
            "[voice_queue] EMPTY — REQUIRE_CLONED_VOICE=true prevents synthetic voice Shorts! "
            "Upload OmniVoice WAVs to assets/voice_queue/ to resume YouTube uploads. Skipping cleanly."
        )
        return {"skipped": True, "reason": "no_unused_cloned_voice"}

    # Check script override (CLI -> voice sidecar -> avatar sidecar -> live AI RSS/topic)
    script: Optional[dict] = None
    if explicit_script is not None:
        script = json.loads(explicit_script.read_text(encoding="utf-8"))
        script.setdefault("source", f"script_file:{explicit_script.name}")
    if script is None:
        script = _load_sidecar_script(voice_file) or _load_sidecar_script(avatar_file)
    if script is None:
        article = None
        if style == "youtube_urdu_news":
            article = fetch_latest_ai_news(set(history.get("news_urls", [])))
            if article:
                history.setdefault("news_urls", []).append(article["link"])
                history["news_urls"] = history["news_urls"][-120:]
        script = generate_urdu_reel_script(pillar, slot_num + 20, date_str, news_article=article)

    # Avoid duplicate IDs with FB/IG
    script["id"] = f"yt_{date_str}_s{slot_num:02d}_{pillar.lower()}"
    avatar_mode = f"lipsync:{avatar_file.name}" if (avatar_file and avatar_file.exists()) else "animated_cutout"

    _, duration = render_urdu_reel_mp4(
        script,
        output_mp4,
        handle=handle,
        voice_audio_path=voice_file,
        avatar_presenter=True,
        avatar_video_path=avatar_file,
        cta_verb="SUBSCRIBE",
    )
    yt_title, yt_desc, yt_tags = _build_youtube_metadata(script, handle)

    # Bold tech thumbnail (Aftab reference portrait + glowing headline) next to the MP4
    thumb_path = output_mp4.with_name(output_mp4.stem + "_thumb.jpg")
    thumb_text = ""
    try:
        render_thumbnail(script, thumb_path, orientation="vertical")
        thumb_text = thumb_path.name
    except Exception as exc:
        print(f"[thumbnail] Render failed ({exc}); YouTube will auto-pick a frame.")
        thumb_path = None  # type: ignore[assignment]

    return {
        "thumbnail_path": str(thumb_path) if thumb_path else "",
        "thumbnail_file": thumb_text,
        "date": date_str,
        "slot": slot_num,
        "style": style,
        "pillar": pillar,
        "topic": script.get("topic", "AI GUIDE"),
        "title": script.get("title", ""),
        "yt_title": yt_title,
        "description": yt_desc,
        "tags": yt_tags,
        "news_url": script.get("news_url", ""),
        "duration_sec": round(duration, 2),
        "avatar_mode": avatar_mode,
        "avatar_file": avatar_file.name if avatar_file else "",
        "voice_file": voice_file.name if voice_file else "",
        "source": script.get("source", "live_ai_reel"),
    }


def cmd_dry_run(args: argparse.Namespace) -> None:
    now = _now_local()
    date_str = now.strftime("%Y-%m-%d")
    handle = os.getenv("BRAND_HANDLE", "@aiwithaftab").strip() or "@aiwithaftab"
    privacy = os.getenv("YOUTUBE_PRIVACY_STATUS", "unlisted").strip() or "unlisted"
    history = _load_history()
    temp_history = json.loads(json.dumps(history))

    out_dir = YT_DOCS_DIR / date_str
    out_dir.mkdir(parents=True, exist_ok=True)
    out_mp4 = out_dir / f"yt_short_slot_{args.slot:02d}.mp4"

    meta = _prepare_short(
        temp_history,
        date_str,
        args.slot,
        out_mp4,
        handle=handle,
        explicit_voice=pathlib.Path(args.voice_file) if args.voice_file else None,
        explicit_script=pathlib.Path(args.script_file) if args.script_file else None,
        explicit_avatar=pathlib.Path(args.avatar_video) if args.avatar_video else None,
        allow_queue=bool(args.use_queue),
    )
    if meta.get("skipped"):
        print(f"[youtube_dry_run] Skipped: {meta.get('reason')}")
        return
    meta["status"] = "DRY-RUN"
    meta["privacy"] = privacy
    meta["rel_video"] = f"{date_str}/{out_mp4.name}"
    meta.pop("thumbnail_path", None)
    if meta.get("thumbnail_file"):
        meta["rel_thumb"] = f"{date_str}/{meta['thumbnail_file']}"
        print(f"[youtube_dry_run] Thumbnail: {out_dir / meta['thumbnail_file']}")

    manifest = out_dir / f"yt_short_slot_{args.slot:02d}.json"
    manifest.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    _build_dashboard_html([meta], handle)
    print(f"[youtube_dry_run] Rendered: {out_mp4} ({meta['duration_sec']}s, {out_mp4.stat().st_size // 1024} KB)")
    print(f"[youtube_dry_run] Title: {meta['yt_title']}")
    print(f"[youtube_dry_run] Avatar: {meta['avatar_mode']}")
    print(f"[youtube_dry_run] Dashboard: {INDEX_HTML}")


def cmd_publish_next(args: argparse.Namespace) -> None:
    now = _now_local()
    date_str = now.strftime("%Y-%m-%d")
    max_per_day = int(os.getenv("YOUTUBE_MAX_PER_DAY", "2"))
    min_gap_min = int(os.getenv("YOUTUBE_MIN_GAP_MINUTES", "180"))
    privacy = os.getenv("YOUTUBE_PRIVACY_STATUS", "unlisted").strip() or "unlisted"
    handle = os.getenv("BRAND_HANDLE", "@aiwithaftab").strip() or "@aiwithaftab"

    history = _load_history()
    today_list = _today_uploads(history, date_str)
    if len(today_list) >= max_per_day:
        print(f"[youtube_autopost] Daily cap reached ({len(today_list)}/{max_per_day}) for {date_str}. Skipping.")
        return

    elapsed = _minutes_since_last_upload(history, now)
    if not args.force and elapsed < min_gap_min:
        print(f"[youtube_autopost] Guardrail active ({elapsed:.0f}m < {min_gap_min}m since last upload). Skipping.")
        return

    slot_num = args.slot if args.slot in (1, 2) else (len(today_list) + 1)
    tmp_dir = pathlib.Path(tempfile.mkdtemp(prefix="aiwithaftab_yt_"))
    try:
        out_mp4 = tmp_dir / f"yt_short_{date_str}_s{slot_num:02d}.mp4"
        meta = _prepare_short(history, date_str, slot_num, out_mp4, handle=handle, allow_queue=True)
        if meta.get("skipped"):
            print(f"[youtube_autopost] Skipped ({meta.get('reason')}) — nothing uploaded.")
            return
        print(f"[youtube_autopost] Uploading Short ({meta['duration_sec']}s, privacy={privacy}): {meta['yt_title']}")

        upload_res = upload_youtube_short(
            out_mp4,
            title=meta["yt_title"],
            description=meta["description"],
            tags=meta["tags"],
            privacy_status=privacy,
            default_language="ur",
        )
        print(f"[youtube_autopost] LIVE ({upload_res['privacy'].upper()}) -> {upload_res['url']}")

        thumb_status = "none"
        if meta.get("thumbnail_path"):
            try:
                set_youtube_thumbnail(upload_res["video_id"], pathlib.Path(meta["thumbnail_path"]))
                thumb_status = "custom"
                print("[youtube_autopost] Custom thumbnail applied.")
            except Exception as exc:
                thumb_status = f"failed: {str(exc)[:160]}"
                print(f"[youtube_autopost] Thumbnail not applied: {exc}")
        meta.pop("thumbnail_path", None)
        meta["thumbnail_status"] = thumb_status

        record = {
            **meta,
            "video_id": upload_res["video_id"],
            "url": upload_res["url"],
            "studio_url": upload_res["studio_url"],
            "privacy": upload_res["privacy"],
            "status": "UPLOADED",
            "uploaded_at": now.isoformat(),
        }
        history.setdefault("uploaded", []).append(record)
        history["uploaded"] = history["uploaded"][-200:]
        if meta.get("voice_file"):
            history.setdefault("used_voice_files", []).append(meta["voice_file"])
            history["used_voice_files"] = history["used_voice_files"][-200:]
        if meta.get("avatar_file"):
            history.setdefault("used_avatar_files", []).append(meta["avatar_file"])
            history["used_avatar_files"] = history["used_avatar_files"][-200:]
        _save_history(history)

        _build_dashboard_html(list(reversed(history["uploaded"][-20:])), handle)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def cmd_set_thumbnail(args: argparse.Namespace) -> None:
    """Backfill: render a thumbnail from history (or overrides) and apply it to VIDEO_ID."""
    video_id = args.set_thumbnail.strip()
    history = _load_history()
    rec = next((r for r in reversed(history.get("uploaded", [])) if r.get("video_id") == video_id), {})
    script = {
        "title": rec.get("title", "AI Guide"),
        "topic": rec.get("topic", "AI GUIDE"),
        "is_news": rec.get("style") == "youtube_urdu_news",
        "scenes": [{}],
    }
    if args.script_file:
        script = json.loads(pathlib.Path(args.script_file).read_text(encoding="utf-8"))
    out = YT_DOCS_DIR / "thumbs" / f"{video_id}.jpg"
    render_thumbnail(
        script, out, orientation="vertical",
        headline=args.thumb_text or None, highlight=args.thumb_highlight or None,
    )
    res = set_youtube_thumbnail(video_id, out)
    print(f"[youtube_thumbnail] Applied to {video_id}: {res.get('thumbnail_url', '')}")
    if rec:
        rec["thumbnail_status"] = "custom"
        _save_history(history)


def main() -> None:
    _load_dotenv()
    parser = argparse.ArgumentParser(description="Daily YouTube Shorts Autopost for AI With Aftab")
    parser.add_argument("--verify-auth", action="store_true", help="Verify YouTube OAuth credentials & print channel info")
    parser.add_argument("--dry-run", action="store_true", help="Render 1 preview Short MP4 locally (no YouTube upload)")
    parser.add_argument("--publish-next", action="store_true", help="Render & upload next daily Short via YouTube Data API v3")
    parser.add_argument("--slot", type=int, default=1, help="1 = AI News Short, 2 = Practical Guide Short")
    parser.add_argument("--force", action="store_true", help="Bypass min-gap guardrail during manual testing")
    parser.add_argument("--use-queue", action="store_true", help="Allow dry-run to consume queued voice/avatar files")
    parser.add_argument("--voice-file", type=str, default="", help="Optional WAV/MP3 voiceover file for --dry-run")
    parser.add_argument("--script-file", type=str, default="", help="Optional JSON script sidecar for --dry-run")
    parser.add_argument("--avatar-video", type=str, default="", help="Optional lip-synced avatar MP4 for --dry-run")
    parser.add_argument("--set-thumbnail", type=str, default="", help="VIDEO_ID: render + apply a thumbnail to an already uploaded video")
    parser.add_argument("--thumb-text", type=str, default="", help="Optional headline override for --set-thumbnail")
    parser.add_argument("--thumb-highlight", type=str, default="", help="Optional highlight word for --set-thumbnail")
    args = parser.parse_args()

    if args.set_thumbnail:
        cmd_set_thumbnail(args)
    elif args.verify_auth:
        info = verify_youtube_auth()
        print(json.dumps(info, indent=2))
    elif args.dry_run:
        cmd_dry_run(args)
    elif args.publish_next:
        cmd_publish_next(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
