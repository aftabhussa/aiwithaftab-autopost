"""
Free Meta Graph API connection diagnostic & helper for @aiwithaftab.
Usage:
  python scripts/check_meta.py                        # Reads .env / env vars and lists Page + IG IDs + quota
  python scripts/check_meta.py --exchange-token       # Exchanges short-lived token for a 60-day long-lived token
"""

from __future__ import annotations

import argparse
import os
import pathlib
import sys

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from meta_publisher import get_instagram_quota  # noqa: E402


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


def exchange_long_lived_token(version: str) -> None:
    app_id = os.getenv("META_APP_ID", "").strip()
    app_secret = os.getenv("META_APP_SECRET", "").strip()
    short_token = os.getenv("META_ACCESS_TOKEN", "").strip()
    if not (app_id and app_secret and short_token):
        print("Set META_APP_ID, META_APP_SECRET, and META_ACCESS_TOKEN in .env first.")
        sys.exit(1)
    resp = requests.get(
        f"https://graph.facebook.com/{version}/oauth/access_token",
        params={
            "grant_type": "fb_exchange_token",
            "client_id": app_id,
            "client_secret": app_secret,
            "fb_exchange_token": short_token,
        },
        timeout=20,
    )
    print("Status:", resp.status_code)
    data = resp.json()
    if "access_token" in data:
        print("\nLONG-LIVED TOKEN (save this as GitHub Secret META_ACCESS_TOKEN):")
        print(data["access_token"])
        print("Expires in (seconds):", data.get("expires_in", "unknown"))
    else:
        print("Error:", data)


def main() -> None:
    _load_dotenv()
    parser = argparse.ArgumentParser()
    parser.add_argument("--exchange-token", action="store_true")
    args = parser.parse_args()

    version = os.getenv("META_GRAPH_VERSION", "v21.0").strip() or "v21.0"
    if args.exchange_token:
        exchange_long_lived_token(version)
        return

    token = os.getenv("META_ACCESS_TOKEN", "").strip()
    if not token:
        print("Missing META_ACCESS_TOKEN. Copy .env.example to .env and fill it in, or see SETUP_FREE_GITHUB.md.")
        sys.exit(1)

    base = f"https://graph.facebook.com/{version}"
    me = requests.get(f"{base}/me", params={"fields": "id,name", "access_token": token}, timeout=20).json()
    print("Token owner:", me)

    perms = requests.get(f"{base}/me/permissions", params={"access_token": token}, timeout=20).json()
    print("Permissions:", perms.get("data", perms))

    pages = requests.get(
        f"{base}/me/accounts",
        params={"fields": "id,name,access_token,instagram_business_account{id,username}", "access_token": token},
        timeout=20,
    ).json()

    data = pages.get("data", [])
    if not data:
        print("\nNo Facebook Pages returned from /me/accounts.")
        biz = requests.get(f"{base}/me/businesses", params={"fields": "id,name", "access_token": token}, timeout=20).json()
        if biz.get("data"):
            print("Businesses found:", biz.get("data"))
            for b in biz["data"]:
                bid = b["id"]
                for edge in ("owned_pages", "client_pages"):
                    r = requests.get(
                        f"{base}/{bid}/{edge}",
                        params={"fields": "id,name,instagram_business_account{id,username}", "access_token": token},
                        timeout=20,
                    ).json()
                    if r.get("data"):
                        print(f"  {b['name']} -> {edge}:", r["data"])
                    elif "error" in r:
                        print(f"  {b['name']} -> {edge} error:", r["error"].get("message"))
                ig_r = requests.get(
                    f"{base}/{bid}/instagram_accounts",
                    params={"fields": "id,username", "access_token": token},
                    timeout=20,
                ).json()
                if ig_r.get("data"):
                    print(f"  {b['name']} -> instagram_accounts:", ig_r["data"])
        elif "error" in biz:
            print("Businesses check:", biz["error"].get("message"))
        print("If you are using a Page Access Token directly, checking configured FB_PAGE_ID / IG_USER_ID...")
        fb_id = os.getenv("FB_PAGE_ID", "").strip()
        ig_id = os.getenv("IG_USER_ID", "").strip()
        if fb_id:
            r = requests.get(f"{base}/{fb_id}", params={"fields": "id,name", "access_token": token}, timeout=20)
            print("FB Page check:", r.status_code, r.json())
        if ig_id:
            r = requests.get(f"{base}/{ig_id}", params={"fields": "id,username", "access_token": token}, timeout=20)
            print("IG Account check:", r.status_code, r.json())
            print("IG 24h quota:", get_instagram_quota(ig_id, token))
        return

    print("\nDiscovered Facebook Pages & Linked Instagram Accounts:")
    for p in data:
        ig = p.get("instagram_business_account") or {}
        print(f"  - FB Page: {p.get('name')} | FB_PAGE_ID={p.get('id')}")
        if ig:
            print(f"    IG Account: @{ig.get('username')} | IG_USER_ID={ig.get('id')}")
            quota = get_instagram_quota(ig["id"], p.get("access_token") or token)
            if quota:
                print(f"    IG 24h Publishing Quota: {quota['usage']} / {quota['total']} used")
        else:
            print("    IG Account: NOT LINKED (Link your IG Business/Creator account to this FB Page!)")
        print("    (Tip: use this Page's access_token as META_ACCESS_TOKEN for permanent/page-scoped access.)")


if __name__ == "__main__":
    main()
