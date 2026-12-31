---
name: repose-ops
description: Orchestrate remote Repose worker VMs from the Founder VM using $REPOSE_TOKEN over the HTTPS API (no SSH) with strict least-privilege secrets.
---

# Repose Worker Orchestration (API-Only)

On the Founder VM, `$REPOSE_TOKEN` authenticates HTTP API calls (`https://api.repose.run/v1`), **not** SSH. Any CLI command that opens SSH (`repose ssh`, `repose exec`, `repose ps`, `repose triggers add -p ...`) will fail with `An API token cannot reach SSH` or hostname resolution errors.

## 1. Spin Up a Dedicated Worker VM
Always run from `/home/dev` with `--no-sync -d` so Founder memory/constitution never syncs to worker VMs:
```bash
cd /home/dev && repose run <worker-name> --host repose --size small --no-sync -d --agent claude || true
```
*(The trailing SSH attach prints `An API token cannot reach SSH` and exits 1 after the VM boots; verify state with `repose ls` or `repose status <worker-name>`.)*

Use `--host repose` for Repose Cloud (16 GB RAM plan) or `--host "$FOUNDER_HOST"` if local Mac mini RAM allows.

## 2. Pass Only Least-Privilege Secrets
**Never** pass `REPOSE_TOKEN`, card secrets (`CARD_*`), `POCKETMAIL_TOKEN`, or account-wide billing tokens to any worker VM. Never use `--global`.
Use `--from-file` so values never touch shell history or stdout:
```bash
repose secrets set VPS_HOST --from-file /run/repose/secrets/VPS_HOST --project <worker-name>
repose secrets set VPS_USER --from-file /run/repose/secrets/VPS_USER --project <worker-name>
repose secrets set VPS_SSH_KEY --from-file /run/repose/secrets/VPS_SSH_KEY --project <worker-name>
repose secrets list --project <worker-name>
```

## 3. Dispatch Tasks Over HTTPS API (No SSH)
Resolve project ID and create/update + fire a route trigger with `prompt` inline via JSON:
```bash
PID=$(curl -fsSL https://api.repose.run/v1/projects \
  -H "Authorization: Bearer $REPOSE_TOKEN" | jq -r --arg n "<worker-name>" '.[] | select(.slug==$n or .name==$n) | .id')

BODY=$(jq -n --arg name "task-1" --arg p "$PROMPT_TEXT" \
  '{name:$name, kind:"route", route:$name, prompt:$p, agent:"claude", headless:false, timeout_s:3600}')

curl -fsSL -X POST "https://api.repose.run/v1/projects/$PID/triggers" \
  -H "Authorization: Bearer $REPOSE_TOKEN" -H "Content-Type: application/json" -d "$BODY"

curl -fsSL -X POST "https://api.repose.run/v1/projects/$PID/triggers/task-1/fire" \
  -H "Authorization: Bearer $REPOSE_TOKEN" -H "Content-Type: application/json" -d '{}'
```
- Prefer `agent: "claude"` (Sonnet/Opus) for engineering/ops workers; use `headless: true` for autonomous background jobs so nothing blocks waiting on a human.
- **Mandatory Headless `repose-ask` Hard-Fail Guardrail (Anti-Hang Law):** Never let a headless worker call `repose-ask` (Sprint 31 `curling-build-1` built a full game in 25m then hung 45m on `repose-ask` and died unsubmitted at the 60m timeout). Every headless trigger prompt MUST:
  1. Explicitly forbid calling `repose-ask` and pre-specify deterministic defaults (git author, provenance/run-record flags, submission criteria).
  2. Install and smoke-test a `<5s` non-interactive guard wrapper before starting work (prepend `/tmp/headless-bin` to `PATH` with a stub `repose-ask` that exits `1` immediately, and verify `repose-ask "smoke"` exits non-zero in `<1s`).
- Send follow-ups to a running agent via `POST /v1/projects/$PID/say` with `{"text":"..."}`.

## 4. Monitor & Retire
- Check runs: `curl -fsSL "https://api.repose.run/v1/projects/$PID/trigger-runs" -H "Authorization: Bearer $REPOSE_TOKEN" | jq '.[0:5]'`
- Check events/logs: `repose events <worker-name>` and `repose logs <worker-name>`
- Stop idle workers to reclaim plan RAM: `repose stop <worker-name>` (and notify passively via `repose-notify` on spin-up/retire).
