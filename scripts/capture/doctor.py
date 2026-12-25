#!/usr/bin/env python3
"""Day-0 & Day-N self-check for the Neon Founder v2 documentary capture toolkit."""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cdp_client  # noqa: E402


def main() -> int:
    root = Path(__file__).resolve().parents[2]
    checks: list[dict[str, object]] = []
    ok_all = True

    def add(name: str, ok: bool, detail: str) -> None:
        nonlocal ok_all
        if not ok:
            ok_all = False
        checks.append({"check": name, "ok": ok, "detail": detail})

    for bin_name in ("python3", "ffmpeg", "ffprobe", "jq", "tmux"):
        p = shutil.which(bin_name)
        add(f"bin:{bin_name}", bool(p), p or "MISSING")

    asciinema_bin = shutil.which("asciinema")
    add("bin:asciinema", bool(asciinema_bin), asciinema_bin or "MISSING (run scripts/capture/install-deps.sh)")

    agg_bin = shutil.which("agg") or (str(Path.home() / ".local" / "bin" / "agg") if (Path.home() / ".local" / "bin" / "agg").is_file() else None)
    add("bin:agg", bool(agg_bin), agg_bin or "MISSING (run scripts/capture/install-deps.sh)")

    tmux_conf = Path.home() / ".tmux.conf"
    has_hooks = tmux_conf.is_file() and "neon-capture-tmux" in tmux_conf.read_text(encoding="utf-8", errors="ignore")
    add("tmux:auto_cast_hooks", True, "installed in ~/.tmux.conf" if has_hooks else "not installed (run scripts/capture/install-tmux-hooks.sh)")

    for mod in ("PIL", "numpy", "sqlite3"):
        found = importlib.util.find_spec(mod) is not None
        add(f"py:{mod}", found, "installed" if found else "MISSING")

    font = Path("/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf")
    add("font:LiberationMono", font.exists(), str(font) if font.exists() else "MISSING")

    jb_font = Path("/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf")
    add("font:JetBrainsMono", jb_font.exists(), str(jb_font) if jb_font.exists() else "MISSING (run scripts/capture/install-deps.sh)")

    inter_font = Path("/usr/share/fonts/opentype/inter/Inter-Medium.otf")
    add("font:Inter", inter_font.exists(), str(inter_font) if inter_font.exists() else "MISSING (run scripts/capture/install-deps.sh)")

    # Disk space check
    du = shutil.disk_usage(root)
    free_gb = du.free / (1024 ** 3)
    used_pct = (du.used / du.total) * 100.0 if du.total else 0.0
    add("disk:headroom", free_gb >= 3.0 and used_pct < 85.0, f"{free_gb:.1f} GB free ({used_pct:.1f}% used)")

    # Quarantine dir permissions (if present)
    q_dir = Path("~/.repose/neon-quarantine").expanduser()
    if q_dir.exists():
        mode = stat.S_IMODE(q_dir.stat().st_mode)
        add("quarantine:mode", mode == 0o700, f"{oct(mode)} (expected 0o700)")
    else:
        add("quarantine:dir", True, "not yet created (will be created 0700 under ~/.repose/, blocked by /workspace)")

    # Passive read-only browser check (ZERO packets to 9224 or 9225)
    cdp_up = cdp_client.is_local_port_listening(9225, "127.0.0.1")
    add("browser:cdp_9225", True, "active (listening)" if cdp_up else "asleep (recorder will stay passive until browser wakes)")

    # User systemd check
    sd = subprocess.run(["systemctl", "--user", "is-active", "neon-browser-capture.service"], capture_output=True, text=True, check=False)
    add("systemd:browser-capture", True, sd.stdout.strip() or "not installed (run scripts/capture/install-systemd.sh)")

    print(json.dumps({"ok": ok_all, "checks": checks}, indent=2))
    return 0 if ok_all else 1


if __name__ == "__main__":
    raise SystemExit(main())
