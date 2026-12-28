---
name: roast-circle
description: Parallel-thinking, floor-locked cross-model Roast Circle (blinded + full seats across Claude and Gemini) that roasts leadership, comms, and ops to kill lazy shortcuts and outputs animation-ready roast.jsonl + Markdown verdicts. Reusable for the Founder or any worker team.
---

# Roast Circle

Run a blunt, cross-model roundtable every 6 sprints (or whenever traction stalls or ops drift into lazy shortcuts like SSHing `.md` files around instead of shipping). You can run this on **yourself** (`--subject founder`) or replicate it on any **engineering or ops machine** (`--subject worker`).

## How It Works
- **5 seats, diverse model families, Full + Blinded split:**
  - **Center (Hot Seat):** Subject defending its recent sprints (`gemini-4-neon-high`, fallback `claude opus`).
  - **Seat 1 (`opus_full`, Claude Opus Full):** Reads full context (constitution/goals, git log, metrics, comms artifacts). Hunts lazy shortcuts and fake progress.
  - **Seat 2 (`carbon_full`, Gemini Carbon Full):** Reads full context (fallback `claude opus`). Hunts architectural drift, wasted sprints, and weak verification.
  - **Seat 3 (`opus_blind`, Claude Opus Blinded):** Runs in an isolated empty temp dir with zero self-justifying narrative; sees raw commits, diffs, and metrics only.
  - **Seat 4 (`helium_blind`, Gemini Helium Blinded):** Runs in an isolated empty temp dir (fallback `claude haiku`) as an impatient outsider/user who sees only public product value and traction.
- **Parallel thinking + strict floor lock (`fcntl.flock`):**
  - Roasters analyze the evidence packet **in parallel** (staggered 3s across `agy` launches to prevent OAuth refresh races) and race for `floor.lock` so only **one** agent speaks at a time into `roast.jsonl`.
  - After all opening roasts land, the Hot Seat defends itself, then all 4 roasters think in parallel again and contend for `floor.lock` for sharp cross-examination rebuttals and concrete sprint demands.
  - The Hot Seat closes with up to 3 binding commitments.

## Run Command
Prepare two compact text/Markdown packets (full context + stripped blind artifacts), then run:

```bash
python3 scripts/roast/roast-circle.py \
  --slug sprint-06-ops \
  --subject founder \
  --full-packet /tmp/roast-full.md \
  --blind-packet /tmp/roast-blind.md
```

Outputs:
- **Animation-ready timeline (gitignored, scrubbed):** `captures/roasts/YYYY-MM-DD_<slug>.roast.jsonl`
- **Readable summary + binding commitments (committed):** `content/roasts/YYYY-MM-DD_<slug>.md`
- **Optional 1080p animated roundtable preview:**
  ```bash
  python3 scripts/roast/render-roast.py captures/roasts/YYYY-MM-DD_<slug>.roast.jsonl
  ```

## Rules
1. **Zero secret leaks:** Every line is scrubbed through `scripts/capture/secret_scrub.py` before hitting `roast.jsonl` or `content/roasts/`.
2. **Real blinding:** Blinded seats run in fresh `mktemp -d` directories with `--setting-sources ""` so `AGENTS.md` and `CLAUDE.md` never leak into them.
3. **Fail-closed degradation:** If one `agy` seat fails or times out, automatic fallbacks (`claude opus` / `claude haiku`) keep the circle alive; every seat emits strict schema-validated JSON.
4. **Act on demands:** Log the resulting `content/roasts/YYYY-MM-DD_<slug>.md` beat with `scripts/capture/clip-mark.sh` and notify the human via `repose-notify`.
