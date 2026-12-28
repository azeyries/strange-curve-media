"""Fail loudly if META_PAGE_TOKEN is missing, expired, or not a never-expiring Page token.

Run daily by the token_check workflow, so a dead token is found before a post is missed.
Uses only the standard library. Exit code 0 = healthy, 1 = needs fixing.

  META_PAGE_ID=... META_PAGE_TOKEN=... python scripts/check_meta_token.py
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

G = "https://graph.facebook.com/v23.0"

FIX = """How to fix (about 3 minutes):
1. Graph API Explorer (developers.facebook.com/tools/explorer): pick the Strange Curve Publisher app, choose
   "User Token" (not Page), tick pages_show_list, pages_read_engagement, pages_manage_posts, read_insights,
   pages_read_user_content, pages_manage_engagement, business_management, then Generate Access Token.
2. Access Token Debugger (developers.facebook.com/tools/debug/accesstoken): paste it, Debug, then Extend Access Token.
3. Back in the Explorer paste the extended token, run me/accounts?fields=id,name,access_token and copy the
   access_token next to Strange Curve.
4. Paste that Page token in the Debugger. It must say Type: Page and Expires: Never. A date means step 2 was skipped.
5. Update the META_PAGE_TOKEN repo secret (Settings > Secrets and variables > Actions)."""


def get(url: str) -> dict:
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read())
        except Exception:
            return {"error": {"message": f"HTTP {e.code}"}}


def main() -> int:
    page, tok = os.environ.get("META_PAGE_ID", ""), os.environ.get("META_PAGE_TOKEN", "")
    problems: list[str] = []
    if not tok:
        problems.append("META_PAGE_TOKEN secret is empty or not set.")
    if not page:
        problems.append("META_PAGE_ID secret is empty or not set.")
    if problems:
        return report(problems)

    q = urllib.parse.urlencode({"fields": "id,name", "access_token": tok})
    r = get(f"{G}/{page}?{q}")
    if "error" in r:
        e = r["error"]
        problems.append(f"Meta rejected the token: {e.get('message')} (code {e.get('code')}, subcode {e.get('error_subcode')}).")
        return report(problems)
    print(f"Token works for Page: {r.get('name')} ({r.get('id')})")

    # Self-debug: shows the token type and expiry. Not fatal if Meta refuses it.
    d = get(f"{G}/debug_token?" + urllib.parse.urlencode({"input_token": tok, "access_token": tok})).get("data")
    if d:
        ttype, exp = d.get("type"), d.get("expires_at", 0)
        print(f"Token type: {ttype}; expires_at: {exp or 'never'}")
        if ttype and ttype != "PAGE":
            problems.append(f"Token type is {ttype}, not PAGE. Use the access_token from me/accounts.")
        if exp:
            days = (exp - time.time()) / 86400
            problems.append(f"Token expires in {days:.1f} days. It is not a never-expiring Page token (the Extend step was skipped).")
        scopes = set(d.get("scopes") or [])
        # the first two are needed to post, the last two to read Reel and photo stats
        missing = {"pages_manage_posts", "pages_read_engagement", "read_insights", "pages_read_user_content"} - scopes
        print("Permissions: " + (", ".join(sorted(scopes)) or "not reported by Meta"))
        if scopes and missing:
            problems.append("Token is missing permissions: " + ", ".join(sorted(missing)))
    else:
        print("::warning::Meta did not return token details, so expiry and permissions are not confirmed.")
    return report(problems) if problems else 0


def report(problems: list[str]) -> int:
    for p in problems:
        print(f"::error::{p}")
    print("\n" + FIX)
    return 1


if __name__ == "__main__":
    sys.exit(main())
