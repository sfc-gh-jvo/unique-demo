import json
import altair as alt
import pandas as pd
import streamlit as st
from snowflake.snowpark.context import get_active_session

st.set_page_config(page_title="UNIQUE Marketing 360", layout="wide")
session = get_active_session()


@st.cache_data(ttl=600)
def q(sql: str) -> pd.DataFrame:
    return session.sql(sql).to_pandas()


st.title("UNIQUE Marketing 360")
st.caption("Next Retail phase one: one governed customer view for personalization (synthetic data)")

seg = q("""SELECT SEGMENT, COUNT(*) CUSTOMERS, ROUND(SUM(SPEND_USD)) REVENUE,
           ROUND(AVG(BOND_LOYALTY_PROPENSITY),2) LOYALTY_PROPENSITY
           FROM UNIQUE_DB.MARKETING.DT_CUSTOMER_360 GROUP BY 1 ORDER BY 3 DESC""")
tab0, tab1, tab2, tab3, tab4 = st.tabs(["Black Friday", "Segments", "Campaigns", "Voice of customer", "Ask your data"])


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

with tab0:
    hourly = q("""SELECT BF_YEAR::STRING BF_YEAR, HOUR_OF_EVENT, EVENT_DAY, SUM(ORDERS)::FLOAT ORDERS,
                  SUM(REVENUE_USD)::FLOAT REVENUE_USD, SUM(MARGIN_USD)::FLOAT MARGIN_USD
                  FROM UNIQUE_DB.MARKETING.V_BF_HOURLY GROUP BY ALL ORDER BY 1, 2""")
    yr = hourly.groupby("BF_YEAR")[["ORDERS", "REVENUE_USD", "MARGIN_USD"]].sum()
    now, last = yr.loc["2026"], yr.loc["2025"]
    peak = hourly[hourly.BF_YEAR == "2026"].nlargest(1, "ORDERS").iloc[0]
    c = st.columns(4)
    c[0].metric("BF week revenue 2026 (USD M)", f"{now.REVENUE_USD/1e6:,.1f}", f"{now.REVENUE_USD/last.REVENUE_USD-1:+.0%} vs 2025")
    c[1].metric("BF week orders", f"{int(now.ORDERS):,}", f"{now.ORDERS/last.ORDERS-1:+.0%} vs 2025")
    c[2].metric("Peak hour orders", f"{int(peak.ORDERS):,}", f"{peak.EVENT_DAY} {int(peak.HOUR_OF_EVENT) % 24:02d}:00", delta_color="off")
    m_now, m_last = now.MARGIN_USD/now.REVENUE_USD, last.MARGIN_USD/last.REVENUE_USD
    c[3].metric("BF week margin", f"{m_now:.1%}", f"{(m_now-m_last)*100:+.1f} pts vs 2025")

    st.altair_chart(alt.Chart(hourly).mark_line().encode(
        x=alt.X("HOUR_OF_EVENT:Q", title="Hours since Thanksgiving 00:00 (Thu -> Cyber Monday)"),
        y=alt.Y("ORDERS:Q", title="Orders per hour"), color=alt.Color("BF_YEAR:N", title="Year"),
        tooltip=["BF_YEAR", "EVENT_DAY", "HOUR_OF_EVENT", "ORDERS"]).properties(title="Orders per hour, Black Friday week"),
        use_container_width=True)

    left, right = st.columns(2)
    roi = q("""SELECT CAMPAIGN, ORDERS, REVENUE_USD::FLOAT REVENUE_USD, DISCOUNT_USD::FLOAT DISCOUNT_USD,
               MARGIN_USD::FLOAT MARGIN_USD, MARGIN_PCT::FLOAT MARGIN_PCT, AVG_DISCOUNT_PCT::FLOAT AVG_DISCOUNT_PCT
               FROM UNIQUE_DB.MARKETING.V_BF_PROMO_ROI WHERE YR = 2026 ORDER BY MARGIN_PCT""")
    left.altair_chart(alt.Chart(roi).mark_bar().encode(
        x=alt.X("MARGIN_PCT:Q", title="Gross margin %", axis=alt.Axis(format="%")), y=alt.Y("CAMPAIGN:N", sort="x", title=None),
        color=alt.condition("datum.MARGIN_PCT < 0", alt.value("#d62728"), alt.value("#29b5e8")),
        tooltip=["CAMPAIGN", "ORDERS", "AVG_DISCOUNT_PCT", "MARGIN_PCT"]).properties(title="Did the promos pay? Margin by campaign (2026)"),
        use_container_width=True)
    funnel = q("SELECT HOUR_TS, EVENT_DAY, EVENTS, CART_ADDS, PURCHASES, CART_TO_PURCHASE::FLOAT CART_TO_PURCHASE FROM UNIQUE_DB.MARKETING.V_BF_FUNNEL ORDER BY 1")
    right.altair_chart(alt.Chart(funnel).mark_area(opacity=0.6).encode(
        x=alt.X("HOUR_TS:T", title=None), y=alt.Y("EVENTS:Q", title="Web/app events per hour"),
        tooltip=["HOUR_TS:T", "EVENT_DAY", "EVENTS", "CART_TO_PURCHASE"]).properties(title="Traffic surge, BF week 2026 (clickstream)"),
        use_container_width=True)
    st.dataframe(roi, use_container_width=True, hide_index=True)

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
    wk = q("SELECT WEEK, SUM(PURCHASES) PURCHASES FROM UNIQUE_DB.MARKETING.V_CAMPAIGN_PERFORMANCE GROUP BY 1 ORDER BY 1")
    st.altair_chart(alt.Chart(wk).mark_line().encode(x="WEEK:T", y="PURCHASES:Q"), use_container_width=True)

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
