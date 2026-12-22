#!/usr/bin/env python3
"""Render real asciinema v2 (.cast) terminal recordings to crisp 1920x1080 H.264 MP4 video.

Pipeline:
  .cast -> pre-render secret_scrub pass -> agg (real terminal rasterizer) -> ffmpeg 1080p fMP4
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import secret_scrub  # noqa: E402

THEME_BG = {
    "github-dark": "#0d1117",
    "dracula": "#282a36",
    "asciinema": "#121314",
    "kanagawa": "#1f1f28",
    "kanagawa-dragon": "#181616",
    "monokai": "#272822",
    "nord": "#2e3440",
    "solarized-dark": "#002b36",
    "gruvbox-dark": "#282828",
    "github-light": "#ffffff",
    "solarized-light": "#fdf6e3",
}


def find_agg() -> str | None:
    p = shutil.which("agg")
    if p:
        return p
    local = Path.home() / ".local" / "bin" / "agg"
    if local.is_file() and os.access(local, os.X_OK):
        return str(local)
    return None


def scrub_cast_copy(src: Path, dst: Path, scrubber: secret_scrub.SecretScrubber) -> int:
    """Copy a .cast file while scrubbing every event line; return event count."""
    lines = src.read_text(encoding="utf-8", errors="replace").splitlines()
    if not lines:
        return 0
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

    texts = [scrubber.scrub_text(ev[2]) for ev in events]
    for i in range(len(texts) - 1):
        combined = texts[i] + texts[i + 1]
        res = scrubber.scrub_text(combined)
        if res != combined:
            texts[i] = res
            texts[i + 1] = ""

    count = 0
    with dst.open("w", encoding="utf-8") as fh:
        fh.write(header + "\n")
        for (ts, kind, _), txt in zip(events, texts):
            if txt:
                fh.write(json.dumps([round(ts, 6), kind, txt], ensure_ascii=False) + "\n")
                count += 1
    return count


def render_one(
    cast_path: Path,
    out_mp4: Path,
    *,
    agg_bin: str,
    scrubber: secret_scrub.SecretScrubber,
    theme: str,
    font_size: int,
    line_height: float,
    speed: float,
    idle_time_limit: float,
    fps: int,
    cols: int | None,
    rows: int | None,
    select_range: str | None,
    crf: int,
    preset: str,
    preview_png: Path | None,
) -> Path:
    bg_hex = THEME_BG.get(theme, "#0d1117")
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="neon-cast-") as td:
        tmp_dir = Path(td)
        clean_cast = tmp_dir / "clean.cast"
        tmp_gif = tmp_dir / "render.gif"
        n_events = scrub_cast_copy(cast_path, clean_cast, scrubber)
        if n_events == 0:
            raise RuntimeError(f"No playable events in {cast_path}")

        agg_cmd = [
            agg_bin,
            "--quiet",
            "--no-loop",
            "--bold-is-bright",
            "--theme", theme,
            "--font-size", str(font_size),
            "--line-height", str(line_height),
            "--speed", str(speed),
            "--idle-time-limit", str(idle_time_limit),
            "--fps-cap", str(fps),
            "--last-frame-duration", "2",
        ]
        if cols:
            agg_cmd += ["--cols", str(cols)]
        if rows:
            agg_cmd += ["--rows", str(rows)]
        if select_range:
            agg_cmd += ["--select", select_range]
        agg_cmd += [str(clean_cast), str(tmp_gif)]

        subprocess.run(agg_cmd, check=True)

        # Scale crisp terminal output into 1840x1000 inside a 1920x1080 matching-bg canvas
        vf = (
            f"fps={fps},"
            f"scale=1840:1000:force_original_aspect_ratio=decrease:flags=lanczos,"
            f"pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color={bg_hex},"
            f"format=yuv420p"
        )
        ff_cmd = [
            "ffmpeg",
            "-hide_banner",
            "-loglevel", "error",
            "-y",
            "-i", str(tmp_gif),
            "-vf", vf,
            "-c:v", "libx264",
            "-preset", preset,
            "-crf", str(crf),
            "-threads", "2",
            "-movflags", "+frag_keyframe+empty_moov+default_base_moof",
            str(out_mp4),
        ]
        subprocess.run(ff_cmd, check=True)

        if preview_png is not None:
            preview_png.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(
                [
                    "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                    "-sseof", "-1", "-i", str(out_mp4),
                    "-frames:v", "1", str(preview_png),
                ],
                check=True,
            )

    return out_mp4


def main() -> int:
    ap = argparse.ArgumentParser(description="Render asciinema .cast files to crisp 1920x1080 H.264 MP4.")
    ap.add_argument("inputs", nargs="*", help="One or more .cast files (omit when using --date)")
    ap.add_argument("-o", "--output", default="", help="Output .mp4 path (single-file mode)")
    ap.add_argument("--date", default="", help="Batch-render all .cast files in captures/casts/YYYY-MM-DD/")
    ap.add_argument("--force", action="store_true", help="Re-render even if output .mp4 already exists")
    ap.add_argument("--theme", default="github-dark")
    ap.add_argument("--font-size", type=int, default=22)
    ap.add_argument("--line-height", type=float, default=1.35)
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--idle-time-limit", type=float, default=2.0)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--cols", type=int, default=None)
    ap.add_argument("--rows", type=int, default=None)
    ap.add_argument("--select", default=None, help="Optional agg --select slice (e.g. 5..100%)")
    ap.add_argument("--crf", type=int, default=18)
    ap.add_argument("--preset", default="veryfast")
    ap.add_argument("--preview-png", default="", help="Optional path to save a 1080p verification PNG")
    ap.add_argument("--secrets-dir", default=os.environ.get("SECRETS_DIR") or str(secret_scrub.DEFAULT_SECRETS_DIR))
    ap.add_argument("--no-secrets-dir", action="store_true")
    args = ap.parse_args()

    agg_bin = find_agg()
    if not agg_bin:
        print("ERROR: agg not found. Run scripts/capture/install-deps.sh first.", file=sys.stderr)
        return 2
    if not shutil.which("ffmpeg"):
        print("ERROR: ffmpeg not found on PATH.", file=sys.stderr)
        return 2

    script_dir = Path(__file__).resolve().parent
    root_dir = script_dir.parents[1]
    scrubber = secret_scrub.SecretScrubber(None if args.no_secrets_dir else Path(args.secrets_dir))

    targets: list[tuple[Path, Path]] = []
    if args.date:
        cast_dir = root_dir / "captures" / "casts" / args.date
        out_dir = root_dir / "captures" / "rendered" / args.date
        if not cast_dir.is_dir():
            print(f"No cast directory for {args.date}: {cast_dir}")
            return 0
        for cp in sorted(cast_dir.glob("*.cast")):
            if cp.stat().st_size < 128:
                continue
            mp4 = out_dir / f"{cp.stem}.mp4"
            if mp4.exists() and not args.force:
                continue
            targets.append((cp, mp4))
    else:
        if not args.inputs:
            ap.error("Provide one or more .cast paths or --date YYYY-MM-DD")
        if args.output and len(args.inputs) > 1:
            ap.error("-o/--output can only be used with a single input .cast")
        for raw in args.inputs:
            cp = Path(raw).resolve()
            if not cp.is_file():
                print(f"ERROR: file not found: {cp}", file=sys.stderr)
                return 2
            if args.output:
                mp4 = Path(args.output)
            else:
                day = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
                mp4 = root_dir / "captures" / "rendered" / day / f"{cp.stem}.mp4"
            targets.append((cp, mp4))

    rendered: list[str] = []
    for cp, mp4 in targets:
        try:
            render_one(
                cp,
                mp4,
                agg_bin=agg_bin,
                scrubber=scrubber,
                theme=args.theme,
                font_size=args.font_size,
                line_height=args.line_height,
                speed=args.speed,
                idle_time_limit=args.idle_time_limit,
                fps=args.fps,
                cols=args.cols,
                rows=args.rows,
                select_range=args.select,
                crf=args.crf,
                preset=args.preset,
                preview_png=Path(args.preview_png) if (args.preview_png and len(targets) == 1) else None,
            )
            size_kb = mp4.stat().st_size // 1024
            print(f"Rendered {mp4} ({size_kb} KB) from {cp.name}")
            rendered.append(str(mp4))
        except Exception as exc:
            print(f"WARN: failed to render {cp}: {exc}", file=sys.stderr)

    return 0 if rendered or args.date else 1


if __name__ == "__main__":
    raise SystemExit(main())
