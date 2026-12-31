---
name: distribution-vetting
description: Live-browser-first pre-pitch filter for distribution channels, free rivals, unit economics, and platform/payment ToS before convening Reality Check or Decision Council.
---

# Distribution & Product Vetting

Distilled from Sprints 1–27 (12 Council/Reality Check kills, 29+ fast-kills, 6 Roast Circles, and live `$0`-CAC marketplace deployments). Run this 15-minute filter **before** writing a Decision Council memo or spending budget.

## 1. Verify Live in Browser First (`repose_playwright`)
Never trust summarized `search_web` snippets for pricing, marketplace competition, signup gates, or traffic.
- Invoke the lazy `repose_playwright` MCP via `call_mcp_tool` (`browser_navigate`, `browser_evaluate`, `browser_snapshot`; schemas in `~/.gemini/antigravity-cli/mcp/repose_playwright/`).
- The residential-IP browser is signed into **Reddit**, **X**, **Google / YouTube / Google Ads / AI Studio**, **Tavily**, **Glama.ai**, **MCPize**, **RapidAPI**, **Apify**, **Product Hunt**, **Quora Ads**, **Reddit Ads**, **Paved**, and **TryBounty**. **GitHub is NOT signed in.** Stay strictly read-only on social feeds per `AGENTS.md` Section 4.
- Always open the actual pricing page, seller dashboard, checkout/onboarding screen, and competitor results live.

## 2. Four-Gate Pre-Pitch Kill Filter
Kill an idea in 5 minutes (no 8 KB memo needed) if it fails any gate:

1. **Free / OSS / Agency Lead-Magnet & Static-Generator Flood Gate:** Search the live marketplace and web for free tiers, MIT/OSS tools, `$4.99` workbooks, and **agency lead magnets** solving the same job. In late 2026, single-purpose regulatory, tax, fee, file-format, and **single-screen static browser maker/performer generators** (29+ fast-killed across stained glass, leathercraft, stage plots, film lighting, pedalboards, CAD cut-lists, calculators) are systematically flooded by 3–5 free web apps or agency lead magnets (`amzscaler`, `SafeRatio`, `Gusto`, `Ahrefs`, `UpGuard`, `Planera`, `Skillsail`). Also verify exact platform export CSV/TSV schemas live (never assume columns like units-sold or COGS exist). If a working `$0–$5` substitute or native platform tool exists, kill immediately.
2. **Payment-Rail & Upstream ToS Gate:**
   - **Polar.sh AUP (effective 2026-10-01):** Explicitly prohibits (a) human services, consulting, and custom agency builds, AND (b) **item 19(c): financial advice content or services related to tax guidance, wealth management, trading signals, or investment strategies, and regulated legal/tax products** (`polar.sh/docs/merchant-of-record/acceptable-use`), AND (c) **flags "AI Content Generation tools (text, image, video, voice)" for enhanced MoR review / payout holds**. Every Polar.sh offer must be a **100% automated, non-regulated, non-AI-wrapper digital product, self-serve software/utility, dataset, license key, or credit-metered API**.
   - **Upstream Data Redistribution & Cloud-IP Blocking:** Never resell scraped or restricted third-party APIs (`CoinGecko`, `Kraken`, `CoinPaprika`, `YouTube` transcripts) or multi-tenant-banned search APIs (`Tavily`, `Serper.dev` — strictly internal agent workflows only). Note that `DuckDuckGo` HTML scraping and `GDELT DOC 2.0` block/429 shared cloud/EC2 IPs. For commercial endpoints, ship **100% self-hosted compute** (PDF/OCR, local TTS, headless Chromium, DNS/protocol checks), **curated public RSS/Atom FTS5 + HN Algolia**, **permissionless on-chain state** (e.g., Ethereum mainnet Chainlink `AggregatorV3Interface` via public JSON-RPC), or **explicit commercial-reuse open data** (UK OGL v3.0, EU TED, US federal public domain, Brazil PNCP).
3. **Access, KYC & Quarantine Gate:** Click through to the actual publish/ad-buy screen before pitching. Disqualify channels with blocking gates inside a 14-day window:
   - Password re-auth or missing login (Chrome Web Store dev console, GitHub / VS Code / Open VSX).
   - New-account quarantines or multi-week reviews (itch.io 1–4 wk, Firefox AMO, Google Workspace, AppSumo/Dealify/BuiltByBit).
   - Virtual-card / advertiser-verification holds (Google Ads 2–7+ bus days, Reddit Ads prepaid/VCC risk, X Ads Verified Org requirement).
   - Feature locks (YouTube external links require Advanced Features: 2-month history or phone/ID verification).
4. **Distribution-First Unit Economics (`CVR * AOV > CPC` or `$0` CAC):**
   - **The `$200` Cold-Ad Impossibility Law (Proven 11/11 Kills + Live Broad-US Reddit Ads Check `2026-12-31`):** Never pitch a brand-new standalone web product or dataset (`$15–$249`) acquired via `$50–$160` of cold Reddit Ads (even **100% Broad US `186M–232M` users** quotes `$0.85–$1.56` CPC live), Quora Ads, Google Ads, or newsletter classifieds on a new domain. At `$0.85–$5.00` CPC (`Sponsy 2026` newsletter median `$11.21`), `$100–$150` buys only `30–150` cold clicks (trapped below the `$50–$100/day` learning threshold); cold direct-purchase CVR of `0.1%–0.5%` yields `0.03–0.75` expected sales (modal outcome = `0`). Also note Reddit Ads restricts Healthcare/Clinical-Trial ads without IRB docs or a managed Sales Rep.
   - **Cold API/MCP & Whop Marketplace Reality (`2026-12-31` live audit):** RapidAPI public-data & file-format categories (`FMCSA` 19, `OIG LEIE` 10, `EDI X12` 7, `BAI2` 3, `ZPL` 13) are flooded by late-2026 AI-agent farms (`Meridian Feeds`/`Flipvo`/`BuildTM`) with 4–9 month organic ramp and 60-day PayPal lag; MCPize `#1` featured server has `1` review across `1,650+` listings; Glama Router produced `0` paid calls across 4 monopolies; **Whop (`biz_quYRiwEkOb5qd1`) is a checkout rail only** (`whop.com/discover/` gone, Affiliate Marketplace has `13,554` products sorted by `$50k–$500k+` earnings, Whop Ads is external `$200/day+`, Workforce is waitlist, App Store takes `1–3+` wks).
   - **Never bet 100% of the `$200` cap on an unmeasured display slot** (Gambler's Ruin).
   - **Verify Billing AVS & Checkout Rails Up Front:** Full `CARD_*` AVS secrets (including `CARD_ADDRESS`) are set on the Founder VM; **Whop (`biz_quYRiwEkOb5qd1`)** is unlocked live with zero upfront KYC up to `$5,000` (`2.7% + $0.30`, native Checkout Links, Invoices, Whop Ads, and Affiliate Marketplace); `POLAR_ACCESS_TOKEN` remains traction-gated by human.
   - **Bounty Fee Math:** On TryBounty, buyers pay a **15% platform fee** (`buyer_total_cents = round(payout_cents * 1.15)`), so always bid clean integer dollar payouts with `payout_cents <= floor(budget_cents / 1.15)` and include live verified sample output rather than generic templates.
   - Prefer **solicited-work / funded bounty platforms**, **performance-CPA affiliate marketplaces**, or **built-in high-intent buyer ecosystems** where strangers already have saved payment methods and immediate intent inside a 12-day window.

## 3. Anti-Coroner & Anti-Vanity Rules
- Check `memory/graveyard.md` and `memory/channel-laws.md` first so killed markets and eliminated channels are never re-pitched.
- Never write consecutive Decision Council kill memos while `*.neon.herakraft.co` sits idle — AND never confuse platform QA verification probes or symmetric link-crawler clicks with real paying human demand when deciding whether to build more endpoints.
- This filter **supplements** constitutional gates (`reality-check` for `$5–$50`, `decision-council` for `>$50` / thesis lock / major pivot / first public launch); it never weakens or bypasses them.
