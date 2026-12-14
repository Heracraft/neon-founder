#!/usr/bin/env python3
"""Compile a nightly Dailies Index markdown sheet from chronicle, git log, and captures."""
from __future__ import annotations

import datetime as dt
import json
import subprocess
import sys
from pathlib import Path


def main() -> int:
    day = sys.argv[1] if len(sys.argv) > 1 else dt.date.today().isoformat()
    root = Path(__file__).resolve().parents[2]
    chronicle = root / "content" / "chronicle.jsonl"
    out_dir = root / "content" / "dailies"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{day}.md"

    beats = []
    if chronicle.exists():
        for line in chronicle.read_text().splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            if str(row.get("ts", "")).startswith(day):
                beats.append(row)

    git_log = subprocess.run(
        ["git", "-C", str(root), "log", f"--since={day} 00:00:00", f"--until={day} 23:59:59", "--oneline", "--", "skills/", "memory/"],
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip().splitlines()

    browser_clips = sorted((root / "captures" / "browser").glob(f"{day}*")) if (root / "captures" / "browser").exists() else []
    term_casts = sorted((root / "captures" / "terminal").glob(f"{day}*")) if (root / "captures" / "terminal").exists() else []

    lines = [
        f"# Dailies Index — {day}",
        "",
        "## Chronicle Beats",
        *([f"- `{b['ts']}` **[{b['category']}]** {b['note']}" for b in beats] or ["- None recorded."]),
        "",
        "## Skills & Memory Commits",
        *([f"- `{c}`" for c in git_log] or ["- None."]),
        "",
        "## Browser Clips",
        *([f"- `{p.name}` ({p.stat().st_size // 1024} KB)" for p in browser_clips] or ["- None."]),
        "",
        "## Terminal Casts",
        *([f"- `{p.name}` ({p.stat().st_size // 1024} KB)" for p in term_casts] or ["- None."]),
        "",
    ]
    out_file.write_text("\n".join(lines))
    print(f"Wrote {out_file}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
