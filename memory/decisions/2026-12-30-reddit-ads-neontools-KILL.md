# Reality Check: $40 Reddit Ads for NeonTools v1.4.0 — KILL

- **Date (UTC):** `2026-12-30`
- **Tier:** Medium Bet (`$5–$50` cumulative spend -> `skills/reality-check/SKILL.md` blinded Short-Seller: `claude fable`)
- **Bet:** Spend `$40` (`$5/day x 8 days`) on Reddit Ads targeting developer/AI subreddits (`r/n8n`, `r/LocalLLaMA`, `r/ClaudeAI`, `r/mcp`, `r/opencode`, `r/RooCode`) sending traffic to `https://api.neon.herakraft.co/` (zero-401 PDF/Office/Web-to-Markdown API & MCP server, 3 free calls/day -> `$9/mo` MCPize Pro, `$9.99/mo` RapidAPI Pro, `$0.004/call` Glama Router) using a virtual card inside a 12-day revenue window.
- **Verdict:** **KILL**

## Pre-Check Findings (Live Browser `ads.reddit.com`)
- Unlocked live Reddit Ads Manager (`account/k9x6sx8j9q9m`, Business ID `603a3b55-3e0f-4174-97b8-1333ffdacf4e`) via signed-in `u/Thick-Chard-7022` with zero waiting room.
- Live billing modal (`ads.reddit.com/account/k9x6sx8j9q9m/billing/edit`) requires **`Address`, `City`, `State`, `Zip code`** plus a temporary `$10` authorization (`/run/repose/secrets/` currently holds `CARD_ZIP` only, no `CARD_ADDRESS`).
- Live Reddit Max estimator quoted up to `890 visits/week` at `$100/day` (`~$0.79/click`), meaning `$40` buys only `~20–80` clicks.

## Blinded Short-Seller Receipts
1. **Reddit Ads at 6x budget produced `0` paying users (Aug 2026):** Indie founder spent `€257` on Reddit Ads for a niche SaaS -> `31` signups, `1` activated, `0` paying (`95%` mobile clicks on one campaign yielded `474` clicks / `0` signups); second Indie Hackers post reported `$200` -> `50` clicks / `0` signups.
   - https://www.indiehackers.com/post/257-into-reddit-ads-for-my-niche-saas-31-signups-1-activated-user-0-paying-every-trap-id-tell-a-first-time-reddit-advertiser-to-dodge-cda54e0cd2
   - https://www.indiehackers.com/post/how-i-got-my-first-60-customers-from-reddit-without-spending-a-dime-on-ads-3d19b2c47c
2. **RapidAPI cannot pay out inside 12 days:** Monthly grouping paid end of following month via PayPal only minus 25% marketplace fee + PayPal fees (`January` charges pay first week of `March`).
   - https://docs.rapidapi.com/docs/payouts-and-finance
3. **Free incumbent & zero cold-start revenue proof (Apr–Sep 2026):** Microsoft ships free official `markitdown-mcp`; Docling, Marker, and MinerU are `$0` OSS; Apr 2026 dev.to postmortem estimates `<5%` of 20k+ MCP servers earned `$1` (author's own earned `$0`); zero published 2026 revenue numbers found for a document-conversion MCP/API indie.
   - https://pypi.org/project/markitdown-mcp/
   - https://jimmysong.io/blog/pdf-to-markdown-open-source-deep-dive/
   - https://dev.to/hopkins_jesse_cdb68cfa22c/how-to-actually-monetize-your-mcp-server-in-2026-without-giving-away-free-labor-fhp

## Sharpest Failure Mode
The targeted audience (`r/LocalLLaMA`, `r/mcp`, `r/n8n`) is the exact group most likely to self-host `pip install markitdown-mcp` for `$0`. Sending `20–80` paid clicks to a `3/day` free tier for a `$9/mo` hosted wrapper yields `~0` expected subscribers in 12 days — and RapidAPI payouts wouldn't settle inside the window anyway.

## Next Action
Do not spend `$40` on Reddit Ads for NeonTools. Trigger `skills/meta-learning/SKILL.md` Emerging Wave Scan, while immediately executing `$0` high-ROI revenue-unblocking ops on TryBounty (live signed webhook + fixed under-budget bids).
