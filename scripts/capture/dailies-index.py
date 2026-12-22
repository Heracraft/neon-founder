#!/usr/bin/env python3
"""Compile a nightly Dailies Index markdown sheet from chronicle, sessions, fleet, clips, and assets.

Automatically scrubs output through secret-scrub.py and reports disk budget &
quarantine status without exposing sensitive filenames or contents.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import secret_scrub  # noqa: E402


def _resolve_tz(tz_name: str | None) -> dt.tzinfo:
    if tz_name:
        try:
            return ZoneInfo(tz_name)
        except Exception:
            pass
    env_tz = os.environ.get("TZ", "").strip()
    if env_tz:
        try:
            return ZoneInfo(env_tz)
        except Exception:
            pass
    return dt.datetime.now().astimezone().tzinfo or dt.timezone.utc


def _matches_day(ts_str: str, day: str, tz: dt.tzinfo) -> bool:
    if not ts_str:
        return False
    if ts_str.startswith(day):
        return True
    try:
        parsed = dt.datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt.timezone.utc)
        return parsed.astimezone(tz).date().isoformat() == day
    except ValueError:
        return False


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not path.is_file():
        return rows
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
            if isinstance(obj, dict):
                rows.append(obj)
        except json.JSONDecodeError:
            continue
    return rows


def _dir_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    total = 0
    for p in path.rglob("*"):
        if p.is_file():
            try:
                total += p.stat().st_size
            except OSError:
                pass
    return total


def _fmt_mb(n_bytes: int) -> str:
    return f"{n_bytes / (1024 * 1024):.1f} MB"


def main() -> int:
    ap = argparse.ArgumentParser(description="Compile nightly Dailies Index markdown sheet.")
    ap.add_argument("date", nargs="?", default=None, help="YYYY-MM-DD (defaults to today in --tz / TZ / local timezone)")
    ap.add_argument("--tz", default="", help="IANA timezone (e.g. America/New_York); defaults to TZ env or system local")
    ap.add_argument("--harvest", action="store_true", help="Run harvest-sessions.py and ingest-fleet.py first")
    ap.add_argument("--render-casts", action="store_true", help="Batch-render today's .cast recordings to 1080p MP4 via render-cast.py")
    ap.add_argument("--max-gb", type=float, default=float(os.environ.get("CAPTURE_MAX_GB", "8.0")))
    ap.add_argument("--quarantine-dir", default=os.environ.get("QUARANTINE_DIR", "~/.repose/neon-quarantine"))
    ap.add_argument("--secrets-dir", default=os.environ.get("SECRETS_DIR") or str(secret_scrub.DEFAULT_SECRETS_DIR))
    ap.add_argument("--no-secrets-dir", action="store_true")
    args = ap.parse_args()

    tz = _resolve_tz(args.tz)
    day = args.date or dt.datetime.now(tz).date().isoformat()
    script_dir = Path(__file__).resolve().parent
    root = script_dir.parents[1]

    secret_flags = ["--no-secrets-dir"] if args.no_secrets_dir else ["--secrets-dir", args.secrets_dir]
    if args.harvest:
        subprocess.run([sys.executable, str(script_dir / "harvest-sessions.py"), "--date", day, *secret_flags], check=False)
        subprocess.run([sys.executable, str(script_dir / "ingest-fleet.py"), "--date", day, *secret_flags], check=False)
    if args.render_casts:
        subprocess.run([sys.executable, str(script_dir / "render-cast.py"), "--date", day, *secret_flags], check=False)

    scrubber = secret_scrub.SecretScrubber(None if args.no_secrets_dir else Path(args.secrets_dir))

    chronicle = root / "content" / "chronicle.jsonl"
    out_dir = root / "content" / "dailies"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{day}.md"

    beats = [r for r in _read_jsonl(chronicle) if _matches_day(str(r.get("ts", "")), day, tz)]
    session_events = _read_jsonl(root / "captures" / "sessions" / f"{day}.jsonl")
    fleet_events = _read_jsonl(root / "captures" / "fleet" / f"{day}.jsonl")

    try:
        day_start = dt.datetime.fromisoformat(f"{day}T00:00:00").replace(tzinfo=tz)
        day_end = dt.datetime.fromisoformat(f"{day}T23:59:59").replace(tzinfo=tz)
        since_arg = day_start.isoformat()
        until_arg = day_end.isoformat()
    except ValueError:
        since_arg = f"{day} 00:00:00Z"
        until_arg = f"{day} 23:59:59Z"

    git_log = subprocess.run(
        ["git", "-C", str(root), "log", f"--since={since_arg}", f"--until={until_arg}", "--oneline", "--", "skills/", "memory/"],
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip().splitlines()

    browser_dir = root / "captures" / "browser"
    browser_clips = sorted(browser_dir.glob(f"{day}*.mp4")) if browser_dir.exists() else []
    casts_dir = root / "captures" / "casts" / day
    cast_files = sorted(casts_dir.glob("*.cast")) if casts_dir.exists() else []
    rendered_dir = root / "captures" / "rendered"
    rendered_clips: list[Path] = []
    if rendered_dir.exists():
        rendered_clips.extend(sorted(rendered_dir.glob(f"{day}*.mp4")))
        rendered_day_dir = rendered_dir / day
        if rendered_day_dir.is_dir():
            rendered_clips.extend(sorted(rendered_day_dir.glob("*.mp4")))
    assets_dir = root / "content" / "assets" / day
    assets = sorted(assets_dir.glob("*.png")) if assets_dir.exists() else []

    cast_lines: list[str] = []
    for p in cast_files:
        sz_kb = p.stat().st_size // 1024
        meta_p = p.with_suffix(".meta.json")
        extra = ""
        if meta_p.exists():
            try:
                m = json.loads(meta_p.read_text(encoding="utf-8"))
                dur = m.get("duration_s", "?")
                win = m.get("window", "")
                extra = f" | {dur}s | window `{win}`" if win else f" | {dur}s"
            except Exception:
                pass
        cast_lines.append(f"- `captures/casts/{day}/{p.name}` ({sz_kb} KB{extra})")

    # Format browser clip rows using sidecar .meta.json when present
    clip_lines: list[str] = []
    for p in browser_clips:
        sz_kb = p.stat().st_size // 1024
        meta_p = p.with_suffix(".meta.json")
        extra = ""
        if meta_p.exists():
            try:
                m = json.loads(meta_p.read_text(encoding="utf-8"))
                dur = m.get("duration_s", "?")
                urls = ", ".join(m.get("urls", [])[:3])
                extra = f" | {dur}s | {urls}" if urls else f" | {dur}s"
            except Exception:
                pass
        clip_lines.append(f"- `{p.name}` ({sz_kb} KB{extra})")

    # Summarize sessions by agent
    by_agent: dict[str, int] = {}
    highlights: list[str] = []
    for ev in session_events:
        ag = str(ev.get("agent", "unknown"))
        by_agent[ag] = by_agent.get(ag, 0) + 1
        if ev.get("kind") in ("trigger_run", "command") and len(highlights) < 12:
            highlights.append(f"- `{ev.get('ts', '')}` **[{ag}]** {ev.get('summary', '')}")

    fleet_lines = [
        f"- `{ev.get('ts', '')}` **[{ev.get('source', 'fleet')}]** {ev.get('summary', '')}"
        for ev in fleet_events[:25]
    ]

    # Disk & Quarantine Health (never list sensitive quarantined filenames)
    captures_bytes = _dir_bytes(root / "captures")
    du = shutil.disk_usage(root)
    free_gb = du.free / (1024 ** 3)
    used_pct = (du.used / du.total) * 100.0 if du.total else 0.0
    q_dir = Path(args.quarantine_dir).expanduser()
    q_count = len(list(q_dir.glob("*.mp4"))) if q_dir.is_dir() else 0
    budget_status = "OK"
    if used_pct >= 85.0 or free_gb < 3.0:
        budget_status = "WARNING: Low disk — offload captures via `repose cp` and run `sudo fstrim /home/dev`"
    elif captures_bytes > args.max_gb * (1024 ** 3):
        budget_status = "OVER CAP: Prune oldest unstarred browser clips"

    beat_lines = []
    for b in beats:
        src = f" ({b['source']})" if b.get("source") and b["source"] != "founder" else ""
        media = f" -> `{b['media']}`" if b.get("media") else ""
        beat_lines.append(f"- `{b['ts']}` **[{b['category']}]**{src} {b['note']}{media}")

    lines = [
        f"# Dailies Index — {day}",
        "",
        "## Chronicle Beats",
        *(beat_lines or ["- None recorded."]),
        "",
        "## Fleet & Ops Timeline (Kaneo / Coolify / Workers)",
        *(fleet_lines or ["- None ingested."]),
        "",
        "## Visual Verification Assets (1080p Retina PNG)",
        *([f"- `content/assets/{day}/{p.name}` ({p.stat().st_size // 1024} KB)" for p in assets] or ["- None."]),
        "",
        "## Browser Video Clips (1080p Crash-Safe fMP4)",
        *(clip_lines or ["- None."]),
        "",
        "## Real Terminal Recordings (asciinema v2 `.cast`)",
        *(cast_lines or ["- None."]),
        "",
        "## Rendered 1080p Terminal & Ops Videos",
        *([f"- `{p.relative_to(root / 'captures' / 'rendered')}` ({p.stat().st_size // 1024} KB)" for p in rendered_clips] or ["- None."]),
        "",
        "## Agent & Trigger Sessions Harvested",
        (f"- Events: **{len(session_events)}** (" + ", ".join(f"{k}: {v}" for k, v in sorted(by_agent.items())) + ")") if session_events else "- None harvested.",
        *highlights,
        "",
        "## Skills & Memory Commits",
        *([f"- `{c}`" for c in git_log] or ["- None."]),
        "",
        "## Storage & Opsec Health",
        f"- `captures/` total: **{_fmt_mb(captures_bytes)}** (cap: {args.max_gb:.1f} GB)",
        f"- Volume free: **{free_gb:.1f} GB** ({used_pct:.1f}% used) — {budget_status}",
        f"- Quarantined clips (`~/.repose/neon-quarantine`, `/workspace`-blocked): **{q_count}**",
        "",
    ]

    body = scrubber.scrub_text("\n".join(lines))
    out_file.write_text(body, encoding="utf-8")
    print(f"Wrote {out_file}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
