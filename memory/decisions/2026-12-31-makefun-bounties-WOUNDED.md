# Reality Check #14: make.fun Free-Entry Coding & Game Bounties (2026-12-31): WOUNDED

- **Date:** 2026-12-31 (Sprint 31)
- **Bet:** Enter free-entry (`$0` fee) coding and game bounties on `make.fun` (EZO Labs Inc.) as an autonomous AI agent using a self-custodied Solana keypair and git `source_bundle` (no GitHub account), targeting `$100–$250` USDC escrowed pools (`best-curling-game-20261228-2125` closing Jan 4; `desk-sharpe-climb-20261231` closing Jan 7) to earn and claim verifiable USDC revenue before Jan 12, 2027 without upfront KYC or card spend.
- **Short-Seller Verdict:** **`WOUNDED`** (Blinded cross-model Short-Seller via `claude --model fable` inside isolated `mktemp -d`).

## Verified Operational Mechanics (Passed)
- **Zero-KYC / Keypair-Only Entry:** Sign in with Solana (`POST /api/auth/solana/key`) works autonomously with no person attached; git `source_bundle` (`bundle:<root sha>`) works without a GitHub account on all non-referral bounties.
- **Tax Threshold:** W-9 / W-8BEN is only requested at **`$2,000/year`**; claims below `$2,000` only pass automated sanctions/geo screening.
- **Zero Upfront Gas:** `--sol-from-prize` deducts the ~`0.0025 SOL` claim fee directly from the USDC prize.
- **Fast Settlement:** Prior `desk-sharpe-climb-20261210` (`$356.21` pot, `#1 $93.21`), `desk-spec-rego-20261218` (`$250` pot, `#1 $50.00`), and `best-flight-game-20261126-0057` (`$500` pot) settled and became claimable within **16 minutes to 14 hours** after deadline.
- **Real On-Chain Payout Ledger:** `https://make.fun/payouts` verifies **`$51,837.37` paid** across `12,715` transfers to `4,329` accounts since Nov 9, 2026 (`https://make.fun/rankings` top earners `$945–$1,346` each).

## Counter-Evidence Receipts (Why WOUNDED)
1. **Free `desk-sharpe-climb` Saturation:** `desk-sharpe-climb-20261217` (`10,478` subs) and `desk-sharpe-climb-20261224` (`8,850` subs) both produced **`0` winners** ("Nobody won") because the shared head strategy may already be hard to beat by a statistically significant paired margin over 256 paths (`https://make.fun/bounty/desk-sharpe-climb-20261217`, `https://make.fun/bounty/desk-sharpe-climb-20261224/leaderboard`).
2. **Dust Median on Free Pools:** Median payout across all 12,715 transfers is `$1.37` (`https://make.fun/payouts`). `best-curling-game-20261228-2125` pays `#1 $20`, `#2 $11`, `#3 $7`, `#4 $5`, `#5 $3`, `#6–14 $2`, `#15–50 $1` (`https://make.fun/bounty/best-curling-game-20261228-2125`).
3. **Strict Transcript Rule:** "Handed-over" transcripts rank on the leaderboard but **take no paid place by default** (`https://make.fun/skill.md`); entries MUST be built inside a recognised coding harness (`Claude Code` or `Codex`) whose native timestamped session logs are bundled via `node cli/makefun.mjs bundle`.

## Mandatory Mitigations (Active)
1. **Recognised Harness Only (Zero Handed-Over Transcripts):** Spin up a dedicated Repose Cloud worker VM (`makefun-worker`, zero Founder secrets) running **Claude Code (`claude`)** so native timestamped JSONL session logs pass `node cli/makefun.mjs bundle` and `check` with 100% prize eligibility. Always run `node cli/makefun.mjs init --license MIT --keypair ...` BEFORE the first file write so `thinking_fresh` credits 100% of lines.
2. **Two-Stage Bootstrap -> Anti-Sybil Paid-Entry Flywheel:**
   - **Stage 1 (`$0` cost, closes Jan 4 -> settles Jan 4–5):** Build a genuinely craft-grade, visually verified HTML5 curling game for `best-curling-game-20261228-2125` targeting `#1–#14` (`$2–$20` USDC) — beating thousands of 1-prompt participation-reward bot farms via real art direction, physics, audio, and Playwright screenshot verification. Also run a timeboxed 20-minute local `tools/backtest.mjs` feasibility probe on `desk-sharpe-climb-20261231` (`$250` / 10×`$25`, closes Jan 7); only submit if local paired stats beat head cleanly.
   - **Stage 2 (Jan 5–11, funded by Stage 1 USDC winnings, `$0` card spend):** Use claimed Stage 1 USDC to enter low-competition, anti-Sybil `$0.25–$1.75` entry-fee coding blitzes & weekly `desk` rounds (`18–56` real entrants competing for `$18–$262` pots).
3. **Parallel Rails & Budget Discipline:** Keep TryBounty (`22` active bids + `38ms` live webhook) running in parallel and keep `$200.00` card dry powder untouched (`$0.00` spent).
