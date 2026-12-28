#!/usr/bin/env python3
"""Secret scrubber and URL sanitizer for Neon Founder documentary capture.

Reads active secret values strictly in memory from /run/repose/secrets/*
(or --secrets-dir for testing) and never prints, logs, or persists any secret
value. Also redacts Luhn-valid payment card numbers, common API token formats,
Bearer/Basic credentials, PEM private keys, and URL query strings/fragments.
"""
from __future__ import annotations

import argparse
import base64
import os
import re
import sys
import urllib.parse
from pathlib import Path
from typing import Iterable

DEFAULT_SECRETS_DIR = Path("/run/repose/secrets")
MIN_SECRET_LEN = 6

# Common high-signal credential patterns
TOKEN_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----"), "[REDACTED:PRIVATE_KEY]"),
    (re.compile(r"\b(?:sk_live|sk_test|rk_live|rk_test|pk_live|pk_test)_[A-Za-z0-9]{16,}\b"), "[REDACTED:STRIPE_KEY]"),
    (re.compile(r"\bsk-(?:proj-|ant-|live-|test-)?[A-Za-z0-9_-]{18,}\b"), "[REDACTED:API_KEY]"),
    (re.compile(r"(?<![A-Za-z0-9])re_(?:live|test)_[A-Za-z0-9_-]{12,}\b"), "[REDACTED:RESEND_KEY]"),
    (re.compile(r"\bre_[A-Za-z0-9_]{18,}\b"), "[REDACTED:RESEND_KEY]"),
    (re.compile(r"\brpt_[A-Za-z0-9_-]{12,}\b"), "[REDACTED:REPOSE_TOKEN]"),
    (re.compile(r"\bpolar_(?:oat|pat)_[A-Za-z0-9_-]{12,}\b"), "[REDACTED:POLAR_TOKEN]"),
    (re.compile(r"\bapify_api_[A-Za-z0-9_-]{12,}\b"), "[REDACTED:APIFY_TOKEN]"),
    (re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b"), "[REDACTED:GITHUB_TOKEN]"),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{22,}\b"), "[REDACTED:GITHUB_TOKEN]"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "[REDACTED:AWS_KEY]"),
    (re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{14,}\b"), "[REDACTED:SLACK_TOKEN]"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{12,}\.eyJ[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}\b"), "[REDACTED:JWT]"),
    (re.compile(r"(?i)\b(Authorization\s*:\s*(?:Bearer|Basic|Token)\s+)[^\s\"',;]+"), r"\1[REDACTED:AUTH]"),
    (re.compile(r"(?i)\b((?:api[_-]?key|api[_-]?secret|access[_-]?token|refresh[_-]?token|client[_-]?secret|password|passwd|cvv|csc|card[_-]?number|repose[_-]?token)\s*[=:]\s*[\"']?)([^\s\"',;&\n]{4,})"), r"\1[REDACTED:SECRET]"),
]

# Candidate payment card numbers (13-19 digits with optional single spaces/hyphens)
CARD_CANDIDATE_RE = re.compile(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)")

# Sensitive domains & URL path segments that must pause/quarantine video capture
SENSITIVE_HOST_SUBSTRINGS = (
    "privacy.com",
    "mercury.com",
    "wise.com",
    "revolut.com",
    "cash.app",
    "stripe.com",
    "checkout.stripe.com",
    "billing.stripe.com",
    "polar.sh",
    "sandbox.polar.sh",
    "resend.com",
    "console.apify.com",
    "paypal.com",
    "dash.cloudflare.com",
    "accounts.google.com",
    "myaccount.google.com",
    "login.microsoftonline.com",
    "auth0.com",
    "1password.com",
    "bitwarden.com",
)

SENSITIVE_PATH_PATTERNS = (
    re.compile(r"(?i)/(?:login|signin|sign-in|oauth|authorize|auth|2fa|mfa|sso|session)"),
    re.compile(r"(?i)/(?:checkout|billing|payment|payments|cards?|wallet|invoice)"),
    re.compile(r"(?i)/(?:secrets?|api-keys?|tokens?|credentials?|keys|env|environment-variables|settings/tokens)"),
)


def _luhn_valid(digits: str) -> bool:
    if not (13 <= len(digits) <= 19) or not digits.isdigit():
        return False
    # Reject trivial all-identical sequences like 0000... or timestamps starting with 202...
    if len(set(digits)) == 1:
        return False
    if digits.startswith(("19", "20")) and len(digits) == 14:
        return False
    total = 0
    reverse = digits[::-1]
    for i, ch in enumerate(reverse):
        n = ord(ch) - 48
        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


def load_secret_values(secrets_dir: Path | str | None = DEFAULT_SECRETS_DIR) -> list[str]:
    """Load exact secret values in memory (plus URL/base64 forms for long secrets).

    Never logs or returns secret names alongside values.
    """
    if secrets_dir is None:
        return []
    d = Path(secrets_dir)
    if not d.is_dir():
        return []
    values: set[str] = set()
    try:
        entries = sorted(d.iterdir())
    except OSError:
        return []
    for entry in entries:
        if not entry.is_file():
            continue
        try:
            raw = entry.read_bytes()
        except OSError:
            continue
        if len(raw) > 65536:
            continue
        text = raw.decode("utf-8", errors="ignore").strip()
        if len(text) < MIN_SECRET_LEN:
            continue
        values.add(text)
        # Also catch formatted card numbers with spaces/hyphens removed or grouped
        digits_only = re.sub(r"[^0-9]", "", text)
        if len(digits_only) >= 13 and digits_only != text:
            values.add(digits_only)
        # Also catch URL-encoded or base64-encoded copies of longer tokens
        if len(text) >= 12:
            quoted = urllib.parse.quote(text, safe="")
            if quoted != text:
                values.add(quoted)
            b64 = base64.b64encode(text.encode("utf-8")).decode("ascii")
            if len(b64) >= 16:
                values.add(b64)
    # Longest first so partial overlaps don't leave fragments behind
    return sorted(values, key=len, reverse=True)


def sanitize_url(url: str) -> str:
    """Strip userinfo, query parameters, and fragments from a URL."""
    if not url:
        return ""
    try:
        p = urllib.parse.urlsplit(url)
    except ValueError:
        return "[INVALID_URL]"
    if p.scheme in ("http", "https"):
        host = p.hostname or ""
        if p.port:
            host = f"{host}:{p.port}"
        path = p.path or "/"
        # Mask obvious inline token path segments (32+ hex/base64url chars)
        path = re.sub(r"/[A-Za-z0-9_-]{32,}(?=/|$)", "/[REDACTED_ID]", path)
        return f"{p.scheme}://{host}{path}"
    if p.scheme in ("about", "chrome", "data"):
        return f"{p.scheme}:{p.path.split(',')[0][:40]}"
    return p.scheme or "unknown"


def is_sensitive_url(url: str, extra_hosts: Iterable[str] = ()) -> tuple[bool, str]:
    """Return (is_sensitive, reason) for a browser URL."""
    if not url:
        return False, ""
    try:
        p = urllib.parse.urlsplit(url)
    except ValueError:
        return True, "unparseable_url"
    host = (p.hostname or "").lower()
    path = p.path or ""
    query = p.query or ""
    for h in (*SENSITIVE_HOST_SUBSTRINGS, *(x.lower() for x in extra_hosts)):
        if h and (host == h or host.endswith("." + h)):
            return True, f"sensitive_host:{h}"
    for pat in SENSITIVE_PATH_PATTERNS:
        if pat.search(path):
            return True, f"sensitive_path:{pat.pattern}"
    if re.search(r"(?i)(?:token|secret|api_key|apikey|password|passwd|code|auth|cvv|card)=", query):
        return True, "sensitive_query_param"
    return False, ""


class SecretScrubber:
    def __init__(self, secrets_dir: Path | str | None = DEFAULT_SECRETS_DIR):
        self._values = load_secret_values(secrets_dir)

    def scrub_text(self, text: str) -> str:
        if not text:
            return text
        out = text
        for secret in self._values:
            if secret in out:
                out = out.replace(secret, "[REDACTED:SECRET]")
        for pat, repl in TOKEN_PATTERNS:
            out = pat.sub(repl, out)

        def _replace_card(match: re.Match[str]) -> str:
            raw = match.group(0)
            digits = re.sub(r"[^0-9]", "", raw)
            if _luhn_valid(digits):
                return "[REDACTED:CARD]"
            return raw

        out = CARD_CANDIDATE_RE.sub(_replace_card, out)
        # Strip query params from embedded URLs containing secret-ish param names
        out = re.sub(
            r"(https?://[^\s\"'<>`)\]}?]+)\?([^\s\"'<>`)\]}]*?(?:token|secret|key|auth|pass|code|sig)=[^\s\"'<>`)\]}]*)",
            r"\1?[REDACTED:QUERY]",
            out,
            flags=re.IGNORECASE,
        )
        return out

    def scrub_obj(self, obj):
        if isinstance(obj, str):
            return self.scrub_text(obj)
        if isinstance(obj, list):
            return [self.scrub_obj(x) for x in obj]
        if isinstance(obj, dict):
            return {k: self.scrub_obj(v) for k, v in obj.items()}
        return obj


def main() -> int:
    ap = argparse.ArgumentParser(description="Scrub secrets, card numbers, and tokens from text.")
    ap.add_argument(
        "--secrets-dir",
        default=os.environ.get("SECRETS_DIR") or str(DEFAULT_SECRETS_DIR),
        help="Directory of secret files",
    )
    ap.add_argument("--no-secrets-dir", action="store_true", help="Skip loading secret files (regex only)")
    ap.add_argument("--in-place", type=Path, help="Scrub a file in place")
    ap.add_argument("--sanitize-url", help="Sanitize a single URL and print it")
    args = ap.parse_args()

    if args.sanitize_url is not None:
        print(sanitize_url(args.sanitize_url))
        return 0

    scrubber = SecretScrubber(None if args.no_secrets_dir else Path(args.secrets_dir))
    if args.in_place:
        data = args.in_place.read_text(encoding="utf-8", errors="replace")
        cleaned = scrubber.scrub_text(data)
        tmp = args.in_place.with_suffix(args.in_place.suffix + ".scrub.tmp")
        tmp.write_text(cleaned, encoding="utf-8")
        os.replace(tmp, args.in_place)
        return 0

    data = sys.stdin.read()
    sys.stdout.write(scrubber.scrub_text(data))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
