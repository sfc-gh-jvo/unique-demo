# UNIQUE — Black Friday Demo Script (SE, 25 min)

Built on the boot camp deck *"SE Boot Camp – Delivering an Effective Snowflake Demo"*:
- **SE focus is David** (Sr Mgr Data Architect, ex-Databricks), with a **custom curated demo of about 25 minutes**, tied to UNIQUE's current-state pains.
- **The AE (Alex focus) presents Snowflake Intelligence for about 10 minutes.** This script hands off to them; it doesn't do their part.
- Every scene uses **Tell → Show → Tell**: here's the cake, let's bake it, here's the cake we baked.
- Keep it high-level until someone asks to go deeper. No dead air. Show more than code.

**Story spine: "The 72 hours that make UNIQUE's year."** Black Friday at 2:00 AM: the doorbusters go live and three things break. Each scene fixes one of them.

### How you're measured → where it happens

| Criterion | Where in the script |
|---|---|
| Well-articulated, practiced, passion and conviction | Opening and close learned word for word; three "big numbers" to slow down on |
| Features and advantages, no feature dumping | One capability per scene, always told as *pain → what changes → what it's worth*. Everything else goes in **Hold back** |
| Conversation, not lecture | Each scene opens with an **[ASK]** and ends with a check-in. Discovery continues throughout |
| Storytelling, relevant, reinforces key points | A 2 AM narrative in UNIQUE's words; the closing Tell in each scene repeats the point |
| 5P objection handling | Section 5: Pause → Paraphrase → Probe → Provide → Proof |

Legend: **[TELL]** say before · **[SHOW]** on screen · **[TELL-BACK]** recap after · **[ASK]** question, then stop talking · **[FILL]** line for a running step (no dead air)

---

## Run of show: deck + app + demo (25 min)

Three windows, in this order: **Deck** (`deck/index.html`, fullscreen) · **App** (Streamlit, UNIQUE Marketing 360) · **Worksheet** (grouped SQL) plus the warehouse tab. Use the slides only as bookends and transitions; spend most of the time in the app and the worksheet. The detailed lines for each scene are in sections 1-6 below.

| Time | Screen | What you do | Line to land |
|---|---|---|---|
| 0:00 | **Slide 1** Black Friday, 2:00 AM | Open with their words, set the night | *"I won't give you a product tour. I'll replay one night."* |
| 1:00 | **Slide 2** What you told us | Point at 2-3 pains, not all six. **[ASK]** *"Which one cost you the most last year?"* | Re-order the scenes to their answer |
| 2:30 | **Slide 3** Three things break | One sentence per card, pause on the punchline | *"The night that makes the year is the night the platform is least able to help."* |
| 3:30 | **Slide 4** One governed platform | 30 s on Land → Refine → Serve → Use, then *"Let me show you."* | Leave the deck here |
| 4:00 | **App: Live ingestion** (last tab) | Slider at 0, then drag to 1. Watch the rates and the pipeline lag change | *"Every source lands in one place, in seconds, not overnight."* Say it is **illustrative**: rates are simulated, the order count is real |
| 6:00 | **Worksheet: Scene 1** | Raw JSON → landing-zone file → `COPY INTO` → DAG | *"4.7 million events, almost a million sessions, no schema up front."* |
| 9:00 | **App: Black Friday → Live now** + `09` step 1 | Counter ticking every 10 s; switch the pipeline to 1 minute | *"Seconds for the war room, minutes for the pipeline, hourly the rest of the year."* |
| 13:00 | **Terminal + warehouse tab: Scene 3** | `bf_load_test.py`, fill the 60 s with the sizing question | *"One to three clusters, 3,000 queries, zero errors - then it lets go."* |
| 16:00 | **Worksheet: clicks meet orders** | The checkout query: 31% mobile vs 2% web at 2 AM | *"About 4,800 checkouts errored and never became an order."* **[ASK]** *"How would you have found that out last year?"* |
| 18:00 | **App: "Did the promos pay?"** + masking/EU query | Doorbusters 10% vs early access 44%; then governance in 90 s | *"Doorbusters bought volume, early access bought margin - known on Monday."* |
| 21:00 | **Slide 9** Prove it on your Black Friday | Walk the 4 POC steps. **[ASK]** *"What would you need to see?"* | Write their answer down |
| 23:00 | **Slide 10** Three things to remember | Replay the 2 AM story in their words | *"Black Friday becomes a busy night, not an IT risk."* |
| 24:00 | Hand-off | *"What if Alex's team could just ask all of this? [AE] will show you."* | AE starts Snowflake Intelligence |

**Skip slides 5-8 live.** They repeat what the demo just proved. Keep them for the PDF/PPTX you send afterwards, or as a fallback if the demo breaks.

**If you run long,** cut in this order: Live ingestion slider (keep 1 min), UNDROP, Voice of customer, Cortex Playground. Never cut the checkout query or the promo chart; those are the two moments that are about *their* money.

**Live ingestion tab, say it straight:** *"This view is illustrative: the source rates are simulated so you can see the shape of a Black Friday ingest. The order counter underneath is real, and in the POC we'd wire your actual Kafka, Informatica and Oracle feeds."* Confirm those source names with Ben before the session.

---

## 0. Setup (T-30 min)

```sql
USE ROLE UNIQUE_ADMIN;
ALTER TASK UNIQUE_DB.CORE.BF_LIVE_FEED RESUME;        -- live orders every 10 s (costs credits: suspend right after)
ALTER WAREHOUSE UNIQUE_BI_WH RESUME IF SUSPENDED;     -- pre-warm
```
- [ ] VPN on (GlobalProtect). Demo account access needs it.
- [ ] Tab 1: Streamlit app, **Black Friday** tab: https://app.snowflake.com/SFSEEUROPE/jvo_demo/#/streamlit-apps/UNIQUE_DB.MARKETING.UNIQUE_MARKETING_360. Check that "Live now" ticks.
- [ ] Tab 2: worksheet with the grouped SQL blocks below, in order (group your SQL so nobody watches you type).
- [ ] Tab 3: **Admin → Warehouses → UNIQUE_BI_WH** to watch clusters.
- [ ] Terminal in `unique_demo/`: `python bf_load_test.py 32 60` (sf_onboarding env).
- [ ] Fill in **[customize]** with Alex's and David's exact words from discovery and the TDD.
- [ ] One real retail **[reference]** from Compass/Glean for the Proof steps. Don't invent one.
- [ ] Agree the hand-off line with your AE.
- [ ] Landing file staged (`sql/11_bf_stage_ingest.sql` setup block; already done). Don't load it before the demo.
- [ ] Confirm the account edition is **Business Critical** (the deck requires it): Snowsight → Admin → Accounts.
- [ ] Optional: install a free weather listing from Marketplace (Snowsight → Data Products → Marketplace → search "weather"; needs terms acceptance) for a "did weather move store traffic on Black Friday?" beat.
- **Right after:** `ALTER TASK UNIQUE_DB.CORE.BF_LIVE_FEED SUSPEND;`

Say once, early: *"This runs on synthetic data shaped like UNIQUE. It shows how the platform behaves, not a benchmark. The POC is where we prove it on your data."*

---

## 1. Opening — TELL the whole cake (2 min)

**[TELL]**
> "David, in our deep dive you told me [customize: e.g. *'Black Friday is the weekend we can't get wrong, and the platform is what we worry about.'*]. So I won't give you a product tour. I'll replay one night: **Black Friday, 2:00 AM.** The doorbusters go live and traffic is **19 times** a normal hour. Three things break: the dashboards crawl when 500 people open them, you're steering on last night's batch, and on Monday nobody can say if the promotions made money.
>
> In the next 25 minutes I'll fix those three, on one platform, and you can push back whenever you like."

**[ASK]** *"Of those three, which one cost you the most last year?"*
→ **Re-order Scenes 2–4 to match the answer.** Tell them you're doing it: *"Then let's start there."*

---

## 2. Scene 1 — Raw Black Friday traffic, usable in minutes (4 min)
*Pain: JSON clickstream unusable by analysts; marts built as workarounds.* Rubric: semi-structured data/VARIANT, Dynamic Tables, DAG.

**[ASK]** *"David, when the web team adds a field to the clickstream, how long until an analyst can use it?"*

**[TELL]** *"I'll show you the raw feed exactly as it lands, then the pipeline that makes it business-ready, with no ETL code."*

**[SHOW]**
```sql
SELECT V FROM UNIQUE_DB.RAW.CLICKSTREAM_RAW LIMIT 5;
SELECT V:device.type::STRING DEVICE, V:campaign::STRING CAMPAIGN, COUNT(*) EVENTS
FROM UNIQUE_DB.RAW.CLICKSTREAM_RAW GROUP BY ALL ORDER BY EVENTS DESC LIMIT 8;
```
Then Snowsight → `UNIQUE_DB.CORE.DT_CLICKS` → **Graph** tab (the DAG: raw → clicks / sales lines → Customer 360).

**[SHOW] Late file in the landing zone** (`sql/11_bf_stage_ingest.sql`, demo steps 1-4, about 90 s):
```sql
LIST @UNIQUE_DB.RAW.LANDING_STAGE/clickstream/;                                   -- the vendor's late Cyber Monday file
SELECT $1:device.app_build::STRING, $1:event_type::STRING
FROM @UNIQUE_DB.RAW.LANDING_STAGE/clickstream/mobile_vendor/ LIMIT 5;             -- query it before loading
COPY INTO UNIQUE_DB.RAW.CLICKSTREAM_RAW (V)
FROM (SELECT $1 FROM @UNIQUE_DB.RAW.LANDING_STAGE/clickstream/mobile_vendor/) FILE_FORMAT = (TYPE = JSON);
ALTER DYNAMIC TABLE UNIQUE_DB.CORE.DT_CLICKS REFRESH;
```
> *"Monday night the mobile vendor drops a late file into your Azure landing zone, 50,000 Cyber Monday events, and it has a new field, `app_build`. You query it where it sits, load it with one statement, and the pipeline picks it up. Nobody changed a schema and no ticket went to the data team."*
> (Setup: the file is already staged. Load it only once, live. COPY skips files it has already loaded, so a second run shows 0 rows.)

**[TELL-BACK]**
> "That's 4.7 million events of raw JSON from almost a million shopping sessions, queried with plain SQL and no schema up front. On Black Friday the peak hour hit about **46,000 events against 2,400 normally**. The pipeline behind it is three SQL statements that Snowflake keeps up to date. Your SQL Server marts become a declared table, not a nightly job someone looks after."

**Check-in:** *"Is that where your team loses time today?"*
**Hold back:** incremental refresh internals, Snowpipe Streaming, external stages (mention only if asked: *"it lands the same way from your Azure storage"*).

---

## 3. Scene 2 — "We see it now, not tomorrow": freshness on demand (5 min)
*Pain: overnight batch only.* Rubric: Dynamic Tables, warehouses and settings.

**[ASK]** *"On Black Friday last year, when did you see Friday's numbers?"* (If "Saturday morning": pause and let it land. That's the turning point of the story.)

**[TELL]** *"Two things: a live view of what's happening in seconds, and how you turn the whole pipeline up for the weekend and back down after."*

**[SHOW]** App → **Live now (refreshes every 10 s)**. Watch the counter tick once.
Then worksheet (`sql/09_bf_peak_live.sql` step 1):
```sql
ALTER DYNAMIC TABLE UNIQUE_DB.CORE.DT_SALES_LINES SET TARGET_LAG = '1 minute';
ALTER DYNAMIC TABLE UNIQUE_DB.CORE.DT_CLICKS      SET TARGET_LAG = '1 minute';
SHOW DYNAMIC TABLES IN DATABASE UNIQUE_DB;
```
**[TELL-BACK]**
> "Orders landing every ten seconds, on your war-room screen. And the full analytics pipeline went from hourly to one minute with one line: no re-engineering, no new cluster. On Tuesday you set it back, so you pay for peak freshness on peak days only."

**Check-in:** *"If you'd seen that at 2 AM, what would you have done differently?"* → **Write the answer down. You'll use it in the close.**
**Hold back:** refresh modes, 1-minute minimum lag (if David asks for real-time: *"the live panel reads the tables directly; Dynamic Tables cover the analytics layer down to one minute"*).

---

## 4. Scene 3 — The 2:00 AM peak doesn't knock it over (6 min)
*Pain: 500 Power BI users, slow under concurrency, business-impacting outages.* Rubric: virtual warehouses, resource monitors and budgets, UNDROP.

**[TELL]** *"Now the villain. 2 AM: everyone opens the dashboard at the same moment. I'll throw 32 analysts at it at once, and you watch the warehouse."*

**[SHOW]** Terminal: `python bf_load_test.py 32 60`, then switch to the warehouse tab.

**[FILL]** (60 s of running, so no dead air)
> *"While that runs: David, how do you size the platform for Black Friday today? Do you buy for the peak and carry it all year?"*
> (If he's quiet:) *"Notice the pipelines are on a separate warehouse, UNIQUE_ETL_WH. Your analysts' rush can't slow your loads, and your loads can't slow the dashboards."*

**[TELL-BACK]** (as it goes 1 → 3 clusters)
> "It added clusters on its own, from one to three. It ran **about 3,000 queries in a minute, roughly 50 a second, with zero errors and nothing queued**, and a median around 400 ms on the smallest size. When the rush ends it shrinks back by itself. You pay for the peak while it happens, by the second."

**[SHOW]** (30 s) Resource monitor `UNIQUE_RM`: 30 credits, notify at 80%, suspend at 100%.
> *"And this is the guardrail your finance team will ask about: a hard limit, so the bill can't run away."*

**Outage moment (60 s, if outages came up in discovery):**
```sql
DROP TABLE UNIQUE_DB.MARKETING.CUSTOMER_RFM;  SELECT 'oops';
UNDROP TABLE UNIQUE_DB.MARKETING.CUSTOMER_RFM;  SELECT COUNT(*) FROM UNIQUE_DB.MARKETING.CUSTOMER_RFM;
```
> *"Someone drops a table at 3 AM. One command and it's back. That's your answer to the outage from four weeks ago."*

**Check-in:** *"How does that compare to your last peak night?"*

**[SHOW] Clicks meet transactions: what the old site lost at 2 AM (60 s)**
```sql
WITH s AS (
  SELECT SESSION_ID, IFF(ANY_VALUE(DEVICE_TYPE)='web','web','mobile') DEVICE,
    BOOLOR_AGG(EVENT_TYPE='begin_checkout') CHECKOUT, BOOLOR_AGG(EVENT_TYPE='checkout_error') ERR,
    MAX(ORDER_ID) ORDER_ID                                                  -- purchase events carry the real order
  FROM UNIQUE_DB.CORE.DT_CLICKS
  WHERE EVENT_TS BETWEEN '2026-11-27 00:00' AND '2026-11-27 03:00' GROUP BY 1)
SELECT DEVICE, COUNT_IF(CHECKOUT) CHECKOUTS, ROUND(COUNT_IF(ERR)/COUNT_IF(CHECKOUT),2) ERROR_RATE,
  COUNT_IF(ERR AND ORDER_ID IS NULL) LOST_CHECKOUTS
FROM s GROUP BY 1;
```
> *"Now join the clickstream to the orders. At 2 AM, about **one in three mobile checkouts hit a payment error** against 2% on the web. Across Black Friday week that's about **4,800 checkouts that errored and never became an order**. Your app team and your marketing team can now look at the same number, because clicks and transactions sit in one place."*
**[ASK]** *"Did you know that was happening last year? How would you have found out?"*
**Hold back:** scaling policies, query acceleration, cache.

---

## 5. Scene 4 — "Did it pay?": one governed answer, safe for 500 people (5 min)
*Pain: the Monday argument about promos; competitor breach in the news; low data maturity.* Rubric: AISQL, RBAC, tags, masking, row access, data quality, Streamlit.

**[ASK]** *"After Black Friday, how long does it take marketing and finance to agree on whether the doorbusters worked?"*

**[TELL]** *"Here's the answer on one screen, and then why you can safely hand that screen to 500 people."*

**[SHOW]** App → **Did the promos pay?**
**[TELL-BACK]**
> "Doorbusters gave away **50%** and kept a **10% margin**. Loyalty early access gave away 20% and kept **44%**. Doorbusters bought volume and early access bought margin, and you have that on Monday morning."

**[SHOW]** (governance, 90 s, grouped)
```sql
USE ROLE UNIQUE_MARKETING; USE SECONDARY ROLES NONE;
SELECT EMAIL, PHONE FROM UNIQUE_DB.MARKETING.DT_CUSTOMER_360 LIMIT 3;          -- masked by tag
USE ROLE UNIQUE_EU_MGR;
SELECT REGION, COUNT(*) FROM UNIQUE_DB.MARKETING.V_SALES GROUP BY 1;           -- EUROPE only
```
> "Marketing sees `*****@example.com`. Your European manager sees Europe, including in this Black Friday dashboard. The rule is written once and every tool respects it, whether that's Power BI, VS Code or this app. After a breach in the news, that's what lets you open data up instead of locking it down."

**[SHOW] Data you can trust on the busiest night (45 s)** (`sql/11_bf_stage_ingest.sql` step 5):
```sql
SELECT SNOWFLAKE.CORE.DUPLICATE_COUNT(SELECT ORDER_ID FROM UNIQUE_DB.CORE.ORDERS)  DUPLICATE_ORDER_IDS,
       SNOWFLAKE.CORE.NULL_COUNT(SELECT CUSTOMER_ID FROM UNIQUE_DB.CORE.ORDERS)  NULL_CUSTOMER_IDS;   -- 0 / 0
```
> *"Duplicate and null checks run on the orders table every time it changes, so on Black Friday, when volumes spike, you know the numbers are clean before Finance quotes them."*
Then 20 s in Snowsight: **Governance & Security → Trust Center**. *"And this is the security posture of the account itself, scanned continuously."*

**Optional 20 s (AISQL):** App → **Voice of customer**: *"Reviews in French and Japanese, translated and classified with plain SQL functions."*
**Optional 30 s (Cortex Playground):** Snowsight → **AI & ML → Playground**. Paste one French review, ask *"Summarize the complaint in one English sentence"*. *"Your analysts try a prompt here first, and the same model is one SQL function away."*
**Hold back:** policy syntax, DMF details, Trust Center (only if security comes up), Snowpark (save it for David's objection).

---

## 6. Close and hand-off — TELL what we baked (3 min)

**[TELL-BACK]** (replay the story, in their words)
> "So back to 2 AM on Black Friday. You can see the traffic as it lands. You're steering on live numbers, not last night's batch. The platform grew with the rush, shrank after it, and stayed within budget. And on Monday you know which promotions made money, from data that's safe to share.
>
> David, you said [customize: their 'what would you have done differently' answer]. That's exactly what we'd prove in a POC."

**[ASK]** *"What would you need to see on your own Black Friday week to be confident before next November?"*

**Hand-off to AE:**
> "And the next question is: what if Alex's team could just *ask* all of this in plain English? [AE name] will show you that with Snowflake Intelligence."

**Next step (agree with your AE):** a POC with Accenture that replays last year's Black Friday week. Netezza workload sample, Power BI repointed, clickstream at peak, success criteria written together, then a security review.

---

## 7. Objections — the 5Ps

**Pause → Paraphrase → Probe → Provide → Proof.** Don't get defensive. Close the loop: *"Does that address it, or is there more behind it?"*

### A. David: "We know Spark and Databricks. Why not just do this there?"
- **Pause.** Nod and breathe.
- **Paraphrase.** "So you want to know if this is worth it when your team already has Spark skills they're good at."
- **Probe.** "What do you most want to keep: the languages, the notebooks, the control?" / "Last Black Friday, where did the effort go: writing logic, or sizing and babysitting clusters?"
- **Provide.** "Your engineers keep writing Python. Snowpark is DataFrame code that reads like PySpark and runs in the same engine as the SQL, with the same governance and no cluster to tune before the peak. You keep the skills and drop the infrastructure work."
- **Proof.** `sql/06_snowpark.sql`: show `BUILD_RFM()` next to the PySpark equivalent (30 s), then point at the scale-out you just watched with nobody resizing anything, plus the **[reference]**. *"Would porting one of your Spark jobs side by side in the POC settle it?"*

### B. "We're on Azure. Why not Microsoft Fabric?"
- **Pause.**
- **Paraphrase.** "So you want this to fit your Azure strategy, not add another platform to run."
- **Probe.** "What matters most: staying in Azure, Power BI, or the commercial relationship?"
- **Provide.** "Snowflake runs in Azure East US 2, your region. Power BI connects natively, so your 500 users keep their tool. What you add is the peak behavior you just saw and one governance model across all of it."
- **Proof.** Be upfront: today's demo is on AWS. Same product and experience; it's a deployment choice. Use the **[reference]**. *"Shall we run the POC in your Azure region?"*

### C. "Three clusters sounds expensive."
- **Pause.**
- **Paraphrase.** "So the concern is that keeping Black Friday up blows the budget."
- **Probe.** "How do you pay for peak today? Are you sized for Black Friday all year?"
- **Provide.** "The extra clusters exist only during the rush, billed per second, then shrink back on their own. Freshness works the same way: minutes for the weekend, hourly otherwise. And the resource monitor is a hard limit."
- **Proof.** The burst just now, and the warehouse back on one cluster. Offer a sizing exercise (Basic/Moderate/Aggressive). **Don't quote prices live.**

### D. "That's synthetic data. Real Black Friday is different."
- **Pause.**
- **Paraphrase.** "Fair. You want to know it holds at your volumes, not in a demo."
- **Probe.** "What would 'real' mean to you: last year's peak hour, the whole week, Power BI on top?"
- **Provide.** "Agreed, and that's why I said up front these aren't benchmarks. They show the behavior; the POC proves it at your scale."
- **Proof.** Offer to replay last year's Black Friday week, with success criteria you write together, for example *peak-hour dashboards under X seconds with 500 concurrent users*.

### E. "After that breach, I'm nervous about opening data to 500 people."
- **Pause.**
- **Paraphrase.** "So self-service only works if you can prove who sees what."
- **Probe.** "What would your security team need to see to sign off?"
- **Provide.** "Policies are defined once and enforced everywhere: SQL, BI, apps and AI. You just saw masking and row-level filtering live."
- **Proof.** Re-run the `UNIQUE_EU_MGR` query. Offer a security review in the POC, and Trust Center if they want account-level posture.

---

## 8. Delivery notes (from the deck)

- **Practice.** Run it twice end to end with a timer, ideally once with a teammate or mentor. Coaches can tell who rehearsed.
- **Energy.** If you aren't excited, they won't be. Slow down on the three big numbers: **19x traffic**, **1 → 3 clusters, 0 errors**, **10% vs 44% margin**.
- **Stay high-level** until David asks to go deeper. If he asks, go into the weeds; he's technical.
- **Read the room.** *"Are we on track for what matters most to you?"* / *"You look intrigued. What jumps out?"*
- **Bring a personal story.** One sentence from your own past about a peak night going wrong makes the story yours.
- **If something breaks,** stay in the story. Recap what they've seen, switch to the app's precomputed charts, or use *"here's how you know this is a live demo"*.
- **Costs.** These are real accounts. Suspend the live feed task right after, and keep warehouses XS.

## 9. Self-check after rehearsal

- [ ] Opened with *their* words and the 2 AM story, not a product
- [ ] Re-ordered scenes based on "which cost you most?"
- [ ] Every scene: Tell → Show → Tell-back, one capability, a business benefit, a check-in
- [ ] No dead air during the load test
- [ ] Customer talked at least 40% of the time
- [ ] At least one objection handled with all 5 Ps, without getting defensive
- [ ] Closed by replaying the story, with a POC ask and a clean hand-off to the AE
- [ ] Feed task suspended
