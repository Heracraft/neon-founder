#!/usr/bin/env python3
"""Multi-machine ops & worker timeline ingester (metadata-only, zero worker code).

Closes the multi-machine blind spot across:
  1. Kaneo board (Latitude ops server) via $KANEO_API_URL + $KANEO_API_KEY
  2. Coolify deployments (Latitude ops server) via Repose connector proxy
     (http://127.0.0.1:9228/coolify/api/v1/deployments) or $COOLIFY_API_URL
  3. Isolated Worker VMs (Mac mini / $FOUNDER_HOST) via read-only `repose` CLI
     metadata (machine status & optional git-log --oneline; never copies code)

All ingested events are secret-scrubbed and merged idempotently into:
    captures/fleet/YYYY-MM-DD.jsonl
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import secret_scrub  # noqa: E402


def _http_json(url: str, headers: dict[str, str] | None = None, timeout: float = 5.0) -> Any | None:
    req = urllib.request.Request(url, headers={"Accept": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8", errors="replace"))
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        return None


def _norm_ts(raw: Any, default_ts: str) -> str:
    if isinstance(raw, str) and len(raw) >= 19 and raw[4] == "-":
        try:
            d = dt.datetime.fromisoformat(raw.replace("Z", "+00:00"))
            if d.tzinfo is None:
                d = d.replace(tzinfo=dt.timezone.utc)
            return d.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        except ValueError:
            pass
    return default_ts


def _event_id(ev: dict[str, Any]) -> str:
    raw = json.dumps([ev.get("ts"), ev.get("source"), ev.get("kind"), ev.get("summary")], sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def fetch_kaneo(day: str, now_ts: str) -> list[dict[str, Any]]:
    base = os.environ.get("KANEO_API_URL", "").rstrip("/")
    key = os.environ.get("KANEO_API_KEY", "")
    if not base:
        return []
    headers = {"Authorization": f"Bearer {key}", "x-api-key": key} if key else {}
    events: list[dict[str, Any]] = []
    # Try common Kaneo task endpoints safely (graceful no-op if schema differs)
    for ep in ("/api/tasks", "/api/v1/tasks", "/tasks"):
        data = _http_json(base + ep, headers=headers)
        if not isinstance(data, list):
            if isinstance(data, dict) and isinstance(data.get("tasks"), list):
                data = data["tasks"]
            else:
                continue
        for t in data[:100]:
            if not isinstance(t, dict):
                continue
            ts = _norm_ts(t.get("updatedAt") or t.get("updated_at") or t.get("createdAt"), now_ts)
            if not ts.startswith(day):
                continue
            title = str(t.get("title") or t.get("name") or "task")
            status = str(t.get("status") or t.get("column") or "updated")
            tid = str(t.get("id") or t.get("number") or "")
            events.append({
                "ts": ts,
                "source": "kaneo",
                "agent": "kaneo",
                "session_id": f"kaneo-{tid}",
                "kind": "fleet_event",
                "tool": "kaneo:card",
                "summary": f"[{status}] {title}",
                "detail": str(t.get("priority") or ""),
                "status": status,
            })
        break
    return events


def fetch_coolify(day: str, now_ts: str) -> list[dict[str, Any]]:
    # Prefer Repose connector proxy (injects credentials outside guest)
    candidates: list[tuple[str, dict[str, str]]] = [
        ("http://127.0.0.1:9228/coolify/api/v1/deployments", {}),
    ]
    env_url = os.environ.get("COOLIFY_API_URL", "").rstrip("/")
    env_tok = os.environ.get("COOLIFY_API_TOKEN", "")
    if env_url and env_tok:
        candidates.append((f"{env_url}/api/v1/deployments", {"Authorization": f"Bearer {env_tok}"}))

    events: list[dict[str, Any]] = []
    for url, headers in candidates:
        data = _http_json(url, headers=headers)
        if not isinstance(data, list):
            continue
        for dep in data[:60]:
            if not isinstance(dep, dict):
                continue
            ts = _norm_ts(dep.get("updated_at") or dep.get("created_at"), now_ts)
            if not ts.startswith(day):
                continue
            app = str(dep.get("application_name") or dep.get("application_id") or "app")
            status = str(dep.get("status") or "unknown")
            commit = str(dep.get("commit") or "")[:8]
            uuid = str(dep.get("deployment_uuid") or dep.get("id") or "")
            events.append({
                "ts": ts,
                "source": "coolify",
                "agent": "coolify",
                "session_id": uuid[:12],
                "kind": "fleet_event",
                "tool": "coolify:deploy",
                "summary": f"{app} deploy -> {status}" + (f" ({commit})" if commit else ""),
                "detail": str(dep.get("commit_message") or "")[:200],
                "status": status,
            })
        break
    return events


def fetch_workers(day: str, now_ts: str, workers: list[str], fetch_git: bool, founder_host: str) -> list[dict[str, Any]]:
    if not shutil.which("repose"):
        return []
    # Never sweep unrelated Repose projects unless explicit --workers or FOUNDER_HOST is configured
    if not workers and not founder_host:
        return []
    events: list[dict[str, Any]] = []
    if not workers:
        proc = subprocess.run(["repose", "ls", "--json"], capture_output=True, text=True, timeout=10, check=False)
        if proc.returncode == 0:
            try:
                items = json.loads(proc.stdout)
                if isinstance(items, list):
                    for item in items:
                        if not isinstance(item, dict):
                            continue
                        name = str(item.get("slug") or item.get("name") or "")
                        state = str(item.get("state") or item.get("status") or "")
                        host = str(item.get("host") or item.get("host_name") or item.get("host_id") or "")
                        if founder_host and host and founder_host.lower() not in host.lower():
                            continue
                        if name and "founder" not in name.lower():
                            workers.append(name)
                            events.append({
                                "ts": now_ts,
                                "source": f"worker:{name}",
                                "agent": f"worker:{name}",
                                "session_id": name,
                                "kind": "fleet_event",
                                "tool": "repose:worker",
                                "summary": f"Worker {name} state={state}",
                                "detail": "",
                                "status": state or "ok",
                            })
            except ValueError:
                pass
    if fetch_git:
        for w in workers[:8]:
            proc = subprocess.run(
                [
                    "repose",
                    "exec",
                    w,
                    "--",
                    "git",
                    "log",
                    f"--since={day} 00:00:00Z",
                    f"--until={day} 23:59:59Z",
                    "--pretty=format:%cI\t%h\t%s",
                    "-n",
                    "25",
                ],
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
            if proc.returncode != 0:
                continue
            for ln in proc.stdout.splitlines():
                parts = ln.split("\t", 2)
                if len(parts) != 3:
                    continue
                cts, sha, subj = parts
                events.append({
                    "ts": _norm_ts(cts, now_ts),
                    "source": f"worker:{w}",
                    "agent": f"worker:{w}",
                    "session_id": sha,
                    "kind": "command",
                    "tool": "git:commit",
                    "summary": f"[{w}] {sha} {subj}",
                    "detail": "",
                    "status": "ok",
                })
    return events


def main() -> int:
    ap = argparse.ArgumentParser(description="Ingest Kaneo, Coolify, and Worker VM timeline events.")
    ap.add_argument("--date", default=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"))
    ap.add_argument("--workers", default="", help="Comma-separated worker project slugs")
    ap.add_argument("--founder-host", default=os.environ.get("FOUNDER_HOST", ""), help="Filter repose ls to this host")
    ap.add_argument("--fetch-worker-git", action="store_true", help="Also query read-only git log --oneline on workers")
    ap.add_argument("--ingest-file", type=Path, help="Optional extra JSONL file of fleet events to merge")
    ap.add_argument("--out-dir", type=Path, help="Output directory (default: captures/fleet)")
    ap.add_argument("--secrets-dir", default=str(secret_scrub.DEFAULT_SECRETS_DIR))
    ap.add_argument("--no-secrets-dir", action="store_true")
    args = ap.parse_args()

    root = Path(__file__).resolve().parents[2]
    out_dir = args.out_dir or (root / "captures" / "fleet")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{args.date}.jsonl"

    scrubber = secret_scrub.SecretScrubber(None if args.no_secrets_dir else Path(args.secrets_dir))
    now_ts = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    existing: list[dict[str, Any]] = []
    seen: set[str] = set()
    if out_file.exists():
        for ln in out_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            if not ln.strip():
                continue
            try:
                row = json.loads(ln)
                if row.get("id"):
                    seen.add(row["id"])
                existing.append(row)
            except json.JSONDecodeError:
                continue

    raw_events: list[dict[str, Any]] = []
    raw_events.extend(fetch_kaneo(args.date, now_ts))
    raw_events.extend(fetch_coolify(args.date, now_ts))
    worker_list = [w.strip() for w in args.workers.split(",") if w.strip()]
    raw_events.extend(fetch_workers(args.date, now_ts, worker_list, args.fetch_worker_git, args.founder_host))

    if args.ingest_file and args.ingest_file.is_file():
        for ln in args.ingest_file.read_text(encoding="utf-8", errors="replace").splitlines():
            if ln.strip():
                try:
                    raw_events.append(json.loads(ln))
                except json.JSONDecodeError:
                    pass

    added = 0
    for ev in raw_events:
        clean = scrubber.scrub_obj(ev)
        eid = _event_id(clean)
        if eid in seen:
            continue
        seen.add(eid)
        clean["id"] = eid
        existing.append(clean)
        added += 1

    existing.sort(key=lambda r: (str(r.get("ts", "")), str(r.get("id", ""))))
    tmp = out_file.with_suffix(".jsonl.tmp")
    with tmp.open("w", encoding="utf-8") as fh:
        for row in existing:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    os.replace(tmp, out_file)

    print(json.dumps({"file": str(out_file), "date": args.date, "added": added, "total": len(existing)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
