import json
import math
import random
import time
import altair as alt
import pandas as pd
import streamlit as st
from snowflake.snowpark.context import get_active_session

st.set_page_config(page_title="UNIQUE Marketing 360", layout="wide")
session = get_active_session()


@st.cache_data(ttl=60)
def q(sql: str) -> pd.DataFrame:
    return session.sql(sql).to_pandas()


st.title("UNIQUE Marketing 360")
st.caption("Next Retail phase one: one governed customer view for personalization (synthetic data)")

seg = q("""SELECT SEGMENT, COUNT(*) CUSTOMERS, ROUND(SUM(SPEND_USD)) REVENUE,
           ROUND(AVG(BOND_LOYALTY_PROPENSITY),2) LOYALTY_PROPENSITY
           FROM UNIQUE_DB.MARKETING.DT_CUSTOMER_360 GROUP BY 1 ORDER BY 3 DESC""")
tab0, tab1, tab2, tab3, tab4, tab5 = st.tabs(["Overview", "Marketing Segment", "Campaigns", "Voice of customer", "Ask your data", "Live ingestion"])


@st.fragment(run_every="10s")
def live_now():
    # Reruns only this section every 10 seconds; reads base tables via V_LIVE_ORDERS (no pipeline lag)
    st.subheader("Live now (refreshes every 10 s)")
    live = session.sql("""SELECT COALESCE(COUNT_IF(ORDER_TS >= DATEADD(second, -10, CURRENT_TIMESTAMP)::TIMESTAMP_NTZ), 0) LAST_10S,
                                 COALESCE(COUNT_IF(ORDER_TS >= DATEADD(minute, -15, CURRENT_TIMESTAMP)::TIMESTAMP_NTZ), 0) LAST_15M,
                                 COALESCE(SUM(IFF(ORDER_TS >= DATEADD(minute, -15, CURRENT_TIMESTAMP)::TIMESTAMP_NTZ, NET_REVENUE_USD, 0)), 0)::FLOAT REV_15M,
                                 MAX(ORDER_TS) LAST_ORDER, CURRENT_TIMESTAMP::TIMESTAMP_NTZ NOW_TS
                          FROM UNIQUE_DB.MARKETING.V_LIVE_ORDERS""").to_pandas().iloc[0]
    per_min = session.sql("""SELECT DATE_TRUNC('minute', ORDER_TS) MINUTE, COUNT(*) ORDERS FROM UNIQUE_DB.MARKETING.V_LIVE_ORDERS
                             WHERE ORDER_TS >= DATEADD(minute, -15, CURRENT_TIMESTAMP)::TIMESTAMP_NTZ GROUP BY 1 ORDER BY 1""").to_pandas()
    l = st.columns(4)
    count = lambda v: int(v) if pd.notna(v) else 0  # COUNT_IF returns NULL when the view has no rows
    l[0].metric("Orders, last 10 s", f"{count(live.LAST_10S):,}")
    l[1].metric("Orders, last 15 min", f"{count(live.LAST_15M):,}")
    l[2].metric("Revenue, last 15 min (USD)", f"{live.REV_15M if pd.notna(live.REV_15M) else 0:,.0f}")
    age = (live.NOW_TS - live.LAST_ORDER).total_seconds() if pd.notna(live.LAST_ORDER) else None
    l[3].metric("Latest order", f"{age:.0f} s ago" if age is not None else "none yet")
    if pd.isna(live.LAST_ORDER):
        st.info("No live orders in the last hour. Start the feed: ALTER TASK UNIQUE_DB.CORE.BF_LIVE_FEED RESUME;")
    if not per_min.empty:
        st.altair_chart(alt.Chart(per_min).mark_bar().encode(x=alt.X("MINUTE:T", title=None), y=alt.Y("ORDERS:Q", title="Orders per minute")),
                        use_container_width=True)
    st.caption(f"Updated {str(live.NOW_TS)[:19]}. Feed: task UNIQUE_DB.CORE.BF_LIVE_FEED every 10 s (sql/10_bf_live_feed.sql).")

SOURCES = [
    # name, path, base rows/s, black-friday multiplier, unit
    ("Clickstream (JSON)", "Kafka -> Snowpipe Streaming", 9500, 6.0, "events"),
    ("Adobe Experience Cloud (CRM)", "Informatica -> Snowflake", 420, 2.0, "records"),
    ("Oracle: Sales", "Informatica -> Snowflake", 310, 5.0, "rows"),
    ("Oracle: Inventory", "Informatica -> Snowflake", 540, 3.0, "rows"),
    ("Oracle: Marketing", "Informatica -> Snowflake", 160, 2.5, "rows"),
    ("Oracle: Financial", "Informatica -> Snowflake", 90, 2.0, "rows"),
]


def _rate(base, mult, intensity, t, seed):
    wave = 1 + 0.12 * math.sin(t / 3.1 + seed) + 0.06 * math.sin(t / 0.9 + seed * 2)
    return base * (1 + (mult - 1) * intensity) * wave * random.uniform(0.96, 1.04)


@st.fragment(run_every="2s")
def ingestion_panel():
    intensity = st.session_state.get("bf_intensity", 0.0)
    now = time.time()
    last = st.session_state.get("ing_last", now)
    dt = min(max(now - last, 0.1), 10)
    st.session_state.ing_last = now
    totals = st.session_state.setdefault("ing_totals", {n: 0 for n, *_ in SOURCES})
    rows = []
    for i, (name, path, base, mult, unit) in enumerate(SOURCES):
        r = _rate(base, mult, intensity, now, i)
        totals[name] += r * dt
        rows.append({"Source": name, "Path": path, "Rows / sec": int(r), "Landed this session": int(totals[name])})
    df = pd.DataFrame(rows)
    total_rate = int(df["Rows / sec"].sum())
    total_rows = int(df["Landed this session"].sum())
    p50 = 1.1 + 0.9 * intensity + random.uniform(-0.1, 0.1)
    p99 = 2.4 + 2.1 * intensity + random.uniform(-0.2, 0.2)

    try:
        real = session.sql("""SELECT COALESCE(COUNT_IF(ORDER_TS >= DATEADD(second,-10,CURRENT_TIMESTAMP)::TIMESTAMP_NTZ), 0) L10,
            COALESCE(COUNT_IF(ORDER_TS >= DATEADD(minute,-1,CURRENT_TIMESTAMP)::TIMESTAMP_NTZ), 0) L60
            FROM UNIQUE_DB.MARKETING.V_LIVE_ORDERS""").to_pandas().iloc[0]
        real_txt = f"{int(real.L60):,} orders in the last minute (real feed)" if real.L60 else "live order feed not running (0 orders in the last minute)"
    except Exception:
        real_txt = "live order feed not running"

    m = st.columns(4)
    m[0].metric("Ingest rate (rows/sec, all sources)", f"{total_rate:,}")
    m[1].metric("Landed this session", f"{total_rows:,}")
    m[2].metric("Source -> queryable (p50 / p99)", f"{p50:.1f}s / {p99:.1f}s")
    m[3].metric("Legacy nightly batch", "~24 h", "-99.99% latency", delta_color="inverse")

    st.markdown("**Pipeline: Raw -> Curated -> Modeled (all inside Snowflake)**")
    lag = "1 min" if intensity > 0.5 else "1 hour"
    stages = st.columns(5)
    stages[0].info("**Sources**\nClickstream, Adobe CRM, Oracle x4")
    stages[1].info("**Integration**\nKafka + Snowpipe Streaming\nInformatica")
    stages[2].success(f"**Raw**\n{int(total_rows):,} rows landed")
    stages[3].success(f"**Curated**\nDynamic Tables, lag {lag}")
    stages[4].success("**Modeled**\nCustomer 360, semantic view")

    left, right = st.columns([3, 2])
    left.dataframe(df, use_container_width=True, hide_index=True)
    hist = st.session_state.setdefault("ing_hist", [])
    hist.append({"t": pd.Timestamp.now(), "rows_per_sec": total_rate})
    del hist[:-60]
    right.altair_chart(alt.Chart(pd.DataFrame(hist)).mark_area(opacity=0.6, color="#29b5e8").encode(
        x=alt.X("t:T", title=None), y=alt.Y("rows_per_sec:Q", title="Rows / sec")).properties(height=220),
        use_container_width=True)
    st.caption(f"{real_txt}. Source throughput and latency on this tab are illustrative (simulated for the demo); "
               "order counts come from UNIQUE_DB.MARKETING.V_LIVE_ORDERS.")


with tab5:
    st.subheader("Backend data ingestion: every source, one platform, seconds not days")
    st.slider("Event intensity (0 = normal day, 1 = Black Friday peak)", 0.0, 1.0, 0.0, 0.05, key="bf_intensity")
    ingestion_panel()
    st.markdown("""
| What we heard | What you are seeing |
|---|---|
| Black Friday lost sales, no supply chain visibility | Oracle Inventory and Sales land continuously, so stock is visible during the event |
| Batch ETL is slow and dated | Snowpipe Streaming lands events in seconds; Dynamic Tables refresh in 1 minute at peak |
| Data fragmented, no customer 360 | Clickstream, CRM and Oracle all land in one Raw layer and feed one Customer 360 |
| Multiple overlapping vendors | Fewer hops: transformations run in Snowflake, no Hadoop or Netezza tier |
""")


with tab0:
    hourly = q("""SELECT BF_YEAR::STRING BF_YEAR, HOUR_OF_EVENT, EVENT_DAY, SUM(ORDERS)::FLOAT ORDERS,
                  SUM(REVENUE_USD)::FLOAT REVENUE_USD, SUM(MARGIN_USD)::FLOAT MARGIN_USD
                  FROM UNIQUE_DB.MARKETING.V_BF_HOURLY GROUP BY ALL ORDER BY 1, 2""")
    yr = hourly.groupby("BF_YEAR")[["ORDERS", "REVENUE_USD", "MARGIN_USD"]].sum()
    now, last = yr.loc["2026"], yr.loc["2025"]
    peak = hourly[hourly.BF_YEAR == "2026"].nlargest(1, "ORDERS").iloc[0]
    c = st.columns(4)
    c[0].metric("Black Friday week revenue 2026 (USD M)", f"{now.REVENUE_USD/1e6:,.1f}", f"{now.REVENUE_USD/last.REVENUE_USD-1:+.0%} vs 2025")
    c[1].metric("Black Friday week orders", f"{int(now.ORDERS):,}", f"{now.ORDERS/last.ORDERS-1:+.0%} vs 2025")
    c[2].metric("Peak hour orders", f"{int(peak.ORDERS):,}", f"{peak.EVENT_DAY} {int(peak.HOUR_OF_EVENT) % 24:02d}:00", delta_color="off")
    m_now, m_last = now.MARGIN_USD/now.REVENUE_USD, last.MARGIN_USD/last.REVENUE_USD
    c[3].metric("Black Friday week margin", f"{m_now:.1%}", f"{(m_now-m_last)*100:+.1f} pts vs 2025")

    # Orders per hour: 2026 as the hero, 2025 as a faded baseline, event days shaded, peaks called out
    days = pd.DataFrame({"START": [0, 24, 48, 72, 96], "END": [24, 48, 72, 96, 120],
                         "DAY": ["Thanksgiving", "Black Friday", "Saturday", "Sunday", "Cyber Monday"],
                         "SHADE": [0, 1, 0, 0, 1]})
    cur, base = hourly[hourly.BF_YEAR == "2026"], hourly[hourly.BF_YEAR == "2025"]
    peaks = cur.loc[cur[cur.EVENT_DAY.isin(["Black Friday", "Cyber Monday"])].groupby("EVENT_DAY").ORDERS.idxmax()].copy()
    peaks["LABEL"] = peaks.apply(lambda r: f"{r.EVENT_DAY} {int(r.HOUR_OF_EVENT) % 24:02d}:00 - {int(r.ORDERS):,} orders/h", axis=1)
    ymax = cur.ORDERS.max() * 1.18
    x = alt.X("HOUR_OF_EVENT:Q", title=None, scale=alt.Scale(domain=[0, 120]), axis=alt.Axis(values=list(range(0, 121, 12)), labelExpr="datum.value % 24 == 0 ? '00:00' : '12:00'"))
    y = alt.Y("ORDERS:Q", title="Orders per hour", scale=alt.Scale(domain=[0, ymax]))
    bands = alt.Chart(days).mark_rect(color="#29b5e8").encode(
        x="START:Q", x2="END:Q", opacity=alt.Opacity("SHADE:Q", scale=alt.Scale(range=[0.03, 0.13]), legend=None))
    day_labels = alt.Chart(days).mark_text(dy=-6, fontWeight="bold", color="#11567F").encode(
        x=alt.X("MID:Q"), y=alt.value(12), text="DAY:N").transform_calculate(MID="(datum.START + datum.END) / 2")
    last_year = alt.Chart(base).mark_line(strokeDash=[4, 3], color="#9aa5ad", strokeWidth=1.5).encode(x=x, y=y, tooltip=["EVENT_DAY", "ORDERS"])
    this_year = alt.Chart(cur).mark_area(color="#29b5e8", opacity=0.35, line={"color": "#11567F", "strokeWidth": 2.5}).encode(
        x=x, y=y, tooltip=["EVENT_DAY", "HOUR_OF_EVENT", "ORDERS"])
    peak_pts = alt.Chart(peaks).mark_point(filled=True, size=120, color="#11567F").encode(x="HOUR_OF_EVENT:Q", y="ORDERS:Q")
    peak_txt = alt.Chart(peaks).mark_text(dy=-14, fontWeight="bold", color="#000000").encode(x="HOUR_OF_EVENT:Q", y="ORDERS:Q", text="LABEL:N")
    st.altair_chart((bands + day_labels + last_year + this_year + peak_pts + peak_txt).properties(
        height=380, title=f"Orders per hour, Black Friday week: 2026 (solid) vs 2025 (dashed) - peak is {peak.ORDERS / cur.ORDERS.mean():.0f}x the average hour"),
        use_container_width=True)

    left, right = st.columns(2)
    roi = q("""SELECT CAMPAIGN, ORDERS, REVENUE_USD::FLOAT REVENUE_USD, DISCOUNT_USD::FLOAT DISCOUNT_USD,
               MARGIN_USD::FLOAT MARGIN_USD, MARGIN_PCT::FLOAT MARGIN_PCT, AVG_DISCOUNT_PCT::FLOAT AVG_DISCOUNT_PCT
               FROM UNIQUE_DB.MARKETING.V_BF_PROMO_ROI WHERE YR = 2026 ORDER BY MARGIN_PCT""")
    roi["CAMPAIGN"] = roi.CAMPAIGN.str.replace("BF_", "Black Friday ").str.replace("_", " ")
    left.altair_chart(alt.Chart(roi).mark_bar().encode(
        x=alt.X("MARGIN_PCT:Q", title="Gross margin %", axis=alt.Axis(format="%")), y=alt.Y("CAMPAIGN:N", sort="x", title=None),
        color=alt.condition("datum.MARGIN_PCT < 0", alt.value("#d62728"), alt.value("#29b5e8")),
        tooltip=[alt.Tooltip("CAMPAIGN", title="Campaign"), alt.Tooltip("ORDERS", title="Orders", format=","),
                 alt.Tooltip("AVG_DISCOUNT_PCT", title="Avg discount", format=".0%"), alt.Tooltip("MARGIN_PCT", title="Gross margin", format=".1%")]
        ).properties(title="Promotion Margin by Campaign (2026)"),
        use_container_width=True)
    funnel = q("SELECT HOUR_TS, EVENT_DAY, EVENTS, CART_ADDS, PURCHASES, CART_TO_PURCHASE::FLOAT CART_TO_PURCHASE FROM UNIQUE_DB.MARKETING.V_BF_FUNNEL ORDER BY 1")
    right.altair_chart(alt.Chart(funnel).mark_area(opacity=0.6).encode(
        x=alt.X("HOUR_TS:T", title=None), y=alt.Y("EVENTS:Q", title="Web/app events per hour"),
        tooltip=["HOUR_TS:T", "EVENT_DAY", "EVENTS", "CART_TO_PURCHASE"]).properties(title="Traffic surge, Black Friday week 2026 (clickstream)"),
        use_container_width=True)
    roi_table = pd.DataFrame({
        "Campaign": roi.CAMPAIGN,
        "Orders": roi.ORDERS.map("{:,.0f}".format),
        "Revenue (USD)": roi.REVENUE_USD.map("${:,.0f}".format),
        "Discount given (USD)": roi.DISCOUNT_USD.map("${:,.0f}".format),
        "Gross margin (USD)": roi.MARGIN_USD.map("${:,.0f}".format),
        "Gross margin %": roi.MARGIN_PCT.map("{:.1%}".format),
        "Avg discount %": roi.AVG_DISCOUNT_PCT.map("{:.1%}".format)})
    st.dataframe(roi_table, use_container_width=True, hide_index=True)

    live_now()

with tab1:
    c = st.columns(3)
    c[0].metric("Customers", f"{int(seg.CUSTOMERS.sum()):,}")
    c[1].metric("Revenue (USD M)", f"{seg.REVENUE.sum()/1e6:,.0f}")
    c[2].metric("Win-back audience", f"{int(seg[seg.SEGMENT.str.startswith('Aband')].CUSTOMERS.sum()):,}")
    left, right = st.columns(2)
    left.altair_chart(alt.Chart(seg).mark_bar().encode(x="REVENUE:Q", y=alt.Y("SEGMENT:N", sort="-x")).properties(title="Revenue by segment"), use_container_width=True)
    reg = q("SELECT REGION, SUM(REVENUE_USD) REVENUE FROM UNIQUE_DB.MARKETING.V_SALES_BY_REGION_LINE GROUP BY 1")
    right.altair_chart(alt.Chart(reg).mark_bar().encode(x="REGION:N", y="REVENUE:Q"), use_container_width=True)
    st.subheader("Next-best-offer copy (Cortex AI)")
    offers = q("SELECT SEGMENT, LIVERAMP_SEGMENT, OFFER_COPY FROM UNIQUE_DB.AI.NEXT_BEST_OFFER ORDER BY SEGMENT, CUSTOMER_ID")
    pick = st.selectbox("Segment", sorted(offers.SEGMENT.unique()))
    for _, r in offers[offers.SEGMENT == pick].head(3).iterrows():
        st.info(f"**{r.LIVERAMP_SEGMENT}**: {r.OFFER_COPY}")

with tab2:
    camp = q("""SELECT CAMPAIGN, SUM(PAGE_VIEWS) PAGE_VIEWS, SUM(CART_ADDS) CART_ADDS, SUM(PURCHASES) PURCHASES
                FROM UNIQUE_DB.MARKETING.V_CAMPAIGN_PERFORMANCE GROUP BY 1""")
    camp["CART_TO_PURCHASE"] = (camp.PURCHASES / camp.CART_ADDS).round(3)
    st.dataframe(camp, use_container_width=True, hide_index=True)
    daily = q("""SELECT EVENT_TS::DATE DAY, REPLACE(REPLACE(CAMPAIGN, 'BF_', 'Black Friday '), '_', ' ') CAMPAIGN, COUNT_IF(EVENT_TYPE = 'purchase') PURCHASES
                 FROM UNIQUE_DB.CORE.DT_CLICKS WHERE CAMPAIGN IS NOT NULL GROUP BY 1, 2 ORDER BY 1""")
    st.altair_chart(alt.Chart(daily).mark_line(point=True).encode(
        x=alt.X("DAY:T", title=None), y=alt.Y("PURCHASES:Q", title="Purchases per day"),
        color=alt.Color("CAMPAIGN:N", title="Campaign"),
        tooltip=[alt.Tooltip("DAY:T", title="Day"), alt.Tooltip("CAMPAIGN", title="Campaign"), alt.Tooltip("PURCHASES", title="Purchases", format=",")]
        ).properties(title="Campaign performance: daily purchases by campaign"), use_container_width=True)

with tab3:
    top = q("""SELECT TOPIC, SENTIMENT, COUNT(*) N FROM UNIQUE_DB.AI.V_REVIEW_TOPICS GROUP BY ALL""")
    st.altair_chart(alt.Chart(top).mark_bar().encode(x="N:Q", y=alt.Y("TOPIC:N", sort="-x"), color="SENTIMENT:N"), use_container_width=True)
    st.caption("Reviews in English, French and Japanese are translated and classified in SQL (AI_TRANSLATE, AI_SENTIMENT, AI_CLASSIFY).")

with tab4:
    st.write("Ask in plain language. The UNIQUE Marketing Analyst agent answers from the governed semantic view.")
    if "chat" not in st.session_state:
        st.session_state.chat = []
    for role, text in st.session_state.chat:
        st.chat_message(role).markdown(text)
    prompt = st.chat_input("e.g. What is total revenue by customer segment and region?")
    if prompt:
        st.chat_message("user").markdown(prompt)
        st.session_state.chat.append(("user", prompt))
        messages = [{"role": r, "content": [{"type": "text", "text": t}]} for r, t in st.session_state.chat]
        with st.chat_message("assistant"), st.spinner("Thinking..."):
            raw = session.sql(
                "SELECT SNOWFLAKE.CORTEX.DATA_AGENT_RUN('UNIQUE_DB.AI.UNIQUE_MARKETING_AGENT', ?, FALSE) AS r",
                params=[json.dumps({"messages": messages})]).collect()[0]["R"]
            resp = json.loads(raw)
            answer = "\n".join(c["text"] for c in resp.get("content", []) if c.get("type") == "text").strip()
            answer = answer or "Sorry, no answer came back."
            st.markdown(answer)
        st.session_state.chat.append(("assistant", answer))
