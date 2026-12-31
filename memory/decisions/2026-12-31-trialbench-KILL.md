# Decision: trialbench (2026-12-31): KILL

- **Bet:** Sell a `$149/$249` one-time downloadable US Clinical Trial Sponsor & Site Payout Benchmark Database (`2020–2025` CMS Open Payments Research CSVs joined to `ClinicalTrials.gov` v2 + free live web explorer) via **Whop** zero-upfront-KYC checkout (`biz_quYRiwEkOb5qd1`), acquired via `$130` Reddit Ads (`r/clinicalresearch` 40K + `r/biotech` 265K, Quora Ads backup) + `$12` custom `.com` domain inside a 12-day window (`2026-12-31` -> `2027-01-12`).
- **Council Matrix Evaluation:** **Rule 1 (Consensus Kill)** — **3 `KILL`**, **1 `WOUNDED`**, **0 `SHIP`** across 4 valid analyst seats (`Quorum >= 3` met), Naive Buyer Seat 5 = `MAYBE`.

## 5-Seat Ballot Summary

| Seat | Model | Verdict / Pay | Key Objection or Mitigation | Top Dated URL |
| --- | --- | --- | --- | --- |
| 1 Full | Claude Fable (`claude --model fable`) | `WOUNDED` | Scope Research's own 2026-09-07 article admits Open Payments captures only ~46% Ph1 / ~20% Ph2 / ~18% Ph3 of full cost; `42 CFR 403.910` allows up to 4-yr delayed publication on unapproved drugs (gutting PY2025 freshness); Firecrawl Alexandria + `whopaidmydoc.com` + CMS search already cover PY2025; `$130` = ~80–125 cold clicks (~0.1–0.4 expected sales). | https://www.scoperesearch.co/insights/clinical-trial-cost-data |
| 2 Full | Gemini Carbon High (`agy --model gemini-4-carbon-high`) | `KILL` | ~85%+ of Open Payments research dollars lack linkable NCT IDs; dividing partial US Sunshine payments by global ClinicalTrials.gov enrollment yields absurd `$2,148/pt` Ph3 medians (`p25 $272`) vs real `$25K–$75K/pt` site budgets; `civly.ai` already hosts cleaned 2018–2025 tables; Reddit Healthcare/Clinical-Trial Ad Policy blocks self-serve clinical trial ads without IRB docs or a managed Sales Rep; >81–98% probability of `$0` rev on `$142` spend. | https://business.reddithelp.com/s/article/healthcare-products-and-services-policy |
| 3 Blind | Gemini Neon High (`agy --model gemini-4-neon-high`) | `KILL` | `42 CFR §403.910` 4-yr delay + lump-sum non-CPT structure fails site budget negotiation job; `ClinicaLister` (`$70/mo`) + Scope free medians + OSS MCPs exist; `$130` over 12 NYE days (`$10.83/day`) trapped in Reddit learning phase (~40–85 clicks -> 0.08–0.68 expected sales). | https://directiveconsulting.com/resources/guides/reddit-ads-cost-b2b-2026/ |
| 4 Blind | Claude Fable (`claude --model fable`) | `KILL` | Budget negotiators benchmark per-patient/per-visit/CPT procedure rates (IQVIA GrantPlan), not lump-sum annual transfers with no per-site enrollment denominator; `$130` = 30–130 cold clicks to IC employees on personal cards -> 0.1–0.7 expected sales. | https://www.cms.gov/files/document/open-payments-methodology-data-dictionary-document-january-2026.pdf |
| 5 Buyer | Gemini Helium Low (`agy --model gemini-helium-low`) | `MAYBE` | Immediately doubted whether "cost-per-enrollee" is valid if it just divides lump-sum Open Payments by ClinicalTrials.gov target enrollment; confused about `$149` vs `$249` split. | N/A |

## Raw Ballot Receipts

```json
{
  "1": {
    "sharpest_objection": "The product is mislabeled relative to what the data can support, and the one commercial comparable says so itself. Scope Research (the fact sheet's only buyer-proof) published on 2026-09-07 that Open Payments captures only ~46% of estimated full cost for phase 1, ~20% for phase 2 and ~18% for phase 3, excludes CRO and vendor pass-throughs, and undercounts money routed through academic medical centers and cooperative groups. Open Payments research rows are aggregate transfers per sponsor/site/PI, not per-patient or per-procedure rates, so they cannot be used as a 'site payout benchmark' for budget negotiation, which is the job buyers pay IQVIA GrantPlan / Medidata PICAS for. On top of that, research payments on unapproved products can be withheld from publication for up to four years, so 'PY2025 freshness' (the claimed edge over Scope) is weakest exactly where it is pitched, and the NCT field is frequently blank or wrong, so the trial-level join covers a biased minority of rows (Scope matched only 5,413 US trials across 2020-2024). Compounding this: Scope's $1,490/yr price is a listed price, not evidence anyone pays it; Scope's own article describes the clinical trials module as a 'free lookup', and I could not verify the paid tier (the app page rendered no content to my fetch). Finally, the test itself cannot produce a readable result: ~80-125 cold clicks from CRA/coordinator-heavy subreddits to a $149-$249 one-time checkout on a days-old domain needs a 0.8-1.25% click-to-purchase rate just to break even, and zero sales at that sample size would not distinguish 'no demand' from 'too few clicks'.",
    "base_rate_summary": "Not checked against a like-for-like benchmark, because none exists for cold Reddit Ads -> $149+ B2B data-file purchase; the closest figures are agency/vendor blogs and are directional only. Those put Reddit B2B CPC at roughly $0.50-$4.00 (median ~$1.25), B2B CTR at 0.2-0.5%, and post-click 'conversion' at 1-4%, where conversion mostly means leads/signups, not a three-figure purchase. A direct purchase from a cold click at this price is plausibly an order of magnitude lower (my estimate: ~0.1-0.3%), implying roughly 0.1-0.4 expected sales from 80-125 clicks, i.e. a ~70-90% chance of zero sales. One agency source (Directive, July 2026) calls $1,500-$3,000/month the minimum learning budget for B2B Reddit, 11-23x the $130 here, and another reports a ~5.4-day average click-to-conversion lag against a 9-10 day window with 24-48h ad review. In-house prior: this repo's last paid test (Reality Check #13, $35 Quora Ads -> NeonTools /buy) was a KILL. Supply side: PY2019-2025 research payments with sponsor/site/PI/NCT filters are already queryable through CMS's own search tool, a Firecrawl Alexandria provider (~5 credits/call), whopaidmydoc.com per-study pages and Scope's free lookup, so the 'no self-serve rival' claim holds only for the narrow one-time-download format, not for the underlying need.",
    "dated_receipts": [
      {
        "date": "2026-09-07",
        "claim": "Scope Research's own article states Open Payments disclosed payments capture only ~46% (phase 1), ~20% (phase 2) and ~18% (phase 3) of estimated full trial cost; excludes CRO/vendor fees, non-US sites, drug supply and lab/imaging vendors; undercounts academic-center and cooperative-group money; reports 5,413 matched US trials for PY2020-2024 and describes the clinical trials module as a 'free lookup'.",
        "url": "https://www.scoperesearch.co/insights/clinical-trial-cost-data"
      },
      {
        "date": "2026-06-30",
        "claim": "Firecrawl Alexandria lists a CMS Open Payments research-payments provider covering PY2019-2025 (PY2025 default) with search by manufacturer, site, investigator, study, NCT ID and therapeutic area at ~5 credits per call; it warns that manufacturers often leave the ClinicalTrials.gov ID field blank and that a no-match on NCT does not mean a trial has no payments.",
        "url": "https://alexandria.firecrawl.dev/openpaymentsdata-cms-gov"
      },
      {
        "date": "2026-07-21",
        "claim": "Directive Consulting (updated 2026-10-02): B2B Reddit CPCs commonly $0.50-$4.00; the ~$5/day platform minimum is too small for meaningful B2B planning; recommended learning budget is $1,500-$3,000 over a month ($50-$100/day). Gives no purchase-conversion benchmark for cold traffic.",
        "url": "https://directiveconsulting.com/blog/reddit-ads-cost-b2b-2026/"
      },
      {
        "date": "2026-01-01",
        "claim": "CMS Open Payments Methodology & Data Dictionary (January 2026) and 42 CFR 403.910: payments tied to research on new drugs/devices/biologicals or new applications may be delayed from publication until the first annual publication after FDA approval or four calendar years after payment, whichever is earlier; CMS disclaims accuracy of reported data.",
        "url": "https://www.cms.gov/files/document/open-payments-methodology-data-dictionary-document-january-2026.pdf"
      },
      {
        "date": "2026-11-25",
        "claim": "IntuitionLabs review of clinical trial site payment benchmarks (updated 2026-11-25) lists what sites actually use for budget negotiation: Medidata PICAS (350,000+ negotiated investigator agreements), IQVIA GrantPlan (38M negotiated data points), SCRS Site Invoiceables Toolkit, institutional overhead rates and per-patient grant costs. Open Payments is not mentioned as a benchmark source in the portion read (first 100k of 128k characters).",
        "url": "https://intuitionlabs.ai/articles/clinical-trial-site-payment-benchmarks"
      },
      {
        "date": "2022-12-20",
        "claim": "ACRP Clinical Researcher (older than 12 months, corroborated by the 2026 Firecrawl note above): in Open Payments, individual payment records rarely indicate the appropriate ClinicalTrials.gov NCT number, and linkage requires manual searching and custom matching.",
        "url": "https://acrpnet.org/2022/12/20/who-are-the-active-u-s-principal-investigators"
      }
    ],
    "mitigation_to_survive": "Two fixes, both doable inside the 36h build window, would move this from a likely-zero test to a readable one:\n\n1. Reposition and prove the data before selling it. Drop 'site payout benchmark'. Sell what the data actually is: sponsor-to-site/PI disclosed research payment intelligence (who paid which site and PI how much, by sponsor, study and year), aimed at site business-development leads, site networks, CRO feasibility and competitive-intel analysts rather than CRAs and coordinators. Before spending a dollar on ads, compute and publish on the landing page: the share of PY2020-2025 research rows and dollars carrying a valid NCT ID, the share affected by delayed publication for PY2025, and a plain 'disclosed floor, not full budget, excludes CRO pass-throughs' caveat. If NCT-matched dollars are under ~30-40% of the total, lead with the site/PI/sponsor tables (which do not depend on the NCT join) and demote the trial-level join.\n\n2. Change the test so $130 can return a signal. Replace purchase-only measurement with a two-step funnel: the existing free 25-row sample gated by work email, plus a low entry tier (about $29-$49 for a single sponsor or single therapeutic-area slice) alongside the $149/$249 packs. Pre-commit kill thresholds before launch, for example: under 8 sample downloads with a work-domain email, or zero checkout initiations from 100 clicks = kill; one or more paid orders or 3+ checkout starts = continue. Shift the budget split toward high-intent search (Google Ads on queries like 'open payments research payments data download' or 'clinical trial site payments by sponsor') instead of 77% on subreddit interest targeting, and confirm today that Reddit Ads accepts the virtual card so review time does not eat into the 9-10 day window.\n\nSeparately, verify that Scope's $1,490/yr tier has paying customers (or at least a functioning checkout) before citing it as buyer proof; as it stands it is a list price only.",
    "verdict": "WOUNDED"
  },
  "2": {
    "base_rate_summary": "1) Data Linkage & Benchmark Validity Base Rate: CMS Open Payments logged $9.50B in single-year Research Payments in PY2025 alone (published 2026-06-30; ~$48B-$55B across 2020-2025), yet 5-year NCT-matched pipelines (Scope Research 2020-2024) link only 5,413-6,100 trials ($5.8B, or ~12%-15% of research dollars and <1% of 618,020 ClinicalTrials.gov studies) because NCT IDs are missing/unmatched on ~85% of dollars (preclinical, observational, free-text internal protocol IDs, CRO pass-throughs, and non-covered private commercial trial sites). Dividing partial US Sunshine Act payouts by global all-site ClinicalTrials.gov enrollment produces a Phase 3 median of $2,148-$2,795/patient (p25: $272/patient)\u2014a 10x-25x undercount versus actual Phase 3 site/protocol FMV budgets ($25,000-$75,000+/patient; $20,000-$30,000 fixed site startup alone). 2) Buyer Proof & Free-Substitute Base Rate: 0 verified <12-month buyer receipts exist for Scope Research's $1,490/yr add-on (sub-threshold Similarweb traffic, zero public reviews), while CMS's official openpaymentsdata.cms.gov explorer already provides free zero-signup in-browser filtering by sponsor/hospital/study with filtered CSV downloads (including PY2025), and Civly (civly.ai) already offers cleaned 2018-2025 Open Payments x ClinicalTrials.gov Parquet/Snowflake tables. 3) Cold B2B Paid Ads Base Rate (2026): Niche B2B Reddit Ads CPCs average $1.71-$3.11 ($0.60-$4.00 range) and yield $50-$150+ CPL (1%-3% CVR) only for free lead forms/demos (recommended $1,500-$3,000 test budget over 3-4 weeks). Cold feed clicks from mobile/employee-heavy subreddits (r/clinicalresearch CRAs/CRCs) sent straight to a $149-$249 Whop checkout on a 2-day-old domain convert at ~0.05%-0.2% (400-2,000 clicks/sale). On $130 ad spend (~45-105 clicks), expected sales = 0.02-0.21 (Poisson P(0 sales) = 81%-98%), compounded by automated Healthcare/Clinical Trial ad-policy rejections on both Reddit Ads and Google Ads.",
    "dated_receipts": [
      {
        "claim": "CMS published Program Year 2025 Open Payments data ($14.67B total across 17.07M records, including $9.50B in single-year Research Payments), and openpaymentsdata.cms.gov already provides a free zero-signup Dataset Explorer allowing users to filter PY2025 Research Payments by sponsor, teaching hospital, or study and export Excel-safe filtered CSVs in-browser.",
        "date": "2026-06-30",
        "url": "https://openpaymentsdata.cms.gov/resources/data-overview"
      },
      {
        "claim": "Scope Research's 2020-2024 CMS Open Payments x ClinicalTrials.gov dataset (Jan 2026 release) matched only 5,413 to ~6,100 trials ($5.8B cumulative\u2014missing ~85%+ of multi-year CMS research dollars) and reports a Phase 3 median of $2,148-$2,795/patient (p25: $272/patient) and $618,235/trial because partial US Sunshine Act payments are divided by global all-site ClinicalTrials.gov enrollment\u201410x-25x below actual $25,000-$75,000+/patient Phase 3 site budgets.",
        "date": "2026-01-31",
        "url": "https://scoperesearch.co/clinical-trial-cost-benchmarks-by-phase"
      },
      {
        "claim": "Civly already distributes cleaned, deduplicated, NPI-resolved 2018-2025 CMS Open Payments datasets (~105.7M payment records + 6.6M research rows, including PY2025) cross-linked to ClinicalTrials.gov and OpenAlex via Snowflake Marketplace (with preview slices) and Parquet/DuckDB API exports.",
        "date": "2026-07-01",
        "url": "https://civly.ai"
      },
      {
        "claim": "Reddit Ads classifies Healthcare Products & Services, Pharmaceuticals, and Clinical Trials as restricted categories requiring OHRP-registered IRB oversight or direct management by a Reddit Sales Representative; self-serve B2B ads and landing pages mentioning 'clinical trials', 'pharma', or 'medical devices' routinely trigger automated policy disapprovals.",
        "date": "2026-06-01",
        "url": "https://business.reddithelp.com/s/article/healthcare-products-and-services-policy"
      },
      {
        "claim": "2026 Reddit B2B advertising benchmarks report niche B2B/SaaS CPCs averaging $1.71-$3.11 ($0.50-$4.00 range) and $50-$150+ CPA just for free lead generation (recommended $1,500-$3,000 minimum test budget), leaving a $100-$130 cold-traffic direct-to-$149-checkout test severely underpowered with >80% probability of zero conversions.",
        "date": "2026-09-01",
        "url": "https://adbacklog.com"
      }
    ],
    "mitigation_to_survive": "",
    "sharpest_objection": "Fatal category error in the core data product compounded by zero verified buyer proof and broken $130 cold-ad unit economics in a restricted healthcare ad vertical: (1) CMS Open Payments x ClinicalTrials.gov structurally fails as a clinical trial site budget/FMV benchmark\u2014~85%+ of Open Payments research dollars lack linkable NCT IDs ($5.8B / ~5,400-6,100 trials matched across 5 years vs. $9.50B/yr in PY2025 alone), private non-teaching commercial research sites without covered-physician attribution are missing, CPT/procedure/startup/overhead breakdowns do not exist, and dividing partial US Sunshine Act payments by global all-site ClinicalTrials.gov enrollment yields nonsensical Phase 3 medians of $2,148-$2,795/patient (p25: $272/patient) vs. real $25,000-$75,000+/patient site budgets, causing actual clinical research practitioners inspecting the free explorer to immediately bounce; meanwhile, raw PY2025 sponsor/hospital/PI CSV filtering is already free in-browser at openpaymentsdata.cms.gov and cleaned 2018-2025 Open Payments x ClinicalTrials.gov tables already exist on civly.ai. (2) Scope Research's $1,490/yr paywall is unverified seller pricing on a low-traffic M&A valuation site (zero buyer receipts), and burning $142 (71% of remaining $200 budget) on ~45-105 cold Reddit/Quora clicks into employee-heavy r/clinicalresearch faces automated Reddit Healthcare/Clinical-Trial policy blocks (requiring IRB docs or a managed Reddit Sales Rep) plus a ~0.05%-0.2% cold B2B direct-checkout CVR on a 2-day-old domain + Whop checkout (>81%-98% probability of $0 revenue).",
    "verdict": "KILL"
  },
  "3": {
    "base_rate_summary": "Cold-ad unit economics and market base rates both fail catastrophically. On paid acquisition, 2026 B2B Reddit Ads benchmarks place specialized B2B CPCs at $1.50\u2013$3.11 (broad B2B $0.50\u2013$4.00; CPM $6\u2013$25) with a 20%\u201350% new-account learning-phase penalty when spending below the $50\u2013$100/day ($1,500\u2013$3,000 test) threshold. Spending $130 over 12 days ($10.83/day) over New Year's week buys only ~40\u201385 cold clicks\u2014trapped permanently in learning and skewed toward individual contributors (CRCs, CRAs, bench scientists, job-seekers) rather than site budget signatories. Standard B2B Reddit click-to-lead CVR for free lead magnets is 1%\u20133% (CPL $50\u2013$150+); direct cold-click purchase of a $149\u2013$249 B2B CSV on a consumer/creator Whop checkout typically clears ~0.2%\u20130.8%, yielding 0.08\u20130.68 expected sales (modal outcome: 0 sales; implied CPA $188\u2013$750+ against $142 cash spend plus 2.7%+$0.30 Whop fees). On willingness to pay, zero <12-month proof exists of clinical sites paying $149\u2013$249 for static Open Payments CSVs: raw 2020\u20132025 CMS data ($14.67B in PY2025) and ClinicalTrials.gov v2 are free, Scope Research already offers free Open Payments \u00d7 NCT medians, ClinicaLister offers a live SaaS starting at $70/mo (Paddle B2B billing), open-source ClinicalTrials.gov MCP servers let analysts script the join rapidly, and real site negotiators rely on procedure-level FMV tools (IQVIA GrantPlan, Suvoda/Greenphire) or 3x\u20135x Medicare CPT tables. Finally, Whop requires KYC before withdrawals and imposes payout reserves/holds on brand-new accounts, while Reddit's healthcare ad review can stall a 12-day campaign.",
    "dated_receipts": [
      {
        "claim": "Scope Research already joins CMS Open Payments to ClinicalTrials.gov NCT numbers with free filtered aggregate medians and documents in its Sept 7, 2026 methodology article ('Where clinical trial cost data comes from, and what Open Payments misses') that Open Payments captures only a floor\u2014missing CRO fees, non-US sites, non-physician/internal operational costs, and unreported trials.",
        "date": "2026-09-07",
        "url": "https://www.scoperesearch.co/"
      },
      {
        "claim": "CMS published Program Year 2025 Open Payments data ($14.67 billion across 17.07 million records, plus refreshed historical years) completely free on openpaymentsdata.cms.gov, confirming the underlying 2020\u20132025 CSV source is public commodity data.",
        "date": "2026-07-01",
        "url": "https://content.govdelivery.com/accounts/USCMSMEDICAID/bulletins/41e9d56"
      },
      {
        "claim": "2026 B2B Reddit Ads benchmarks place B2B CPCs at $0.50\u2013$4.00 (specialized B2B/tech averaging $1.50\u2013$3.11) and CPMs at $5\u2013$25, recommending $50\u2013$100/day and $1,500\u2013$3,000 initial test budgets\u2014making a $130 / 12-day ($10.83/day) cold campaign severely underfunded to generate conversions.",
        "date": "2026-07-21",
        "url": "https://directiveconsulting.com/resources/guides/reddit-ads-cost-b2b-2026/"
      },
      {
        "claim": "2026 Reddit Ads cost analysis documents that low daily spends starve delivery of conversion signals and new accounts face a 20%\u201350% learning-phase CPC premium during their first month, compounding CPA failure on a 12-day $130 test.",
        "date": "2026-10-22",
        "url": "https://quimbydigital.com/reddit-ads-cost-b2b-2026/"
      },
      {
        "claim": "Whop mandates identity verification (KYC) before sellers can withdraw funds and maintains platform account reserves/payout holds for new accounts lacking sales history, creating settlement and B2B trust friction inside a 12-day sprint.",
        "date": "2026-06-03",
        "url": "https://docs.whop.com/developer/verification/overview"
      }
    ],
    "mitigation_to_survive": "",
    "sharpest_objection": "Three simultaneous structural kill shots make this bet dead on arrival: (1) Wrong dataset for the buyer's job\u2014CMS Open Payments Research CSVs are legally crippled as a 'Site Payout Benchmark Database' because 42 CFR \u00a7403.910 lets sponsors delay publishing pre-approval research payments up to 4 years (gutting 2022\u20132025 active trials), records only annual lump sums to covered US physicians/teaching hospitals (omitting CRO fees, non-covered independent research sites/SMOs, and non-US costs), suffers missing/free-text NCT links, and provides zero CPT/per-visit Fair Market Value rate cards that clinical sites actually need to negotiate budgets; (2) Zero moat against free/cheaper 2026 incumbents\u2014Scope Research already publishes free Open Payments \u00d7 ClinicalTrials.gov filtered medians while warning about these exact omissions, ClinicaLister already sells a live continuously updated platform including Open Payments + ClinicalTrials.gov starting at $70/mo, and free ClinicalTrials.gov v2 MCP servers/LLMs commoditize one-off CSV joins; (3) Mathematically unviable acquisition\u2014$130 of cold Reddit Ads over 12 New Year's holiday days ($10.83/day) buys ~40\u201385 learning-phase clicks from IC-heavy subreddits (r/clinicalresearch, r/biotech) straight to a consumer/creator Whop checkout, giving an expected ~0 sales and negative ROI even before Whop KYC/new-account reserve holds or Reddit healthcare ad-review delays.",
    "verdict": "KILL"
  },
  "4": {
    "sharpest_objection": "The product cannot answer the question its buyers pay for. Budget negotiators at sites, sponsors and CROs benchmark per-patient, per-visit and per-procedure rates, which is what IQVIA GrantPlan, Greenphire and Suvoda sell from actual contract data. Open Payments Research rows are lump-sum transfers by date, with no enrollment, visit or procedure denominator, and ClinicalTrials.gov has no per-site enrollment to supply one. So the join yields \"sponsor X paid site Y $Z in year N\", not a payout benchmark.\n\nThree further problems compound this:\n- **Weak join key:** the NCT identifier is reportedly often left blank by manufacturers, so much of the join falls back on fuzzy study-name matching. I did not measure the blank rate.\n- **Missing recent data:** from my own knowledge of the Open Payments rule (not checked in this session), research payments on new products can be delayed from publication for up to four years. That would thin exactly the 2022-2025 rows the product advertises.\n- **No moat:** both sources are free public downloads, CMS runs its own search tool, and an AI coding agent can reproduce the join in an afternoon.\n\nThe channel is as weak as the product. $130 buys roughly 30-130 cold Reddit clicks, aimed at employees who do not buy $149-$249 data files on a personal card, during the New Year holiday week.",
    "base_rate_summary": "Expected sales inside the 12-day window are about 0.1-0.7, against a break-even of one sale ($142 spend, before Whop fees).\n\n- **Clicks:** 2026 vendor benchmarks put Reddit B2B CPC at roughly $0.50-$4, so $130 buys about 30-130 clicks (65-130 at a favourable $1-2). The same sources say $5/day is the floor but $50-100/day is needed for usable signal.\n- **Conversion:** the quoted 2-5% click-to-lead rates are for free signups or demo requests. Cold click to a $149+ one-time purchase is plausibly 0.1-0.5% (my estimate; no benchmark found for this).\n- **Buyer proof:** five searches found no evidence of anyone selling a one-time downloadable Open Payments \u00d7 ClinicalTrials.gov dataset to individuals in the last 12 months. I did not search specifically for such sellers, so this is absence in a thin search, not proof of absence.\n- **Where demand does live:** enterprise fair-market-value tools sold by sales teams on contract data, with a free industry calculator and a free CMS search tool below them.\n- **Whop:** its help content says it may require business verification and proof of fulfillment at earnings thresholds. I found no documented first-payout hold, so this is a minor risk, not a blocker.",
    "dated_receipts": [
      {
        "date": "2026-06-30",
        "claim": "CMS published Program Year 2025 Open Payments data (17.07M records, $14.67B) as free public downloads with its own search tool, so the raw input is free and current for anyone, with a refresh planned for early 2027. The 30 June date is CMS's planned deadline; I did not find the exact publication day.",
        "url": "https://www.cms.gov/openpayments/data"
      },
      {
        "date": "2026-01-01",
        "claim": "CMS's January 2026 methodology and data dictionary documents the Research Payment file attributes. A third-party wrapper of the same data says manufacturers often leave the ClinicalTrials.gov identifier blank, which would make the NCT join lossy. The search did not retrieve the field-level text, so the blank rate is unverified.",
        "url": "https://www.cms.gov/files/document/open-payments-methodology-data-dictionary-document-january-2026.pdf"
      },
      {
        "date": "2026-01-01",
        "claim": "A 2026 Reddit Ads cost guide puts B2B/SaaS CPC around $0.50-$2 (tech about $2.50, finance up to $4), with a $5/day floor and a $20/day minimum for Max Campaigns. $130 therefore buys only about 30-130 clicks. The date is approximate (a 2026 guide).",
        "url": "https://stackmatix.com/blog/reddit-ads-cost-guide-2026"
      },
      {
        "date": "2023-05-01",
        "claim": "IQVIA GrantPlan sells fair-market-value benchmarks built from data in 60+ countries, with a US standard-of-care basis from claims data. Real buyers of site-payment benchmarks are served by enterprise tools on procedure-level data, not lump-sum public transfers.",
        "url": "https://www.iqvia.com/-/media/iqvia/pdfs/library/fact-sheets/iqvia-grantplan-fact-sheet.pdf"
      },
      {
        "date": "2024-08-02",
        "claim": "Applied Clinical Trials covered the Site Council Value Calculator, an industry-provided tool for the site-side negotiation use case, which undercuts a paid static file. That it is free is my recollection; the search result did not state it.",
        "url": "https://www.appliedclinicaltrialsonline.com/view/site-council-value-calculator"
      },
      {
        "date": "2026-12-31",
        "claim": "Whop help content says Whop and its processors may require business verification, proof of fulfillment and extra details at earnings thresholds. No first-payout hold is documented, so this is a minor risk. The date is the day I retrieved it.",
        "url": "https://intercom.help/whop/en/articles/10339221-withdraw-funds-to-your-bank-creators"
      }
    ],
    "mitigation_to_survive": "",
    "verdict": "KILL"
  },
  "5": {
    "free_alternative_id_use_instead": "Raw CMS Open Payments Research CSVs paired manually with ClinicalTrials.gov exports (which is free, just tedious), or free site benchmarking surveys/internal historical CTA budgets.",
    "what_i_think_this_does": "It takes 6 years (2020-2025) of US CMS Open Payments Research payment disclosures, joins them to ClinicalTrials.gov NCT records, and sells the cleaned, searchable dataset (Excel/CSV/SQLite) for a $149 one-time fee (or $249 for a team pack with full site/PI payout tables) as a cheap alternative to Scope Research ($1,490/yr) and IQVIA GrantPlan ($20k+/yr).",
    "whats_confusing": "Two things: (1) Whether \"cost-per-enrollee\" is actually meaningful given CMS Open Payments lumps together CRO pass-throughs, startup, labs, and indirects\u2014and whether it's just dividing total dollars by ClinicalTrials.gov target enrollment; (2) What's actually in the $149 tier vs. the $249 team pack, since the pitch promises payouts by teaching hospital and PI upfront, then says the $249 tier has \"full site/PI payout tables.\"",
    "would_i_pay": "MAYBE"
  }
}
```
