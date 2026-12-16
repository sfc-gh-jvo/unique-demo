USE ROLE UNIQUE_ADMIN; USE WAREHOUSE UNIQUE_ETL_WH; USE SCHEMA UNIQUE_DB.AI;

-- 1) Unstructured feedback -> structured signal (multilingual, in-SQL)
CREATE OR REPLACE TABLE REVIEWS_ENRICHED AS
SELECT r.REVIEW_ID, r.PRODUCT_ID, r.CUSTOMER_ID, r.REVIEW_TEXT,
  AI_TRANSLATE(r.REVIEW_TEXT, '', 'en') REVIEW_TEXT_EN,
  AI_SENTIMENT(r.REVIEW_TEXT) SENTIMENT_RAW,
  AI_CLASSIFY(r.REVIEW_TEXT, ['product quality','sizing & fit','delivery','app / checkout','loyalty program','price & value'], {'output_mode':'multi'}) TOPICS
FROM REVIEWS r;

CREATE OR REPLACE VIEW V_REVIEW_TOPICS AS
SELECT e.REVIEW_ID, p.PRODUCT_LINE, e.SENTIMENT_RAW:categories[0].sentiment::STRING SENTIMENT, t.value::STRING TOPIC
FROM REVIEWS_ENRICHED e JOIN UNIQUE_DB.CORE.PRODUCTS p USING (PRODUCT_ID),
LATERAL FLATTEN(e.TOPICS:labels) t;

-- 2) Personalization: next-best-offer copy per segment (small, cost-controlled sample)
CREATE OR REPLACE TABLE NEXT_BEST_OFFER AS
WITH seg_sample AS (
  SELECT * FROM UNIQUE_DB.MARKETING.DT_CUSTOMER_360 WHERE EMAIL_OPT_IN QUALIFY ROW_NUMBER() OVER (PARTITION BY SEGMENT ORDER BY CUSTOMER_ID) <= 5)
SELECT CUSTOMER_ID, SEGMENT, LIVERAMP_SEGMENT, HOME_REGION,
  AI_COMPLETE('claude-haiku-4-5',
    'You are a marketer for UNIQUE, a global fashion retailer (lines: WARMTECH, ULDown, AIRist). Write exactly 2 sentences of personalized email body copy for the Black Friday week campaign (Gold/Silver loyalty early access on Thanksgiving, doorbusters on Black Friday, Cyber Monday online deals); pick the moment that fits this customer. Output only those 2 sentences: no subject line, no greeting, no markdown, no emojis. '
    ||'Customer segment: '||SEGMENT||'; third-party interest: '||COALESCE(LIVERAMP_SEGMENT,'n/a')||'; loyalty tier: '||LOYALTY_TIER||'; region: '||HOME_REGION||'.') OFFER_COPY
FROM seg_sample;

-- 3) Governed natural-language analytics (Cortex Analyst) over the RAP-protected view
CREATE OR REPLACE SEMANTIC VIEW UNIQUE_DB.MARKETING.UNIQUE_MARKETING_SV
  TABLES (
    sales AS UNIQUE_DB.MARKETING.V_SALES PRIMARY KEY (ORDER_ID, LINE_NO),
    cust  AS UNIQUE_DB.MARKETING.DT_CUSTOMER_360 PRIMARY KEY (CUSTOMER_ID)
  )
  RELATIONSHIPS ( sales_to_cust AS sales (CUSTOMER_ID) REFERENCES cust )
  DIMENSIONS (
    sales.region AS sales.REGION WITH SYNONYMS=('geo','market'),
    sales.country AS sales.COUNTRY,
    sales.channel AS sales.CHANNEL WITH SYNONYMS=('online or store'),
    sales.product_line AS sales.PRODUCT_LINE WITH SYNONYMS=('brand line','collection'),
    sales.category AS sales.CATEGORY,
    sales.order_month AS DATE_TRUNC('month', sales.ORDER_DATE),
    sales.order_date AS sales.ORDER_DATE WITH SYNONYMS=('day','date'),
    sales.order_hour AS HOUR(sales.ORDER_TS) WITH SYNONYMS=('hour of day'),
    sales.campaign AS COALESCE(sales.CAMPAIGN, 'Full price / regular') WITH SYNONYMS=('promotion','promo','black friday campaign')
      COMMENT='BF_Early_Access = Thanksgiving loyalty early access, BF_Doorbusters = Black Friday to Sunday, Cyber_Monday = Cyber Monday',
    cust.segment AS cust.SEGMENT WITH SYNONYMS=('customer segment','audience'),
    cust.loyalty_tier AS cust.LOYALTY_TIER,
    cust.liveramp_segment AS cust.LIVERAMP_SEGMENT WITH SYNONYMS=('third-party audience','enrichment segment')
  )
  METRICS (
    sales.total_revenue AS SUM(sales.NET_REVENUE_USD) WITH SYNONYMS=('sales','revenue'),
    sales.gross_margin AS SUM(sales.NET_REVENUE_USD - sales.COST_USD),
    sales.gross_margin_pct AS SUM(sales.NET_REVENUE_USD - sales.COST_USD) / NULLIF(SUM(sales.NET_REVENUE_USD), 0) WITH SYNONYMS=('margin %','margin rate'),
    sales.discount_given AS SUM(sales.LIST_REVENUE_USD - sales.NET_REVENUE_USD) WITH SYNONYMS=('markdown','promo cost'),
    sales.avg_discount_pct AS AVG(sales.DISCOUNT_PCT),
    sales.units_sold AS SUM(sales.QTY),
    sales.order_count AS COUNT(DISTINCT sales.ORDER_ID),
    cust.customer_count AS COUNT(DISTINCT cust.CUSTOMER_ID),
    cust.avg_loyalty_propensity AS AVG(cust.BOND_LOYALTY_PROPENSITY)
  )
  COMMENT='UNIQUE marketing analytics: sales by region/line/campaign joined to customer segments and third-party enrichment. Black Friday week is Thanksgiving Thursday to Cyber Monday: 2025-11-27..2025-12-01 and 2026-11-26..2026-11-30';

GRANT SELECT ON SEMANTIC VIEW UNIQUE_DB.MARKETING.UNIQUE_MARKETING_SV TO ROLE UNIQUE_MARKETING;
GRANT SELECT ON SEMANTIC VIEW UNIQUE_DB.MARKETING.UNIQUE_MARKETING_SV TO ROLE UNIQUE_EU_MGR;
GRANT USAGE ON SCHEMA UNIQUE_DB.AI TO ROLE UNIQUE_MARKETING;
GRANT SELECT ON ALL TABLES IN SCHEMA UNIQUE_DB.AI TO ROLE UNIQUE_MARKETING;
GRANT SELECT ON ALL VIEWS IN SCHEMA UNIQUE_DB.AI TO ROLE UNIQUE_MARKETING;

SELECT TOPIC, SENTIMENT, COUNT(*) N FROM V_REVIEW_TOPICS GROUP BY ALL ORDER BY 3 DESC LIMIT 8;
SELECT SEGMENT, LEFT(OFFER_COPY,160) COPY FROM NEXT_BEST_OFFER QUALIFY ROW_NUMBER() OVER (PARTITION BY SEGMENT ORDER BY CUSTOMER_ID)=1;
SELECT * FROM SEMANTIC_VIEW(UNIQUE_DB.MARKETING.UNIQUE_MARKETING_SV DIMENSIONS segment METRICS total_revenue, customer_count) ORDER BY total_revenue DESC;
