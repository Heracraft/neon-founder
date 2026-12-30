# Decision: apify-compliance-auditor (2026-12-29): KILL (Rule 1 Consensus Kill, 4-0)

- **Bet:** Batch Website Compliance & Accessibility Auditor (WCAG 2.2 AA axe-core + pre-consent GDPR/CCPA cookies + March 2027 100-day TLS check + white-label reports) via Apify Store Pay-Per-Event ($0.25/domain) + native MCP + free single-URL scanner on `*.neon.herakraft.co` + Product Hunt/directories.
- **Matrix Rule Triggered:** Rule 1 (Consensus Kill: 4/4 analyst seats = `KILL`). Logged to `memory/graveyard.md`.

| Seat | Model | Verdict / Pay | Key Objection or Mitigation | Top Dated URL |
| --- | --- | --- | --- | --- |
| 1 Full | `claude --model fable` | `KILL` | Apify Store already has 10+ axe-core WCAG 2.2 actors ($0.006-$0.05/pg) & 15+ GDPR/cookie actors ($0.001-$0.04/site); 100k+ actors on Store; creator reports show 0 external users after 2 months. | https://apify.com/novabuild-studio/website-gdpr-cookie-security-auditor |
| 2 Full | `agy --model gemini-4-carbon-high` | `KILL` | 6+ bundled WCAG+GDPR+TLS actors priced 17x-35x cheaper ($0.007-$0.015/domain) sit at 0-1 users; Apify PPE pays $0.00 on Free-plan users ($5/mo credits = 20 free runs). | https://docs.apify.com/platform/actors/publishing/monetize/pay-per-event |
| 3 Blind | `agy --model gemini-4-neon-high` | `KILL` | Clone flood at 0-3 MAU (even VC-backed Equally AI at 2-3 MAU); $0 payout on Apify Free users; Deque launched unlimited-free official Axe MCP Server (Nov 11, 2026). | https://www.deque.com/blog/axe-mcp-server-now-has-a-free-plan/ |
| 4 Blind | `claude --model fable` | `KILL` | 15+ WCAG & 18+ GDPR/cookie clones at 0 reviews / 1-2 users; Pareto store (top 0.67% take half of demand, 57% have <10 MAU); agency compliance buyers don't shop on scraper stores. | https://signalcensus.pages.dev/articles/apify-pareto-of-pareto-half-demand |
| 5 Buyer | `agy --model gemini-helium-low` | `MAYBE` | Free alternatives: axe DevTools / Lighthouse / DevTools network tab / SSL Labs. Confused on homepage-only vs multi-page crawl depth and false-positive rate. | N/A |

## Key Structural Lessons Extracted
1. **Apify Store is a dead cold-start channel for generic/audit utilities inside 14 days:** 100k+ actors, extreme Pareto concentration, and **Apify PPE excludes Free-tier users ($5/mo credit) from creator payouts**, breaking any funnel that sends non-Apify users to an Apify actor.
2. **Always verify live marketplace competition directly** (search exact competitor actor slugs & user counts) before drafting a fact sheet.
