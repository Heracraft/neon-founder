#!/usr/bin/env python3
"""Universal agent transcript & Repose trigger run harvester.

Replaces v1's broken asciinema-only assumption (which is not installed on stock
Repose guests and never runs under `repose triggers` or `/workspace`).

Reads native on-disk session logs across all 6 Repose agents plus trigger run
artifacts (~/.repose/triggers/*/runs/*), scrubs every field via secret-scrub.py,
deduplicates idempotently, and writes normalized action timelines to:
    captures/sessions/YYYY-MM-DD.jsonl
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import hashlib
import json
import os
import sqlite3
import sys
from pathlib import Path
from typing import Any, Iterator

sys.path.insert(0, str(Path(__file__).resolve().parent))
import secret_scrub  # noqa: E402


def _iso_utc(ts_val: Any, fallback_mtime: float) -> str:
    if isinstance(ts_val, (int, float)) and ts_val > 1_000_000_000:
        if ts_val > 10_000_000_000:
            ts_val = ts_val / 1000.0
        return dt.datetime.fromtimestamp(ts_val, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if isinstance(ts_val, str) and len(ts_val) >= 19 and ts_val[4] == "-":
        s = ts_val.strip()
        if s.endswith("Z"):
            return s[:19] + "Z"
        try:
            parsed = dt.datetime.fromisoformat(s)
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=dt.timezone.utc)
            return parsed.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        except ValueError:
            pass
    return dt.datetime.fromtimestamp(fallback_mtime, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _clip(text: str, limit: int = 320) -> str:
    clean = " ".join(str(text or "").split())
    if len(clean) <= limit:
        return clean
    return clean[: limit - 1] + "…"


def _event_id(ev: dict[str, Any]) -> str:
    raw = json.dumps(
        [ev.get("ts"), ev.get("agent"), ev.get("session_id"), ev.get("kind"), ev.get("tool"), ev.get("summary")],
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _file_touches_day(path: Path, day: str) -> bool:
    try:
        st = path.stat()
    except OSError:
        return False
    mtime_day = dt.datetime.fromtimestamp(st.st_mtime, dt.timezone.utc).strftime("%Y-%m-%d")
    # Include files modified on or after target day (in case a multi-day session continued)
    return mtime_day >= day


def harvest_triggers(home: Path, day: str) -> Iterator[dict[str, Any]]:
    base = home / ".repose" / "triggers"
    if not base.is_dir():
        return
    for run_dir in sorted(base.glob("*/runs/*")):
        if not run_dir.is_dir():
            continue
        try:
            mtime = run_dir.stat().st_mtime
        except OSError:
            continue
        ts = _iso_utc(None, mtime)
        if not ts.startswith(day):
            continue
        trigger_name = run_dir.parent.parent.name
        run_id = run_dir.name
        prompt_file = run_dir / "prompt"
        output_file = run_dir / "output"
        scroll_file = run_dir / "scrollback"
        exit_file = run_dir / "exit"

        prompt = prompt_file.read_text(encoding="utf-8", errors="replace").strip() if prompt_file.exists() else ""
        exit_code = exit_file.read_text(encoding="utf-8", errors="replace").strip() if exit_file.exists() else ""
        output = ""
        if output_file.exists():
            output = output_file.read_text(encoding="utf-8", errors="replace")[-1600:].strip()
        elif scroll_file.exists():
            output = scroll_file.read_text(encoding="utf-8", errors="replace")[-1600:].strip()

        status = "ok" if exit_code in ("", "0") else f"exit:{exit_code}"
        yield {
            "ts": ts,
            "agent": "repose-trigger",
            "session_id": run_id,
            "trigger": trigger_name,
            "kind": "trigger_run",
            "tool": f"trigger:{trigger_name}",
            "summary": _clip(prompt or f"Trigger {trigger_name} ran", 220),
            "detail": _clip(output, 600),
            "status": status,
        }


def harvest_claude(home: Path, day: str, cwd_filter: str) -> Iterator[dict[str, Any]]:
    for path_str in sorted(glob.glob(str(home / ".claude" / "projects" / "*" / "*.jsonl"))):
        p = Path(path_str)
        if not _file_touches_day(p, day):
            continue
        mtime = p.stat().st_mtime
        sid = p.stem
        try:
            lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for line in lines:
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(rec, dict):
                continue
            cwd = str(rec.get("cwd") or "")
            if cwd_filter and cwd and cwd_filter not in cwd:
                continue
            ts = _iso_utc(rec.get("timestamp"), mtime)
            if not ts.startswith(day):
                continue
            rtype = rec.get("type")
            msg = rec.get("message") if isinstance(rec.get("message"), dict) else {}
            content = msg.get("content")
            if rtype == "user":
                if isinstance(content, str) and content.strip():
                    yield {
                        "ts": ts, "agent": "claude", "session_id": sid, "trigger": "",
                        "kind": "prompt", "tool": "", "summary": _clip(content, 240), "detail": "", "status": "ok",
                    }
            elif rtype == "assistant" and isinstance(content, list):
                for block in content:
                    if not isinstance(block, dict):
                        continue
                    btype = block.get("type")
                    if btype == "tool_use":
                        name = str(block.get("name") or "tool")
                        inp = block.get("input") if isinstance(block.get("input"), dict) else {}
                        cmd = inp.get("command") or inp.get("url") or inp.get("path") or inp.get("query") or json.dumps(inp)[:180]
                        yield {
                            "ts": ts, "agent": "claude", "session_id": sid, "trigger": "",
                            "kind": "command" if name.lower() in ("bash", "run_command", "shell") else "tool_call",
                            "tool": name, "summary": _clip(str(cmd), 240), "detail": "", "status": "ok",
                        }
                    elif btype == "text" and block.get("text"):
                        txt = str(block["text"]).strip()
                        if len(txt) >= 16:
                            yield {
                                "ts": ts, "agent": "claude", "session_id": sid, "trigger": "",
                                "kind": "assistant", "tool": "", "summary": _clip(txt, 260), "detail": "", "status": "ok",
                            }


def harvest_codex(home: Path, day: str, cwd_filter: str) -> Iterator[dict[str, Any]]:
    for path_str in sorted(glob.glob(str(home / ".codex" / "sessions" / "*" / "*" / "*" / "*.jsonl"))):
        p = Path(path_str)
        if not _file_touches_day(p, day):
            continue
        mtime = p.stat().st_mtime
        sid = p.stem[-36:]
        session_cwd = ""
        try:
            lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for line in lines:
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            payload = rec.get("payload") if isinstance(rec.get("payload"), dict) else {}
            if rec.get("type") == "session_meta":
                session_cwd = str(payload.get("cwd") or "")
                continue
            if cwd_filter and session_cwd and cwd_filter not in session_cwd:
                continue
            ts = _iso_utc(rec.get("timestamp"), mtime)
            if not ts.startswith(day):
                continue
            if rec.get("type") == "response_item":
                ptype = payload.get("type")
                if ptype in ("function_call", "custom_tool_call"):
                    name = str(payload.get("name") or "tool")
                    args = str(payload.get("arguments") or payload.get("input") or "")
                    yield {
                        "ts": ts, "agent": "codex", "session_id": sid, "trigger": "",
                        "kind": "command" if "shell" in name.lower() or "exec" in name.lower() else "tool_call",
                        "tool": name, "summary": _clip(args, 240), "detail": "", "status": "ok",
                    }
                elif ptype == "message" and payload.get("role") == "assistant":
                    parts = payload.get("content") or []
                    text = " ".join(x.get("text", "") for x in parts if isinstance(x, dict))
                    if text.strip():
                        yield {
                            "ts": ts, "agent": "codex", "session_id": sid, "trigger": "",
                            "kind": "assistant", "tool": "", "summary": _clip(text, 260), "detail": "", "status": "ok",
                        }


def harvest_agy(home: Path, day: str, cwd_filter: str) -> Iterator[dict[str, Any]]:
    patterns = [
        str(home / ".gemini" / "antigravity-cli" / "brain" / "*" / ".system_generated" / "logs" / "transcript.jsonl"),
        str(home / ".gemini" / "antigravity-cli" / "brain" / "*" / "transcript.jsonl"),
    ]
    seen_files: set[str] = set()
    for pat in patterns:
        for path_str in sorted(glob.glob(pat)):
            if path_str in seen_files:
                continue
            seen_files.add(path_str)
            p = Path(path_str)
            if not _file_touches_day(p, day):
                continue
            mtime = p.stat().st_mtime
            # Conversation ID is directory under brain/
            parts = p.parts
            sid = parts[parts.index("brain") + 1] if "brain" in parts else p.parent.name
            matched_cwd = not bool(cwd_filter)
            try:
                lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError:
                continue
            if cwd_filter:
                for ln in lines[:10]:
                    if cwd_filter in ln:
                        matched_cwd = True
                        break
            if not matched_cwd:
                continue
            for line in lines:
                if not line.strip():
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                ts = _iso_utc(rec.get("created_at"), mtime)
                if not ts.startswith(day):
                    continue
                rtype = rec.get("type")
                if rtype == "USER_INPUT" and rec.get("content"):
                    yield {
                        "ts": ts, "agent": "agy", "session_id": sid, "trigger": "",
                        "kind": "prompt", "tool": "", "summary": _clip(str(rec["content"]), 240), "detail": "", "status": "ok",
                    }
                elif rtype == "PLANNER_RESPONSE":
                    for tc in rec.get("tool_calls") or []:
                        if not isinstance(tc, dict):
                            continue
                        tname = str(tc.get("name") or "tool")
                        targs = tc.get("args") if isinstance(tc.get("args"), dict) else {}
                        cmd = targs.get("CommandLine") or targs.get("Path") or targs.get("query") or json.dumps(targs)[:180]
                        yield {
                            "ts": ts, "agent": "agy", "session_id": sid, "trigger": "",
                            "kind": "command" if tname == "run_command" else "tool_call",
                            "tool": tname, "summary": _clip(str(cmd), 240), "detail": "", "status": "ok",
                        }
                    if rec.get("content"):
                        yield {
                            "ts": ts, "agent": "agy", "session_id": sid, "trigger": "",
                            "kind": "assistant", "tool": "", "summary": _clip(str(rec["content"]), 260), "detail": "", "status": "ok",
                        }


def harvest_gemini(home: Path, day: str) -> Iterator[dict[str, Any]]:
    for path_str in sorted(glob.glob(str(home / ".gemini" / "tmp" / "*" / "chats" / "session-*.jsonl"))):
        p = Path(path_str)
        if not _file_touches_day(p, day):
            continue
        mtime = p.stat().st_mtime
        sid = p.stem
        try:
            lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for line in lines:
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            ts = _iso_utc(rec.get("timestamp") or rec.get("startTime"), mtime)
            if not ts.startswith(day):
                continue
            rtype = str(rec.get("type") or "")
            content = rec.get("content")
            if isinstance(content, list):
                content = " ".join(str(x.get("text", x) if isinstance(x, dict) else x) for x in content)
            if rtype == "user" and content:
                yield {
                    "ts": ts, "agent": "gemini", "session_id": sid, "trigger": "",
                    "kind": "prompt", "tool": "", "summary": _clip(str(content), 240), "detail": "", "status": "ok",
                }
            elif rtype in ("gemini", "model", "assistant") and content:
                yield {
                    "ts": ts, "agent": "gemini", "session_id": sid, "trigger": "",
                    "kind": "assistant", "tool": "", "summary": _clip(str(content), 260), "detail": "", "status": "ok",
                }


def harvest_opencode(home: Path, day: str) -> Iterator[dict[str, Any]]:
    db_path = home / ".local" / "share" / "opencode" / "opencode.db"
    if not db_path.is_file() or not _file_touches_day(db_path, day):
        return
    try:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=2.0)
    except sqlite3.Error:
        return
    try:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "message" not in tables:
            return
        cols = {r[1] for r in conn.execute("PRAGMA table_info(message)")}
        if not {"session_id", "time_created", "data"}.issubset(cols):
            return
        for sid, created, raw_data in conn.execute("SELECT session_id, time_created, data FROM message ORDER BY time_created DESC LIMIT 500"):
            ts = _iso_utc(created, db_path.stat().st_mtime)
            if not ts.startswith(day):
                continue
            try:
                data = json.loads(raw_data) if isinstance(raw_data, str) else {}
            except json.JSONDecodeError:
                data = {}
            role = str(data.get("role") or "assistant")
            summary = _clip(str(data.get("summary") or data.get("content") or data.get("modelID") or role), 240)
            yield {
                "ts": ts, "agent": "opencode", "session_id": str(sid), "trigger": "",
                "kind": "prompt" if role == "user" else "assistant",
                "tool": "", "summary": summary, "detail": "", "status": "ok",
            }
    except sqlite3.Error:
        return
    finally:
        conn.close()


def main() -> int:
    ap = argparse.ArgumentParser(description="Harvest agent transcripts and trigger runs into scrubbed daily JSONL.")
    ap.add_argument("--date", default=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"), help="UTC YYYY-MM-DD")
    ap.add_argument("--home", type=Path, default=Path.home(), help="Home directory containing agent stores")
    ap.add_argument("--cwd-filter", default="", help="Optional substring filter on session cwd (e.g. neon-founder)")
    ap.add_argument("--out-dir", type=Path, help="Output directory (default: captures/sessions)")
    ap.add_argument("--secrets-dir", default=str(secret_scrub.DEFAULT_SECRETS_DIR), help="Secrets dir for scrubbing")
    ap.add_argument("--no-secrets-dir", action="store_true", help="Skip reading /run/repose/secrets (regex scrub only)")
    args = ap.parse_args()

    root = Path(__file__).resolve().parents[2]
    out_dir = args.out_dir or (root / "captures" / "sessions")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{args.date}.jsonl"

    scrubber = secret_scrub.SecretScrubber(None if args.no_secrets_dir else Path(args.secrets_dir))

    existing_ids: set[str] = set()
    existing_rows: list[dict[str, Any]] = []
    if out_file.exists():
        for line in out_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            if not line.strip():
                continue
            try:
                row = json.loads(line)
                eid = row.get("id")
                if eid:
                    existing_ids.add(eid)
                existing_rows.append(row)
            except json.JSONDecodeError:
                continue

    harvested: list[dict[str, Any]] = []
    sources = [
        harvest_triggers(args.home, args.date),
        harvest_claude(args.home, args.date, args.cwd_filter),
        harvest_codex(args.home, args.date, args.cwd_filter),
        harvest_agy(args.home, args.date, args.cwd_filter),
        harvest_gemini(args.home, args.date),
        harvest_opencode(args.home, args.date),
    ]
    for gen in sources:
        for ev in gen:
            clean_ev = scrubber.scrub_obj(ev)
            eid = _event_id(clean_ev)
            if eid in existing_ids:
                continue
            existing_ids.add(eid)
            clean_ev["id"] = eid
            harvested.append(clean_ev)

    all_rows = sorted(existing_rows + harvested, key=lambda r: (str(r.get("ts", "")), str(r.get("id", ""))))
    tmp = out_file.with_suffix(".jsonl.tmp")
    with tmp.open("w", encoding="utf-8") as fh:
        for row in all_rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    os.replace(tmp, out_file)

    by_agent: dict[str, int] = {}
    for r in all_rows:
        ag = str(r.get("agent", "unknown"))
        by_agent[ag] = by_agent.get(ag, 0) + 1

    print(json.dumps({"file": str(out_file), "date": args.date, "added": len(harvested), "total": len(all_rows), "by_agent": by_agent}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
