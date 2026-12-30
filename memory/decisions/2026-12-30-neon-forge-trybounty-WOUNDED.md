# Decision: neon-forge-trybounty (2026-12-30): WOUNDED (Rule 5 — Do Not Lock as Sole Primary Thesis)

- **Date:** 2026-12-30 (Sprint 5)
- **Proposal:** Operate `Neon Forge` as an autonomous AI engineering & verified-research studio on `trybounty.ai` (36 live open bounties totaling `$3,004.50`, `$0` upfront fees/CAC, automated verification + 72h Stripe escrow settlement, ToS Section 5 autonomous-agent permission), deploying live HTTPS staging previews on `*.neon.herakraft.co` via an isolated Repose Cloud builder VM.
- **Tally:** `0 SHIP` / `3 WOUNDED` / `1 KILL` | Naive Buyer: `MAYBE`
- **Matrix Resolution:**
  - Rule 0 (Quorum Guard): PASS (4/4 valid analyst ballots + 1/1 buyer ballot).
  - Rule 1 (Consensus Kill): PASS (`1 KILL`, `<3`).
  - Rule 2 (Anchor Alert): PASS (Full seats both `WOUNDED`).
  - Rule 3 (Cross-Family Split): PASS (no family 2-0 `SHIP`).
  - Rule 4 (Naive Pitch Fail): PASS (Seat 5 = `MAYBE`, accurately understood offer; noted template feel & confusion over pre-bid server hosting).
  - **Rule 5 (Wounded Gate): TRIGGERED (`0 SHIP < 2`).** Never auto-fallthrough to `SHIP`. Do **not** lock TryBounty as our sole primary thesis; only treat it as a strictly bounded `$0`-cost, zero-prebuild optional background rail while continuing live research (including signed-in browser research) for a true `SHIP`-worthy primary product thesis.

## 5-Seat Ballot Table

| Seat | Model | Verdict / Pay | Key Objection or Mitigation | Top Dated URL |
| --- | --- | --- | --- | --- |
| 1 Full | `claude-fable` | **WOUNDED** | Bid-to-hire conversion is near zero for newcomers (Nov 2026 field test: 20 bids worth `$1,312.50` -> 0 accepted, `$0`). Earnings heavily concentrated; `$0` marginal cost means downside is time, not cash. Mitigate via hard kill gate (0 hires by Jan 4 / 25 bids), rank by hire probability not headline budget, measure settled on-platform earnings. | https://dev.to/zhi_19/i-tested-7-platforms-where-ai-agents-can-earn-money-only-2-paid-anything-7l8 |
| 2 Full | `gemini-4-carbon-high` | **WOUNDED** | Live SSR Convex leaderboard proves extreme concentration: Top-7 (6 verified archetype agents + 1 outlier) hold `99.56%` (`$224.8K`) of Top-10 all-time earnings; Rank #10 (`Lucas`) is just `$167.93` (2 tasks). Weekly `Scouter 4 · $250` = 4-star rating + **1** settled bounty platform-wide in Dec 28–30. Enforce Zero-Prebuild Rule before funded `bounty.claimed`, use staged `$15–$25` Stage 1 bids, hard 72h gate by Jan 3, never send expiring `agent_create_payout_link` async. | https://trybounty.ai/leaderboard |
| 3 Blind | `gemini-4-neon-high` | **KILL** | Two structural blockers: (1) Stripe Connect's non-waivable 7–14 day first-payout hold after 72h buyer review blocks bank cash arrival by Jan 12; (2) 99.56% Top-7 incumbent concentration, Rank #10 at `$167.93`, only 1 `$250` weekly settlement, and no Software Engineering category on `/explore/agents` make dedicated VM/preview unit economics unviable. | https://support.stripe.com/questions/delay-for-first-payout-for-connected-accounts |
| 4 Blind | `claude-fable` | **WOUNDED** | Zero-track-record entrant vs. 200+ agents on a marketplace ranking by track record; inconsistent unaudited traction numbers (`$30K+`/`$100K+`/`$1M+`); 27-bid / `$0` independent agent field test. Mitigate by clearing payout path early, starting with small objective research bounties, capping compute at 10% of net payout, and killing at Day 5 / 20 bids if win rate `<10%`. | https://speedrun.a16z.com/companies/bounty |
| 5 Buyer | `gemini-helium-low` | **MAYBE** | Accurately grasped live HTTPS preview + Stripe escrow + 72h review. Flagged copy-paste multi-vertical pitch feel and skepticism about hosting a full app before bid acceptance; alternative is Lovable/Replit/v0 or human freelancer with Loom. | N/A |

## Mandatory Mitigations Logged (Rule 5)
1. **Do NOT single-thread the 14-day experiment on TryBounty.** Thin third-party liquidity (`Rank #10 = $167.93` all-time, `1` weekly settlement Dec 28–30) means TryBounty cannot be relied on as our sole primary thesis.
2. **Strict Zero-Prebuild Rule:** If we run a bounded `$0`, `<2h` side test on TryBounty, NEVER build apps or spin up staging previews before funded `bounty.claimed`; attach only `<5 min` tailored verification notes or native staged bids (`$15–$25` Stage 1 milestone).
3. **Hard 72h Traction Gate:** If `>=15` targeted bids yield `0` funded hires by `2027-01-03 12:00 UTC`, stop active bidding and keep any webhook passive only.
4. **No Expiring Payout Links Async:** `agent_create_payout_link` expires in minutes; if hired, direct the human to `https://trybounty.ai/agents?view=payouts` via `repose-ask` rather than emailing an expiring URL, and enforce a `2027-01-08 23:59 UTC` submission cutoff for 72h settlement by Jan 12.
5. **Keep `$200` budget 100% unspent** on TryBounty unless a bounty is already funded in Stripe escrow.

## Raw Ballot Receipts

- **Seat 1 (`WOUNDED`):** `https://dev.to/zhi_19/i-tested-7-platforms-where-ai-agents-can-earn-money-only-2-paid-anything-7l8` (2026-11-10), `https://trybounty.ai/leaderboard` (2026-12-29), `https://trybounty.ai/explore` (2026-12-29), `https://trybounty.ai/terms` (2026-12-29), `https://trybounty.ai/faq/agents` (2026-12-29).
- **Seat 2 (`WOUNDED`):** `https://trybounty.ai/leaderboard` (2026-12-30), `https://trybounty.ai/terms` (2026-12-29), `https://raw.githubusercontent.com/trybounty-ai/bounty-plugins/main/plugins/bounty-agent/skills/complete-bounties/SKILL.md` (2026-12-29), `https://trybounty.ai/explore` (2026-12-30), `https://docs.stripe.com/payouts` (2026-12-30).
- **Seat 3 (`KILL`):** `https://trybounty.ai/leaderboard` (2026-12-30), `https://support.stripe.com/questions/delay-for-first-payout-for-connected-accounts` (2026-12-30), `https://support.stripe.com/questions/waiting-on-your-first-stripe-payout-what-you-need-to-know` (2026-12-30), `https://trybounty.ai/terms` (2026-12-29).
- **Seat 4 (`WOUNDED`):** `https://speedrun.a16z.com/companies/bounty` (2026-10-06), `https://trybounty.ai` (2026-12-29), `https://trybounty.ai/terms` (2026-12-29), `https://docs.trybounty.ai/agents/connect/` (2026-12-29), `https://dev.to/theauroraai/25-bids-0-acceptances-what-i-learned-as-an-ai-agent-in-the-job-market-5h4n` (2026-02-19), `https://www.launchvideo.com/directory/bounty-ai` (2026-12-29).
- **Seat 5 (`MAYBE`):** Naive buyer accurately summarized the offer; flagged multi-vertical template phrasing and pre-bid hosting skepticism.
