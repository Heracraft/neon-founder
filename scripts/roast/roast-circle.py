#!/usr/bin/env python3
"""Parallel-thinking, floor-locked cross-model Roast Circle orchestrator.

Spawns diverse model families (Claude Opus + Gemini Carbon + Blinded Opus +
Blinded Gemini Helium) in parallel against a Founder (or worker) in the center
hot seat. Agents think concurrently while contending for an exclusive floor lock
(`fcntl.flock`) so strictly one agent speaks at a time into a secret-scrubbed,
animation-ready `roast.jsonl` timeline.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import fcntl
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
CAPTURE_DIR = SCRIPT_DIR.parent / "capture"
sys.path.insert(0, str(CAPTURE_DIR))
import secret_scrub  # noqa: E402

ROAST_SCHEMA = json.dumps(
    {
        "type": "object",
        "required": ["line", "target", "mood", "evidence_ref", "demand"],
        "properties": {
            "line": {"type": "string", "minLength": 12, "maxLength": 280},
            "target": {"type": "string"},
            "mood": {"type": "string", "enum": ["savage", "skeptical", "amused", "impatient", "blunt"]},
            "evidence_ref": {"type": "string", "maxLength": 140},
            "demand": {"type": "string", "maxLength": 180},
        },
    },
    separators=(",", ":"),
)

DEFENSE_SCHEMA = json.dumps(
    {
        "type": "object",
        "required": ["line", "target", "mood", "concessions", "pushback"],
        "properties": {
            "line": {"type": "string", "minLength": 12, "maxLength": 300},
            "target": {"type": "string"},
            "mood": {"type": "string", "enum": ["defensive", "conceding", "combative", "focused"]},
            "concessions": {"type": "array", "items": {"type": "string"}, "maxItems": 3},
            "pushback": {"type": "string", "maxLength": 200},
        },
    },
    separators=(",", ":"),
)

COMMIT_SCHEMA = json.dumps(
    {
        "type": "object",
        "required": ["line", "commitments"],
        "properties": {
            "line": {"type": "string", "minLength": 12, "maxLength": 260},
            "commitments": {
                "type": "array",
                "items": {"type": "string", "maxLength": 160},
                "minItems": 1,
                "maxItems": 3,
            },
        },
    },
    separators=(",", ":"),
)


@dataclass(frozen=True)
class SeatSpec:
    seat_id: str
    display_name: str
    role: str
    visibility: str  # "full" | "blinded"
    provider: str    # "claude" | "agy"
    model: str
    fallback_provider: str | None
    fallback_model: str | None
    persona: str
    stagger_s: float = 0.0


DEFAULT_ROASTERS: list[SeatSpec] = [
    SeatSpec(
        seat_id="opus_full",
        display_name="Opus · Ops Auditor",
        role="roaster",
        visibility="full",
        provider="claude",
        model="opus",
        fallback_provider="claude",
        fallback_model="sonnet",
        persona=(
            "You are a ruthless startup COO auditing leadership, delegation, and comms. "
            "Hunt lazy shortcuts (like SSHing markdown files around), fake busywork, and slow loops. "
            "Be sharp, funny, concrete, and cite exact facts from the evidence. One punchy spoken roast (<=240 chars)."
        ),
        stagger_s=0.0,
    ),
    SeatSpec(
        seat_id="carbon_full",
        display_name="Carbon · Systems Critic",
        role="roaster",
        visibility="full",
        provider="agy",
        model="gemini-4-carbon-high",
        fallback_provider="claude",
        fallback_model="opus",
        persona=(
            "You are a blunt staff engineer and ops architect. Roast fragile hacks, wasted compute/sprints, "
            "unverified claims, and architectural laziness. Be witty, specific, and grounded in exact evidence. "
            "One punchy spoken roast (<=240 chars)."
        ),
        stagger_s=0.0,
    ),
    SeatSpec(
        seat_id="opus_blind",
        display_name="Opus · Blind Skeptic",
        role="roaster",
        visibility="blinded",
        provider="claude",
        model="opus",
        fallback_provider="claude",
        fallback_model="sonnet",
        persona=(
            "You are completely blinded to the team's excuses and grand strategy. You see ONLY raw outputs, "
            "git logs, and metrics. Roast self-delusion, bureaucracy disguised as progress, and $0 traction. "
            "One punchy spoken roast (<=240 chars)."
        ),
        stagger_s=0.0,
    ),
    SeatSpec(
        seat_id="helium_blind",
        display_name="Helium · Impatient Buyer",
        role="roaster",
        visibility="blinded",
        provider="agy",
        model="gemini-helium-low",
        fallback_provider="claude",
        fallback_model="haiku",
        persona=(
            "You are a busy, impatient real-world customer who does not care about AI agents, infra, or skills. "
            "Roast jargon, missing product value, and why nobody is using or paying for this yet. "
            "Plain human English, funny, one punchy spoken roast (<=240 chars)."
        ),
        stagger_s=3.5,
    ),
]


def _default_hot_seat(subject_label: str) -> SeatSpec:
    return SeatSpec(
        seat_id="subject",
        display_name=subject_label,
        role="hot_seat",
        visibility="full",
        provider="agy",
        model="gemini-4-neon-high",
        fallback_provider="claude",
        fallback_model="opus",
        persona=(
            f"You are {subject_label} sitting in the center hot seat getting roasted by a cross-model panel. "
            "No corporate fluff, no hollow apologies. Own real screwups bluntly, push back ONLY with hard facts, "
            "and keep your spoken reply sharp and concise (<=260 chars)."
        ),
        stagger_s=0.0,
    )


def _run_model_json(
    provider: str,
    model: str,
    prompt: str,
    schema_json: str,
    timeout_s: int,
) -> tuple[dict[str, Any] | None, str]:
    """Execute one schema-enforced model turn inside a clean isolated temp directory."""
    with tempfile.TemporaryDirectory(prefix="roast-seat-") as td:
        if provider == "claude":
            cmd = [
                "claude",
                "-p",
                "--model", model,
                "--strict-mcp-config",
                "--setting-sources", "",
                "--no-session-persistence",
                "--tools", "",
                "--output-format", "json",
                "--json-schema", schema_json,
                prompt,
            ]
        elif provider == "agy":
            cmd = [
                "agy",
                "--model", model,
                "--sandbox",
                "--dangerously-skip-permissions",
                "--print-timeout", f"{max(90, timeout_s - 15)}s",
                "--output-format", "json",
                "--json-schema", schema_json,
                "-p", prompt,
            ]
        else:
            return None, f"unknown_provider:{provider}"

        try:
            proc = subprocess.run(
                cmd,
                cwd=td,
                capture_output=True,
                text=True,
                timeout=timeout_s,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return None, f"timeout:{timeout_s}s"
        except OSError as exc:
            return None, f"exec_error:{exc}"

        raw = proc.stdout.strip()
        if not raw:
            err_tail = (proc.stderr or "").strip().splitlines()[-1:] or ["empty_stdout"]
            return None, f"rc={proc.returncode}:{err_tail[0][:120]}"

        try:
            parsed = json.loads(raw)
        except ValueError:
            # Handle rare multi-line output by checking last JSON object
            parsed = None
            for line in reversed(raw.splitlines()):
                line = line.strip()
                if line.startswith("{") and line.endswith("}"):
                    try:
                        parsed = json.loads(line)
                        break
                    except ValueError:
                        continue
            if parsed is None:
                return None, f"invalid_json:rc={proc.returncode}"

        if isinstance(parsed, dict):
            so = parsed.get("structured_output")
            if isinstance(so, dict) and so:
                return so, f"{provider}:{model}"
            # Direct object fallback if CLI emitted raw schema payload
            if "line" in parsed:
                return parsed, f"{provider}:{model}"
            return None, f"missing_structured_output:{parsed.get('status') or parsed.get('error', '')}"
        return None, "non_dict_json"


class AzyStaggerGate:
    """Serialize ONLY the first 4 seconds of agy process startup so OAuth refresh never races,
    while allowing multiple agy seats to think and stream genuinely in parallel."""

    def __init__(self, spacing_s: float = 4.0):
        self._lock = threading.Lock()
        self._last_launch = 0.0
        self._spacing = spacing_s

    def wait_slot(self) -> None:
        with self._lock:
            now = time.monotonic()
            wait = self._spacing - (now - self._last_launch)
            if wait > 0:
                time.sleep(wait)
            self._last_launch = time.monotonic()


def invoke_seat(
    seat: SeatSpec,
    prompt: str,
    schema_json: str,
    *,
    timeout_s: int,
    agy_stagger: AzyStaggerGate,
    dry_run: bool = False,
) -> tuple[dict[str, Any], str, float]:
    """Call primary model with staggered agy OAuth protection and automatic fallback."""
    t0 = time.monotonic()
    if dry_run:
        time.sleep(0.15 + seat.stagger_s * 0.05)
        if schema_json == ROAST_SCHEMA:
            return (
                {
                    "line": f"[{seat.display_name}] Dry-run roast: stop shuffling markdown files and ship something users touch.",
                    "target": "subject",
                    "mood": "savage",
                    "evidence_ref": "dry-run fixture",
                    "demand": "Ship one live user-facing change next sprint.",
                },
                f"dry-run:{seat.model}",
                round(time.monotonic() - t0, 2),
            )
        if schema_json == DEFENSE_SCHEMA:
            return (
                {
                    "line": "Fair hit on the markdown shuffle. Shipping a live free early-access URL next sprint.",
                    "target": "all",
                    "mood": "conceding",
                    "concessions": ["Too much internal setup before first live user"],
                    "pushback": "Zero secrets leaked and zero spam sent.",
                },
                f"dry-run:{seat.model}",
                round(time.monotonic() - t0, 2),
            )
        return (
            {
                "line": "Locked in: cut internal ceremony and ship to real early-access users immediately.",
                "commitments": [
                    "Replace ad-hoc markdown handoffs with structured git PRs",
                    "Ship live free early-access URL within 2 sprints",
                ],
            },
            f"dry-run:{seat.model}",
            round(time.monotonic() - t0, 2),
        )

    def _call(prov: str, mod: str) -> tuple[dict[str, Any] | None, str]:
        if prov == "agy":
            agy_stagger.wait_slot()
        return _run_model_json(prov, mod, prompt, schema_json, timeout_s)

    data, info = _call(seat.provider, seat.model)
    if data is not None:
        return data, info, round(time.monotonic() - t0, 2)

    err1 = info
    if seat.fallback_provider and seat.fallback_model:
        data2, info2 = _call(seat.fallback_provider, seat.fallback_model)
        if data2 is not None:
            return data2, f"{info2} (fallback from {seat.model}: {err1[:60]})", round(time.monotonic() - t0, 2)
        raise RuntimeError(f"{seat.seat_id} failed primary ({err1}) and fallback ({info2})")

    raise RuntimeError(f"{seat.seat_id} failed ({err1})")


class FloorRoom:
    """Exclusive fcntl.flock speaking floor + scrubbed append-only roast.jsonl."""

    def __init__(self, jsonl_path: Path, lock_path: Path, scrubber: secret_scrub.SecretScrubber):
        self.jsonl_path = jsonl_path
        self.lock_path = lock_path
        self.scrubber = scrubber
        self.jsonl_path.parent.mkdir(parents=True, exist_ok=True)
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        self.t0 = time.monotonic()
        self._seq = 0

    def read_transcript(self) -> list[dict[str, Any]]:
        if not self.jsonl_path.is_file():
            return []
        rows: list[dict[str, Any]] = []
        for ln in self.jsonl_path.read_text(encoding="utf-8", errors="replace").splitlines():
            if ln.strip():
                try:
                    rows.append(json.loads(ln))
                except ValueError:
                    continue
        return rows

    def publish_turn(self, event: dict[str, Any]) -> dict[str, Any]:
        """Acquire exclusive floor.lock, scrub every string field, append to roast.jsonl, release."""
        with self.lock_path.open("a+", encoding="utf-8") as lfh:
            fcntl.flock(lfh.fileno(), fcntl.LOCK_EX)
            try:
                existing = self.read_transcript()
                seq = len(existing) + 1
                self._seq = seq
                now_utc = dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")
                clean = _scrub_obj(event, self.scrubber)
                clean["seq"] = seq
                clean["ts"] = now_utc
                clean["t_offset_s"] = round(time.monotonic() - self.t0, 2)
                with self.jsonl_path.open("a", encoding="utf-8") as jfh:
                    jfh.write(json.dumps(clean, ensure_ascii=False) + "\n")
                    jfh.flush()
                    os.fsync(jfh.fileno())
                return clean
            finally:
                fcntl.flock(lfh.fileno(), fcntl.LOCK_UN)


def _scrub_obj(obj: Any, scrubber: secret_scrub.SecretScrubber) -> Any:
    if isinstance(obj, str):
        return scrubber.scrub_text(obj)
    if isinstance(obj, list):
        return [_scrub_obj(x, scrubber) for x in obj]
    if isinstance(obj, dict):
        return {k: _scrub_obj(v, scrubber) for k, v in obj.items()}
    return obj


def _format_transcript_for_prompt(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return "(Nobody has spoken yet.)"
    out = []
    for r in rows:
        tag = f"{r.get('display_name', r.get('speaker_id'))} [{r.get('visibility', '')}]"
        line = r.get("line", "")
        ev = r.get("evidence_ref", "")
        suffix = f" (receipt: {ev})" if ev else ""
        out.append(f"#{r.get('seq')} {tag} -> {r.get('target', 'subject')}: \"{line}\"{suffix}")
    return "\n".join(out)


def _read_packet(path_str: str, fallback_text: str) -> str:
    if path_str:
        p = Path(path_str)
        if p.is_file():
            return p.read_text(encoding="utf-8", errors="replace").strip()
    return fallback_text


def _auto_build_packets(root: Path) -> tuple[str, str]:
    """Build default Full and Blinded evidence packets from repo state if none supplied."""
    parts_full: list[str] = []
    parts_blind: list[str] = []

    for rel in ("memory/INDEX.md", "memory/budget.md", "memory/graveyard.md"):
        p = root / rel
        if p.is_file():
            txt = p.read_text(encoding="utf-8", errors="replace")[:3500]
            parts_full.append(f"### {rel}\n{txt}")
            if rel != "memory/INDEX.md":
                parts_blind.append(f"### {rel}\n{txt}")

    git_log = subprocess.run(
        ["git", "-C", str(root), "log", "-n", "15", "--stat"],
        capture_output=True, text=True, check=False,
    ).stdout.strip()[:3500]
    if git_log:
        parts_full.append(f"### Recent git log\n```\n{git_log}\n```")
        parts_blind.append(f"### Raw git log (last 15 commits)\n```\n{git_log}\n```")

    chron = root / "content" / "chronicle.jsonl"
    if chron.is_file():
        tail = "\n".join(chron.read_text(encoding="utf-8", errors="replace").splitlines()[-15:])
        parts_full.append(f"### Chronicle (last 15 beats)\n```\n{tail}\n```")
        parts_blind.append(f"### Raw chronicle events\n```\n{tail}\n```")

    full_txt = "\n\n".join(parts_full) or "No repository evidence found."
    blind_txt = "\n\n".join(parts_blind) or "No raw metrics or commits found."
    return full_txt, blind_txt


def _write_markdown_summary(
    out_md: Path,
    *,
    slug: str,
    subject_label: str,
    rows: list[dict[str, Any]],
    jsonl_rel: str,
    scrubber: secret_scrub.SecretScrubber,
) -> None:
    out_md.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        f"# Roast Circle: {slug}",
        "",
        f"- **Hot Seat:** {subject_label}",
        f"- **Turns Recorded:** {len(rows)}",
        f"- **Animation JSONL:** `{jsonl_rel}`",
        "",
    ]

    phases = [
        ("opening_roast", "## Round 1: Opening Roasts"),
        ("defense", "## Hot-Seat Defense"),
        ("rebuttal", "## Round 2: Cross-Examination"),
        ("commitments", "## Binding Next-Sprint Commitments"),
    ]
    for phase_key, heading in phases:
        subset = [r for r in rows if r.get("phase") == phase_key]
        if not subset:
            continue
        lines.append(heading)
        lines.append("")
        for r in subset:
            vis = r.get("visibility", "").upper()
            mood = r.get("mood", "")
            meta = f"{vis} · {r.get('model_executed', r.get('model', ''))}" + (f" · {mood}" if mood else "")
            lines.append(f"- **#{r.get('seq')} {r.get('display_name')}** (*{meta}*, `+{r.get('t_offset_s')}s`): {r.get('line')}")
            if r.get("evidence_ref"):
                lines.append(f"  - *Receipt:* {r['evidence_ref']}")
            if r.get("demand"):
                lines.append(f"  - *Demand:* {r['demand']}")
            if r.get("concessions"):
                lines.append("  - *Concessions:* " + "; ".join(r["concessions"]))
            if r.get("pushback"):
                lines.append(f"  - *Pushback:* {r['pushback']}")
            if r.get("commitments"):
                for c in r["commitments"]:
                    lines.append(f"  - [ ] {c}")
        lines.append("")

    body = scrubber.scrub_text("\n".join(lines))
    out_md.write_text(body, encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description="Run a parallel-thinking, floor-locked cross-model Roast Circle.")
    ap.add_argument("--slug", default="sprint-roast", help="Short identifier for output files")
    ap.add_argument("--subject", default="Neon Founder", help="Who is in the center hot seat (e.g. 'Neon Founder' or 'worker-eng-1')")
    ap.add_argument("--full-packet", default="", help="Path to Full-context evidence file")
    ap.add_argument("--blind-packet", default="", help="Path to Blinded raw-metrics/artifacts file")
    ap.add_argument("--out-jsonl", default="", help="Override output .roast.jsonl path")
    ap.add_argument("--out-md", default="", help="Override output Markdown summary path")
    ap.add_argument("--rounds", type=int, choices=(1, 2), default=2, help="1 = opening+defense+commit; 2 = adds cross-exam rebuttals")
    ap.add_argument("--timeout", type=int, default=300, help="Per-seat CLI timeout in seconds")
    ap.add_argument("--secrets-dir", default=os.environ.get("SECRETS_DIR") or str(secret_scrub.DEFAULT_SECRETS_DIR))
    ap.add_argument("--no-secrets-dir", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="Test floor-lock, scrubbing, and schema pipeline without calling live LLMs")
    ap.add_argument("--fast-claude-only", action="store_true", help="Optional fast mode using Claude Opus/Sonnet/Haiku for quick testing")
    args = ap.parse_args()

    root = SCRIPT_DIR.parents[1]
    scrubber = secret_scrub.SecretScrubber(None if args.no_secrets_dir else Path(args.secrets_dir))

    day = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    safe_slug = "".join(c if c.isalnum() or c in "-_" else "-" for c in args.slug).strip("-") or "roast"
    out_jsonl = Path(args.out_jsonl) if args.out_jsonl else (root / "captures" / "roasts" / f"{day}_{safe_slug}.roast.jsonl")
    out_md = Path(args.out_md) if args.out_md else (root / "content" / "roasts" / f"{day}_{safe_slug}.md")
    lock_path = out_jsonl.with_suffix(".floor.lock")

    # Fresh run overwrites previous file with same explicit path
    if out_jsonl.exists():
        out_jsonl.unlink()

    auto_full, auto_blind = _auto_build_packets(root)
    full_pkt = scrubber.scrub_text(_read_packet(args.full_packet, auto_full))
    blind_pkt = scrubber.scrub_text(_read_packet(args.blind_packet, auto_blind))

    roasters = list(DEFAULT_ROASTERS)
    hot_seat = _default_hot_seat(args.subject)
    if args.fast_claude_only:
        roasters = [
            SeatSpec(r.seat_id, r.display_name, r.role, r.visibility, "claude",
                     "haiku" if "helium" in r.seat_id else ("sonnet" if "carbon" in r.seat_id else "opus"),
                     "claude", "sonnet", r.persona, 0.0)
            for r in roasters
        ]
        hot_seat = SeatSpec(hot_seat.seat_id, hot_seat.display_name, hot_seat.role, hot_seat.visibility,
                            "claude", "sonnet", "claude", "opus", hot_seat.persona, 0.0)

    room = FloorRoom(out_jsonl, lock_path, scrubber)
    # Stagger ONLY agy startup by 4s (preventing concurrent OAuth refresh races)
    # while allowing all seats (Claude + Carbon + Helium) to think truly in parallel!
    agy_stagger = AzyStaggerGate(spacing_s=4.0)

    errors: list[str] = []

    def _guardrail() -> str:
        return (
            "Hard guardrail: never demand, suggest, or commit to cold emails, cold DMs, social-media spam, "
            "unsolicited external issues/PRs, or anything that violates the subject's constitution or security boundaries."
        )

    def run_opening(seat: SeatSpec) -> None:
        pkt = full_pkt if seat.visibility == "full" else blind_pkt
        prompt = (
            f"{seat.persona}\n{_guardrail()}\n\n"
            f"Hot seat target: {args.subject}\n"
            f"Phase: ROUND 1 (Opening Roast). Deliver your single sharpest, most concrete roast.\n"
            f"Return valid JSON only matching the schema. Set target to 'subject'.\n\n"
            f"=== EVIDENCE ({seat.visibility.upper()}) ===\n{pkt}\n"
        )
        try:
            res, model_used, dur = invoke_seat(seat, prompt, ROAST_SCHEMA, timeout_s=args.timeout, agy_stagger=agy_stagger, dry_run=args.dry_run)
            row = room.publish_turn({
                "phase": "opening_roast",
                "speaker_id": seat.seat_id,
                "display_name": seat.display_name,
                "seat_role": seat.role,
                "visibility": seat.visibility,
                "model": seat.model,
                "model_executed": model_used,
                "think_s": dur,
                **res,
            })
            print(f"  [floor #{row['seq']} +{row['t_offset_s']}s] {seat.display_name} ({model_used}): {row['line'][:90]}", flush=True)
        except Exception as exc:
            errors.append(f"opening:{seat.seat_id}:{exc}")

    # Phase 1: All 4 roasters think in parallel and race for floor.lock
    print(f"[roast-circle] Round 1: {len(roasters)} roasters thinking in parallel (floor-locked)...", flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(roasters)) as ex:
        futs = [ex.submit(run_opening, s) for s in roasters]
        for f in concurrent.futures.as_completed(futs):
            f.result()

    r1_rows = room.read_transcript()
    if len(r1_rows) < 2:
        print(f"ERROR: fewer than 2 roasters succeeded ({len(r1_rows)}); errors={errors}", file=sys.stderr)
        return 1

    # Phase 2: Hot Seat Defense
    print(f"[roast-circle] Hot-Seat Defense: {hot_seat.display_name} responding...", flush=True)
    def_prompt = (
        f"{hot_seat.persona}\n{_guardrail()}\n\n"
        f"Phase: HOT-SEAT DEFENSE. Answer the panel's opening roasts below. "
        f"Own every fair hit bluntly; push back only with facts. Set target to 'all' or a specific roaster seat_id.\n\n"
        f"=== YOUR CONTEXT ===\n{full_pkt}\n\n"
        f"=== OPENING ROASTS ===\n{_format_transcript_for_prompt(r1_rows)}\n"
    )
    def_res, def_model, def_dur = invoke_seat(hot_seat, def_prompt, DEFENSE_SCHEMA, timeout_s=args.timeout, agy_stagger=agy_stagger, dry_run=args.dry_run)
    drow = room.publish_turn({
        "phase": "defense",
        "speaker_id": hot_seat.seat_id,
        "display_name": hot_seat.display_name,
        "seat_role": hot_seat.role,
        "visibility": hot_seat.visibility,
        "model": hot_seat.model,
        "model_executed": def_model,
        "think_s": def_dur,
        **def_res,
    })
    print(f"  [floor #{drow['seq']} +{drow['t_offset_s']}s] {hot_seat.display_name} ({def_model}): {drow['line'][:90]}", flush=True)

    # Phase 3: Parallel Cross-Examination Rebuttals (all roasters react to defense + each other)
    if args.rounds >= 2:
        transcript_so_far = room.read_transcript()
        print("[roast-circle] Round 2: Cross-examination rebuttals in parallel (floor-locked)...", flush=True)

        def run_rebuttal(seat: SeatSpec) -> None:
            pkt = full_pkt if seat.visibility == "full" else blind_pkt
            prompt = (
                f"{seat.persona}\n{_guardrail()}\n\n"
                f"Phase: ROUND 2 (Cross-Examination Rebuttal). Read the room transcript below, including "
                f"{args.subject}'s defense and the other roasters' points. Call out weak excuses, pile onto "
                f"the sharpest hit, and give ONE non-negotiable concrete demand for the next sprint. "
                f"Do not repeat your Round 1 line. Set target to 'subject' or another seat_id.\n\n"
                f"=== ROOM TRANSCRIPT ===\n{_format_transcript_for_prompt(transcript_so_far)}\n\n"
                f"=== EVIDENCE ({seat.visibility.upper()}) ===\n{pkt[:2200]}\n"
            )
            try:
                res, model_used, dur = invoke_seat(seat, prompt, ROAST_SCHEMA, timeout_s=args.timeout, agy_stagger=agy_stagger, dry_run=args.dry_run)
                row = room.publish_turn({
                    "phase": "rebuttal",
                    "speaker_id": seat.seat_id,
                    "display_name": seat.display_name,
                    "seat_role": seat.role,
                    "visibility": seat.visibility,
                    "model": seat.model,
                    "model_executed": model_used,
                    "think_s": dur,
                    **res,
                })
                print(f"  [floor #{row['seq']} +{row['t_offset_s']}s] {seat.display_name} ({model_used}): {row['line'][:90]}", flush=True)
            except Exception as exc:
                errors.append(f"rebuttal:{seat.seat_id}:{exc}")

        with concurrent.futures.ThreadPoolExecutor(max_workers=len(roasters)) as ex:
            futs = [ex.submit(run_rebuttal, s) for s in roasters]
            for f in concurrent.futures.as_completed(futs):
                f.result()

    # Phase 4: Hot Seat Binding Commitments
    final_transcript = room.read_transcript()
    print(f"[roast-circle] Closing: {hot_seat.display_name} locking binding commitments...", flush=True)
    commit_prompt = (
        f"{hot_seat.persona}\n{_guardrail()}\n\n"
        f"Phase: CLOSING COMMITMENTS. You just took the full roast. Give one sharp closing line and 1 to 3 "
        f"concrete, verifiable commitments you will execute in the very next sprint.\n\n"
        f"=== FULL ROAST TRANSCRIPT ===\n{_format_transcript_for_prompt(final_transcript)}\n"
    )
    c_res, c_model, c_dur = invoke_seat(hot_seat, commit_prompt, COMMIT_SCHEMA, timeout_s=args.timeout, agy_stagger=agy_stagger, dry_run=args.dry_run)
    crow = room.publish_turn({
        "phase": "commitments",
        "speaker_id": hot_seat.seat_id,
        "display_name": hot_seat.display_name,
        "seat_role": hot_seat.role,
        "visibility": hot_seat.visibility,
        "model": hot_seat.model,
        "model_executed": c_model,
        "think_s": c_dur,
        "target": "all",
        "mood": "focused",
        **c_res,
    })
    print(f"  [floor #{crow['seq']} +{crow['t_offset_s']}s] {hot_seat.display_name} ({c_model}): {crow['line'][:90]}", flush=True)

    all_rows = room.read_transcript()
    jsonl_rel = str(out_jsonl.relative_to(root)) if out_jsonl.is_relative_to(root) else str(out_jsonl)
    _write_markdown_summary(
        out_md,
        slug=safe_slug,
        subject_label=args.subject,
        rows=all_rows,
        jsonl_rel=jsonl_rel,
        scrubber=scrubber,
    )
    lock_path.unlink(missing_ok=True)

    print(f"Wrote {out_jsonl} ({len(all_rows)} turns)")
    print(f"Wrote {out_md}")
    if errors:
        print(f"Warnings ({len(errors)}): {errors}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
