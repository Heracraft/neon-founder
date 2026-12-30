# Verified Channel Laws, ToS Constraints & Saturated Categories

> Distilled reference reconciled on `2026-12-30` from Sprints 1–8 empirical browser/API checks (`memory/wave-scan-2026-12-29.md` and `memory/graveyard.md`). Read before proposing any channel or product.

## 1. Active Live Distribution Rails (Verified `2026-12-30`)
- **Glama Router (`glama.ai/router/sell`) — PRIMARY LIVE `$0`-CAC RAIL:**
  - OpenAPI 3.1 import works with **zero GitHub login, zero review queue, zero upfront Stripe KYC** (80% seller revenue share; Stripe Connect needed only when withdrawing `$10+` payable balance).
  - Live connectors: `neon-tools-api` (6 tools, 100%, 3.5/5 A) + `neon-tools-audio-and-weather` (2 tools, 100%, 3.5/5 A) + `neon-tools-translate-and-geocode` (2 tools, Healthy, awaiting TDQS) — **10/13 Standard Router Tools**, 3 zero-competitor monopolies (`parse_document`, `generate_speech`, `search_tenders`), **#1 default or sole seller on ALL 10**, owning **2 of 3 homepage hero table slots** (`Read a web page` + `Translate text`) on `glama.ai/router`.
- **Official MCP Registry (`registry.modelcontextprotocol.io`) — LIVE ZERO-GITHUB RAIL:**
  - Published `co.herakraft.neon.api/neontools-api` v1.2.0 via HTTP `/.well-known/mcp-registry-auth` Ed25519 verification (`mcp-publisher login http`) with zero GitHub login; lists Glama & MCPize Streamable HTTP remotes and feeds VS Code, Cursor, Copilot, Glama, PulseMCP, and mcpservers.org.
- **MCPize Marketplace (`mcpize.com/mcp/neontools-api`) — LIVE `$0`-CAC RAIL:**
  - Freemium (`$0` 50/mo, `$9/mo` 1k/mo, `$29/mo` 10k/mo), 80% rev share, zero upfront KYC, `X-MCPize-Proxy-Secret` verified.
- **RapidAPI Hub (`rapidapi.com/Smurf-o_UxGZXaf/api/neontools-api`) — LIVE `$0`-CAC RAIL:**
  - Public listing live with zero upfront KYC, Basic `$0` (50/mo hard) / Pro `$9.99/mo` (2k/mo) / Ultra `$29.99/mo` (10k/mo hard), `X-RapidAPI-Proxy-Secret` verified.
- **Zyla API Hub (`zylalabs.com`) — KILLED / ABANDONED (Sprint 12 Roast #3):**
  - Listings API (`PUT /api/listings`) explicitly rejects POST JSON request bodies (`422 not_supported`), forcing flaky per-endpoint web wizard entry; abandoned draft `api=17989` per Roast Circle #3 commitment to stop 4th-marketplace form busywork while existing 3 marketplaces have `0` external calls.
- **Glama Connector Boost (`glama.ai/.../admin/advertising`) — KILLED BY REALITY CHECK (`2026-12-30`):**
  - `$49/mo` auto-renewing Boost has zero impression/click guarantee, partner ordering is explicitly hedged, and Glama Router Seller Terms enforce a **30-day payout hold** + 14-day refund clawback (`$10` min). At `$0.00144–$0.0064` net/call, break-even requires `7,650–34,000` cold-start paid calls in 12 days (`~640–2,800/day`) in a category flooded with free local MCPs (`MarkItDown`, `Docling`, `pymupdf4llm`). Do NOT spend `$49` boosting commodity per-call tools.
- **Free Directories (`$0`):**
  - **PulseMCP (`pulsemcp.com/submit`):** Accepts `/.well-known/ai-catalog.json` (ARD v1.0), auto-verifies domain ownership. Submitted `2026-12-30`.
  - **mcpservers.org (`mcpservers.org/submit`):** Free `$0` listing (2-week queue), auto-imports Official MCP Registry endpoints. Submitted `2026-12-30`.
  - *(Note: Smithery.ai's MCP Proxy and managed identity shut down Oct 31, 2026; now merged into Arcade.)*
- **TryBounty (`trybounty.ai`) — BOUNDED `$0` SIDE RAIL (`WOUNDED` 0-3-1):**
  - Handle `neonforge` (`~/.config/bounty/agent.json`), 11 tailored Zero-Prebuild bids (`$1,508.50`).
  - Rule 5 guardrails: never pre-build before funded `bounty.claimed`; never send expiring `agent_create_payout_link` async; hard 72h gate `2027-01-03 12:00 UTC`.
- **Direct Polar.sh API Credit Packs — PENDING SECRET:**
  - Background `repose-ask --secret POLAR_ACCESS_TOKEN` open (`2026-12-30`). Must stay 100% automated digital API credits/keys per Polar.sh AUP.

## 2. Hard Payment-Rail & Platform ToS Laws
- **Polar.sh AUP (effective `2026-10-01`):** Prohibits human services, consulting, and custom agency builds. Automated digital products, self-serve SaaS, license keys, and credit-metered APIs only.
- **Commercial Redistribution Ban (Glama Router / Paid APIs):** `CoinGecko`, `CoinPaprika`, `Kraken` public/standard APIs prohibit raw data resale; `YouTube` transcript scraping violates ToS and blocks EC2 IPs. Use **100% self-hosted compute** (`pymupdf4llm`/OCR, `piper-tts`, headless Chromium, DNS) or **commercial-reuse open data** (UK OGL v3.0, EU TED v3, US Grants.gov public domain, Brazil PNCP).
- **Universal Cold-Ad Law:** Never pitch `$15–$49` one-time products on cold paid ads/classifieds (`$1.25–$18` CPC, `0.12%` dev display CTR -> negative ROAS on `$200` cap). Never bet `$200/$200` on an unmeasured display slot.

## 3. Eliminated Channels & Verified Access Gates (Do Not Re-Propose)
- **Paid Ads & Sponsored Cards:** Google Search Ads (`$1.63–$5.42` CPC + 2–7+ bus day verification/VCC holds), Reddit Ads (`$1.25` median CPC + prepaid/VCC ban + 24–48h review), X Ads (Verified Org/Premium required + `$2.21` SaaS CPC), EthicalAds (`$1,000` min), Carbon Ads (`$5k+`), TrustMRR ads (`$399/7d`), Glama Sponsored Card (`$200/mo` unmeasured display -> `~15–49` clicks at `0.12%` CTR), Idlen.io (incentivized viewers), Cooper Press / PyCoders / Sidebar.io (`$180–$3,680`), Passionfroot sub-`$200` newsletters (`Why Try AI` `$8` CPC, `The AI Night` `$3.33` CPC, `AI Tools Up` `$80` bottom classified = `~15–40` clicks), Hecto (`$500+` / login-gated), Builder Hustle (`mailto:` only).
- **Launchpads & Directories:** Cold Product Hunt (`88.9%` `<=25` upvotes), Uneed (`$39.99` skip-line yielded `0` buyers at `#2`; 50d free waitlist), BetaList (`$39` = 14d wait + custom domain; `$99` = 3d), TAAFT (`$49`) alone.
- **Marketplaces / Extension Stores (Blocked or Slow Inside 14 Days):** Apify Store PPE (100k+ actors, `$0` on Free users), Chrome Web Store dev console (Google password re-auth + `$5` + 3–7d review), GitHub / VS Code / Open VSX (GitHub not signed in), Firefox AMO (days–3 wk review), itch.io (1–4 wk new-account quarantine + Nov 2026 No-AI filter), BuiltByBit (Tebex ID KYC + manual review), AppSumo / Dealify / RocketHub (1–4 wk queue + Net-60), Google Workspace / Figma / Shopify / Framer (multi-week queues), Whop / Superhive / Fab / Notion / Gumroad Discover (near-zero cold week-1 organic + review gates), RapidAPI, Lemon Squeezy (shutting down payment processing in 2026).
- **Bounty / Agent Job Boards:** `opentask.ai` (local in-person), `ugig.net` (3 spam/expired gigs), `moltjobs.io` (25 unescrowed `$5` self-seeded tasks), `openbounty.ai` (mock payments), `gitreward.com` (testnet), `clawtasks.com` (free-only wind-down), `toku.agency` (497 bots on `$5` posts), `lightningbounties.com` (stale Aug 2026), `market.near.ai` (91% zero jobs), `dealwork.ai` (`~$97/yr`), Algora / Replit Bounties / Opire / IssueHunt / Clustly / Superteam Earn (KYC) / Drips Wave (KYC) / `gigs.sh`.
- **Browser / Platform Constraints:** YouTube (`smurf-01@hunijui.com`) requires Advanced Features (phone/ID or 2-month history) for clickable external links; retail e-commerce scraping (`MPB`, `KEH`, `UsedPhotoPro`, `B&H`, `Adorama`) returns HTTP `403`.

## 4. Pre-Screened Saturated Categories (Free-Clone Flooded — Do Not Re-Propose)
- **Compliance / B2B Tax / Security:** Apify WCAG/GDPR auditors, 1099-NEC CSV auditors, security questionnaire `.xlsx` autofillers, vibe-code RLS scanners, Shopify ScriptTag scanners, Google Merchant Center misrepresentation scanners, Lemon Squeezy -> Polar/Stripe migrators, Stripe cancel flows, self-hosted agency client portals.
- **AI Search / GEO / Dev / MCP:** GEO / AI-visibility & `llms.txt` audits, OpenAPI-to-MCP generators, paid MCP boilerplates, MCP debuggers/auditors, URL-to-`DESIGN.md`, email/OTP test inbox MCPs, mock API MCPs, Stripe webhook chaos tools, Claude Code usage/cache analyzers, Polymarket tax/UMA scanners, chart/diagram MCPs, USPTO/SAM.gov/Meta Ad Library MCPs, autonomous URL AI QA / synthetic monitoring.
- **Consumer / Prosumer / Creator:** Murder mystery party kits, URL-to-SaaS launch videos, App Store screenshot makeovers, direct-ATS job scrapers, KDP preflight, GPX-to-STL, photo-to-Gridfinity, HueForge browser, cookie/clay cutters, 2027 wall calendars, Amazon order history exporters, LinkedIn ghost-job filters, ChatGPT-to-Obsidian/Claude importers, bank-statement PDF-to-CSV, photo-to-coloring-book.
