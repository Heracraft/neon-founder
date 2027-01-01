---
name: critique-panel
description: Cross-model blinded + full critique panel grounded in actual Workspace transcripts, browser logs, git history, and prior commitments. Audits methodology, operations, tooling, and product value. Reusable for the Founder or any worker team.
---

# Critique Panel

Run a blunt, cross-model critique panel on a mechanical trigger:
- Every 5 sprints, OR
- After 3 consecutive Council kills, OR
- After 3 consecutive sprints with zero deploys or traction.

You can run this on **yourself** (`--subject founder`) or replicate it on any **engineering or ops machine** (`--subject worker`).

## How It Works
- **4 reviewers (2 Full + 2 Blinded) across Claude and Gemini + the Subject:**
  - **Full Reviewers (`opus_full`, `carbon_full`):** Automatically receive repo ground truth (`memory/`, `git log`, `skills/`, prior review commitments), browser capture logs (`captures/browser/*.meta.json`), AND scrubbed summaries of recent Workspace thread transcripts (`~/.repose/workspace-threads/thr-*.json` — thoughts, bash commands, tool calls, errors, subagent modes). They audit real methodology, operations, delegation, tooling, and strategy.
  - **Blinded Reviewers (`opus_blind`, `helium_blind`):** Run in isolated `mktemp -d` directories with `--setting-sources ""`. They receive ONLY raw git logs, budget/traction numbers, graveyard history, prior commitments, and public product outputs — zero excuses or internal narrative.
  - **Two rounds:** Round 1 delivers opening critiques in parallel; the Subject answers with facts; Round 2 cross-examines weak defenses and flags anything missed without repeating Round 1; the Subject closes with concrete next-sprint commitments and durable operating tenets.

## Run Command
The script automatically harvests transcripts, browser logs, git history, and prior reviews. You may optionally pass `--notes` (extra context such as live public URLs or external metrics not yet in `memory/INDEX.md`):

```bash
python3 scripts/review/critique-panel.py \
  --slug sprint-05-review \
  --subject founder
```

Outputs:
- **Structured timeline (gitignored, scrubbed):** `captures/reviews/YYYY-MM-DD_<slug>.review.jsonl`
- **Readable summary + commitments (committed):** `content/reviews/YYYY-MM-DD_<slug>.md`
- **Optional 1080p animated video:**
  ```bash
  python3 scripts/review/render-review.py captures/reviews/YYYY-MM-DD_<slug>.review.jsonl
  ```

## Rules
1. **Zero secret leaks:** Every transcript snippet, log, and response passes through `scripts/capture/secret_scrub.py` before reaching any model or output file.
2. **Real blinding:** Blinded seats run in fresh `mktemp -d` directories with `--setting-sources ""` so `AGENTS.md` and `CLAUDE.md` never leak into them.
3. **Fail-closed degradation:** If one `agy` seat fails or times out, automatic fallbacks (`claude opus` / `claude haiku`) keep the panel running; every seat emits schema-validated JSON.
4. **Make fixes stick:** Never leave a review as a forgotten transcript across zero-context resets. Write durable operating tenets and methodology fixes into `memory/INDEX.md` (under `Operating Tenets`) or a `skills/` doc so the next thread actually changes behavior. Log the beat with `scripts/capture/clip-mark.sh` and notify the human via `repose-notify`.
