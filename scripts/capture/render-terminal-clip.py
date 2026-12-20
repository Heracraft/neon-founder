#!/usr/bin/env python3
"""Deterministic 1920x1080 studio terminal & ops-HUD documentary clip renderer.

Turns scrubbed CLI/API/agent/fleet JSONL timelines (Coolify, Kaneo, Cloudflare,
Resend, worker commits, repose-ask gates) into broadcast-crisp 1080p 30fps H.264
fragmented MP4 video using ONLY stock Python 3.12 + PIL + Liberation fonts + ffmpeg.

Solves the "CLI/API infra doesn't make good video" and Cloudflare Turnstile
dashboard blockers with zero extra agent tokens and zero browser fragility.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import sys
import textwrap
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import secret_scrub  # noqa: E402

W, H = 1920, 1080

FONT_PATHS = {
    "mono": "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
    "mono_bold": "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
    "sans": "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "sans_bold": "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
}

PALETTE = {
    "bg": (7, 11, 20),
    "card": (13, 19, 33),
    "card_border": (36, 49, 74),
    "header": (17, 25, 43),
    "rail": (15, 22, 38),
    "divider": (32, 44, 68),
    "text": (226, 232, 240),
    "text_bright": (248, 250, 252),
    "muted": (125, 144, 173),
    "dim": (78, 95, 122),
    "cyan": (56, 189, 248),
    "emerald": (52, 211, 153),
    "amber": (251, 191, 36),
    "crimson": (248, 113, 113),
    "violet": (167, 139, 250),
    "blue": (96, 165, 250),
    "badge_bg": (23, 35, 58),
}


def load_font(key: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    p = FONT_PATHS.get(key, "")
    if p and Path(p).exists():
        return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def detect_tag(ev: dict[str, Any]) -> tuple[str, tuple[int, int, int]]:
    blob = " ".join(
        str(ev.get(k, "")) for k in ("source", "agent", "tool", "category", "kind", "summary")
    ).lower()
    status = str(ev.get("status", "ok")).lower()
    category = str(ev.get("category", "")).lower()
    kind = str(ev.get("kind", "")).lower()
    if "repose-ask" in blob or "gate" in blob or "spend" in blob:
        return "GATE", PALETTE["amber"]
    is_status_err = (
        ("fail" in status)
        or ("err" in status)
        or status.startswith("exit:")
        or status in ("alert", "oom", "blocked")
    )
    is_alert_kind = category in ("alert", "error", "failure", "incident", "oom") or kind in ("alert", "error", "failure", "incident", "oom")
    if is_status_err or is_alert_kind or (status != "ok" and ("fail" in blob or "error" in blob or "oom" in blob)):
        return "ALERT", PALETTE["crimson"]
    if "coolify" in blob or "deploy" in blob:
        return "COOLIFY", PALETTE["emerald"]
    if "kaneo" in blob:
        return "KANEO", PALETTE["violet"]
    if "cloudflare" in blob or "dns" in blob or "mx " in blob:
        return "CF-DNS", PALETTE["amber"]
    if "resend" in blob or "mail" in blob or "email" in blob:
        return "RESEND", PALETTE["cyan"]
    if "worker" in blob or "git:commit" in blob:
        return "WORKER", PALETTE["blue"]
    if ev.get("kind") == "command":
        return "CLI", PALETTE["cyan"]
    if ev.get("kind") == "assistant":
        return "FOUNDER", PALETTE["text_bright"]
    return "OPS", PALETTE["cyan"]


def detect_services(events: list[dict[str, Any]]) -> dict[str, str]:
    """Track state of core startup infra surfaces seen up to current event."""
    services = {
        "Coolify Ops": "pending",
        "Kaneo Board": "pending",
        "Cloudflare DNS": "pending",
        "Resend Mail": "pending",
        "Worker Fleet": "pending",
        "Hard Gates": "pending",
    }
    for ev in events:
        blob = " ".join(str(ev.get(k, "")) for k in ("source", "tool", "category", "summary", "detail")).lower()
        status = str(ev.get("status", "ok")).lower()
        failed = ("fail" in status) or ("err" in status) or status.startswith("exit:") or (status != "ok" and "error" in blob and "resolved" not in blob and "fixed" not in blob)
        state = "error" if failed else "ok"
        if "coolify" in blob or "deploy" in blob:
            services["Coolify Ops"] = state
        if "kaneo" in blob:
            services["Kaneo Board"] = state
        if "cloudflare" in blob or "dns" in blob or "spf" in blob or "dkim" in blob:
            services["Cloudflare DNS"] = state
        if "resend" in blob or "email" in blob or "mail" in blob:
            services["Resend Mail"] = state
        if "worker" in blob or "git:commit" in blob:
            services["Worker Fleet"] = state
        if "repose-ask" in blob or "gate" in blob or "spend" in blob:
            services["Hard Gates"] = "gate"
    return services


def normalize_input_rows(
    paths: list[Path],
    scrubber: secret_scrub.SecretScrubber,
    limit: int,
    date_filter: str = "",
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for path in paths:
        if not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.strip():
                continue
            try:
                raw = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(raw, dict):
                continue
            clean = scrubber.scrub_obj(raw)
            summary = str(clean.get("summary") or clean.get("note") or "").strip()
            if not summary:
                continue
            ts = str(clean.get("ts") or "")
            if date_filter and not ts.startswith(date_filter):
                continue
            rows.append({
                "ts": ts,
                "source": str(clean.get("source") or clean.get("agent") or "founder"),
                "kind": str(clean.get("kind") or clean.get("category") or "event"),
                "category": str(clean.get("category") or ""),
                "tool": str(clean.get("tool") or ""),
                "summary": summary,
                "detail": str(clean.get("detail") or "").strip(),
                "status": str(clean.get("status") or "ok"),
            })
    rows.sort(key=lambda r: r["ts"])
    if len(rows) > limit:
        rows = rows[-limit:]
    return rows


def build_wrapped_lines(
    visible_events: list[dict[str, Any]],
    active_chars: int | None,
    max_cols: int = 72,
) -> list[tuple[str, str, tuple[int, int, int], bool]]:
    """Build display lines: (prefix_ts, tag, color, text_line) -> simplified tuples."""
    lines: list[tuple[str, str, tuple[int, int, int], str]] = []
    for idx, ev in enumerate(visible_events):
        is_last = idx == len(visible_events) - 1
        tag, color = detect_tag(ev)
        ts_short = ev["ts"][11:19] if len(ev["ts"]) >= 19 else "00:00:00"
        prefix = "$ " if ev["kind"] == "command" else ""
        full_summary = prefix + ev["summary"]
        if is_last and active_chars is not None:
            shown = full_summary[:active_chars]
            show_detail = active_chars >= len(full_summary)
        else:
            shown = full_summary
            show_detail = True

        wrapped = textwrap.wrap(shown, width=max_cols) or [""]
        for wi, wline in enumerate(wrapped):
            cursor = " ▌" if (is_last and active_chars is not None and wi == len(wrapped) - 1 and not show_detail) else ""
            lines.append((ts_short if wi == 0 else "", tag if wi == 0 else "", color, wline + cursor))

        if show_detail and ev["detail"]:
            det_wrapped = textwrap.wrap("> " + ev["detail"], width=max_cols - 2)[:2]
            for dline in det_wrapped:
                lines.append(("", "", PALETTE["muted"], "  " + dline))
        # Spacer between events
        lines.append(("", "", PALETTE["dim"], ""))
    return lines


def render_frame(
    title: str,
    subtitle: str,
    all_events: list[dict[str, Any]],
    shown_count: int,
    active_chars: int | None,
    progress: float,
    fonts: dict[str, Any],
    blink_on: bool,
) -> Image.Image:
    img = Image.new("RGB", (W, H), PALETTE["bg"])
    draw = ImageDraw.Draw(img)

    # Outer studio card
    cx0, cy0, cx1, cy1 = 56, 44, W - 56, H - 44
    draw.rounded_rectangle([cx0, cy0, cx1, cy1], radius=18, fill=PALETTE["card"], outline=PALETTE["card_border"], width=2)

    # Header bar
    hy1 = cy0 + 76
    draw.rounded_rectangle([cx0 + 2, cy0 + 2, cx1 - 2, hy1], radius=16, fill=PALETTE["header"])
    draw.rectangle([cx0 + 2, hy1 - 18, cx1 - 2, hy1], fill=PALETTE["header"])
    draw.line([(cx0 + 2, hy1), (cx1 - 2, hy1)], fill=PALETTE["divider"], width=2)

    # Window dots
    dot_colors = [(239, 68, 68), (245, 158, 11), (34, 197, 94)]
    for i, dc in enumerate(dot_colors):
        dx = cx0 + 30 + i * 24
        dy = cy0 + 38
        draw.ellipse([dx - 7, dy - 7, dx + 7, dy + 7], fill=dc)

    draw.text((cx0 + 116, cy0 + 16), title, font=fonts["sans_b24"], fill=PALETTE["text_bright"])
    draw.text((cx0 + 116, cy0 + 46), subtitle, font=fonts["sans_15"], fill=PALETTE["muted"])

    visible = all_events[:shown_count]
    cur_ev = visible[-1] if visible else {"ts": "", "summary": "Initializing...", "status": "ok", "kind": "event"}
    cur_tag, cur_color = detect_tag(cur_ev)
    clock_str = cur_ev["ts"].replace("T", " ").replace("Z", " UTC") if cur_ev.get("ts") else "UTC"

    # Right header status pill + clock
    pill_text = f"●  {cur_tag}"
    pb = draw.textbbox((0, 0), pill_text, font=fonts["mono_b16"])
    pw = (pb[2] - pb[0]) + 32
    px1 = cx1 - 28
    px0 = px1 - pw
    draw.rounded_rectangle([px0, cy0 + 20, px1, cy0 + 56], radius=18, fill=PALETTE["badge_bg"], outline=cur_color, width=2)
    draw.text((px0 + 16, cy0 + 29), pill_text, font=fonts["mono_b16"], fill=cur_color)

    cb = draw.textbbox((0, 0), clock_str, font=fonts["mono_16"])
    cw = cb[2] - cb[0]
    draw.text((px0 - cw - 24, cy0 + 29), clock_str, font=fonts["mono_16"], fill=PALETTE["muted"])

    # Split body: left terminal stream + right ops rail
    footer_h = 56
    by0 = hy1 + 1
    by1 = cy1 - footer_h
    rail_x = cx1 - 470
    draw.rectangle([rail_x, by0, cx1 - 2, by1], fill=PALETTE["rail"])
    draw.line([(rail_x, by0), (rail_x, by1)], fill=PALETTE["divider"], width=2)

    # Render terminal lines (auto-scroll to newest)
    lines = build_wrapped_lines(visible, active_chars, max_cols=70)
    line_h = 34
    max_lines = (by1 - by0 - 44) // line_h
    tail = lines[-max_lines:]
    y = by0 + 24
    for ts_s, tag_s, color, txt in tail:
        if ts_s:
            draw.text((cx0 + 28, y + 3), ts_s, font=fonts["mono_18"], fill=PALETTE["dim"])
        if tag_s:
            tb = draw.textbbox((0, 0), tag_s, font=fonts["mono_b15"])
            tw = max(84, (tb[2] - tb[0]) + 18)
            draw.rounded_rectangle([cx0 + 132, y + 1, cx0 + 132 + tw, y + 27], radius=6, fill=PALETTE["badge_bg"], outline=color, width=1)
            draw.text((cx0 + 141, y + 5), tag_s, font=fonts["mono_b15"], fill=color)
        if txt:
            text_color = PALETTE["text_bright"] if tag_s else (PALETTE["muted"] if txt.strip().startswith(">") else PALETTE["text"])
            draw.text((cx0 + 242, y + 1), txt, font=fonts["mono_20"], fill=text_color)
        y += line_h

    if blink_on and active_chars is None:
        draw.rectangle([cx0 + 242, min(y, by1 - 36), cx0 + 256, min(y + 22, by1 - 14)], fill=PALETTE["cyan"])

    # Right Ops Telemetry Rail
    rx = rail_x + 28
    ry = by0 + 26
    draw.text((rx, ry), "ACTIVE BEAT", font=fonts["mono_b14"], fill=PALETTE["muted"])
    ry += 28
    beat_lines = textwrap.wrap(cur_ev.get("summary", ""), width=32)[:5]
    beat_box_h = max(116, 30 + len(beat_lines) * 28)
    draw.rounded_rectangle([rx, ry, cx1 - 28, ry + beat_box_h], radius=12, fill=PALETTE["card"], outline=cur_color, width=2)
    by_t = ry + 16
    for bl in beat_lines:
        draw.text((rx + 16, by_t), bl, font=fonts["sans_b20"], fill=PALETTE["text_bright"])
        by_t += 28
    ry += beat_box_h + 32

    draw.text((rx, ry), "INFRA & FLEET STATUS", font=fonts["mono_b14"], fill=PALETTE["muted"])
    ry += 30
    services = detect_services(visible)
    for sname, sstate in services.items():
        if sstate == "ok":
            scol, slabel = PALETTE["emerald"], "VERIFIED"
        elif sstate == "error":
            scol, slabel = PALETTE["crimson"], "ALERT"
        elif sstate == "gate":
            scol, slabel = PALETTE["amber"], "PAUSED"
        else:
            scol, slabel = PALETTE["dim"], "STANDBY"
        draw.rounded_rectangle([rx, ry, cx1 - 28, ry + 48], radius=10, fill=PALETTE["card"], outline=PALETTE["divider"], width=1)
        draw.ellipse([rx + 16, ry + 18, rx + 28, ry + 30], fill=scol)
        draw.text((rx + 40, ry + 13), sname, font=fonts["sans_b18"], fill=PALETTE["text"])
        lb = draw.textbbox((0, 0), slabel, font=fonts["mono_b14"])
        lw = lb[2] - lb[0]
        draw.text((cx1 - 44 - lw, ry + 16), slabel, font=fonts["mono_b14"], fill=scol)
        ry += 58

    ry += 16
    draw.text((rx, ry), f"EVENTS REPLAYED:  {shown_count:02d} / {len(all_events):02d}", font=fonts["mono_b16"], fill=PALETTE["cyan"])
    ry += 30
    draw.text((rx, ry), f"SOURCE:           {cur_ev.get('source', 'founder')[:20]}", font=fonts["mono_16"], fill=PALETTE["muted"])

    # Footer progress bar
    draw.line([(cx0 + 2, by1), (cx1 - 2, by1)], fill=PALETTE["divider"], width=2)
    bar_x0, bar_y0, bar_x1, bar_y1 = cx0 + 28, by1 + 22, cx1 - 360, by1 + 34
    draw.rounded_rectangle([bar_x0, bar_y0, bar_x1, bar_y1], radius=6, fill=PALETTE["badge_bg"])
    fill_w = max(12, int((bar_x1 - bar_x0) * max(0.0, min(1.0, progress))))
    draw.rounded_rectangle([bar_x0, bar_y0, bar_x0 + fill_w, bar_y1], radius=6, fill=PALETTE["cyan"])
    draw.text((cx1 - 336, by1 + 19), "REPOSE MICROVM · SCRUBBED 1080P", font=fonts["mono_b14"], fill=PALETTE["dim"])

    return img


def main() -> int:
    ap = argparse.ArgumentParser(description="Render 1920x1080 documentary ops replay video from JSONL timelines.")
    ap.add_argument("inputs", nargs="+", type=Path, help="Input JSONL file(s) (sessions, fleet, chronicle)")
    ap.add_argument("-o", "--output", required=True, type=Path, help="Output 1080p MP4 file")
    ap.add_argument("--title", default="NEON FOUNDER · OPS TIMELINE")
    ap.add_argument("--subtitle", default="Autonomous 30-Day Startup · Scrubbed Command & Fleet Replay")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--max-events", type=int, default=24)
    ap.add_argument("--seconds-per-event", type=float, default=1.4)
    ap.add_argument("--max-duration", type=float, default=40.0)
    ap.add_argument("--date", default="", help="Optional YYYY-MM-DD filter for multi-day JSONL inputs")
    ap.add_argument("--snapshot-png", type=Path, help="Optional path to save a 1920x1080 preview PNG keyframe")
    ap.add_argument("--secrets-dir", default=str(secret_scrub.DEFAULT_SECRETS_DIR))
    ap.add_argument("--no-secrets-dir", action="store_true")
    args = ap.parse_args()

    scrubber = secret_scrub.SecretScrubber(None if args.no_secrets_dir else Path(args.secrets_dir))
    events = normalize_input_rows(args.inputs, scrubber, args.max_events, date_filter=args.date)
    if not events:
        print("ERROR: No renderable events found in input JSONL(s).", file=sys.stderr)
        return 2

    fps = max(10, args.fps)
    per_event_s = min(args.seconds_per_event, max(0.6, (args.max_duration - 2.0) / max(1, len(events))))
    frames_per_event = max(6, int(round(per_event_s * fps)))
    end_hold_frames = int(round(2.0 * fps))
    total_frames = len(events) * frames_per_event + end_hold_frames

    fonts = {
        "sans_b24": load_font("sans_bold", 24),
        "sans_b20": load_font("sans_bold", 20),
        "sans_b18": load_font("sans_bold", 18),
        "sans_15": load_font("sans", 15),
        "mono_20": load_font("mono", 20),
        "mono_18": load_font("mono", 18),
        "mono_16": load_font("mono", 16),
        "mono_b16": load_font("mono_bold", 16),
        "mono_b15": load_font("mono_bold", 15),
        "mono_b14": load_font("mono_bold", 14),
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{W}x{H}",
        "-r",
        str(fps),
        "-i",
        "pipe:0",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-tune",
        "zerolatency",
        "-crf",
        "21",
        "-pix_fmt",
        "yuv420p",
        "-threads",
        "2",
        "-g",
        str(fps * 2),
        "-movflags",
        "+frag_keyframe+empty_moov+default_base_moof",
        "-flush_packets",
        "1",
        "-y",
        str(args.output),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    frame_idx = 0
    snapshot_saved = False
    snap_target = int(total_frames * 0.78)

    try:
        for ev_i, ev in enumerate(events):
            prefix_len = 2 if ev["kind"] == "command" else 0
            full_len = len(ev["summary"]) + prefix_len
            type_frames = max(3, int(frames_per_event * 0.45))
            hold_frames = frames_per_event - type_frames

            # Typing reveal frames
            for tf in range(type_frames):
                frac = (tf + 1) / type_frames
                chars = max(1, int(round(full_len * frac)))
                img = render_frame(
                    args.title,
                    args.subtitle,
                    events,
                    ev_i + 1,
                    chars if tf < type_frames - 1 else None,
                    frame_idx / max(1, total_frames - 1),
                    fonts,
                    blink_on=(frame_idx // (fps // 2)) % 2 == 0,
                )
                proc.stdin.write(img.tobytes())
                frame_idx += 1

            # Hold frames (reuse rendered RGB buffer except cursor blink -> fast!)
            hold_on = render_frame(
                args.title, args.subtitle, events, ev_i + 1, None,
                frame_idx / max(1, total_frames - 1), fonts, blink_on=True,
            )
            hold_off = render_frame(
                args.title, args.subtitle, events, ev_i + 1, None,
                frame_idx / max(1, total_frames - 1), fonts, blink_on=False,
            )
            if args.snapshot_png and not snapshot_saved and frame_idx >= snap_target:
                args.snapshot_png.parent.mkdir(parents=True, exist_ok=True)
                hold_on.save(args.snapshot_png)
                snapshot_saved = True
            buf_on = hold_on.tobytes()
            buf_off = hold_off.tobytes()
            for _ in range(hold_frames):
                blink = (frame_idx // max(1, fps // 2)) % 2 == 0
                proc.stdin.write(buf_on if blink else buf_off)
                frame_idx += 1

        # Final hold
        final_img = render_frame(
            args.title, args.subtitle, events, len(events), None, 1.0, fonts, blink_on=False
        )
        if args.snapshot_png and not snapshot_saved:
            args.snapshot_png.parent.mkdir(parents=True, exist_ok=True)
            final_img.save(args.snapshot_png)
        final_buf = final_img.tobytes()
        for _ in range(end_hold_frames):
            proc.stdin.write(final_buf)
            frame_idx += 1
    finally:
        proc.stdin.close()
        proc.stdin = None
        proc.wait()
        err = proc.stderr.read() if proc.stderr else b""
        if proc.stderr:
            proc.stderr.close()

    if proc.returncode != 0:
        print(f"ffmpeg failed ({proc.returncode}): {err.decode('utf-8', errors='ignore')}", file=sys.stderr)
        return 1

    out_bytes = args.output.stat().st_size
    print(
        json.dumps(
            {
                "file": str(args.output),
                "events": len(events),
                "frames": frame_idx,
                "duration_s": round(frame_idx / fps, 2),
                "bytes": out_bytes,
                "snapshot_png": str(args.snapshot_png) if args.snapshot_png else None,
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
