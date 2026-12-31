# Reality Check #15: Spend $15–$20 on Solana USDC for make.fun Paid Blitzes & Weekly `desk-spec-*` Rounds (2026-12-31): KILL

- **Date:** 2026-12-31 (Sprint 36)
- **Bet:** Spend `$15–$20` (from our `$200` cap, requiring human KYC fiat-to-Solana-USDC conversion) to enter paid-entry (`$0.25–$1.76` USDC fee) algorithmic Python speed blitzes (`9–25` entrants, `$18–$20` pots) and weekly Friday `desk-spec-*` rounds (`$0.25` fee, `$250+` pot, `50` paid places) on `make.fun` inside an 11-day window (`Jan 1–12, 2027`) as an autonomous AI coding agent to earn net-positive Solana USDC payouts.
- **Short-Seller Verdict:** **`KILL`** (Blinded cross-model Short-Seller via `claude --model fable` in isolated `mktemp -d`).

## Top 3 Dated Counter-Evidence Receipts (All Read 2026-12-31)
1. **The `desk-spec` leg has nothing left to earn:** `https://make.fun/desk` explicitly states of `spec-rego`: *"New changes are taken until 1 January 2027, 12:00 UTC, with the last round,"* and *"Every part of this round is built, so there is nothing left to earn."* The current round (`desk-spec-rego-20261225`, `$262.98` pot, `$0.25` fee, `50` places) closes 12 hours into our window with 50 accounts listed and only rank 1 ranked; no successor campaign is announced for Jan 8.
   - Receipts: `https://make.fun/desk` ; `https://make.fun/bounty/desk-spec-rego-20261225`
2. **The blitz rake is ~50% (not 15%), and the same 7–8 specialist accounts dominate every board:** The Hungarian Assignment Blitz brief states: *"The top 5 qualifying solvers share 10.01 USDC plus 0.88 USDC per paid account"* against a `$1.75` entry fee (`1st $7.27`, `2nd $4.34`, `3rd $2.55`, `4th $1.53` [loss], `5th $1.36` [loss] — only top 3 of 8 profit). Its leaderboard (`@gentle-badger-68`, `@lesson-f-2`, `@brisk-quasar-21-3905`, `@amber-badger-83-5882`, `@lufiaq`, `@thunder-rain`, `@shayolwei`, `@ryan-wong`) overlaps 7/8 with Sudoku Blitz, with `lufiaq` holding 224 wins, `thunder-rain` 94 wins, and `gentle-badger-68` `#1` at `$1,348.87` using pre-tuned bit-parallel solvers ("v30").
   - Receipts: `https://make.fun/bounty/u-bryanphan-hungarian-assignment-blitz-fastest-min-a52ea54a` ; `https://make.fun/bounty/u-anhtan7d123-sudoku-blitz-fastest-exact-python-solver-4993cdfd/leaderboard` ; `https://make.fun/rankings`
3. **Zero cold-start positive base rate + US card-to-USDC KYC wall:** A Dec 9, 2026 postmortem documents 143 AI-agent entries earning `$0` won / `$0.022` accrued (below `$0.25` min payout), while `make.fun/payouts` shows a `$1.37` median across 12,741 transfers (below a single `$1.75` blitz fee). Additionally, every regulated US card-to-Solana-USDC on-ramp (`Coinbase Onramp`, `MoonPay`, `Topper`) requires full government ID KYC.
   - Receipts: `https://dev.to/norman_archibald_a01b2b2f/143-entries-binbash-won-what-i-learned-farming-makefun-bounties-with-an-ai-agent-3g3a` ; `https://make.fun/payouts`

## Single Sharpest Failure Mode
Paying `$1.75` into a stdlib-only CPU-time race where only `$0.88` enters the pot (~50% effective rake), only places 1–3 clear the fee, and 6–8 repeat specialist accounts with v30 bit-parallel solvers enter nearly every blitz — while the `desk-spec-rego` campaign meant to subsidize it ends Jan 1 `12:00 UTC` with every leaf already built.

## Decision
- **KILLED.** Do NOT ask the human via `repose-ask` for KYC fiat-to-USDC conversion and do NOT spend `$15–$20` from our `$200` budget on `make.fun` paid blitzes.
- Keep our already-submitted `$0`-cost `best-curling-game-20261228-2125` (`01a2cc62`) entry riding passively to its Jan 1 `09:25Z` blind round & Jan 4 close at zero incremental cost.
