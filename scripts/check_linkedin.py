"""
Safe LinkedIn API diagnostic & setup helper for Aftab Hussain (@aiwithaftab).

Security guarantee: NEVER prints LINKEDIN_ACCESS_TOKEN or client secrets.

Usage:
  python scripts/check_linkedin.py               # Verifies token & prints LINKEDIN_PERSON_URN
  python scripts/check_linkedin.py --dry-check   # Checks local assets/fonts/env presence (no network)
  python scripts/check_linkedin.py --auth-url    # Prints OAuth 2.0 auth URL helper (needs LINKEDIN_CLIENT_ID)
"""

from __future__ import annotations

import argparse
import os
import pathlib
import sys
import urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from linkedin_publisher import get_api_version, get_userinfo  # noqa: E402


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


def _print_setup_guide() -> None:
    print(
        "\nQuick Free LinkedIn Setup (100% $0/month):\n"
        "  1. Open https://www.linkedin.com/developers/apps -> Create app\n"
        "  2. Products tab -> Add BOTH self-serve products:\n"
        "       - Share on LinkedIn (grants w_member_social)\n"
        "       - Sign In with LinkedIn using OpenID Connect (grants openid + profile)\n"
        "  3. Open https://www.linkedin.com/developers/tools/oauth/token-generator\n"
        "     Check openid, profile, w_member_social -> Request access token\n"
        "  4. Put LINKEDIN_ACCESS_TOKEN in local .env (gitignored) and re-run:\n"
        "       python scripts/check_linkedin.py\n"
        "  5. Save LINKEDIN_ACCESS_TOKEN and LINKEDIN_PERSON_URN strictly in GitHub Secrets.\n"
        "     Full guide: LINKEDIN_STRATEGY.md\n"
    )


def cmd_dry_check() -> None:
    print("=== LinkedIn Local Readiness Check (no credentials printed) ===")
    print(f"API Version (default): {get_api_version()}")

    assets_ok = True
    checks = [
        ("Portrait", ROOT / "assets" / "aftab_portrait.jpg"),
        ("Logo", ROOT / "assets" / "ai_with_aftab_logo.png"),
        ("Poppins-Black", ROOT / "assets" / "fonts" / "Poppins-Black.ttf"),
        ("Poppins-Bold", ROOT / "assets" / "fonts" / "Poppins-Bold.ttf"),
        ("JetBrainsMono-Bold", ROOT / "assets" / "fonts" / "JetBrainsMono-Bold.ttf"),
        ("BebasNeue", ROOT / "assets" / "fonts" / "BebasNeue-Regular.ttf"),
    ]
    for label, path in checks:
        exists = path.exists()
        status = "OK" if exists else "MISSING"
        print(f"  [{status}] {label}: {path.relative_to(ROOT)}")
        if not exists:
            assets_ok = False

    print("\nEnvironment presence (values intentionally hidden):")
    for var in ("LINKEDIN_ACCESS_TOKEN", "LINKEDIN_PERSON_URN", "GEMINI_API_KEY", "GROQ_API_KEY"):
        present = bool(os.getenv(var, "").strip())
        print(f"  [{'SET' if present else 'NOT SET'}] {var}")

    if not assets_ok:
        sys.exit(1)
    print("\nLocal readiness OK.")


def cmd_auth_url() -> None:
    client_id = os.getenv("LINKEDIN_CLIENT_ID", "").strip()
    redirect_uri = os.getenv("LINKEDIN_REDIRECT_URI", "https://www.linkedin.com/developers/tools/oauth/redirect").strip()
    if not client_id:
        print(
            "Tip: The easiest $0 path uses LinkedIn's built-in OAuth Token Generator:\n"
            "  https://www.linkedin.com/developers/tools/oauth/token-generator\n\n"
            "If you prefer a manual OAuth URL, set LINKEDIN_CLIENT_ID (and optional LINKEDIN_REDIRECT_URI)\n"
            "in your local environment and re-run with --auth-url."
        )
        return
    params = {
        "response_type": "code",
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "state": "aiwithaftab_linkedin_setup",
        "scope": "openid profile w_member_social",
    }
    url = f"https://www.linkedin.com/oauth/v2/authorization?{urllib.parse.urlencode(params)}"
    print("Open this URL in your browser to authorize openid, profile, and w_member_social:")
    print(url)


def main() -> None:
    _load_dotenv()
    parser = argparse.ArgumentParser(description="Safe LinkedIn API diagnostic for @aiwithaftab")
    parser.add_argument("--dry-check", action="store_true", help="Verify local assets and env var presence only")
    parser.add_argument("--auth-url", action="store_true", help="Print manual OAuth 2.0 authorization URL")
    args = parser.parse_args()

    if args.dry_check:
        cmd_dry_check()
        return
    if args.auth_url:
        cmd_auth_url()
        return

    token = os.getenv("LINKEDIN_ACCESS_TOKEN", "").strip()
    if not token:
        print("LINKEDIN_ACCESS_TOKEN is not set in local environment or .env.")
        _print_setup_guide()
        sys.exit(1)

    print(f"Checking LinkedIn token against userinfo (API version configured: {get_api_version()})...")
    try:
        info = get_userinfo(token)
    except Exception as exc:
        print(f"ERROR: {exc}")
        _print_setup_guide()
        sys.exit(1)

    discovered_urn = info["person_urn"]
    name = info.get("name") or f"{info.get('given_name', '')} {info.get('family_name', '')}".strip() or "Authenticated Member"
    print("\nToken Status: VALID (raw token intentionally not printed)")
    print(f"Member Name : {name}")
    print(f"Locale      : {info.get('locale', 'unknown')}")
    print(f"Person URN  : {discovered_urn}")

    configured_urn = os.getenv("LINKEDIN_PERSON_URN", "").strip()
    if configured_urn:
        if configured_urn == discovered_urn:
            print("Configured LINKEDIN_PERSON_URN matches token owner: YES")
        else:
            print("WARNING: Configured LINKEDIN_PERSON_URN does NOT match token owner!")
            print(f"  Update LINKEDIN_PERSON_URN in GitHub Secrets to: {discovered_urn}")

    print("\nNext step: store BOTH values strictly in GitHub Secrets (never commit or paste in chat):")
    print("  - LINKEDIN_ACCESS_TOKEN  (the token you generated in LinkedIn OAuth Tools)")
    print(f"  - LINKEDIN_PERSON_URN    ({discovered_urn})")
    print("\nNote: Verify 'Share on LinkedIn' (w_member_social) is active on your LinkedIn app")
    print("before your first live post. Run workflow_dispatch mode=dry-run first, then mode=live.")


if __name__ == "__main__":
    main()
