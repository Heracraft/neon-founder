#!/usr/bin/env python3
"""Real-time secret-scrubbed asciinema v2 (.cast) recorder for tmux pipe-pane.

Attached automatically via tmux hooks (`install-tmux-hooks.sh`) using `pipe-pane -o`
so every `repose triggers` window and interactive tmux pane produces a real,
crash-safe asciinema v2 `.cast` recording with zero manual wrapping and zero
CPU overhead while idle.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import select
import shlex
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import secret_scrub  # noqa: E402


def _safe_slug(val: str, fallback: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "-", val.strip()).strip("-")
    return cleaned[:48] or fallback


def _scrub_cast_file_in_place(cast_path: Path, scrubber: secret_scrub.SecretScrubber) -> None:
    """Second-pass scrub over the completed .cast file to catch secrets split across chunks."""
    if not cast_path.is_file():
        return
    try:
        lines = cast_path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return
    if not lines:
        return
    header = lines[0]
    events: list[tuple[float, str, str]] = []
    for line in lines[1:]:
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            if isinstance(row, list) and len(row) >= 3 and isinstance(row[2], str):
                events.append((float(row[0]), str(row[1]), row[2]))
        except (ValueError, TypeError):
            continue

    # Scrub each event text individually, and also check sliding pairs so a
    # secret split across two adjacent PTY reads is redacted cleanly.
    scrubbed_texts = [scrubber.scrub_text(ev[2]) for ev in events]
    for i in range(len(scrubbed_texts) - 1):
        combined = scrubbed_texts[i] + scrubbed_texts[i + 1]
        res = scrubber.scrub_text(combined)
        if res != combined:
            # Put the scrubbed combined text into slot i and empty slot i+1
            scrubbed_texts[i] = res
            scrubbed_texts[i + 1] = ""

    tmp = cast_path.with_suffix(".cast.scrubtmp")
    with tmp.open("w", encoding="utf-8") as fh:
        fh.write(header + "\n")
        for (ts, kind, _), txt in zip(events, scrubbed_texts):
            if txt:
                fh.write(json.dumps([round(ts, 6), kind, txt], ensure_ascii=False) + "\n")
    tmp.replace(cast_path)


def main() -> int:
    ap = argparse.ArgumentParser(description="Stream tmux pipe-pane bytes into a scrubbed asciinema v2 .cast file.")
    ap.add_argument("--attach", nargs=6, metavar=("SOCKET", "PANE", "SESSION", "WINDOW", "COLS", "ROWS"),
                    help="Attach pipe-pane -o on the given tmux socket/pane (called by tmux hooks)")
    ap.add_argument("--session", default="tmux")
    ap.add_argument("--window", default="pane")
    ap.add_argument("--pane", default="0")
    ap.add_argument("--cols", type=int, default=140)
    ap.add_argument("--rows", type=int, default=40)
    ap.add_argument("--out-dir", default=os.environ.get("CAST_OUT_DIR", ""), help="Override captures/casts base directory")
    ap.add_argument("--max-mb", type=float, default=float(os.environ.get("CAST_MAX_MB", "25")))
    ap.add_argument("--min-free-mb", type=float, default=float(os.environ.get("MIN_FREE_MB", "3072")))
    ap.add_argument("--secrets-dir", default=os.environ.get("SECRETS_DIR") or str(secret_scrub.DEFAULT_SECRETS_DIR))
    ap.add_argument("--no-secrets-dir", action="store_true")
    args = ap.parse_args()

    if args.attach:
        sock, pane_id, sess, win, cols_s, rows_s = args.attach
        cmd_parts = [
            sys.executable,
            str(Path(__file__).resolve()),
            "--session", sess,
            "--window", win,
            "--pane", pane_id,
            "--cols", cols_s or "140",
            "--rows", rows_s or "40",
        ]
        if args.out_dir:
            cmd_parts += ["--out-dir", args.out_dir]
        if args.no_secrets_dir:
            cmd_parts += ["--no-secrets-dir"]
        elif args.secrets_dir:
            cmd_parts += ["--secrets-dir", args.secrets_dir]
        pipe_cmd = " ".join(shlex.quote(p) for p in cmd_parts)
        res = subprocess.run(["tmux", "-S", sock, "pipe-pane", "-o", "-t", pane_id, pipe_cmd], check=False)
        return res.returncode

    script_dir = Path(__file__).resolve().parent
    root_dir = script_dir.parents[1]
    base_dir = Path(args.out_dir) if args.out_dir else (root_dir / "captures" / "casts")

    now = dt.datetime.now(dt.timezone.utc)
    day_str = now.strftime("%Y-%m-%d")
    time_str = now.strftime("%H-%M-%S")
    day_dir = base_dir / day_str
    day_dir.mkdir(parents=True, exist_ok=True)

    # Check free disk headroom before opening a new recording
    try:
        free_mb = shutil.disk_usage(day_dir).free / (1024 * 1024)
        if free_mb < args.min_free_mb:
            return 0
    except OSError:
        pass

    scrubber = secret_scrub.SecretScrubber(None if args.no_secrets_dir else Path(args.secrets_dir))

    win_slug = _safe_slug(args.window, "win")
    pane_slug = _safe_slug(args.pane.lstrip("%"), "p0")
    stem = f"{time_str}_{win_slug}_p{pane_slug}"
    cast_path = day_dir / f"{stem}.cast"
    meta_path = day_dir / f"{stem}.meta.json"

    cols = max(40, min(300, args.cols or 140))
    rows = max(12, min(120, args.rows or 40))

    header = {
        "version": 2,
        "width": cols,
        "height": rows,
        "timestamp": int(now.timestamp()),
        "title": f"{args.session}:{args.window} ({args.pane})",
        "env": {"TERM": "xterm-256color", "SHELL": "/bin/bash"},
    }

    stop_flag = False

    def _on_signal(_signum: int, _frame: object) -> None:
        nonlocal stop_flag
        stop_flag = True

    signal.signal(signal.SIGTERM, _on_signal)
    signal.signal(signal.SIGINT, _on_signal)
    signal.signal(signal.SIGHUP, _on_signal)

    stdin_fd = sys.stdin.fileno()
    os.set_blocking(stdin_fd, False)

    t0 = time.monotonic()
    max_bytes = int(args.max_mb * 1024 * 1024)
    total_raw_bytes = 0
    event_count = 0
    buf = bytearray()
    last_data_t = t0

    with cast_path.open("w", encoding="utf-8") as fh:
        fh.write(json.dumps(header, ensure_ascii=False) + "\n")
        fh.flush()

        def flush_buf() -> None:
            nonlocal buf, event_count, total_raw_bytes
            if not buf:
                return
            text = bytes(buf).decode("utf-8", errors="replace")
            buf.clear()
            scrubbed = scrubber.scrub_text(text)
            if not scrubbed:
                return
            elapsed = round(max(0.0, time.monotonic() - t0), 6)
            line = json.dumps([elapsed, "o", scrubbed], ensure_ascii=False) + "\n"
            fh.write(line)
            fh.flush()
            event_count += 1
            total_raw_bytes += len(line.encode("utf-8"))

        while not stop_flag and total_raw_bytes < max_bytes:
            timeout = 0.08 if buf else 2.0
            try:
                rlist, _, _ = select.select([stdin_fd], [], [], timeout)
            except (InterruptedError, ValueError):
                break
            if rlist:
                try:
                    chunk = os.read(stdin_fd, 16384)
                except BlockingIOError:
                    continue
                except OSError:
                    break
                if not chunk:
                    flush_buf()
                    break
                buf.extend(chunk)
                last_data_t = time.monotonic()
                if len(buf) >= 8192 or b"\n" in chunk:
                    flush_buf()
            else:
                if buf and (time.monotonic() - last_data_t) >= 0.06:
                    flush_buf()

        flush_buf()

    duration = round(max(0.0, time.monotonic() - t0), 2)

    # Discard empty/trivial panes (e.g. instant-exit helper windows)
    if event_count == 0 or total_raw_bytes < 64:
        try:
            cast_path.unlink(missing_ok=True)
        except OSError:
            pass
        return 0

    _scrub_cast_file_in_place(cast_path, scrubber)

    meta = {
        "session": args.session,
        "window": args.window,
        "pane": args.pane,
        "cols": cols,
        "rows": rows,
        "started_at": now.isoformat().replace("+00:00", "Z"),
        "ended_at": dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z"),
        "duration_s": duration,
        "events": event_count,
        "size_bytes": cast_path.stat().st_size if cast_path.exists() else 0,
        "cast": str(cast_path.relative_to(root_dir)) if cast_path.is_relative_to(root_dir) else str(cast_path),
    }
    meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
