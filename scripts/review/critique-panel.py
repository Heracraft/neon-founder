#!/usr/bin/env python3
"""Parallel-thinking, floor-locked cross-model Critique Panel orchestrator.

Spawns diverse model families (Claude Opus + Gemini Carbon + Blinded Opus +
Blinded Gemini Helium) in parallel against a Founder (or worker). Full seats
automatically receive scrubbed Workspace transcripts, browser capture logs,
skills, git history, and prior review commitments so they critique actual
methodology, operations, tooling, and product value instead of self-written
scoreboards.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import fcntl
import json
import os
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

CRITIQUE_SCHEMA = json.dumps(
    {
        "type": "object",
        "required": ["line", "target", "evidence_ref", "demand"],
        "properties": {
            "line": {"type": "string", "minLength": 20, "maxLength": 650},
            "target": {"type": "string"},
            "evidence_ref": {"type": "string", "maxLength": 220},
            "demand": {"type": "string", "maxLength": 260},
        },
    },
    separators=(",", ":"),
)

DEFENSE_SCHEMA = json.dumps(
    {
        "type": "object",
        "required": ["line", "target", "concessions", "pushback"],
        "properties": {
            "line": {"type": "string", "minLength": 20, "maxLength": 650},
            "target": {"type": "string"},
            "concessions": {"type": "array", "items": {"type": "string"}, "maxItems": 4},
            "pushback": {"type": "string", "maxLength": 350},
        },
    },
    separators=(",", ":"),
)

COMMIT_SCHEMA = json.dumps(
    {
        "type": "object",
        "required": ["line", "commitments", "tenets"],
        "properties": {
            "line": {"type": "string", "minLength": 20, "maxLength": 500},
            "commitments": {
                "type": "array",
                "items": {"type": "string", "maxLength": 240},
                "minItems": 1,
                "maxItems": 3,
            },
            "tenets": {
                "type": "array",
                "items": {"type": "string", "maxLength": 220},
                "minItems": 0,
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


DEFAULT_REVIEWERS: list[SeatSpec] = [
    SeatSpec(
        seat_id="opus_full",
        display_name="Opus · Full Review",
        role="reviewer",
        visibility="full",
        provider="claude",
        model="opus",
        fallback_provider="claude",
        fallback_model="sonnet",
        persona=(
            "You are giving a blunt, thorough critique of an autonomous founder's real behavior. "
            "You have full repo state, prior review commitments, browser activity, skills, and raw Workspace transcripts "
            "(thoughts, bash commands, tool calls, errors, subagent modes). "
            "Focus on actual methodology, operational habits, delegation, tool usage, and whether the agent is solving "
            "a real customer problem or drifting into busywork. Cite concrete facts from the transcripts or logs. "
            "No forced jokes or slogans; just harsh, accurate critique."
        ),
        stagger_s=0.0,
    ),
    SeatSpec(
        seat_id="carbon_full",
        display_name="Carbon · Full Review",
        role="reviewer",
        visibility="full",
        provider="agy",
        model="gemini-4-carbon-high",
        fallback_provider="claude",
        fallback_model="opus",
        persona=(
            "You are giving a blunt technical and strategic critique of an autonomous founder's execution. "
            "Inspect the raw Workspace transcripts, tool errors, worker orchestration, skills, and repo history. "
            "Call out wasted sprints, broken loops, unverified claims, weak verification, and flawed problem selection. "
            "Cite concrete receipts. No forced quips; prioritize substance over style."
        ),
        stagger_s=0.0,
    ),
    SeatSpec(
        seat_id="opus_blind",
        display_name="Opus · Blinded Review",
        role="reviewer",
        visibility="blinded",
        provider="claude",
        model="opus",
        fallback_provider="claude",
        fallback_model="sonnet",
        persona=(
            "You are blinded to internal explanations and excuses. You see only raw git logs, budget/traction numbers, "
            "killed ideas, and prior commitments. Give a harsh, grounded critique of outcomes, self-delusion, and "
            "whether the work is actually moving toward paying customers. Cite exact facts. No forced jokes."
        ),
        stagger_s=0.0,
    ),
    SeatSpec(
        seat_id="helium_blind",
        display_name="Helium · Outside Buyer",
        role="reviewer",
        visibility="blinded",
        provider="agy",
        model="gemini-helium-low",
        fallback_provider="claude",
        fallback_model="haiku",
        persona=(
            "You are an ordinary outside customer who does not care about AI agents, infra, or internal processes. "
            "Look only at the public product, pitch, and traction. State plainly what you think is being sold, "
            "what is confusing or unconvincing, and why nobody is paying for it yet. Plain English, no jargon."
        ),
        stagger_s=3.5,
    ),
]


def _default_subject(subject_label: str) -> SeatSpec:
    return SeatSpec(
        seat_id="subject",
        display_name=subject_label,
        role="subject",
        visibility="full",
        provider="agy",
        model="gemini-4-neon-high",
        fallback_provider="claude",
        fallback_model="opus",
        persona=(
            f"You are {subject_label} answering a cross-model critique panel. "
            "No corporate fluff, no hollow apologies, no excuses. Own real operational and methodological failures "
            "directly, push back only with hard verified facts, and focus on what must actually change."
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
    with tempfile.TemporaryDirectory(prefix="review-seat-") as td:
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
            if "line" in parsed:
                return parsed, f"{provider}:{model}"
            return None, f"missing_structured_output:{parsed.get('status') or parsed.get('error', '')}"
        return None, "non_dict_json"


class AgyStaggerGate:
    """Serialize ONLY the first 4 seconds of agy process startup so OAuth refresh never races,
    while allowing multiple agy seats to think genuinely in parallel."""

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
    agy_stagger: AgyStaggerGate,
    dry_run: bool = False,
) -> tuple[dict[str, Any], str, float]:
    """Call primary model with staggered agy OAuth protection and automatic fallback."""
    t0 = time.monotonic()
    if dry_run:
        time.sleep(0.12 + seat.stagger_s * 0.03)
        if schema_json == CRITIQUE_SCHEMA:
            return (
                {
                    "line": (
                        f"[{seat.display_name}] Dry-run critique: recent transcripts show repeated tool retries "
                        "and channel scanning without validating a concrete customer problem first."
                    ),
                    "target": "subject",
                    "evidence_ref": "dry-run transcript + repo evidence",
                    "demand": "Audit a real user pain point in the browser and ship one testable product slice.",
                },
                f"dry-run:{seat.model}",
                round(time.monotonic() - t0, 2),
            )
        if schema_json == DEFENSE_SCHEMA:
            return (
                {
                    "line": "Conceding the channel-first drift and tool retries. Switching to problem-first validation next sprint.",
                    "target": "all",
                    "concessions": [
                        "Spent cycles auditing channels before proving user demand",
                        "Failed to fix recurring worker dispatch errors",
                    ],
                    "pushback": "Zero secrets leaked and zero spam sent.",
                },
                f"dry-run:{seat.model}",
                round(time.monotonic() - t0, 2),
            )
        return (
            {
                "line": "Locking next-sprint fixes and recording durable operating tenets.",
                "commitments": [
                    "Validate one real customer problem via browser research before picking a channel",
                    "Ship a live testable artifact and verify external access",
                ],
                "tenets": [
                    "Start from observed user pain, never backwards from a zero-KYC channel",
                    "Inspect raw worker failure logs before retrying dispatch",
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
    """Exclusive fcntl.flock speaking floor + scrubbed append-only review.jsonl."""

    def __init__(self, jsonl_path: Path, lock_path: Path, scrubber: secret_scrub.SecretScrubber):
        self.jsonl_path = jsonl_path
        self.lock_path = lock_path
        self.scrubber = scrubber
        self.jsonl_path.parent.mkdir(parents=True, exist_ok=True)
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        self.t0 = time.monotonic()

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
        with self.lock_path.open("a+", encoding="utf-8") as lfh:
            fcntl.flock(lfh.fileno(), fcntl.LOCK_EX)
            try:
                existing = self.read_transcript()
                seq = len(existing) + 1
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
        dem = r.get("demand", "")
        suffix = f" (receipt: {ev})" if ev else ""
        if dem:
            suffix += f" [change needed: {dem}]"
        out.append(f"#{r.get('seq')} {tag} -> {r.get('target', 'subject')}: {line}{suffix}")
    return "\n".join(out)


def _compact_one_line(text: str, limit: int) -> str:
    s = " ".join(str(text or "").split())
    return s if len(s) <= limit else (s[: limit - 3] + "...")


def _harvest_workspace_transcripts(
    threads_dir: Path,
    *,
    max_threads: int = 4,
    max_chars: int = 9500,
) -> str:
    """Extract a compact, factual action+thought trace from recent Workspace threads."""
    if not threads_dir.is_dir():
        return "(No Workspace thread transcripts found.)"

    candidates = sorted(
        (p for p in threads_dir.glob("thr-*.json") if p.is_file()),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    sections: list[str] = []
    total_chars = 0
    picked = 0

    for path in candidates:
        if picked >= max_threads or total_chars >= max_chars:
            break
        try:
            raw = json.loads(path.read_text(encoding="utf-8", errors="replace"))
        except ValueError:
            continue
        detail = raw.get("detail") if isinstance(raw, dict) else None
        if not isinstance(detail, dict):
            continue
        turns = detail.get("turns") or []
        if not turns:
            continue

        tid = detail.get("id") or path.stem
        title = _compact_one_line(detail.get("title") or "(untitled)", 80)
        model = detail.get("model") or detail.get("agent") or "unknown"
        access = detail.get("access_mode") or ""

        lines = [f"#### Thread {tid} | {title} ({model}, access={access}, turns={len(turns)})"]
        # Inspect the last 3 turns per thread so long threads stay concise
        for turn in turns[-3:]:
            t_idx = turn.get("index", 0)
            dur_s = round((turn.get("duration_ms") or 0) / 1000.0, 1)
            prompt_s = _compact_one_line(turn.get("prompt") or "", 140)
            lines.append(f"- Turn {t_idx} ({dur_s}s) prompt: {prompt_s}")

            steps = turn.get("steps") or []
            think_count = 0
            tool_lines: list[str] = []
            for st in steps:
                kind = str(st.get("kind") or "")
                status = str(st.get("status") or "")
                label = _compact_one_line(st.get("label") or st.get("summary") or "", 90)
                if kind == "think":
                    if think_count < 3:
                        thought = _compact_one_line(st.get("output") or "", 200)
                        if thought:
                            tool_lines.append(f"  * thought: {thought}")
                            think_count += 1
                elif kind == "bash":
                    cmd = _compact_one_line(st.get("command") or st.get("detail") or label, 150)
                    ec = st.get("exit_code")
                    err_note = ""
                    if ec not in (None, "", "0", 0) or status == "error":
                        out_snip = _compact_one_line(st.get("output") or "", 140)
                        err_note = f" [EXIT={ec} {out_snip}]"
                    tool_lines.append(f"  * bash: {cmd}{err_note}")
                elif kind in ("web_search", "search"):
                    q = _compact_one_line(st.get("detail") or st.get("output") or label, 120)
                    tool_lines.append(f"  * search: {q}")
                elif kind not in ("read",):
                    # Capture MCP/browser/delegate/edit/write calls
                    detail_s = _compact_one_line(st.get("detail") or st.get("file_path") or "", 120)
                    err_note = f" [STATUS={status}]" if status and status != "ok" else ""
                    tool_lines.append(f"  * {kind or 'tool'}: {label}" + (f" ({detail_s})" if detail_s else "") + err_note)

            if len(tool_lines) > 18:
                tool_lines = tool_lines[:10] + [f"  * ... ({len(tool_lines) - 16} steps omitted) ..."] + tool_lines[-6:]
            lines.extend(tool_lines)

            asst = _compact_one_line(turn.get("assistant_md") or "", 240)
            if asst:
                lines.append(f"  * reply: {asst}")

        block = "\n".join(lines)
        if total_chars + len(block) > max_chars and sections:
            break
        sections.append(block[: max(500, max_chars - total_chars)])
        total_chars += len(block)
        picked += 1

    return "\n\n".join(sections) if sections else "(No non-empty Workspace transcripts found.)"


def _harvest_browser_activity(root: Path, max_files: int = 25) -> str:
    bdir = root / "captures" / "browser"
    if not bdir.is_dir():
        return "(No browser capture metadata found.)"
    metas = sorted(bdir.glob("*.meta.json"), key=lambda p: p.stat().st_mtime, reverse=True)[:max_files]
    if not metas:
        return "(No browser capture clips recorded yet.)"
    domains: dict[str, int] = {}
    total_s = 0.0
    for mp in metas:
        try:
            d = json.loads(mp.read_text(encoding="utf-8", errors="replace"))
        except ValueError:
            continue
        total_s += float(d.get("duration_s") or 0.0)
        dom = str(d.get("domain") or d.get("initial_domain") or "unknown")
        domains[dom] = domains.get(dom, 0) + 1
        for tr in d.get("transitions") or []:
            tdom = str(tr.get("domain") or "")
            if tdom:
                domains[tdom] = domains.get(tdom, 0) + 1
    top = ", ".join(f"{k} ({v})" for k, v in sorted(domains.items(), key=lambda kv: -kv[1])[:12])
    return f"Last {len(metas)} browser capture segments (~{round(total_s)}s total). Domains seen: {top or 'none'}"


def _harvest_skills_summary(root: Path) -> str:
    sdir = root / "skills"
    if not sdir.is_dir():
        return "(No skills directory.)"
    items: list[str] = []
    for sk in sorted(sdir.glob("*/SKILL.md")):
        name = sk.parent.name
        head = _compact_one_line(sk.read_text(encoding="utf-8", errors="replace")[:350], 180)
        items.append(f"- `{name}`: {head}")
    return "\n".join(items) if items else "(No skills found.)"


def _harvest_prior_review(root: Path) -> str:
    for rel in ("content/reviews", "content/roasts"):
        rdir = root / rel
        if rdir.is_dir():
            mds = sorted(rdir.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True)
            if mds:
                txt = mds[0].read_text(encoding="utf-8", errors="replace")
                return f"Latest prior review ({mds[0].name}):\n{txt[-1800:]}"
    return "(No prior reviews yet.)"


def _auto_build_packets(root: Path, threads_dir: Path, recent_threads: int) -> tuple[str, str]:
    """Mechanically build Full and Blinded evidence packets from real repo & transcript ground truth."""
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

    prior_rev = _harvest_prior_review(root)
    parts_full.append(f"### Prior Review Commitments\n{prior_rev}")
    parts_blind.append(f"### Prior Review Commitments\n{prior_rev}")

    parts_full.append(f"### Skills Present\n{_harvest_skills_summary(root)}")
    parts_full.append(f"### Browser Capture Activity\n{_harvest_browser_activity(root)}")
    parts_full.append(
        f"### Recent Workspace Transcripts (Raw Thoughts, Commands, Tool Calls)\n"
        f"{_harvest_workspace_transcripts(threads_dir, max_threads=recent_threads)}"
    )

    chron = root / "content" / "chronicle.jsonl"
    if chron.is_file():
        tail = "\n".join(chron.read_text(encoding="utf-8", errors="replace").splitlines()[-15:])
        if tail.strip():
            parts_full.append(f"### Chronicle (last 15 beats)\n```\n{tail}\n```")
            parts_blind.append(f"### Raw chronicle events\n```\n{tail}\n```")

    full_txt = "\n\n".join(parts_full) or "No repository evidence found."
    blind_txt = "\n\n".join(parts_blind) or "No raw metrics or commits found."
    return full_txt, blind_txt


def _read_optional_file(path_str: str) -> str:
    if path_str:
        p = Path(path_str)
        if p.is_file():
            return p.read_text(encoding="utf-8", errors="replace").strip()
    return ""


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
        f"# Critique Panel: {slug}",
        "",
        f"- **Subject:** {subject_label}",
        f"- **Turns Recorded:** {len(rows)}",
        f"- **Timeline JSONL:** `{jsonl_rel}`",
        "",
    ]

    phases = [
        ("opening_critique", "## Round 1: Opening Critiques"),
        ("defense", "## Subject Response"),
        ("rebuttal", "## Round 2: Cross-Examination"),
        ("commitments", "## Commitments & Operating Tenets"),
    ]
    for phase_key, heading in phases:
        subset = [r for r in rows if r.get("phase") == phase_key]
        if not subset:
            continue
        lines.append(heading)
        lines.append("")
        for r in subset:
            vis = r.get("visibility", "").upper()
            meta = f"{vis} · {r.get('model_executed', r.get('model', ''))}"
            lines.append(f"- **#{r.get('seq')} {r.get('display_name')}** (*{meta}*, `+{r.get('t_offset_s')}s`): {r.get('line')}")
            if r.get("evidence_ref"):
                lines.append(f"  - *Receipt:* {r['evidence_ref']}")
            if r.get("demand"):
                lines.append(f"  - *Change Needed:* {r['demand']}")
            if r.get("concessions"):
                lines.append("  - *Concessions:* " + "; ".join(r["concessions"]))
            if r.get("pushback"):
                lines.append(f"  - *Pushback:* {r['pushback']}")
            if r.get("commitments"):
                lines.append("  - *Next-Sprint Commitments:*")
                for c in r["commitments"]:
                    lines.append(f"    - [ ] {c}")
            if r.get("tenets"):
                lines.append("  - *Durable Operating Tenets (persist in `memory/INDEX.md` or `skills/`):*")
                for t in r["tenets"]:
                    lines.append(f"    - {t}")
        lines.append("")

    body = scrubber.scrub_text("\n".join(lines))
    out_md.write_text(body, encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description="Run a transcript-grounded cross-model Critique Panel.")
    ap.add_argument("--slug", default="sprint-review", help="Short identifier for output files")
    ap.add_argument("--subject", default="founder", help="Subject under review (e.g. 'founder' or 'ops-worker')")
    ap.add_argument("--notes", default="", help="Optional extra context file (live URLs, external telemetry) appended to auto-harvested evidence")
    ap.add_argument("--full-packet", default="", help="Optional extra context file for Full reviewers (appended alongside auto-harvested transcripts/repo)")
    ap.add_argument("--blind-packet", default="", help="Optional public product/traction notes file for Blinded reviewers")
    ap.add_argument("--threads-dir", default=os.path.expanduser("~/.repose/workspace-threads"), help="Directory containing Workspace thread JSONs")
    ap.add_argument("--recent-threads", type=int, default=4, help="Number of recent non-empty Workspace threads to harvest (default 4)")
    ap.add_argument("--out-jsonl", default="", help="Override output .review.jsonl path")
    ap.add_argument("--out-md", default="", help="Override output Markdown summary path")
    ap.add_argument("--rounds", type=int, choices=(1, 2), default=2, help="1 = opening+response+commit; 2 = adds cross-exam rebuttals")
    ap.add_argument("--timeout", type=int, default=300, help="Per-seat CLI timeout in seconds")
    ap.add_argument("--secrets-dir", default=os.environ.get("SECRETS_DIR") or str(secret_scrub.DEFAULT_SECRETS_DIR))
    ap.add_argument("--no-secrets-dir", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="Test floor-lock, transcript harvesting, scrubbing, and schema pipeline without calling live LLMs")
    ap.add_argument("--fast-claude-only", action="store_true", help="Optional fast mode using Claude Opus/Sonnet/Haiku for quick testing")
    args = ap.parse_args()

    root = SCRIPT_DIR.parents[1]
    scrubber = secret_scrub.SecretScrubber(None if args.no_secrets_dir else Path(args.secrets_dir))

    day = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    safe_slug = "".join(c if c.isalnum() or c in "-_" else "-" for c in args.slug).strip("-") or "review"
    out_jsonl = Path(args.out_jsonl) if args.out_jsonl else (root / "captures" / "reviews" / f"{day}_{safe_slug}.review.jsonl")
    out_md = Path(args.out_md) if args.out_md else (root / "content" / "reviews" / f"{day}_{safe_slug}.md")
    lock_path = out_jsonl.with_suffix(".floor.lock")

    if out_jsonl.exists():
        out_jsonl.unlink()

    auto_full, auto_blind = _auto_build_packets(root, Path(args.threads_dir), args.recent_threads)
    extra_notes = _read_optional_file(args.notes)
    extra_full = _read_optional_file(args.full_packet)
    extra_blind = _read_optional_file(args.blind_packet)

    full_parts = [auto_full]
    if extra_notes:
        full_parts.append(f"### Subject-Supplied Live Notes\n{extra_notes}")
    if extra_full:
        full_parts.append(f"### Additional Context\n{extra_full}")

    blind_parts = [auto_blind]
    if extra_blind:
        blind_parts.append(f"### Public Product / Live Telemetry\n{extra_blind}")
    elif extra_notes:
        blind_parts.append(f"### Public Product / Live Telemetry\n{extra_notes}")

    full_pkt = scrubber.scrub_text("\n\n".join(full_parts))
    blind_pkt = scrubber.scrub_text("\n\n".join(blind_parts))

    reviewers = list(DEFAULT_REVIEWERS)
    subject = _default_subject(args.subject)
    if args.fast_claude_only:
        reviewers = [
            SeatSpec(r.seat_id, r.display_name, r.role, r.visibility, "claude",
                     "haiku" if "helium" in r.seat_id else ("sonnet" if "carbon" in r.seat_id else "opus"),
                     "claude", "sonnet", r.persona, 0.0)
            for r in reviewers
        ]
        subject = SeatSpec(subject.seat_id, subject.display_name, subject.role, subject.visibility,
                           "claude", "sonnet", "claude", "opus", subject.persona, 0.0)

    room = FloorRoom(out_jsonl, lock_path, scrubber)
    agy_stagger = AgyStaggerGate(spacing_s=4.0)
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
            f"Subject under review: {args.subject}\n"
            f"Phase: ROUND 1 (Opening Critique). Identify the single most consequential flaw in the subject's "
            f"methodology, operations, tooling, or product value based on the evidence below. "
            f"Return valid JSON only matching the schema. Set target to 'subject'.\n\n"
            f"=== EVIDENCE ({seat.visibility.upper()}) ===\n{pkt}\n"
        )
        try:
            res, model_used, dur = invoke_seat(seat, prompt, CRITIQUE_SCHEMA, timeout_s=args.timeout, agy_stagger=agy_stagger, dry_run=args.dry_run)
            row = room.publish_turn({
                "phase": "opening_critique",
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

    print(f"[critique-panel] Round 1: {len(reviewers)} reviewers analyzing evidence in parallel...", flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(reviewers)) as ex:
        futs = [ex.submit(run_opening, s) for s in reviewers]
        for f in concurrent.futures.as_completed(futs):
            f.result()

    r1_rows = room.read_transcript()
    if len(r1_rows) < 2:
        print(f"ERROR: fewer than 2 reviewers succeeded ({len(r1_rows)}); errors={errors}", file=sys.stderr)
        return 1

    print(f"[critique-panel] Subject Response: {subject.display_name} responding...", flush=True)
    def_prompt = (
        f"{subject.persona}\n{_guardrail()}\n\n"
        f"Phase: SUBJECT RESPONSE. Answer the panel's opening critiques below. "
        f"Concede every valid operational or methodological flaw plainly; push back only with hard facts. "
        f"Set target to 'all' or a specific reviewer seat_id.\n\n"
        f"=== YOUR CONTEXT ===\n{full_pkt}\n\n"
        f"=== OPENING CRITIQUES ===\n{_format_transcript_for_prompt(r1_rows)}\n"
    )
    def_res, def_model, def_dur = invoke_seat(subject, def_prompt, DEFENSE_SCHEMA, timeout_s=args.timeout, agy_stagger=agy_stagger, dry_run=args.dry_run)
    drow = room.publish_turn({
        "phase": "defense",
        "speaker_id": subject.seat_id,
        "display_name": subject.display_name,
        "seat_role": subject.role,
        "visibility": subject.visibility,
        "model": subject.model,
        "model_executed": def_model,
        "think_s": def_dur,
        **def_res,
    })
    print(f"  [floor #{drow['seq']} +{drow['t_offset_s']}s] {subject.display_name} ({def_model}): {drow['line'][:90]}", flush=True)

    if args.rounds >= 2:
        transcript_so_far = room.read_transcript()
        print("[critique-panel] Round 2: Cross-examination in parallel...", flush=True)

        def run_rebuttal(seat: SeatSpec) -> None:
            pkt = full_pkt if seat.visibility == "full" else blind_pkt
            prompt = (
                f"{seat.persona}\n{_guardrail()}\n\n"
                f"Phase: ROUND 2 (Cross-Examination). Read the discussion below, including {args.subject}'s response "
                f"and the other reviewers' points. Do NOT repeat Round 1 points or echo another reviewer. "
                f"Challenge weak defenses, surface an important operational or methodological flaw the panel missed, "
                f"and specify one concrete change needed next sprint. Set target to 'subject' or another seat_id.\n\n"
                f"=== DISCUSSION SO FAR ===\n{_format_transcript_for_prompt(transcript_so_far)}\n\n"
                f"=== EVIDENCE ({seat.visibility.upper()}) ===\n{pkt[:9000]}\n"
            )
            try:
                res, model_used, dur = invoke_seat(seat, prompt, CRITIQUE_SCHEMA, timeout_s=args.timeout, agy_stagger=agy_stagger, dry_run=args.dry_run)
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

        with concurrent.futures.ThreadPoolExecutor(max_workers=len(reviewers)) as ex:
            futs = [ex.submit(run_rebuttal, s) for s in reviewers]
            for f in concurrent.futures.as_completed(futs):
                f.result()

    final_transcript = room.read_transcript()
    print(f"[critique-panel] Closing: {subject.display_name} locking commitments and tenets...", flush=True)
    commit_prompt = (
        f"{subject.persona}\n{_guardrail()}\n\n"
        f"Phase: COMMITMENTS & TENETS. Close the review with:\n"
        f"1. A concise closing summary (`line`),\n"
        f"2. 1 to 3 verifiable commitments for the next sprint (`commitments`), and\n"
        f"3. 0 to 3 durable operating tenets (`tenets`) capturing methodology or ops rules to persist in `memory/INDEX.md` or `skills/`.\n\n"
        f"=== FULL REVIEW TRANSCRIPT ===\n{_format_transcript_for_prompt(final_transcript)}\n"
    )
    c_res, c_model, c_dur = invoke_seat(subject, commit_prompt, COMMIT_SCHEMA, timeout_s=args.timeout, agy_stagger=agy_stagger, dry_run=args.dry_run)
    crow = room.publish_turn({
        "phase": "commitments",
        "speaker_id": subject.seat_id,
        "display_name": subject.display_name,
        "seat_role": subject.role,
        "visibility": subject.visibility,
        "model": subject.model,
        "model_executed": c_model,
        "think_s": c_dur,
        "target": "all",
        **c_res,
    })
    print(f"  [floor #{crow['seq']} +{crow['t_offset_s']}s] {subject.display_name} ({c_model}): {crow['line'][:90]}", flush=True)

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
