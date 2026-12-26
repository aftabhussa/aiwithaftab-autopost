"""
One-Time Local OAuth Setup Helper for AI With Aftab YouTube Shorts Autopost.

Usage:
  1) Download your Google Cloud Desktop OAuth client JSON and save it as:
       client_secret.json   (inside aiwithaftab-autopost/ — gitignored!)
  2) Run:
       python scripts/setup_youtube_oauth.py
  3) Sign in with the Google account owning "AI With Aftab".
  4) The script verifies your channel name and writes the 3 values into:
       state/youtube_oauth_secrets.local.txt  (gitignored!)
     so you can copy them straight into GitHub -> Settings -> Secrets -> Actions.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate one-time YouTube OAuth refresh token")
    parser.add_argument(
        "--client-secret",
        type=str,
        default=str(ROOT / "client_secret.json"),
        help="Path to downloaded Google Cloud OAuth Desktop client JSON",
    )
    parser.add_argument(
        "--append-env",
        action="store_true",
        help="Also append YOUTUBE_CLIENT_ID/SECRET/REFRESH_TOKEN to local .env if missing",
    )
    args = parser.parse_args()

    secret_path = pathlib.Path(args.client_secret)
    if not secret_path.exists():
        print(f"ERROR: OAuth client JSON not found at: {secret_path}")
        print("Follow YOUTUBE_SETUP.md Step 2 to download client_secret.json first.")
        sys.exit(1)

    raw = json.loads(secret_path.read_text(encoding="utf-8"))
    cfg = raw.get("installed") or raw.get("web") or {}
    client_id = cfg.get("client_id", "")
    client_secret = cfg.get("client_secret", "")
    if not (client_id and client_secret):
        print("ERROR: Invalid client_secret.json (missing client_id/client_secret).")
        sys.exit(1)

    flow = InstalledAppFlow.from_client_secrets_file(str(secret_path), scopes=SCOPES)
    print("Opening browser for Google OAuth sign-in — select your 'AI With Aftab' channel...")
    creds = flow.run_local_server(port=0, prompt="consent", access_type="offline")
    if not creds.refresh_token:
        print("ERROR: Google did not return a refresh_token. Revoke previous access and rerun with prompt='consent'.")
        sys.exit(1)

    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
    ch_resp = yt.channels().list(part="snippet,statistics", mine=True).execute()
    items = ch_resp.get("items", [])
    if not items:
        print("WARNING: No YouTube channel found on this account. Make sure you chose the right Brand Account.")
        ch_title = "UNKNOWN"
        ch_id = "UNKNOWN"
    else:
        ch = items[0]
        ch_id = str(ch.get("id", ""))
        ch_title = str(ch.get("snippet", {}).get("title", ""))

    out_dir = ROOT / "state"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "youtube_oauth_secrets.local.txt"
    out_file.write_text(
        f"# Copy these 3 secrets to GitHub -> Settings -> Secrets and variables -> Actions\n"
        f"# Connected Channel: {ch_title} ({ch_id})\n"
        f"# NEVER commit this file! It is gitignored.\n\n"
        f"YOUTUBE_CLIENT_ID={client_id}\n"
        f"YOUTUBE_CLIENT_SECRET={client_secret}\n"
        f"YOUTUBE_REFRESH_TOKEN={creds.refresh_token}\n"
        f"YOUTUBE_PRIVACY_STATUS=unlisted\n",
        encoding="utf-8",
    )

    if args.append_env:
        env_path = ROOT / ".env"
        existing = env_path.read_text(encoding="utf-8") if env_path.exists() else ""
        lines_to_add = []
        for k, v in (
            ("YOUTUBE_CLIENT_ID", client_id),
            ("YOUTUBE_CLIENT_SECRET", client_secret),
            ("YOUTUBE_REFRESH_TOKEN", creds.refresh_token),
            ("YOUTUBE_PRIVACY_STATUS", "unlisted"),
        ):
            if f"{k}=" not in existing:
                lines_to_add.append(f"{k}={v}")
        if lines_to_add:
            sep = "\n" if existing and not existing.endswith("\n") else ""
            env_path.write_text(existing + sep + "\n".join(lines_to_add) + "\n", encoding="utf-8")
            print(f"Updated local .env with {len(lines_to_add)} YouTube setting(s).")

    print("\nSUCCESS!")
    print(f"Connected Channel: {ch_title} ({ch_id})")
    print(f"Saved local secret sheet (gitignored): {out_file}")
    print("Next step: Add YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET, and YOUTUBE_REFRESH_TOKEN to GitHub Secrets.")


if __name__ == "__main__":
    main()
