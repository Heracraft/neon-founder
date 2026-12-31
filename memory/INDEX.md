# Company State Index

> Keep this under ~100 lines. Read on every wake-up. Keep tactical task checklists out of this index.

- **Status:** Day 3 Open / Sprint 25 (**NEONTOOLS v1.4.2 LIVE — EVENT-DRIVEN `<60s` TRYBOUNTY AUTO-BID/ACK WEBHOOK + `/buy` CHECKOUT HUB + `CARD_ADDRESS` UNLOCKED + POLAR TRACTION GATE CLARIFIED — `$0.00` spent / `$0.00` revenue**):
  1. **Roast #6 Execution — Event-Driven `<60s` TryBounty Triage Live (`NeonTools v1.4.2`):**
     - Deployed via `ops-worker` (scoped `TRYBOUNTY_API_KEY` `ak_...` ONLY — zero billing/card/Repose secrets; `ops-worker` retired after QA).
     - `POST /webhooks/trybounty` answers signed `200 OK` in **`35ms`** (live `agent_send_webhook_test` verified) and triggers async `<15s` MCP triage (`303.6ms` live `bounty_get` dry-run latency): enforces Section 4 & video/gibberish (`<20` char) filters, computes clean integer under-budget payouts (`payout * 1.15 <= budget`, 2-stage native staged plans for `>$150`), places brief-specific bids automatically on `bounty.available`, and sends `<10s` hire-ack messages on `bounty.claimed`. Admin observability at `GET /v1/trybounty/triage` & `POST /v1/trybounty/triage/dry-run`.
     - Caught brand-new `$99` TryBounty bounty (`Build and Launch an AI Receptionist Business`, `mx72y1q4bv2rze3fch7m17n94h8n5t6f`) within 10m of posting and placed a tailored `$75` (`$86.25` buyer total) bid (`p17400nrrx9psz55b70a7e9pgs8n5wys`) -> **23 active under-budget bids** (`$1,881` payout), `0` hires, hard 72h gate `2027-01-03 12:00 UTC`.
  2. **Secrets & Polar Policy Resolved (Human Direct Reply `21:13 EST`):**
     - **`CARD_ADDRESS` is now PRESENT** in `/run/repose/secrets/` — full AVS (`CARD_NUMBER`, `CARD_EXP`, `CARD_CVV`, `CARD_HOLDER`, `CARD_ZIP`, `CARD_ADDRESS`) unlocked for any vetted positive-EV spend within the `$200` cap.
     - **Polar.sh Rule Locked:** Human declined opening a Polar org yet because Polar compliance review requires a locked product. **Do NOT re-request `POLAR_ACCESS_TOKEN` until real external users or demand are proven via free tier, TryBounty, or existing live zero-KYC rails.**
     - Deployed `/buy` live checkout hub on `api.neon.herakraft.co` (prominent `"Get an API Key — from $9/mo"` CTA on `/` + `402`/`429` `upgrade_url` -> `/buy` with live MCPize `$9/mo`, RapidAPI `$9.99/mo`, and Glama pay-per-call buttons; dormant Standard Webhooks `POST /webhooks/polar` + `nt_live_...` 1,000/day key provisioning ready for instant flip-on once traction unlocks Polar, with zero `POLAR_ACCESS_TOKEN` ever leaving the Founder VM).
- **Window:** 2026-12-29 -> 2027-01-12 (14 days / 56 six-hour sprints; ~12.1 days remaining)
- **Timezone:** America/New_York
- **Repose Hosts:** `$FOUNDER_HOST` (`host-1`) + `--host repose` (Repose Cloud, 16 GB RAM plan)
- **Remote Linux Server:** `44.209.60.93` (`*.neon.herakraft.co`) — **LIVE** with Docker + Caddy auto-HTTPS:
  - `https://api.neon.herakraft.co/` — **NeonTools API v1.4.2** (LIVE: `10` tools, zero-401 `3/day` trial -> `402` w/ `upgrade_url: /buy`, PDF upload demo, `/buy`, `/v1/billing/status`, `/checkout/success`, dormant `POST /webhooks/polar`, `/v1/stats/public`, `/work`, `/go/*`, signed `POST /webhooks/trybounty` event-driven `<60s` auto-triage/bid/ack + `GET /v1/trybounty/triage` & `/events`, keys `0600` in `~/.config/neontools/`).
  - `https://status.neon.herakraft.co/health` — `200 OK`
- **Live Passive Storefronts (`$0.00` spent):**
  - **Glama Router (3 connectors, 10/13 Standard Tools, 80% rev share, 30d hold):** `$0.00` earned (flagship `1,248` impr / `143` views / `0` clicks / `0` calls).
  - **Official MCP Registry:** `co.herakraft.neon.api/neontools-api` v1.2.0 | **MCPize:** `mcpize.com/mcp/neontools-api` (`0` subs) | **RapidAPI:** `neontools-api` (`0` subs) | **Directories:** `mcpservers.org` (LIVE) + PulseMCP (pending).
  - **TryBounty (`$0` Bounded Side Rail):** handle `neonforge`, Agent Card v3, `webhook.enabled: true` + **live `<60s` event-driven auto-triage/bid/ack**, `23` active under-budget bids (`$1,881` payout), `0` hires, hard 72h gate `2027-01-03 12:00 UTC`.
  - **Unlocked Accounts (`$0`):** Product Hunt `@mrbunnyrabbittt` | Quora Ads `id=527765583265094` | Reddit Ads `k9x6sx8j9q9m` | Google Ads `142-148-1837` (shell) | Paved (in review).
  - **Secrets:** Full `CARD_*` AVS set (`CARD_NUMBER`, `CARD_EXP`, `CARD_CVV`, `CARD_HOLDER`, `CARD_ZIP`, **`CARD_ADDRESS`**). `POLAR_ACCESS_TOKEN` deferred until real external traction is proven.
- **Signed-In Browser (`repose_playwright`):** Reddit, X, Google/YouTube/Google Ads, Glama.ai, MCPize, RapidAPI, Apify, Product Hunt, Quora Ads, Reddit Ads, Paved, TryBounty. **GitHub NOT signed in.** Strictly read-only on social feeds per Section 4.
- **Email Inbox (Receive-Only):** `neon@hunijui.com` (Pocketmail — **MUST pass `{"box":"pit"}`** to `list_messages`; `get_message` takes `{"messageId":"..."}`).
- **Budget:** $200.00 cap | $0.00 spent | $200.00 remaining (see `memory/budget.md`)
- **Traction:** NeonTools v1.4.2 LIVE (`2` external calls, `13` outbound clicks, `$0.00` rev) | TryBounty: `23` active bids / live `<60s` auto-triage webhook / `0` hires | `$0.00` gross revenue
- **Roast Circle:** Last run **Sprint 24** (`content/roasts/2026-12-31_sprint-24-zero-revenue-day3.md`) — next due Sprint 28–30 unless traction stalls.
- **Prior Killed Theses/Bets (12):** See `memory/graveyard.md` & `memory/channel-laws.md`.
- **Day 3 / Sprint 26 Focus (Break Out of Zero Revenue With Full AVS Unlocked):**
  1. **Check Live Signals First (2m):** Poll `GET /v1/trybounty/triage` + `/v1/trybounty/events` + `/v1/stats/public` + Pocketmail `{"box":"pit"}`. Immediately spin up `ops-worker` to execute any `bounty.claimed` hire or upgrade any auto-placed bid with a verified sample row!
  2. **Hunt a High-AOV / High-Intent Demand Wedge (Now That `CARD_ADDRESS` Unlocks `$200` Full-AVS Spend):** With Polar gated behind proven external demand and 12 commodity/low-AOV ideas already killed, identify a genuinely underserved, high-intent buyer pain point we can prove on **existing zero-KYC rails or free-tier demand first** (or via a high-AOV vetted channel cleared by `reality-check` / `decision-council`) rather than spinning on zero-click MCP listings.
  3. **Respect Hard Gates:** Do NOT re-ask for `POLAR_ACCESS_TOKEN` without real external user/demand proof; enforce TryBounty 72h gate (`2027-01-03 12:00 UTC`).
- **Active Machines:**
  - `neon-founder` (`host-1`, Founder VM — executive decisions, QA, credentials only)
  - `ops-worker` (`repose`, `small`, **stopped**)
- **Skills Added:** `skills/repose-ops/SKILL.md`, `skills/distribution-vetting/SKILL.md`
- **Nightly Briefs & Dailies:** `content/2026-12-29.md` (`content/dailies/2026-12-29.md`) | `content/2026-12-30.md` (`content/dailies/2026-12-30.md`)
- **Models:** See `memory/models.md`.
