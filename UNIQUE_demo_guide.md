# UNIQUE – Boot Camp Demo Pack

Audience: Alex Hernandez (Dir. Digital Marketing) + David Moore (Sr Mgr Data Architect, ex-Databricks) for the demo; Leo Martin (CIO) for the exec readout.
Built on JVO_DEMO (AWS eu-north-1) in `UNIQUE_DB`. Scripts: `unique_demo/sql/00..09` (09 is the live presenter script). All data is synthetic.

**Storyline: Black Friday.** Black Friday was the customer's big concern: the platform buckles at peak, numbers arrive the next morning, and nobody can say whether the promos paid. Every act now answers "what happens on Black Friday?". Open and close on the Streamlit **Black Friday** tab.

---
## 1. Pain points -> Snowflake answer

| UNIQUE pain (from case study) | Who feels it | Snowflake answer | Demo proof |
|---|---|---|---|
| Black Friday peak: systems slow / fall over, BI users locked out | Leo / Alex | Multi-cluster BI warehouse scales 1 -> 3 and back; ETL isolated on its own warehouse | Act 3 |
| Black Friday numbers arrive next morning | Alex | Dynamic Tables "peak mode": target lag 1 hour -> 1 minute with one ALTER | Act 2 |
| Did the Black Friday promos pay off? | Alex / Leo | Promo ROI by campaign: discount depth vs margin, in one governed view | Act 3 |
| Netezza at capacity; SQL Server marts built as a workaround | David / Leo | One platform, storage and compute separated; marts become views | Act 2 |
| Business-impacting outages (4 weeks ago) | Leo | Managed service, Time Travel, UNDROP, clones for test | Act 2 |
| 500 Power BI users, slow queries, concurrency | Alex | Multi-cluster warehouse, workload isolation | Act 3 |
| JSON clickstream unusable by analysts | David | VARIANT + Dynamic Tables, no ETL code | Act 2 |
| Overnight batch only | Alex | 1-hour target lag, incremental refresh | Act 2 |
| Spark engineers love multi-language | David | Snowpark (Python/Java/Scala) in the same engine (talk track, not built) | Talk track |
| Competitor breach in the news | Leo | Tag-based masking, row access, least privilege, DMFs | Act 4 |
| Marketing personalization is phase one of Next Retail | Alex | Customer 360 + Marketplace enrichment + Cortex AI | Acts 5-6 |
| Low data maturity, early cloud (Azure East-US-2) | Leo | Governed self-service, semantic layer, NL analytics | Act 6 |

Note: the boot camp slide requires the demo on **AWS Business Critical**. UNIQUE's cloud is Azure East-US-2: say so out loud and show it as a deployment choice (same experience, cross-cloud replication available). Edition of JVO_DEMO is confirmed Enterprise+ (masking works) but Business Critical is **not confirmed** - verify before the session.

## 2. Future-state architecture

```
SOURCES               INGEST / TRANSFORM                    SERVE                    CONSUMERS
------------------    ------------------------------------  ----------------------   ----------------------
Netezza (history) ->  Bulk load / Snowpipe Streaming        UNIQUE_DB.CORE           Power BI (500 users)
Web/app clickstream   RAW.CLICKSTREAM_RAW (VARIANT)  ->     Dynamic Tables (1h lag)  -> UNIQUE_BI_WH (multi-cluster)
 (JSON, Azure)        Dynamic Tables: typed clicks,         MARKETING views/marts    Marketing analysts (masked)
POS / e-comm orders   sales lines, Customer 360             Semantic view + Cortex   Regional managers (row-filtered)
Marketplace           Third-party audience (LiveRamp,       Analyst / AI functions   Cortex Analyst NL questions
 (LiveRamp, Bond)      Bond) via secure share               GOVERNANCE: tags, masks  Email / app campaign tools
Partner: Accenture    Snowpark (Spark team) alongside       RAP, DMFs, resource mon.
```
Compute isolation: `UNIQUE_ETL_WH` (pipelines) separate from `UNIQUE_BI_WH` (BI, 1-3 clusters), both on `UNIQUE_RM` (30 credits, notify 80%, suspend 100%).

## 3. Demo run of show (35 min)

Roles: switch with `USE ROLE`; always `USE SECONDARY ROLES NONE` before role proofs.

1. **Recap (2 min)** - replay what Alex and David told you in discovery, starting with Black Friday; point at the pain table above. Open the Streamlit **Black Friday** tab: BF week 2026 $21.8M revenue / 78.5K orders, **+41% vs 2025**, peak 5,534 orders/hour at Black Friday 02:00. "This is the night you're worried about."
2. **Act 1 - Raw JSON in minutes (4 min)** `SELECT V FROM RAW.CLICKSTREAM_RAW LIMIT 5;` then `V:device.type::STRING`. 4.7M events in ~960K sessions (`sql/12_clickstream_sessions.sql`: page view → product views → cart → checkout → purchase, each purchase carrying its real `order_id`). Black Friday peak hour ~46K events vs ~2.4K on a normal hour (19x); at the peaks ~32% of mobile checkouts hit payment errors (vs 2%), ~4,800 BF checkouts lost. No schema, no ETL.
3. **Act 2 - Pipelines without code + peak mode (7 min)** show `CORE.DT_CLICKS`, `DT_SALES_LINES`, `MARKETING.DT_CUSTOMER_360`; `SHOW DYNAMIC TABLES` -> TARGET_LAG 1 hour, INCREMENTAL. Then run `09_bf_peak_live.sql` steps 1-2: lag to **1 minute** for the event, 500 orders land, `REFRESH`, hit **Refresh live** in the app (verified: 504 orders in last 15 min). "Overnight batch becomes minutes on the night that matters, and back to hourly after (step 4) so you don't pay for it all year." Then `CREATE TABLE ... CLONE` and Time Travel/UNDROP as the outage answer.
   - **10-second live view:** `sql/10_bf_live_feed.sql`. The serverless task `CORE.BF_LIVE_FEED` (`SCHEDULE='10 SECONDS'`) lands about 40 orders every 10 s. The app's "Live now" panel reruns every 10 s (`st.fragment(run_every="10s")`, Streamlit 1.52.2) on `MARKETING.V_LIVE_ORDERS`, which reads the base tables directly. Talk track: "The analytics pipeline is hourly, or 1 minute in peak mode (the Dynamic Table minimum). The war-room view is seconds." `ALTER TASK UNIQUE_DB.CORE.BF_LIVE_FEED RESUME` before the demo and `SUSPEND` after: it costs serverless credits that `UNIQUE_RM` doesn't cover.
4. **Act 3 - Black Friday peak: concurrency and promo ROI (7 min)** run `python bf_load_test.py 32 60` (sf_onboarding conda python) and keep Snowsight on `UNIQUE_BI_WH`: measured **1 -> 3 clusters**, 3,006 queries in 60s (~50/s), p50 414 ms, p95 846 ms, 0 errors, 0 queued, XS. ETL keeps running on `UNIQUE_ETL_WH` untouched. Then the app's promo chart / `MARKETING.V_BF_PROMO_ROI` (2026): Doorbusters 50% avg discount -> **10% margin**; Cyber Monday 33%; Early Access (loyalty) 44%; full price 53%. "Doorbusters bought volume, early access bought margin: next year, shift budget." Say clearly: synthetic data, not a Netezza benchmark; the POC is where the 5x/6.2x claims are earned.
5. **Act 4 - Governance (6 min)** `03_governance.sql` proof: Marketing sees `*****@example.com`, `***-***-3210`; `UNIQUE_EU_MGR` sees EUROPE rows only (~280K vs 1.09M sales lines; the BF views inherit this and show EUROPE only); Marketing cannot read `CORE` (least privilege). Tie to the competitor breach.
6. **Act 5 - Marketplace enrichment (3 min)** `MARKETING.EXTERNAL_AUDIENCE_SIM` is a stand-in for LiveRamp/Bond. Say it is simulated; in the POC it arrives as a live share, no copy.
7. **Act 6 - Cortex AI (8 min)** (a) `AI.V_REVIEW_TOPICS`: multilingual (FR/JA) reviews translated, sentiment and topic via SQL; (b) `AI.NEXT_BEST_OFFER`: per-segment Black Friday email copy with AI_COMPLETE (early access / doorbusters / Cyber Monday); (c) ask Cortex Analyst or the agent on `MARKETING.UNIQUE_MARKETING_SV`: "How did Black Friday week 2026 revenue compare to 2025?", "Which Black Friday campaign had the lowest margin percentage in 2026?".
8. **Close (2 min)** next step: Accenture-led POC (see readout). Hand to Alex for business value.

Fallback if anything fails: results are all persisted tables (`AI.REVIEWS_ENRICHED`, `AI.NEXT_BEST_OFFER`), so no live AI call is needed.

**Added after first pass**
- **Snowpark (for David's Spark team)**: `sql/06_snowpark.sql` - Python UDF `MARKETING.CLEAN_PHONE` and Snowpark DataFrame procedure `MARKETING.BUILD_RFM()` (writes `CUSTOMER_RFM`; RFM ranks line up with segments: High Value 13.0 > Core 9.3 > Win-back 7.8 > Casual 5.3). Show the DataFrame code next to PySpark idioms, then `CALL BUILD_RFM()`.
- **Streamlit app** `UNIQUE_DB.MARKETING.UNIQUE_MARKETING_360` (source `streamlit/`): tabs Segments, Campaigns, Voice of customer, Ask your data. All SQL smoke-tested via CLI; **not visually checked** and the Ask tab (uses `_snowflake` API call) is untested inside Snowsight. It runs with owner rights (UNIQUE_ADMIN), so it shows all regions.
- **Cortex Analyst test** (`test_analyst.py`, run with the sf_onboarding conda python): "total revenue by customer segment and region" returned correct SQL against the semantic view; as `UNIQUE_EU_MGR` the same API returned only EUROPE (90.4M), so row access holds through AI.

Honest gaps: no live Power BI connection, no agent, marketplace data simulated.

## 4. Executive readout (30 min, Leo + Alex)

Keep it conversational; 5 sections, ~5 slides.

**Value map** (tie to Leo's goals: improve margins, mitigate risk, drive growth)
- Revenue growth: personalized campaigns, 360 view, enrichment -> higher conversion, win-back of abandoners (about 4% of customers in demo data).
- Cost reduction: retire Netezza + SQL Server marts, pay per second, no capacity project.
- Risk: governed PII, audited access, resilience (answers breach + outage events).
- Enabler: self-service for 500 BI users; Spark team stays productive via Snowpark.

**POC summary** (reuse the guide's "Example UNIQUE POC Results" - label as example): ~5x vs Netezza; overnight batch 4.5h vs 6h; hourly ingest validated; consistent concurrency; Power BI 6.2x faster; JSON clickstream usable; Marketplace data (LiveRamp, Bond) integrated; Python via Snowpark.

**Customer story**: pick a retail reference from the retail sales play (do not invent one; get it from Compass/Glean before the session).

**High-level pricing**: do not quote numbers from this pack. Run `jp-skills` (jp-sizing) or Credit Blizzard (go/credit-blizzard, needs Snowhouse access) with the sizing questionnaire; inputs to gather: Netezza size and users, 500 BI users concurrency, clickstream volume/day, hourly refresh, AI usage. Present Basic/Moderate/Aggressive scenarios, ramp and growth, and "protect the discount" framing. Check the Consumption Estimator example linked in the guide for format.

**Next steps (MSP)**: discovery follow-up -> POC scope with Accenture (Netezza workload sample, Power BI repoint, clickstream) -> success criteria -> security review -> commercial proposal. Use the Mutual Success Plan example in the guide.

## 5. Before the session checklist
- [ ] Verify JVO_DEMO edition / BC on AWS (slide requirement)
- [ ] Watch "CoCo Setup & Best Practices" (Fri Dec 11, 18:00 Oslo) and the Demo Setup/Prep recording; adapt this pack
- [ ] Dry run end to end with a timer; pre-warm `UNIQUE_BI_WH`
- [ ] Optionally add Snowpark UDF and a Streamlit app via CoCo
- [ ] Run sizing (jp-sizing / Credit Blizzard) for the pricing slide
- [ ] Teardown: drop `UNIQUE_DB`, `UNIQUE_*_WH`, `UNIQUE_RM`, roles after boot camp
