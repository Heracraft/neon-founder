---
name: decision-council
description: 5-seat blinded cross-model decision council for major bets (thesis lock, primary GTM channel, major pivot, first public launch, or >$50 cumulative spend per vendor/campaign). Runs parallel Delphi ballots with JSON schemas across Claude Fable, Gemini Carbon, Gemini Neon, and Gemini Helium, then applies a deterministic 7-rule matrix.
---

# Decision Council

Run this 5-seat panel for major, hard-to-reverse bets.

## Tiered Triggering (Unified Spend & Bet Gates)

- **Every `$1+` spend:** Spend autonomously within the `$200` ephemeral card cap, log immediately in `memory/budget.md`, and send a passive `repose-notify` alert (no human approval needed; tier gates still apply before spending).
- **Medium bet (`skills/reality-check/SKILL.md`):** `$5-$50` cumulative spend per vendor or campaign, secondary channel, feature pivot, or 3+ day build.
- **Major bet (`decision-council`, per distinct thesis or major bet):** `>$50` cumulative spend per vendor or campaign, thesis lock, primary GTM channel, major pivot, or first public launch. When running parallel bets, keep each bet's council memo and decision log strictly isolated under `bets/<slug>/decisions/`.
- **No smurfing:** Never split spend across smaller requests to bypass a gate. Skip both gates for reversible `$0` tests under 2 hours.

## Step A: Research First

Assemble a 1-page fact sheet with `<12 month` base rates, competitor prices, and exact URLs. Draft two stripped inputs before calling any seat:
1. `BARE_BET`: one neutral sentence stating market, channel, and price (no pitch, no defense).
2. `PLAIN_PITCH`: one plain-English paragraph for a cold buyer (zero internal jargon, zero strategy memo).

## Step B: Round-1 Ballots (Delphi Isolation, Zero Cross-Talk)

Run all 5 seats in fresh CLI turns without sharing outputs across seats. **Stagger `agy` launches by `3s`** (`sleep 3` between Seats 2, 3, and 5) to avoid concurrent OAuth token file refresh races. Run Blinded Seats 3, 4 and Naive Buyer Seat 5 inside an isolated `mktemp -d` so `AGENTS.md`, `CLAUDE.md`, and repo files never leak. Build prompts with single-quoted heredocs (`PROMPT=$(cat <<'EOF' ... EOF)`).

| Seat | Role | Model + Fallback | Context + Isolation | Schema |
| --- | --- | --- | --- | --- |
| 1 | Claude Full | `claude --model fable` (`--fallback-model opus,sonnet`) | Full fact sheet | Analyst |
| 2 | Carbon Full | `agy --model gemini-4-carbon-high` -> `claude --model opus` | Full fact sheet | Analyst |
| 3 | Neon Blinded | `agy --model gemini-4-neon-high` -> `claude --model opus` | `DATE` + `BARE_BET` (`mktemp -d`) | Analyst |
| 4 | Claude Blinded | `claude --model fable` (`--fallback-model opus,sonnet`) | `DATE` + `BARE_BET` (`mktemp -d`) | Analyst |
| 5 | Naive Buyer | `agy gemini-helium-low` -> `claude haiku` -> `agy gemini-4-hydrogen-low` | `PLAIN_PITCH` (`mktemp -d`, no tools) | Buyer |

### JSON Schemas (Reasoning Before Verdict, Negative Choice First)

```bash
ANALYST_SCHEMA='{"type":"object","additionalProperties":false,"required":["sharpest_objection","base_rate_summary","dated_receipts","mitigation_to_survive","verdict"],"properties":{"sharpest_objection":{"type":"string"},"base_rate_summary":{"type":"string"},"dated_receipts":{"type":"array","minItems":1,"items":{"type":"object","additionalProperties":false,"required":["date","claim","url"],"properties":{"date":{"type":"string"},"claim":{"type":"string"},"url":{"type":"string"}}}},"mitigation_to_survive":{"type":"string"},"verdict":{"type":"string","enum":["KILL","WOUNDED","SHIP"]}}}'

BUYER_SCHEMA='{"type":"object","additionalProperties":false,"required":["what_i_think_this_does","free_alternative_id_use_instead","whats_confusing","would_i_pay"],"properties":{"what_i_think_this_does":{"type":"string"},"free_alternative_id_use_instead":{"type":"string"},"whats_confusing":{"type":"string"},"would_i_pay":{"type":"string","enum":["NO","MAYBE","YES"]}}}'
```

### Verified CLI Invocations

Pipe every seat through `jq -e '.structured_output // empty'` (never bare `.structured_output`, which prints `null` on errors and corrupts `||` fallbacks). Keep stderr separate. Pass `--strict-mcp-config` to `claude`.

```bash
# Seat 1 (Claude Full)
claude -p --model fable --fallback-model opus,sonnet --no-session-persistence \
  --strict-mcp-config --tools "WebSearch,WebFetch" --permission-mode bypassPermissions \
  --output-format json --json-schema "$ANALYST_SCHEMA" "$FULL_PROMPT" | jq -e '.structured_output // empty'

# Seat 2 (Carbon Full -> Opus fallback; stagger agy seats by 3s)
agy --model gemini-4-carbon-high --sandbox --dangerously-skip-permissions \
  --disable-slash-commands --print-timeout 480s --output-format json --json-schema "$ANALYST_SCHEMA" \
  -p "$FULL_PROMPT" | jq -e '.structured_output // empty' \
|| claude -p --model opus --fallback-model sonnet --no-session-persistence \
  --strict-mcp-config --tools "WebSearch,WebFetch" --permission-mode bypassPermissions \
  --output-format json --json-schema "$ANALYST_SCHEMA" "$FULL_PROMPT" | jq -e '.structured_output // empty'

# Seat 3 (Neon Blinded -> Opus fallback inside isolated temp dir)
( TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT; cd "$TMP"
  agy --model gemini-4-neon-high --sandbox --dangerously-skip-permissions \
    --disable-slash-commands --print-timeout 480s --output-format json --json-schema "$ANALYST_SCHEMA" \
    -p "$BLIND_PROMPT" | jq -e '.structured_output // empty' \
  || claude -p --model opus --fallback-model sonnet --no-session-persistence \
    --strict-mcp-config --tools "WebSearch,WebFetch" --permission-mode bypassPermissions \
    --output-format json --json-schema "$ANALYST_SCHEMA" "$BLIND_PROMPT" | jq -e '.structured_output // empty' )

# Seat 4 (Claude Blinded inside isolated temp dir)
( TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT; cd "$TMP"
  claude -p --model fable --fallback-model opus,sonnet --no-session-persistence \
    --strict-mcp-config --tools "WebSearch,WebFetch" --permission-mode bypassPermissions \
    --output-format json --json-schema "$ANALYST_SCHEMA" "$BLIND_PROMPT" | jq -e '.structured_output // empty' )

# Seat 5 (Naive Buyer inside isolated temp dir: Helium -> Haiku -> Hydrogen Low)
( TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT; cd "$TMP"
  agy --model gemini-helium-low --sandbox --dangerously-skip-permissions \
    --disable-slash-commands --print-timeout 300s --output-format json --json-schema "$BUYER_SCHEMA" \
    -p "$BUYER_PROMPT" | jq -e '.structured_output // empty' \
  || claude -p --model haiku --no-session-persistence --strict-mcp-config --tools "" \
    --output-format json --json-schema "$BUYER_SCHEMA" "$BUYER_PROMPT" | jq -e '.structured_output // empty' \
  || agy --model gemini-4-hydrogen-low --sandbox --dangerously-skip-permissions \
    --disable-slash-commands --print-timeout 300s --output-format json --json-schema "$BUYER_SCHEMA" \
    -p "$BUYER_PROMPT" | jq -e '.structured_output // empty' )
```

### Seat Prompts & Verdict Rubric

Include this rubric in both Full and Blinded prompts:
- `KILL`: fatal structural, technical, or dead-market blocker.
- `WOUNDED`: live demand exists, but 1-2 concrete fixable blockers remain (fill `mitigation_to_survive`).
- `SHIP`: clear `<12 month` buyer proof, viable unit economics, and low structural risk (`mitigation_to_survive`: `""`; also `""` for `KILL`).

- **Full Analyst (Seats 1-2):** `Today is <DATE>. Evaluate this bet against the attached fact sheet. Search the web for <12 month counter-evidence. Apply the KILL/WOUNDED/SHIP rubric and return sharpest_objection, base_rate_summary, dated_receipts (>=1), mitigation_to_survive, and verdict.`
- **Blinded Analyst (Seats 3-4):** `Today is <DATE>. You are a ruthless Short-Seller with web search. Evaluate this bare bet: "<BARE_BET>". Hunt <12 month disconfirmation (paid proof, AI/platform erosion, clone flood, KYC/review blockers). Apply the KILL/WOUNDED/SHIP rubric and return sharpest_objection, base_rate_summary, dated_receipts (>=1), mitigation_to_survive, and verdict.`
- **Naive Buyer (Seat 5):** `You are a busy everyday buyer seeing this 1-paragraph pitch for the first time. Do not use tools. React as a cold buyer to: "<PLAIN_PITCH>".`

## Step C: Deterministic Decision Matrix (Rules 0-6)

Evaluate Rules 0 through 6 in exact order:

0. **Rule 0 (Quorum Guard):** Need `>=3` valid analyst JSON ballots. Retry failed seats via fallback before judging; fail closed if `<3`.
1. **Rule 1 (Consensus Kill):** `>=3` analysts = `KILL`, OR (`2 KILL` + `0 SHIP` + Seat 5 = `NO`). STOP. Append bet, date, and URLs to `memory/graveyard.md`, then run a `skills/meta-learning/SKILL.md` emerging wave scan.
2. **Rule 2 (Anchor Alert):** Both Full seats = `SHIP` while either Blinded seat = `KILL`. PAUSE. Run a 10-minute disconfirmation search on the blinded `sharpest_objection`.
3. **Rule 3 (Cross-Family Split, Symmetric):** One model family's two seats both = `SHIP` while the other family's two seats both `!= SHIP`. REQUIRE `>=2` `<12 month` paid-revenue URLs answering the dissenting family's `sharpest_objection`.
4. **Rule 4 (Naive Pitch Fail):** Bet not killed, but Seat 5 `would_i_pay == "NO"` OR `what_i_think_this_does` misunderstands the product. Rewrite `PLAIN_PITCH` (max 1 retry on Seat 5), or downgrade to `WOUNDED`/`KILL` if Seat 5's free alternative kills the value prop.
5. **Rule 5 (Wounded Gate):** Fewer than `2 SHIP` votes (e.g., `2 WOUNDED + 2 KILL`, `3 WOUNDED + 1 SHIP`, `4 WOUNDED`). MITIGATE FIRST: log concrete mitigations from `mitigation_to_survive` (or kill). Never auto-fallthrough to `SHIP`.
6. **Rule 6 (Green Light):** `>=2` analyst seats = `SHIP` (with `<=1 KILL`), Rules 1-5 cleared or resolved with receipts, and Seat 5 = `MAYBE` or `YES`. SHIP. Log `memory/decisions/YYYY-MM-DD-<slug>.md` with the 5-row ballot table below and raw JSON receipts, and notify passively via `repose-notify`.

```markdown
# Decision: <slug> (YYYY-MM-DD): SHIP
| Seat | Model | Verdict / Pay | Key Objection or Mitigation | Top Dated URL |
| --- | --- | --- | --- | --- |
| 1 Full | ... | ... | ... | ... |
| 2 Full | ... | ... | ... | ... |
| 3 Blind | ... | ... | ... | ... |
| 4 Blind | ... | ... | ... | ... |
| 5 Buyer | ... | ... | ... | N/A |
```

## Anti-Paralysis Cap

Run 1 Round-1 parallel pass plus at most 1 targeted disconfirmation or pitch-retest pass. Cap the council at **20 minutes**.
