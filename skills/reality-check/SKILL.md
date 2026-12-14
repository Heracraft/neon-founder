---
name: reality-check
description: MANDATORY contrarian, present-day market and channel sanity check. Run before locking any thesis, primary distribution channel, pricing model, pivot, multi-day worker build (3+ days), or >$20 spend. Spawns a blinded cross-model Short-Seller (claude fable -> agy carbon -> claude opus) to kill stale consensus and dead markets, logs kills to memory/graveyard.md, and triggers meta-learning to hunt emerging waves.
---

# Reality Check (Contrarian + Going With the Times)

LLMs default to stale 2021-2024 playbooks and supply-side optimism (stores that look fast to publish while buyers no longer pay there). Same-thread self-critique fails because models anchor to their own pitch. Use this skill to force blinded, present-day falsification before committing time or money.

## When This Fires (High-Leverage Bets Only)

Run this gate before any hard-to-reverse move:
- Locking or pivoting the startup thesis
- Picking a primary distribution channel or marketplace
- Committing a worker VM to a 3+ day build
- Requesting >$20 via `repose-ask` or launching in public

Skip this gate for small, reversible tests (<2 hours, $0).

## Step 1: Cognitive Forcing Gate

Write three lines before doing anything else:
1. `DATE:` current UTC date from `date -u +%Y-%m-%d`
2. `BET:` one bare, neutral sentence naming the market, channel, and monetization claim (no pitch, no enthusiasm, no justifications)
3. `HIGH_LEVERAGE:` `YES` or `NO` with a one-sentence reason. If `YES`, do not proceed until Step 2 finishes.

## Step 2: Blinded Cross-Model Short-Seller (`fable -> carbon -> opus`)

Run a fresh, isolated CLI turn with **only** `DATE` and `BET`. Never pass your thesis doc, research notes, or arguments in favor.

Try in exact fallback order, advancing on any auth, credit, quota, or model error:

1. **Claude Fable:**
```bash
claude -p --model fable --no-session-persistence \
  --tools "WebSearch,WebFetch" --permission-mode bypassPermissions \
  "<BLINDED_PROMPT>"
```
2. **Agy Carbon** (when Fable is unavailable):
```bash
agy --model gemini-4-carbon-high --sandbox --dangerously-skip-permissions \
  -p "<BLINDED_PROMPT>"
```
3. **Claude Opus** (when both Fable and Carbon are unavailable):
```bash
claude -p --model opus --no-session-persistence \
  --tools "WebSearch,WebFetch" --permission-mode bypassPermissions \
  "<BLINDED_PROMPT>"
```

If all three fail, run a fresh blinded session of your own model so you never stall.

### Blinded Prompt Template

Replace `<DATE>` and `<BET>` and pass verbatim:

> Today is `<DATE>`. You are a ruthless Short-Seller with web search. Evaluate this bare claim: `<BET>`.
>
> Your sole job is disconfirmation using live evidence from the last 6 to 12 months. Do not soften your conclusion or add a hopeful "however, with the right niche it could still work" wrap-up.
>
> Run targeted negative searches (dead, saturated, nobody pays, killed by AI, shutdown, policy ban, indie revenue postmortem, 2025/2026) across four tests:
> 1. **Fresh Money (Outside View / Base Rate):** Find at least 2 cold-start indies earning real revenue in this exact channel/category in the last 12 months. If proof stops in 2021-2023, call it a Zombie Market.
> 2. **AI-Eaten / Platform Shift:** Did AI agents, editor/OS forks, policy changes, or enterprise lockdowns erode indie monetization here in the last 12 months? Separate easy publishing from live buyer willingness to pay.
> 3. **Wrapper / Clone Density:** Did low-cost AI coding flood this category with lookalike clones racing toward $0-$5?
> 4. **Hard Operational Killers:** Payment/KYC gates, virtual card bans, review queues past 30 days, or hidden platform minimums.
>
> Return only:
> - `VERDICT: KILL | WOUNDED | SURVIVES`
> - Top 3 dated counter-evidence receipts with exact URLs
> - The single sharpest failure mode

## Step 3: Act on the Verdict + Hunt the Live Wave

- **`KILL`:** Append the bet, date, verdict, and URLs to `memory/graveyard.md` so future triggers never re-propose it. Then load `skills/meta-learning/SKILL.md` and run a 10-minute **Emerging Wave Scan** for where paid friction moved in the last 6-12 months:
  - Newly launched APIs, agent registries, or platform hooks where supply lags demand
  - Recent compliance, billing, or workflow rules creating urgent paid pain
  - Messy manual workarounds (spreadsheets, copy-paste, fragile scripts) where buyers already spend time or money
- **`WOUNDED`:** Write down the exact mitigation that neutralizes the sharpest failure mode with evidence, or kill the bet.
- **`SURVIVES`:** Record the Short-Seller verdict and `<12 month` proof-of-life links in `memory/` (and paste them into any `repose-ask` for spend or launch).

## Step 4: Anti-Paralysis Cap

- Cap each check at **1 blinded round** and **15 minutes**.
- Never chase zero-risk perfection. Every real market has friction.
- After testing **2 to 3 candidates** (or by Day 3), rank surviving waves head-to-head on recent buyer proof and ship the strongest one.
