#!/usr/bin/env python3
"""Render real asciinema v2 (.cast) terminal recordings to studio-grade 1920x1080 H.264 MP4.

Pipeline:
  .cast -> pre-render secret_scrub pass -> agg (JetBrains Mono + curated studio palette)
        -> PIL 1920x1080 floating obsidian terminal window frame -> ffmpeg 1080p H.264 MP4
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import secret_scrub  # noqa: E402

# Curated 18-color (bg, fg, 16 ANSI) palettes tuned for crisp H.264 yuv420p video legibility.
STUDIO_THEMES: dict[str, dict[str, Any]] = {
    "studio-dark": {
        "agg_theme": (
            "12141a,eceef2,"
            "1e222b,f27474,6ee7b7,f7c97e,7aa2f7,c099ff,7adce8,d5dbe6,"
            "6e7789,ff8f8f,86efac,fde68a,93c5fd,d8b4fe,a5f3fc,f8fafc"
        ),
        "term_bg": (18, 20, 26),       # #12141a (exact match with agg_theme[0])
        "bar_bg": (24, 27, 35),        # #181b23
        "bar_rule": (39, 44, 58),      # #272c3a
        "border": (48, 55, 72),        # #303748
        "border_top": (72, 82, 106),   # subtle top-edge specular highlight
        "backdrop_outer": (10, 11, 15),
        "backdrop_inner": (22, 27, 38),
        "title_ink": (198, 206, 222),
        "badge_bg": (31, 36, 48),
        "badge_rule": (48, 55, 72),
        "badge_ink": (140, 150, 172),
        "shadow_rgba": (0, 0, 0, 175),
        "dots": [(224, 108, 117), (229, 192, 123), (152, 195, 121)],
    },
    "studio-light": {
        "agg_theme": (
            "fafaf8,1c1e24,"
            "2c303a,c93b3b,15803d,b45309,1d4ed8,7e22ce,0e7490,4b5563,"
            "6b7280,dc2626,16a34a,d97706,2563eb,9333ea,0891b2,111827"
        ),
        "term_bg": (250, 250, 248),    # #fafaf8
        "bar_bg": (242, 242, 238),
        "bar_rule": (222, 222, 216),
        "border": (210, 212, 218),
        "border_top": (255, 255, 255),
        "backdrop_outer": (231, 233, 238),
        "backdrop_inner": (244, 245, 248),
        "title_ink": (72, 78, 92),
        "badge_bg": (234, 235, 240),
        "badge_rule": (214, 216, 224),
        "badge_ink": (100, 108, 124),
        "shadow_rgba": (15, 20, 35, 58),
        "dots": [(232, 112, 108), (235, 185, 84), (104, 188, 106)],
    },
}

ALT_SCREEN_RE = re.compile(r"\x1b\[\?(?:1049|1047|47)h")

CANVAS_W, CANVAS_H = 1920, 1080
WIN_W, WIN_H = 1760, 956
WIN_X = (CANVAS_W - WIN_W) // 2  # 80
WIN_Y = (CANVAS_H - WIN_H) // 2  # 62
WIN_RADIUS = 18
BAR_H = 54
PAD_X = 36
PAD_Y = 26
CONTENT_X = WIN_X + PAD_X
CONTENT_Y = WIN_Y + BAR_H + PAD_Y
CONTENT_W = WIN_W - 2 * PAD_X             # 1688
CONTENT_H = WIN_H - BAR_H - 2 * PAD_Y     # 850


def find_agg() -> str | None:
    p = shutil.which("agg")
    if p:
        return p
    local = Path.home() / ".local" / "bin" / "agg"
    if local.is_file() and os.access(local, os.X_OK):
        return str(local)
    return None


def _load_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for p in candidates:
        if Path(p).is_file():
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                continue
    return ImageFont.load_default()


def _build_studio_frame(
    out_png: Path,
    *,
    theme_cfg: dict[str, Any],
    title: str,
    badge: str,
) -> None:
    """Render a crisp 1920x1080 studio backdrop + floating rounded terminal window."""
    # Smooth radial gradient backdrop via numpy (fast, zero banding)
    yy, xx = np.mgrid[0:CANVAS_H, 0:CANVAS_W]
    nx = (xx - CANVAS_W * 0.50) / (CANVAS_W * 0.65)
    ny = (yy - CANVAS_H * 0.18) / (CANVAS_H * 0.85)
    dist = np.clip(np.sqrt(nx * nx + ny * ny), 0.0, 1.0)
    t = (1.0 - dist) ** 1.6

    outer = np.array(theme_cfg["backdrop_outer"], dtype=np.float32)
    inner = np.array(theme_cfg["backdrop_inner"], dtype=np.float32)
    bg_arr = outer + (inner - outer) * t[..., None]
    canvas = Image.fromarray(np.clip(bg_arr, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")

    # Soft diffused drop shadow behind the floating window
    shadow_layer = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shadow_layer)
    sdraw.rounded_rectangle(
        [WIN_X + 2, WIN_Y + 18, WIN_X + WIN_W - 2, WIN_Y + WIN_H + 22],
        radius=WIN_RADIUS + 4,
        fill=theme_cfg["shadow_rgba"],
    )
    shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(radius=34))
    canvas = Image.alpha_composite(canvas, shadow_layer)

    # Window body & titlebar drawn onto masked layer for razor-clean rounded corners
    win_layer = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    wdraw = ImageDraw.Draw(win_layer)
    wdraw.rectangle([WIN_X, WIN_Y, WIN_X + WIN_W, WIN_Y + WIN_H], fill=(*theme_cfg["term_bg"], 255))
    wdraw.rectangle([WIN_X, WIN_Y, WIN_X + WIN_W, WIN_Y + BAR_H], fill=(*theme_cfg["bar_bg"], 255))
    wdraw.line(
        [(WIN_X, WIN_Y + BAR_H), (WIN_X + WIN_W, WIN_Y + BAR_H)],
        fill=(*theme_cfg["bar_rule"], 255),
        width=1,
    )

    mask = Image.new("L", (CANVAS_W, CANVAS_H), 0)
    mdraw = ImageDraw.Draw(mask)
    mdraw.rounded_rectangle([WIN_X, WIN_Y, WIN_X + WIN_W, WIN_Y + WIN_H], radius=WIN_RADIUS, fill=255)
    win_layer.putalpha(mask)
    canvas = Image.alpha_composite(canvas, win_layer)

    # Hairline border + subtle top specular edge
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        [WIN_X, WIN_Y, WIN_X + WIN_W, WIN_Y + WIN_H],
        radius=WIN_RADIUS,
        outline=(*theme_cfg["border"], 255),
        width=1,
    )
    draw.line(
        [(WIN_X + WIN_RADIUS, WIN_Y), (WIN_X + WIN_W - WIN_RADIUS, WIN_Y)],
        fill=(*theme_cfg["border_top"], 180),
        width=1,
    )

    # Window control dots (left)
    dot_y = WIN_Y + BAR_H // 2
    dot_r = 6
    for idx, rgb in enumerate(theme_cfg["dots"]):
        cx = WIN_X + 26 + idx * 22
        draw.ellipse([cx - dot_r, dot_y - dot_r, cx + dot_r, dot_y + dot_r], fill=(*rgb, 235))

    # Window title (center)
    ui_font = _load_font(
        [
            "/usr/share/fonts/opentype/inter/Inter-Medium.otf",
            "/usr/share/fonts/truetype/inter/Inter-Medium.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ],
        16,
    )
    mono_font = _load_font(
        [
            "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Medium.ttf",
            "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
        ],
        13,
    )

    clean_title = (title or "neon-founder · terminal").strip()[:72]
    tb = draw.textbbox((0, 0), clean_title, font=ui_font)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    draw.text(
        (WIN_X + (WIN_W - tw) // 2, WIN_Y + (BAR_H - th) // 2 - tb[1]),
        clean_title,
        font=ui_font,
        fill=(*theme_cfg["title_ink"], 255),
    )

    # Subtle right-side mono badge
    if badge:
        bb = draw.textbbox((0, 0), badge, font=mono_font)
        bw, bh = bb[2] - bb[0], bb[3] - bb[1]
        pill_w = bw + 20
        pill_h = 26
        px1 = WIN_X + WIN_W - 22 - pill_w
        py1 = WIN_Y + (BAR_H - pill_h) // 2
        draw.rounded_rectangle(
            [px1, py1, px1 + pill_w, py1 + pill_h],
            radius=7,
            fill=(*theme_cfg["badge_bg"], 255),
            outline=(*theme_cfg["badge_rule"], 255),
            width=1,
        )
        draw.text(
            (px1 + (pill_w - bw) // 2, py1 + (pill_h - bh) // 2 - bb[1]),
            badge,
            font=mono_font,
            fill=(*theme_cfg["badge_ink"], 255),
        )

    canvas.convert("RGB").save(out_png, format="PNG")


def scrub_and_inspect_cast(
    src: Path, dst: Path, scrubber: secret_scrub.SecretScrubber
) -> tuple[int, dict[str, Any], bool]:
    """Copy a .cast while scrubbing every event; return (event_count, header, is_alt_screen)."""
    lines = src.read_text(encoding="utf-8", errors="replace").splitlines()
    if not lines:
        return 0, {}, False
    try:
        header = json.loads(lines[0])
        if not isinstance(header, dict):
            header = {"version": 2, "width": 96, "height": 22}
    except ValueError:
        header = {"version": 2, "width": 96, "height": 22}

    events: list[tuple[float, str, str]] = []
    is_alt_screen = False
    for line in lines[1:]:
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            if isinstance(row, list) and len(row) >= 3 and isinstance(row[2], str):
                if not is_alt_screen and ALT_SCREEN_RE.search(row[2]):
                    is_alt_screen = True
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
        fh.write(json.dumps(header, ensure_ascii=False) + "\n")
        for (ts, kind, _), txt in zip(events, texts):
            if txt:
                fh.write(json.dumps([round(ts, 6), kind, txt], ensure_ascii=False) + "\n")
                count += 1
    return count, header, is_alt_screen


def _pick_geometry(
    header: dict[str, Any],
    is_alt_screen: bool,
    req_cols: int | None,
    req_rows: int | None,
    req_font_size: int | None,
    line_height: float,
) -> tuple[int, int, int]:
    """Pick crisp native-DPI cols, rows, and font size so text fills the 1080p window cleanly."""
    hdr_cols = int(header.get("width") or 96)
    hdr_rows = int(header.get("height") or 22)

    if req_cols or req_rows:
        cols = req_cols or hdr_cols
        rows = req_rows or hdr_rows
    elif is_alt_screen:
        # Full-screen TUIs (claude/agy/vim) require exact recorded dimensions
        cols, rows = hdr_cols, hdr_rows
    else:
        # Scrolling CLI/trigger sessions look sharpest at ~100-108 cols so git logs don't wrap mid-word
        cols = max(96, min(108, hdr_cols))
        rows = max(19, min(24, hdr_rows))

    if req_font_size:
        font_size = req_font_size
    else:
        # JetBrains Mono advance ~0.60 * font_size; fill CONTENT_W x CONTENT_H cleanly with balanced margins
        max_fs_w = CONTENT_W / ((cols + 1.5) * 0.60)
        max_fs_h = CONTENT_H / ((rows + 1.2) * line_height)
        font_size = int(max(15, min(28, min(max_fs_w, max_fs_h))))

    return cols, rows, font_size


def _format_title(header: dict[str, Any], cast_path: Path, custom_title: str) -> str:
    if custom_title:
        return custom_title
    raw = str(header.get("title") or "").strip()
    if raw:
        # Turn "founder:standup (%1)" into "neon-founder · standup"
        raw = re.sub(r"\s*\(%\d+\)\s*$", "", raw)
        if ":" in raw:
            sess, win = raw.split(":", 1)
            return f"{sess}  ·  {win}"
        return raw
    return f"neon-founder  ·  {cast_path.stem}"


def render_one(
    cast_path: Path,
    out_mp4: Path,
    *,
    agg_bin: str,
    scrubber: secret_scrub.SecretScrubber,
    theme: str,
    font_size: int | None,
    line_height: float,
    speed: float,
    idle_time_limit: float,
    fps: int,
    cols: int | None,
    rows: int | None,
    select_range: str | None,
    title: str,
    badge: str,
    crf: int,
    preset: str,
    faststart: bool,
    preview_png: Path | None,
) -> Path:
    theme_cfg = STUDIO_THEMES.get(theme, STUDIO_THEMES["studio-dark"])
    agg_theme = theme_cfg["agg_theme"] if theme in STUDIO_THEMES else theme
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="neon-cast-") as td:
        tmp_dir = Path(td)
        clean_cast = tmp_dir / "clean.cast"
        tmp_gif = tmp_dir / "render.gif"
        frame_png = tmp_dir / "studio_frame.png"

        n_events, header, is_alt_screen = scrub_and_inspect_cast(cast_path, clean_cast, scrubber)
        if n_events == 0:
            raise RuntimeError(f"No playable events in {cast_path}")

        eff_cols, eff_rows, eff_fs = _pick_geometry(header, is_alt_screen, cols, rows, font_size, line_height)
        eff_title = _format_title(header, cast_path, title)
        if badge:
            eff_badge = badge
        else:
            ts_val = header.get("timestamp")
            if isinstance(ts_val, (int, float)) and ts_val > 0:
                eff_badge = dt.datetime.fromtimestamp(ts_val, tz=dt.timezone.utc).strftime("%Y-%m-%d")
            else:
                eff_badge = "tmux"

        _build_studio_frame(frame_png, theme_cfg=theme_cfg, title=eff_title, badge=eff_badge)

        agg_cmd = [
            agg_bin,
            "--quiet",
            "--no-loop",
            "--bold-is-bright",
            "--text-font-family", "JetBrains Mono,DejaVu Sans Mono,Liberation Mono",
            "--theme", agg_theme,
            "--font-size", str(eff_fs),
            "--line-height", str(line_height),
            "--speed", str(speed),
            "--idle-time-limit", str(idle_time_limit),
            "--fps-cap", str(fps),
            "--last-frame-duration", "2.5",
            "--cols", str(eff_cols),
            "--rows", str(eff_rows),
        ]
        if select_range:
            agg_cmd += ["--select", select_range]
        agg_cmd += [str(clean_cast), str(tmp_gif)]

        subprocess.run(agg_cmd, check=True)

        # Measure rendered GIF to preserve 1:1 sharpness whenever it already fits inside CONTENT_W x CONTENT_H
        with Image.open(tmp_gif) as gim:
            gw, gh = gim.size

        if gw <= CONTENT_W and gh <= CONTENT_H:
            scale_step = f"fps={fps}"
            ox = CONTENT_X + (CONTENT_W - gw) // 2
            oy = CONTENT_Y + max(0, (CONTENT_H - gh) // 6)  # optically top-anchored inside generous padding
        else:
            scale_step = (
                f"fps={fps},"
                f"scale={CONTENT_W}:{CONTENT_H}:force_original_aspect_ratio=decrease:flags=lanczos"
            )
            ox = CONTENT_X
            oy = CONTENT_Y

        filter_complex = (
            f"[1:v]{scale_step}[term];"
            f"[0:v][term]overlay=x={ox}:y={oy}:shortest=1,format=yuv420p[out]"
        )

        movflags = "+faststart" if faststart else "+frag_keyframe+empty_moov+default_base_moof"
        ff_cmd = [
            "ffmpeg",
            "-hide_banner",
            "-loglevel", "error",
            "-y",
            "-framerate", str(fps),
            "-loop", "1",
            "-i", str(frame_png),
            "-i", str(tmp_gif),
            "-filter_complex", filter_complex,
            "-map", "[out]",
            "-c:v", "libx264",
            "-preset", preset,
            "-crf", str(crf),
            "-threads", "2",
            "-movflags", movflags,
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
    ap = argparse.ArgumentParser(description="Render asciinema .cast files to studio-grade 1920x1080 H.264 MP4.")
    ap.add_argument("inputs", nargs="*", help="One or more .cast files (omit when using --date)")
    ap.add_argument("-o", "--output", default="", help="Output .mp4 path (single-file mode)")
    ap.add_argument("--date", default="", help="Batch-render all .cast files in captures/casts/YYYY-MM-DD/")
    ap.add_argument("--force", action="store_true", help="Re-render even if output .mp4 already exists")
    ap.add_argument("--theme", default="studio-dark", help="studio-dark (default), studio-light, or any agg theme")
    ap.add_argument("--font-size", type=int, default=None, help="Override auto-fitted JetBrains Mono font size")
    ap.add_argument("--line-height", type=float, default=1.42)
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--idle-time-limit", type=float, default=2.0)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--cols", type=int, default=None)
    ap.add_argument("--rows", type=int, default=None)
    ap.add_argument("--select", default=None, help="Optional agg --select slice (e.g. 5..100%)")
    ap.add_argument("--title", default="", help="Custom window titlebar text")
    ap.add_argument("--badge", default="", help="Custom right-hand titlebar badge")
    ap.add_argument("--crf", type=int, default=16)
    ap.add_argument("--preset", default="veryfast")
    ap.add_argument("--faststart", action="store_true", help="Write standard web +faststart MP4 instead of fMP4")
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
                title=args.title,
                badge=args.badge,
                crf=args.crf,
                preset=args.preset,
                faststart=args.faststart,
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
