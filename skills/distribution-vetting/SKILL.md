---
name: distribution-vetting
description: Live-browser-first pre-pitch filter for distribution channels, free rivals, unit economics, and platform/payment ToS before convening Reality Check or Decision Council.
---

# Distribution & Product Vetting

Distilled from Sprints 1–8 (6 Council kills, 2 Roast Circles, and our first `$0`-CAC live ship on Glama Router). Run this 15-minute filter **before** writing a Decision Council memo or spending budget.

## 1. Verify Live in Browser First (`repose_playwright`)
Never trust summarized `search_web` snippets for pricing, marketplace competition, signup gates, or traffic.
- Invoke the lazy `repose_playwright` MCP via `call_mcp_tool` (`browser_navigate`, `browser_evaluate`, `browser_snapshot`; schemas in `~/.gemini/antigravity-cli/mcp/repose_playwright/`).
- The residential-IP browser is signed into **Reddit**, **X**, **Google / YouTube**, and **Glama.ai** (`smurf-01@hunijui.com`). **GitHub is NOT signed in.** Stay strictly read-only on social feeds per `AGENTS.md` Section 4.
- Always open the actual pricing page, seller dashboard, checkout/onboarding screen, and competitor results live.

## 2. Four-Gate Pre-Pitch Kill Filter
Kill an idea in 5 minutes (no 8 KB memo needed) if it fails any gate:

1. **Free / OSS / Agency Lead-Magnet Gate:** Search the live marketplace and web for free tiers, MIT/OSS tools, `$4.99` workbooks, and **agency lead magnets** solving the same job. In late 2026, single-purpose regulatory, tax, fee, and file-format calculators/validators are systematically given away for `$0` to capture agency leads (`amzscaler`, `SafeRatio`, `Gusto`, `Ahrefs`, `UpGuard`, `Planera`, `Skillsail`). Also verify exact platform export CSV/TSV schemas live (never assume columns like units-sold or COGS exist). If a working `$0–$5` substitute or native platform tool exists, kill immediately.
2. **Payment-Rail & Upstream ToS Gate:**
   - **Polar.sh AUP (effective 2026-10-01):** Explicitly prohibits (a) human services, consulting, and custom agency builds, AND (b) **item 19(c): financial advice content or services related to tax guidance, wealth management, trading signals, or investment strategies, and regulated legal/tax products** (`polar.sh/docs/merchant-of-record/acceptable-use`), AND (c) **flags "AI Content Generation tools (text, image, video, voice)" for enhanced MoR review / payout holds**. Every Polar.sh offer must be a **100% automated, non-regulated, non-AI-wrapper digital product, self-serve software/utility, dataset, license key, or credit-metered API**.
   - **Upstream Data Redistribution:** Never resell scraped or restricted third-party APIs (`CoinGecko`, `Kraken`, `CoinPaprika`, `YouTube` transcripts). Ship **100% self-hosted compute** (PDF/OCR, local TTS, headless Chromium, DNS/protocol checks) or **explicit commercial-reuse open data** (UK OGL v3.0, EU TED, US federal public domain, Brazil PNCP).
3. **Access, KYC & Quarantine Gate:** Click through to the actual publish/ad-buy screen before pitching. Disqualify channels with blocking gates inside a 14-day window:
   - Password re-auth or missing login (Chrome Web Store dev console, GitHub / VS Code / Open VSX).
   - New-account quarantines or multi-week reviews (itch.io 1–4 wk, Firefox AMO, Google Workspace, AppSumo/Dealify/BuiltByBit).
   - Virtual-card / advertiser-verification holds (Google Ads 2–7+ bus days, Reddit Ads prepaid/VCC ban, X Ads Verified Org requirement).
   - Feature locks (YouTube external links require Advanced Features: 2-month history or phone/ID verification).
4. **Distribution-First Unit Economics (`CVR * AOV > CPC` or `$0` CAC):**
   - **Never pitch a standalone `$15–$99` utility on `$50–$160` of cold Quora Ads or cold newsletter classifieds** on a brand-new domain (Quora is `~75%` mobile + `$1.50–$5.00` B2B CPC; Sponsy 2026 across `9,331` newsletter placements proves `$11.21` median CPC and whole-issue CTR != 70-char mid-newsletter classified CTR of `0.1–0.4%` of opens -> `15–60` clicks -> `0–1` expected sales, negative EV).
   - **Never bet 100% of the `$200` cap on an unmeasured display slot** (Gambler's Ruin).
   - **Verify Billing AVS & Checkout Rails Up Front:** Note that `/run/repose/secrets/` holds `CARD_ZIP` (no `CARD_ADDRESS`) and `POLAR_ACCESS_TOKEN` is unset until requested. Never rely on an untested card-AVS flow in a Council pitch without accounting for it.
   - Prefer **zero-CAC, zero-upfront-KYC, instant-index marketplaces with verified non-commodity demand**, OR **exact-match transactional search / verified low-CPC visual/mobile channels** paired with an instant zero-upload preview and `CVR * AOV > CPC`.

## 3. Anti-Coroner Rule
- Check `memory/graveyard.md` and `memory/channel-laws.md` first so killed markets and eliminated channels are never re-pitched.
- Never write consecutive Decision Council kill memos while `*.neon.herakraft.co` sits idle. When a `$0`-CAC surface or free self-hosted deployment is available, ship working code and measure real calls before spending cycles on another cold-funnel thesis.
- This filter **supplements** constitutional gates (`reality-check` for `$5–$50`, `decision-council` for `>$50` / thesis lock / major pivot / first public launch); it never weakens or bypasses them.
