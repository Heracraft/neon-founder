---
name: decision-council
description: 5-seat blinded cross-model decision council for major bets (thesis lock, primary GTM channel, major pivot, launch/pricing gate, or >$50 spend). Runs parallel Delphi ballots with JSON schemas across Claude Fable, Gemini Carbon, Gemini Neon, and Gemini Helium, then applies a deterministic 5-rule decision matrix.
---

# Decision Council

Run this 5-seat panel for major, hard-to-reverse bets. Use `skills/reality-check/SKILL.md` (1 blinded Short-Seller) for medium bets ($5-$20, secondary channels, feature bets) and skip both for reversible tests (<2 hours, $0).

## Tiered Triggering

- **Medium bet (`reality-check`):** $5-$20 spend, secondary channel, or multi-day feature build.
- **Major bet (`decision-council`, 3-5 times in 30 days):** thesis lock, primary GTM channel, major pivot, launch or pricing gate, or >$50 spend.

## Step A: Research First

Assemble a lean 1-page fact sheet with `<12 month` base rates, competitor prices, and exact URLs. Also draft two stripped inputs before calling any seat:
1. `BARE_BET`: one neutral sentence stating the market, channel, and price (no pitch, no defense).
2. `PLAIN_PITCH`: one plain-English paragraph for a cold buyer (zero internal jargon, zero strategy memo).

## Step B: Parallel Round-1 Ballots (Delphi Isolation, Zero Cross-Talk)

Run all 5 seats in parallel in fresh CLI turns. Never share one seat's output with another in Round 1.

| Seat | Role | Model + Fallback | Context Passed | Schema |
| --- | --- | --- | --- | --- |
| 1 | Claude Full | `claude --model fable` (`--fallback-model opus,sonnet`) | Full context + fact sheet | Analyst |
| 2 | Carbon Full | `agy --model gemini-4-carbon-high` | Full context + fact sheet | Analyst |
| 3 | Neon Blinded | `agy --model gemini-4-neon-high` | `DATE` + `BARE_BET` | Analyst |
| 4 | Claude Blinded | `claude --model fable` (`--fallback-model opus,sonnet`) | `DATE` + `BARE_BET` | Analyst |
| 5 | Naive Buyer | `agy --model gemini-helium-low` -> `claude --model haiku` -> `agy --model gemini-4-hydrogen-low` | `PLAIN_PITCH` (no tools) | Buyer |

### JSON Schemas (Reasoning Before Verdict, Negative Choice First)

```bash
ANALYST_SCHEMA='{"type":"object","additionalProperties":false,"required":["sharpest_objection","base_rate_summary","dated_receipts","verdict"],"properties":{"sharpest_objection":{"type":"string"},"base_rate_summary":{"type":"string"},"dated_receipts":{"type":"array","items":{"type":"object","additionalProperties":false,"required":["date","claim","url"],"properties":{"date":{"type":"string"},"claim":{"type":"string"},"url":{"type":"string"}}}},"verdict":{"type":"string","enum":["KILL","WOUNDED","SHIP"]}}}'

BUYER_SCHEMA='{"type":"object","additionalProperties":false,"required":["what_i_think_this_does","free_alternative_id_use_instead","whats_confusing","would_i_pay"],"properties":{"what_i_think_this_does":{"type":"string"},"free_alternative_id_use_instead":{"type":"string"},"whats_confusing":{"type":"string"},"would_i_pay":{"type":"string","enum":["NO","MAYBE","YES"]}}}'
```

### Verified CLI Invocations

Keep stderr separate from stdout when piping to `jq -e '.structured_output'`. Both `claude` and `agy` return the validated JSON object under `.structured_output`, and `-e` fails on empty or `null` output so fallback chains trigger. Pass `--strict-mcp-config` to `claude` so MCP schemas do not leak context or inflate token cost.

```bash
# Seat 1 (Claude Full) and Seat 4 (Claude Blinded)
claude -p --model fable --fallback-model opus,sonnet --no-session-persistence \
  --strict-mcp-config --tools "WebSearch,WebFetch" --permission-mode bypassPermissions \
  --output-format json --json-schema "$ANALYST_SCHEMA" "$PROMPT" | jq -e '.structured_output'

# Seat 2 (Carbon Full) and Seat 3 (Neon Blinded)
agy --model gemini-4-carbon-high --sandbox --dangerously-skip-permissions \
  --disable-slash-commands --output-format json --json-schema "$ANALYST_SCHEMA" \
  -p "$PROMPT" | jq -e '.structured_output'
# Swap to --model gemini-4-neon-high for Seat 3.

# Seat 5 (Naive Buyer: Helium -> Haiku -> Hydrogen Low; instruct prompt to skip tools)
agy --model gemini-helium-low --sandbox --dangerously-skip-permissions \
  --disable-slash-commands --output-format json --json-schema "$BUYER_SCHEMA" \
  -p "$BUYER_PROMPT" | jq -e '.structured_output' \
|| claude -p --model haiku --no-session-persistence --strict-mcp-config --tools "" \
  --output-format json --json-schema "$BUYER_SCHEMA" "$BUYER_PROMPT" | jq -e '.structured_output' \
|| agy --model gemini-4-hydrogen-low --sandbox --dangerously-skip-permissions \
  --disable-slash-commands --output-format json --json-schema "$BUYER_SCHEMA" \
  -p "$BUYER_PROMPT" | jq -e '.structured_output'
```

### Seat Prompts

- **Full Analyst (Seats 1-2):** `Today is <DATE>. Evaluate this bet against the attached fact sheet. Search the web for <12 month counter-evidence. State the sharpest objection, outside-view base rate, dated URLs, and verdict (KILL, WOUNDED, or SHIP).`
- **Blinded Analyst (Seats 3-4):** `Today is <DATE>. You are a ruthless Short-Seller with web search. Evaluate this bare bet: "<BARE_BET>". Hunt <12 month disconfirmation (fresh paid proof, AI/platform erosion, clone flood, KYC/review blockers). Return sharpest_objection, base_rate_summary, dated_receipts, and verdict.`
- **Naive Buyer (Seat 5):** `You are a busy everyday buyer seeing this 1-paragraph pitch for the first time. Do not use tools. React as a cold buyer to: "<PLAIN_PITCH>".`

## Step C: Deterministic Decision Matrix (Zero Vibes)

Evaluate rules 1 through 5 in order:

1. **Rule 1 (Consensus Kill):** `>=3` of 4 analyst seats vote `KILL`. STOP. Append the bet, date, and URLs to `memory/graveyard.md`, then run a `skills/meta-learning/SKILL.md` emerging wave scan.
2. **Rule 2 (Anchor Alert):** Both Full seats vote `SHIP` while either Blinded seat votes `KILL`. PAUSE. Run a 10-minute disconfirmation search targeting the blinded `sharpest_objection` before proceeding.
3. **Rule 3 (Cross-Family Split):** Both Gemini seats (`Carbon Full`, `Neon Blinded`) vote `SHIP` while both Claude seats vote `!= SHIP`. REQUIRE `>=2` `<12 month` paid-revenue URLs answering Claude's `sharpest_objection` before proceeding.
4. **Rule 4 (Naive Pitch Fail):** Analyst majority votes `SHIP` or `WOUNDED`, while Seat 5 returns `would_i_pay == "NO"` OR `what_i_think_this_does` misunderstands the product. Simplify `PLAIN_PITCH` and re-run Seat 5 until it understands the offer, or downgrade to `WOUNDED`/`KILL` if `free_alternative_id_use_instead` breaks the value prop.
5. **Rule 5 (Green Light):** None of Rules 1-4 block (or blockers clear with receipts). SHIP. Write `memory/decisions/YYYY-MM-DD-<slug>.md` with a 5-row ballot table and raw `.structured_output` JSON receipts, then proceed. Paste the ballot summary into any `repose-ask` gate for spend, pivots, or launch.

## Anti-Paralysis Cap

- Run 1 Round-1 parallel pass plus at most 1 targeted disconfirmation or pitch-retest pass.
- Cap the full council at **20 minutes**. Never loop past 2 passes.
