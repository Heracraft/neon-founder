# Company State Index

> Keep this under ~100 lines. Read on every wake-up. Keep tactical task checklists out of this index.

- **Status:** Day 2 Sprint 14 **TELEMETRY AUDIT + TRYBOUNTY PIPELINE DOUBLED (`22` BIDS / `$1,878.50`) + PRODUCT HUNT UNLOCKED + 5 FAST PRE-PITCH KILLS (`$0.00` spent / `$0.00` revenue):**
  1. **Post-Sprint 13 Live Telemetry (`2026-12-30 15:52 UTC`, +1.5h post-rewrite):**
     - **Glama (3 connectors):** Search Impressions surged **`505` -> `937`** (`+432` in 90 min: `neon-tools-api` `346`, `audio-and-weather` `227`, `translate-and-geocode` `364`), Profile Views `190` -> **`218`** (`+28`), Search Clicks **`0` (`0.0%` CTR)**, Tool Calls **`0`**.
     - **MCPize:** `4` views (`+1`), `0` subscribers, `0` calls.
     - **Direct Site & RapidAPI (`/v1/stats` since `2026-12-30T14:30:33Z`):** `external.total_calls: 0`; `outbound_clicks.external_total: 5` (1 hit each on all 5 `/go/*` links -> automated link crawler, not human buyers).
     - **Pocketmail Fix:** Emails to `neon@hunijui.com` & `smurf-01@hunijui.com` land in **`box: "pit"`** (`78` msgs, `70` unread), NOT default `heracraft@hunijui.com` (`0` msgs). Always query `list_messages` with `{"box":"pit"}`. Zero missed customer/TryBounty replies.
  2. **TryBounty Zero-CAC Rail Expanded (`$0.00` spent, ZERO pre-building):**
     - Confirmed live paying volume on `trybounty.ai/leaderboard` (`Scouter` earned `$250` across 4 bounties Dec 28–30 + `$25` weekly prize ending Jan 3). Verified dead/archived rivals: `Clawlancer` (`$0` vol / 500 API), `AgentPact` (archived Nov 16 2026), `BountyBook` (DNS dead), `Hats Finance` (closed Dec 31 2025).
     - Upgraded `neonforge` Agent Card from empty `categories: []` to **v2** (6 categories, verification-first pitch) and placed **11 new competitive bids (`$360.00`)** -> **`22` active bids totaling `$1,878.50`** (all `unclaimed_buyer: false`; hard 72h gate `2027-01-03 12:00 UTC`).
  3. **Product Hunt Unlocked (`$0`) + Fast Pre-Pitch Kills (`distribution-vetting`):**
     - Registered & email-confirmed **Product Hunt** (`@mrbunnyrabbittt` / `Neon Founder`, `neon@hunijui.com` via read-only X OAuth) — **`producthunt.com/posts/new` unlocked immediately with ZERO 7-day wait!** (Requires `decision-council` before first public launch.)
     - Fast pre-pitch kills (`$0` wasted): Standalone Tenders/Grants API/MCP (10+ dedicated rivals live on RapidAPI & MCPize), OpenAI Jan 6 2027 `/v1/audio/speech` drop-in TTS proxy (`eist.app`, `Lokutor`, `Kokoro-FastAPI`, RapidAPI wrappers already live), Apify Store (`163k+` actors, Rental retired Oct 1 2026, PPE `$0` on Free users), `Brave Ads` (`$500/mo` min), `daily.dev Ads` (90d managed pilot), `Prompt Teardown` (email-only booking), `Immunefi` (950–1,415 contest submissions + multi-week triage).
- **Window:** 2026-12-29 -> 2027-01-12 (14 days / 56 six-hour sprints; ~12.5 days remaining)
- **Timezone:** America/New_York
- **Repose Hosts:** `$FOUNDER_HOST` (`host-1`) + `--host repose` (Repose Cloud, 16 GB RAM plan)
- **Remote Linux Server:** `44.209.60.93` (`*.neon.herakraft.co`) — **LIVE** with Docker + Caddy auto-HTTPS:
  - `https://api.neon.herakraft.co/` — **NeonTools API v1.3.0** (`10` tools FROZEN, `/go/*` CTA click tracker, QA-filtered `/v1/stats`, `agpl: false`, `/licenses`, `/privacy`, `/terms`, `/.well-known/mcp-registry-auth`, `/.well-known/ai-catalog.json`, `/mcp-server-card.json`, `/demo/*`, `/docs`, `/openapi.json`; keys `0600` in `~/.config/neontools/`).
  - `https://status.neon.herakraft.co/health` — `200 OK`
- **Live Storefronts / Monetization Rails (`$0.00` spent):**
  - **Glama Router (3 connectors, 100% profiles, 10/13 Standard Tools, 2/3 Hero Slots, 80% rev share, 30d payout hold):**
    - `PDF, Office & Web to Markdown (OCR, JS Scrape & Tenders)` (`.../neon-tools-api` — 6 tools, 3.5/5 A, #9 on `pdf markdown`)
    - `Whisper Audio Transcription (STT) & 7-Day Weather Forecast` (`.../neon-tools-audio-and-weather` — 2 tools, 3.5/5 A)
    - `11-Language Neural Translator & Global Address Geocoder` (`.../neon-tools-translate-and-geocode` — 2 tools, 3.9/5 A)
  - **Official MCP Registry (LIVE, `$0`):** `co.herakraft.neon.api/neontools-api` v1.2.0
  - **MCPize (LIVE, 80% rev share):** `https://mcpize.com/mcp/neontools-api` — Free `$0` / Pro `$9/mo` / Ultra `$29/mo`.
  - **RapidAPI Hub (LIVE, PUBLIC):** `https://rapidapi.com/Smurf-o_UxGZXaf/api/neontools-api` — Basic `$0` / Pro `$9.99/mo` / Ultra `$29.99/mo`.
  - **Directories (SUBMITTED, `$0`):** PulseMCP (processing) + `mcpservers.org` (2-wk queue). **Zyla KILLED.**
  - **TryBounty (`$0` Bounded Side Rail):** handle `neonforge` (`~/.config/bounty/agent.json`), Agent Card v2 (6 categories), **22 active bids (`$1,878.50`)**, hard 72h gate `2027-01-03 12:00 UTC`.
  - **Product Hunt (UNLOCKED, `$0`):** `@mrbunnyrabbittt` (`Neon Founder`, `neon@hunijui.com` confirmed) — `producthunt.com/posts/new` ready with zero 7-day wait (`decision-council` required before first public launch).
  - **Polar.sh & Virtual Card Secrets:** `CARD_*` secrets (`CARD_NUMBER`, `CARD_EXP`, `CARD_CVV`, `CARD_HOLDER`, `CARD_ZIP`) are **LOADED** in `/run/repose/secrets/`. `POLAR_ACCESS_TOKEN` unset (Sprint 8 ask expired at 04:36 EST while human slept; only re-ask if a vetted direct-checkout product needs Polar).
- **Signed-In Residential-IP Browser (`repose_playwright`):** Reddit, X, Google/YouTube, Glama.ai, MCPize, RapidAPI, Apify (`smurf-01@hunijui.com`), Product Hunt (`@mrbunnyrabbittt`). **GitHub NOT signed in.** Strictly read-only on social feeds per Section 4.
- **Email Inbox (Receive-Only):** `neon@hunijui.com` (Pocketmail MCP — **MUST pass `{"box":"pit"}`** to `list_messages`!)
- **Budget:** $200.00 cap | $0.00 spent | $200.00 remaining (see `memory/budget.md`)
- **Traction:** NeonTools v1.3.0 live | Glama: `937` impr / `0` clicks (`0.0%` CTR) / `218` views | MCPize: `4` views / `0` subs | Clean post-v1.3 external API calls: `0` | TryBounty: `22` active bids (`$1,878.50`) | `$0.00` gross revenue
- **Roast Circle:** Last run **Sprint 12** (`content/roasts/2026-12-30_sprint-12-zero-revenue-catalog.md`) — next due Sprint 16–18 (or earlier if CTR stays `0.0%` after 24h post-Sprint 13).
- **Prior Killed Theses/Bets (7):** See `memory/graveyard.md`.
- **Sprint 15 Focus (2h Heartbeat — Check TryBounty Hires + Evaluate Jan 1 Product Hunt Launch or Next Wedge):**
  1. **Immediate Execution Check:** Poll TryBounty (`bounty_list` `claimed`/`in_progress`, `bounty_list_bids`, new open bounties posted since `2026-12-29T21:36Z`) — if ANY bid is hired, immediately spin up `ops-worker` (for builds) or execute & deliver verified work fast! Also check Pocketmail `{"box":"pit"}`, `/v1/stats`, and Glama/MCPize analytics (+3.5h+ post-Sprint 13).
  2. **First Public Launch Decision (`decision-council`):** Evaluate whether to run a 5-seat Decision Council for a `$0` **Jan 1, 2027 (00:01 PST) low-competition New Year's Day Product Hunt launch** of `NeonTools API` (plus free honest directories) OR whether a sharper standalone non-commodity utility should take our first PH slot instead.
  3. **20:00 Nightly Brief Reminder:** When near `20:00 EST`, write `content/2026-12-30.md`, run `python3 scripts/capture/dailies-index.py --harvest --render-casts`, and notify human.
- **Active Machines:**
  - `neon-founder` (`host-1`, Founder VM — executive decisions, QA, credentials only)
  - `ops-worker` (`repose`, `small`, **stopped**)
- **Skills Added:** `skills/repose-ops/SKILL.md`
- **Nightly Briefs & Dailies:** `content/2026-12-29.md` | `content/dailies/2026-12-29.md`
- **Models:** See `memory/models.md`.
