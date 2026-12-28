#!/usr/bin/env python3
"""Render a Roast Circle `.roast.jsonl` transcript into a clean studio 1080p animated MP4.

Visual design:
- Monochrome-first obsidian studio stage (matches our JetBrains Mono + Inter terminal aesthetic).
- Left stage: circular roundtable with the Hot Seat in the center and 4 roaster nodes around the ring.
  Active speaker ring + subtle directional beam illuminate toward the target; parallel seats show subtle
  thinking/listening states.
- Right panel: crisp Inter typography dialogue card showing speaker, BLINDED/FULL badge, active roast
  quote, receipt/demand callout, and round progress.
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import textwrap
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1920, 1080
FPS = 24

# Curated obsidian studio palette (restraint-first, zero neon rainbow slop)
BG_OUTER = (10, 11, 15)
BG_INNER = (21, 25, 35)
CARD_BG = (18, 20, 26)
CARD_BORDER = (46, 53, 68)
INK_PRIMARY = (238, 241, 247)
INK_MUTED = (146, 156, 178)
INK_DIM = (96, 106, 126)

MOOD_ACCENT = {
    "savage": (242, 116, 116),     # coral red
    "impatient": (247, 201, 126),  # warm amber
    "skeptical": (122, 162, 247),  # luminous sky
    "amused": (192, 153, 255),     # soft lavender
    "blunt": (242, 146, 116),      # warm ember
    "defensive": (247, 201, 126),  # amber
    "combative": (242, 116, 116),  # coral
    "conceding": (110, 231, 183),  # emerald mint
    "focused": (110, 231, 183),    # emerald mint
}

PHASE_LABEL = {
    "opening_roast": "ROUND 1 · OPENING ROAST",
    "defense": "HOT SEAT · DEFENSE",
    "rebuttal": "ROUND 2 · CROSS-EXAMINATION",
    "commitments": "VERDICT · BINDING COMMITMENTS",
}

SEAT_POSITIONS: dict[str, tuple[int, int]] = {
    "subject": (520, 555),
    "opus_full": (285, 310),
    "carbon_full": (755, 310),
    "opus_blind": (285, 800),
    "helium_blind": (755, 800),
}

SEAT_SHORT = {
    "subject": ("FOUNDER", "HOT SEAT"),
    "opus_full": ("OPUS", "FULL · OPS"),
    "carbon_full": ("CARBON", "FULL · SYS"),
    "opus_blind": ("OPUS", "BLINDED"),
    "helium_blind": ("HELIUM", "BLINDED BUYER"),
}


def _load_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for p in candidates:
        if Path(p).is_file():
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                continue
    return ImageFont.load_default()


def _make_backdrop() -> Image.Image:
    yy, xx = np.mgrid[0:H, 0:W]
    nx = (xx - 520.0) / 1100.0
    ny = (yy - 540.0) / 800.0
    dist = np.clip(np.sqrt(nx * nx + ny * ny), 0.0, 1.0)
    t = (1.0 - dist) ** 1.5
    outer = np.array(BG_OUTER, dtype=np.float32)
    inner = np.array(BG_INNER, dtype=np.float32)
    arr = outer + (inner - outer) * t[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")


def _draw_ring_scene(
    base: Image.Image,
    turn: dict[str, Any],
    turn_idx: int,
    total_turns: int,
    progress: float,
    fonts: dict[str, Any],
) -> Image.Image:
    frame = base.copy()
    draw = ImageDraw.Draw(frame)

    speaker = str(turn.get("speaker_id", "subject"))
    target = str(turn.get("target", "subject"))
    if target not in SEAT_POSITIONS:
        target = "subject" if speaker != "subject" else "all"
    mood = str(turn.get("mood", "blunt"))
    accent = MOOD_ACCENT.get(mood, (238, 241, 247))

    # Top header bar (minimal)
    phase_txt = PHASE_LABEL.get(str(turn.get("phase", "")), "ROAST CIRCLE")
    draw.text((72, 54), "ROAST CIRCLE", font=fonts["eyebrow"], fill=INK_MUTED)
    draw.text((72, 82), phase_txt, font=fonts["header"], fill=INK_PRIMARY)
    counter_txt = f"TURN {turn_idx + 1} / {total_turns}"
    cb = draw.textbbox((0, 0), counter_txt, font=fonts["mono_sm"])
    draw.text((W - 72 - (cb[2] - cb[0]), 66), counter_txt, font=fonts["mono_sm"], fill=INK_DIM)

    # Subtle outer ring connecting the 4 roasters
    cx, cy = SEAT_POSITIONS["subject"]
    ring_r = 335
    draw.ellipse(
        [cx - ring_r, cy - ring_r, cx + ring_r, cy + ring_r],
        outline=(34, 40, 54, 255),
        width=2,
    )

    # Directional floor-lock beam from active speaker to target
    if speaker in SEAT_POSITIONS:
        sx, sy = SEAT_POSITIONS[speaker]
        targets = [k for k in SEAT_POSITIONS if k != "subject"] if target == "all" else [target]
        pulse = 0.55 + 0.45 * math.sin(progress * math.pi * 2.0)
        beam_alpha = int(125 + 85 * pulse)
        for tgt in targets:
            if tgt == speaker or tgt not in SEAT_POSITIONS:
                continue
            tx, ty = SEAT_POSITIONS[tgt]
            # Animated traveling dot along beam
            beam_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            bdraw = ImageDraw.Draw(beam_layer)
            bdraw.line([(sx, sy), (tx, ty)], fill=(*accent, beam_alpha), width=4)
            t_dot = (progress * 1.4) % 1.0
            dx = int(sx + (tx - sx) * t_dot)
            dy = int(sy + (ty - sy) * t_dot)
            bdraw.ellipse([dx - 8, dy - 8, dx + 8, dy + 8], fill=(*accent, 235))
            frame = Image.alpha_composite(frame, beam_layer)
            draw = ImageDraw.Draw(frame)

    # Draw all 5 seats
    for sid, (px, py) in SEAT_POSITIONS.items():
        is_active = sid == speaker
        is_hot = sid == "subject"
        rad = 78 if is_hot else 64

        if is_active:
            pad_g = rad + 54
            box_sz = pad_g * 2
            glow = Image.new("RGBA", (box_sz, box_sz), (0, 0, 0, 0))
            gdraw = ImageDraw.Draw(glow)
            gdraw.ellipse([pad_g - rad - 18, pad_g - rad - 18, pad_g + rad + 18, pad_g + rad + 18], fill=(*accent, 72))
            glow = glow.filter(ImageFilter.GaussianBlur(radius=18))
            frame.alpha_composite(glow, dest=(px - pad_g, py - pad_g))
            draw = ImageDraw.Draw(frame)

        node_fill = (26, 30, 40, 255) if is_active else (18, 20, 27, 255)
        node_outline = (*accent, 255) if is_active else ((72, 82, 104, 255) if is_hot else (44, 51, 66, 255))
        draw.ellipse([px - rad, py - rad, px + rad, py + rad], fill=node_fill, outline=node_outline, width=3 if is_active else 2)

        name_lbl, sub_lbl = SEAT_SHORT[sid]
        if is_hot and turn.get("seat_role") == "hot_seat" and turn.get("display_name"):
            name_lbl = str(turn["display_name"]).upper()[:14]

        nb = draw.textbbox((0, 0), name_lbl, font=fonts["node_title"])
        nw, nh = nb[2] - nb[0], nb[3] - nb[1]
        draw.text((px - nw // 2, py - nh - 2), name_lbl, font=fonts["node_title"], fill=INK_PRIMARY if is_active else (196, 204, 220))

        sb = draw.textbbox((0, 0), sub_lbl, font=fonts["node_sub"])
        sw = sb[2] - sb[0]
        draw.text((px - sw // 2, py + 8), sub_lbl, font=fonts["node_sub"], fill=accent if is_active else INK_DIM)

        # Floor-lock pill below active speaker (opaque dark tint blended with accent so text stays razor sharp)
        if is_active:
            pill = "FLOOR LOCK"
            pb = draw.textbbox((0, 0), pill, font=fonts["pill"])
            pw, ph = pb[2] - pb[0], pb[3] - pb[1]
            px1, py1 = px - (pw + 24) // 2, py + rad + 14
            pill_bg = (
                int(CARD_BG[0] * 0.82 + accent[0] * 0.18),
                int(CARD_BG[1] * 0.82 + accent[1] * 0.18),
                int(CARD_BG[2] * 0.82 + accent[2] * 0.18),
                255,
            )
            draw.rounded_rectangle([px1, py1, px1 + pw + 24, py1 + ph + 12], radius=8, fill=pill_bg, outline=(*accent, 220), width=1)
            draw.text((px1 + 12, py1 + 6 - pb[1]), pill, font=fonts["pill"], fill=accent)

    # Right dialogue card
    cx1, cy1, cx2, cy2 = 1010, 170, 1848, 930
    draw.rounded_rectangle([cx1, cy1, cx2, cy2], radius=20, fill=(*CARD_BG, 255), outline=(*CARD_BORDER, 255), width=1)
    # Top accent hairline inside card
    draw.line([(cx1 + 24, cy1 + 1), (cx2 - 24, cy1 + 1)], fill=(*accent, 190), width=2)

    # Speaker header inside card
    speaker_name = str(turn.get("display_name", speaker))
    vis_badge = str(turn.get("visibility", "")).upper() or "FULL"
    mood_badge = mood.upper()
    draw.text((cx1 + 42, cy1 + 38), speaker_name, font=fonts["card_speaker"], fill=INK_PRIMARY)

    # Badges row
    bx = cx1 + 42
    by = cy1 + 88
    for text_b, col_b in ((vis_badge, INK_MUTED), (mood_badge, accent)):
        bb = draw.textbbox((0, 0), text_b, font=fonts["pill"])
        bw, bh = bb[2] - bb[0], bb[3] - bb[1]
        draw.rounded_rectangle([bx, by, bx + bw + 22, by + bh + 12], radius=7, fill=(28, 33, 44, 255), outline=(*col_b, 150), width=1)
        draw.text((bx + 11, by + 6 - bb[1]), text_b, font=fonts["pill"], fill=col_b)
        bx += bw + 34

    # Quote text (wrapped cleanly to card width, typewriter-revealed over first 42% of turn)
    raw_line = str(turn.get("line", "")).strip()
    reveal_frac = min(1.0, progress / 0.42) if progress < 0.42 else 1.0
    shown_chars = max(1, int(len(raw_line) * reveal_frac))
    shown_text = f"“{raw_line[:shown_chars]}”" if reveal_frac >= 1.0 else f"“{raw_line[:shown_chars]}"
    wrapped = textwrap.wrap(shown_text, width=38)

    qy = cy1 + 152
    for wline in wrapped[:8]:
        draw.text((cx1 + 42, qy), wline, font=fonts["quote"], fill=INK_PRIMARY)
        qy += 44

    # Evidence / Demand / Commitments footer inside card (generous clearance above progress bar)
    fy = cy2 - 238
    draw.line([(cx1 + 42, fy), (cx2 - 42, fy)], fill=(36, 42, 56, 255), width=1)
    fy += 20

    if turn.get("evidence_ref"):
        draw.text((cx1 + 42, fy), "RECEIPT", font=fonts["label"], fill=INK_DIM)
        fy += 20
        for el in textwrap.wrap(str(turn["evidence_ref"]), width=60)[:2]:
            draw.text((cx1 + 42, fy), el, font=fonts["meta"], fill=INK_MUTED)
            fy += 24
        fy += 12

    if turn.get("demand"):
        draw.text((cx1 + 42, fy), "NEXT-SPRINT DEMAND", font=fonts["label"], fill=accent)
        fy += 20
        for dl in textwrap.wrap(str(turn["demand"]), width=60)[:2]:
            draw.text((cx1 + 42, fy), dl, font=fonts["meta_hi"], fill=INK_PRIMARY)
            fy += 24
    elif turn.get("commitments"):
        draw.text((cx1 + 42, fy), "LOCKED COMMITMENTS", font=fonts["label"], fill=accent)
        fy += 22
        for c in turn["commitments"][:3]:
            for cl in textwrap.wrap(f"• {c}", width=60)[:1]:
                draw.text((cx1 + 42, fy), cl, font=fonts["meta_hi"], fill=INK_PRIMARY)
                fy += 26
    elif turn.get("concessions"):
        draw.text((cx1 + 42, fy), "CONCEDED", font=fonts["label"], fill=accent)
        fy += 22
        for c in turn["concessions"][:2]:
            for cl in textwrap.wrap(f"• {c}", width=60)[:1]:
                draw.text((cx1 + 42, fy), cl, font=fonts["meta_hi"], fill=INK_PRIMARY)
                fy += 26

    # Progress bar along bottom of card
    bar_x1, bar_x2, bar_y = cx1 + 42, cx2 - 42, cy2 - 24
    draw.rounded_rectangle([bar_x1, bar_y, bar_x2, bar_y + 4], radius=2, fill=(32, 38, 50, 255))
    fill_w = int((bar_x2 - bar_x1) * min(1.0, max(0.02, progress)))
    draw.rounded_rectangle([bar_x1, bar_y, bar_x1 + fill_w, bar_y + 4], radius=2, fill=(*accent, 210))

    return frame.convert("RGB")


def main() -> int:
    ap = argparse.ArgumentParser(description="Render a Roast Circle .roast.jsonl into a 1080p animated MP4.")
    ap.add_argument("input_jsonl", help="Path to .roast.jsonl")
    ap.add_argument("-o", "--output", default="", help="Output .mp4 path")
    ap.add_argument("--sec-per-turn", type=float, default=3.4, help="Seconds per spoken turn (default 3.4s)")
    ap.add_argument("--preview-png", default="", help="Optional path to save a 1080p preview frame PNG")
    ap.add_argument("--faststart", action="store_true")
    args = ap.parse_args()

    in_path = Path(args.input_jsonl).resolve()
    if not in_path.is_file():
        print(f"ERROR: file not found: {in_path}", file=sys.stderr)
        return 2

    turns = [json.loads(ln) for ln in in_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    if not turns:
        print("ERROR: empty roast transcript", file=sys.stderr)
        return 2

    out_mp4 = Path(args.output) if args.output else in_path.with_suffix(".mp4")
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    inter_med = [
        "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf",
        "/usr/share/fonts/opentype/inter/Inter-Medium.otf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    inter_reg = [
        "/usr/share/fonts/opentype/inter/Inter-Regular.otf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    jb_med = [
        "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Medium.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
    ]
    fonts = {
        "eyebrow": _load_font(jb_med, 14),
        "header": _load_font(inter_med, 26),
        "mono_sm": _load_font(jb_med, 15),
        "node_title": _load_font(inter_med, 18),
        "node_sub": _load_font(jb_med, 12),
        "pill": _load_font(jb_med, 12),
        "card_speaker": _load_font(inter_med, 30),
        "quote": _load_font(inter_reg, 31),
        "label": _load_font(jb_med, 12),
        "meta": _load_font(inter_reg, 18),
        "meta_hi": _load_font(inter_med, 18),
    }

    backdrop = _make_backdrop()
    movflags = "+faststart" if args.faststart else "+frag_keyframe+empty_moov+default_base_moof"
    ff_cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "pipe:0",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
        "-pix_fmt", "yuv420p", "-threads", "2",
        "-movflags", movflags,
        str(out_mp4),
    ]
    proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    frames_per_turn = max(24, int(round(args.sec_per_turn * FPS)))
    preview_saved = False

    for idx, turn in enumerate(turns):
        # Scale duration slightly by line length for comfortable reading
        line_len = len(str(turn.get("line", "")))
        n_frames = max(frames_per_turn, int(round((2.6 + line_len * 0.015) * FPS)))
        for f_i in range(n_frames):
            prog = f_i / max(1, n_frames - 1)
            img = _draw_ring_scene(backdrop, turn, idx, len(turns), prog, fonts)
            if args.preview_png and not preview_saved and idx == 0 and prog >= 0.72:
                Path(args.preview_png).parent.mkdir(parents=True, exist_ok=True)
                img.save(args.preview_png, format="PNG")
                preview_saved = True
            proc.stdin.write(img.tobytes())

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        err = proc.stderr.read().decode("utf-8", errors="ignore") if proc.stderr else ""
        print(f"ERROR: ffmpeg exited {rc}: {err}", file=sys.stderr)
        return rc

    print(f"Rendered {out_mp4} ({out_mp4.stat().st_size // 1024} KB, {len(turns)} turns)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
