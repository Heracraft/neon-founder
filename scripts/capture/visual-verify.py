#!/usr/bin/env python3
"""Crisp 1920x1080 Retina Visual Verification Pass helper.

Captures a native 1920x1080 (1536x864 @ 1.25x DPR) PNG screenshot of a live
self-hosted or public UI (Coolify, Kaneo, deployed app, DNS check) without
leaving Chromium's viewport mutated afterward.

Refuses to capture sensitive credential/card pages unless explicitly overridden,
and detects Cloudflare Turnstile / CAPTCHA walls so the agent never wastes
tokens fighting bot checks.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cdp_client  # noqa: E402
import secret_scrub  # noqa: E402

DOM_CHECK_JS = r"""(() => {
  const title = (document.title || "").trim();
  const bodyText = (document.body ? document.body.innerText : "").slice(0, 4000);
  const captcha = Boolean(
    document.querySelector('iframe[src*="challenges.cloudflare.com"], iframe[src*="turnstile"], iframe[src*="recaptcha"], iframe[src*="hcaptcha"], .cf-turnstile, #cf-challenge-running')
    || /just a moment\.\.\.|verify you are human|checking your browser|enable javascript and cookies to continue/i.test(title + " " + bodyText)
  );
  const sensitiveInputs = Array.from(document.querySelectorAll('input, textarea')).filter(el => {
    const type = (el.getAttribute('type') || '').toLowerCase();
    const ac = (el.getAttribute('autocomplete') || '').toLowerCase();
    const ident = ((el.name || '') + ' ' + (el.id || '') + ' ' + (el.placeholder || '')).toLowerCase();
    if (type === 'password') return true;
    if (ac.startsWith('cc-')) return true;
    if (/(card.?num|cvv|cvc|csc|credit.?card|secret.?key|api.?key|private.?key|repose.?token)/.test(ident)) return true;
    return false;
  });
  return JSON.stringify({
    url: location.href,
    title,
    captcha,
    sensitiveCount: sensitiveInputs.length,
  });
})()"""


def slugify(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9._-]+", "-", text.strip().lower()).strip("-")
    return s[:48] or "verify"


def main() -> int:
    ap = argparse.ArgumentParser(description="Capture a 1920x1080 retina visual verification screenshot via CDP.")
    ap.add_argument("label", help="Short beat/asset label (e.g. coolify-healthy, kaneo-day3)")
    ap.add_argument("--url", help="Optional URL to open or match in an existing tab")
    ap.add_argument("--cdp-host", default="127.0.0.1")
    ap.add_argument("--cdp-port", type=int, default=9225)
    ap.add_argument("--width", type=int, default=1536, help="CSS width (default 1536 * 1.25 = 1920)")
    ap.add_argument("--height", type=int, default=864, help="CSS height (default 864 * 1.25 = 1080)")
    ap.add_argument("--dpr", type=float, default=1.25, help="Device scale factor (default 1.25)")
    ap.add_argument("--wait", type=float, default=0.6, help="Seconds to wait after layout/navigation")
    ap.add_argument("--out-dir", type=Path, help="Output directory (default: content/assets/YYYY-MM-DD)")
    ap.add_argument("--mark", action="store_true", help="Also log a beat via clip-mark.sh")
    ap.add_argument("--source", default="founder", help="Chronicle source tag if --mark is set")
    ap.add_argument("--allow-sensitive", action="store_true", help="Override sensitive-page refusal (NOT recommended)")
    args = ap.parse_args()

    if not cdp_client.is_local_port_listening(args.cdp_port, args.cdp_host):
        print(f"ERROR: CDP port {args.cdp_host}:{args.cdp_port} is not listening (browser not active).", file=sys.stderr)
        return 2

    pages = cdp_client.fetch_json(f"http://{args.cdp_host}:{args.cdp_port}/json/list")
    page_targets = [t for t in pages if t.get("type") == "page" and t.get("webSocketDebuggerUrl")]
    if not page_targets:
        print("ERROR: No open page targets in Chromium.", file=sys.stderr)
        return 2

    target = page_targets[0]
    if args.url:
        for t in page_targets:
            if t.get("url", "").startswith(args.url):
                target = t
                break

    client = cdp_client.CDPClient(target["webSocketDebuggerUrl"])
    try:
        client.send("Page.enable")
        if args.url and not target.get("url", "").startswith(args.url):
            client.send("Page.navigate", {"url": args.url})
            time.sleep(max(1.2, args.wait))

        probe_res = client.send("Runtime.evaluate", {"expression": DOM_CHECK_JS, "returnByValue": True})
        info = json.loads(probe_res.get("result", {}).get("value", "{}"))
        raw_url = info.get("url", target.get("url", ""))
        clean_url = secret_scrub.sanitize_url(raw_url)

        if info.get("captcha"):
            print(
                f"BLOCKED_CAPTCHA: {clean_url} is gated by a CAPTCHA/Turnstile check. "
                "Do not bypass; use render-terminal-clip.py for API/CLI verification instead.",
                file=sys.stderr,
            )
            return 3

        url_sens, reason = secret_scrub.is_sensitive_url(raw_url)
        dom_sens = int(info.get("sensitiveCount", 0)) > 0
        if (url_sens or dom_sens) and not args.allow_sensitive:
            why = reason or f"sensitive_inputs={info.get('sensitiveCount')}"
            print(
                f"REFUSED_SENSITIVE: {clean_url} ({why}). "
                "Refusing to write potentially sensitive UI to content/assets/.",
                file=sys.stderr,
            )
            return 4

        # Apply transient 1920x1080 retina viewport, snap PNG, ALWAYS restore
        client.send(
            "Emulation.setDeviceMetricsOverride",
            {
                "width": args.width,
                "height": args.height,
                "deviceScaleFactor": args.dpr,
                "mobile": False,
            },
        )
        try:
            time.sleep(max(0.25, args.wait))
            shot = client.send("Page.captureScreenshot", {"format": "png"})
        finally:
            try:
                client.send("Emulation.clearDeviceMetricsOverride")
            except Exception:
                pass

        png_bytes = base64.b64decode(shot["data"])
        now = dt.datetime.now(dt.timezone.utc)
        day = now.strftime("%Y-%m-%d")
        ts = now.strftime("%Y-%m-%d_%H-%M-%S")
        root = Path(__file__).resolve().parents[2]
        out_dir = args.out_dir or (root / "content" / "assets" / day)
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / f"{ts}_{slugify(args.label)}.png"
        out_path.write_bytes(png_bytes)

        # Read PNG header dimensions
        w = int.from_bytes(png_bytes[16:20], "big")
        h = int.from_bytes(png_bytes[20:24], "big")
        rel_path = str(out_path.relative_to(root)) if out_path.is_relative_to(root) else str(out_path)
        print(json.dumps({"file": str(out_path), "rel": rel_path, "width": w, "height": h, "bytes": len(png_bytes), "url": clean_url}))

        if args.mark:
            clip_mark = Path(__file__).resolve().parent / "clip-mark.sh"
            note = f"Visual verification ({args.label}): {clean_url}"
            subprocess.run(
                [str(clip_mark), "--source", args.source, "--media", rel_path, "visual_verify", note],
                check=False,
            )
        return 0
    finally:
        client.close()


if __name__ == "__main__":
    raise SystemExit(main())
