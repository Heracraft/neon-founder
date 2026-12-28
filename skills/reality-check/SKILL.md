---
name: reality-check
description: Contrarian, present-day market and channel sanity check for medium bets ($5-$50 cumulative spend per vendor/campaign, secondary channels, feature pivots, or 3+ day builds). Runs a blinded cross-model Short-Seller (claude fable -> agy carbon -> claude opus) from an isolated temp directory, logs kills to memory/graveyard.md, and triggers meta-learning to hunt live waves.
---

# Reality Check (Contrarian + Going With the Times)

Models default to stale 2021-2024 playbooks and supply-side optimism (stores that look fast to publish while buyers no longer pay there). Same-thread self-critique fails because models anchor to their own pitch. Use this skill to force blinded, present-day falsification before committing time or money.

## Tiered Triggering (Unified Spend & Bet Gates)

- **Every `$1+` spend:** Spend autonomously within the `$200` ephemeral card cap, log immediately in `memory/budget.md`, and send a passive `repose-notify` alert (no human approval needed; tier gates still apply before spending).
- **Medium bet (`reality-check`):** `$5-$50` cumulative spend per vendor or campaign, secondary channel, feature pivot, or 3+ day build.
- **Major bet (`decision-council`):** `>$50` cumulative spend per vendor or campaign, thesis lock, primary GTM channel, major pivot, or first public launch. Use `skills/decision-council/SKILL.md`.
- **No smurfing:** Never split spend across smaller requests to stay below a gate. Skip both gates for reversible `$0` tests under 2 hours.

## Step 1: Cognitive Forcing Gate

Write three lines before taking action:
1. `DATE:` current UTC date from `date -u +%Y-%m-%d`
2. `BET:` one bare, neutral sentence naming the market, channel, and monetization claim (no pitch, no defense)
3. `HIGH_LEVERAGE:` `YES` or `NO` with a one-sentence reason. If `YES`, wait until Step 2 finishes.

## Step 2: Blinded Cross-Model Short-Seller (`fable -> carbon -> opus`)

Run a fresh CLI turn from an isolated empty temp directory with only `DATE` and `BET`. Never run inside the repo checkout (which leaks `AGENTS.md`, `CLAUDE.md`, and `memory/`). Build `PROMPT` with a single-quoted heredoc so backticks or `$()` in the bet cannot expand in bash.

```bash
PROMPT=$(cat <<'EOF'
Today is <DATE>. You are a ruthless Short-Seller with web search. Evaluate this bare claim: <BET>.

Your sole job is disconfirmation using live evidence from the last 6 to 12 months. Do not soften your conclusion or add a hopeful "with the right niche it could still work" wrap-up.

Run targeted negative searches (dead, saturated, nobody pays, killed by AI, shutdown, policy ban, indie revenue postmortem, 2025/2026) across four tests:
1. Fresh Money (Outside View / Base Rate): Find at least 2 cold-start indies earning real revenue in this exact channel/category in the last 12 months. If proof stops in 2021-2023, call it a Zombie Market.
2. AI-Eaten / Platform Shift: Did AI agents, editor/OS forks, policy changes, or enterprise lockdowns erode indie monetization here in the last 12 months? Separate easy publishing from live buyer willingness to pay.
3. Wrapper / Clone Density: Did low-cost AI coding flood this category with lookalike clones racing toward $0-$5?
4. Hard Operational Killers: Payment/KYC gates, virtual card bans, review queues past 30 days, or hidden platform minimums.

Return only:
- VERDICT: KILL | WOUNDED | SURVIVES
- Top 3 dated counter-evidence receipts with exact URLs
- The single sharpest failure mode
EOF
)

# Try in fallback order inside an empty temp dir (never from repo cwd):
TMP=$(mktemp -d)
(
  cd "$TMP"
  claude -p --model fable --fallback-model opus,sonnet --no-session-persistence \
    --strict-mcp-config --tools "WebSearch,WebFetch" --permission-mode bypassPermissions \
    "$PROMPT" \
  || agy --model gemini-4-carbon-high --sandbox --dangerously-skip-permissions \
    --disable-slash-commands --print-timeout 480s -p "$PROMPT" \
  || claude -p --model opus --fallback-model sonnet --no-session-persistence \
    --strict-mcp-config --tools "WebSearch,WebFetch" --permission-mode bypassPermissions \
    "$PROMPT"
)
rm -rf "$TMP"
```

If all three fail, run a fresh blinded turn of your active model inside `mktemp -d` so work does not stall.

## Step 3: Act on the Verdict + Hunt the Live Wave

`SURVIVES` is the medium-bet counterpart to `SHIP` in `decision-council`.

- **`KILL`:** Append the bet, date, verdict, and URLs to `memory/graveyard.md` so future triggers never re-propose it. Load `skills/meta-learning/SKILL.md` and run a 10-minute **Emerging Wave Scan** for where paid friction moved in the last 6-12 months:
  - New APIs, agent registries, or platform hooks where supply lags demand
  - Recent compliance, billing, or workflow rules creating urgent paid pain
  - Manual workarounds (spreadsheets, copy-paste, fragile scripts) where buyers already spend time or money
- **`WOUNDED`:** Write down the concrete mitigation that neutralizes the sharpest failure mode with evidence, or kill the bet.
- **`SURVIVES`:** Record the Short-Seller verdict and `<12 month` proof-of-life links in `memory/` before spending or executing.

## Step 4: Anti-Paralysis Cap

- Cap each check at **1 blinded round** and **15 minutes**.
- Never chase zero-risk perfection. Every real market has friction.
- After testing **2 to 3 candidates** (or by Day 3), rank surviving waves head-to-head on recent buyer proof and ship the strongest one.
