USE ROLE UNIQUE_ADMIN; USE WAREHOUSE UNIQUE_ETL_WH; USE SCHEMA UNIQUE_DB.CORE;

CREATE OR REPLACE TABLE STORES AS
SELECT ROW_NUMBER() OVER (ORDER BY SEQ4()) AS STORE_ID,
  CASE WHEN SEQ4()=0 THEN 'UNIQUE Online' ELSE 'UNIQUE '||c.city END AS STORE_NAME,
  c.city, c.country, c.region, IFF(SEQ4()=0,'Online','Store') AS CHANNEL
FROM (SELECT * FROM VALUES
 ('Online','Global','AMERICAS'),('New York','USA','AMERICAS'),('Los Angeles','USA','AMERICAS'),('Toronto','Canada','AMERICAS'),
 ('London','UK','EUROPE'),('Paris','France','EUROPE'),('Berlin','Germany','EUROPE'),('Stockholm','Sweden','EUROPE'),('Madrid','Spain','EUROPE'),
 ('Tokyo','Japan','ASIA'),('Osaka','Japan','ASIA'),('Shanghai','China','ASIA'),('Seoul','South Korea','ASIA'),('Singapore','Singapore','ASIA'),('Bangkok','Thailand','ASIA'))
 AS c(city,country,region) , TABLE(GENERATOR(ROWCOUNT=>1)) g;

CREATE OR REPLACE TABLE PRODUCTS AS
SELECT SEQ4()+1 AS PRODUCT_ID,
  GET(ARRAY_CONSTRUCT('WARMTECH','ULDown','AIRist','Everyday Tee','Denim'), UNIFORM(0,4,RANDOM())::INT)::STRING AS PRODUCT_LINE,
  GET(ARRAY_CONSTRUCT('Jacket','Vest','Tee','Pants','Sweater','Dress'), UNIFORM(0,5,RANDOM())::INT)::STRING AS CATEGORY,
  'Style '||(1000+SEQ4()) AS PRODUCT_NAME,
  ROUND(UNIFORM(15,180,RANDOM()),0) AS UNIT_PRICE_USD
FROM TABLE(GENERATOR(ROWCOUNT=>200));

CREATE OR REPLACE TABLE CUSTOMERS AS
SELECT SEQ4()+1 AS CUSTOMER_ID,
  'Customer '||(SEQ4()+1) AS FULL_NAME,
  'cust'||(SEQ4()+1)||'@example.com' AS EMAIL,
  '+1555'||LPAD(UNIFORM(0,9999999,RANDOM())::STRING,7,'0') AS PHONE,
  UNIFORM(1,15,RANDOM()) AS HOME_STORE_ID,
  GET(ARRAY_CONSTRUCT('Bronze','Silver','Gold'), UNIFORM(0,2,RANDOM())::INT)::STRING AS LOYALTY_TIER,
  DATEADD(day,-UNIFORM(30,1500,RANDOM()),CURRENT_DATE) AS SIGNUP_DATE,
  UNIFORM(0,1,RANDOM())=1 AS EMAIL_OPT_IN
FROM TABLE(GENERATOR(ROWCOUNT=>50000));

-- Regular trading (18 months) plus Black Friday week (Thanksgiving Thu -> Cyber Monday) for 2025 and 2026.
-- BF 2026 is ~45% bigger than 2025, online-heavy, with a midnight doorbuster spike and a Cyber Monday evening peak.
CREATE OR REPLACE TABLE ORDERS AS
WITH regular AS (
  SELECT UNIFORM(1,50000,RANDOM()) AS CUSTOMER_ID,
    IFF(UNIFORM(1,100,RANDOM())<=18,1,UNIFORM(2,15,RANDOM())) AS STORE_ID,
    DATEADD(minute,-UNIFORM(0,60*24*540,RANDOM()),CURRENT_TIMESTAMP)::TIMESTAMP_NTZ AS ORDER_TS,
    NULL::STRING AS CAMPAIGN
  FROM TABLE(GENERATOR(ROWCOUNT=>400000))),
bf_raw AS (
  SELECT w.START_TS, UNIFORM(1,100,RANDOM()) AS P
  FROM (SELECT * FROM VALUES ('2025-11-27'::TIMESTAMP_NTZ, 69), ('2026-11-26'::TIMESTAMP_NTZ, 100) AS w(START_TS, KEEP_PCT)) w,
       TABLE(GENERATOR(ROWCOUNT=>87000)) g
  WHERE UNIFORM(1,100,RANDOM()) <= w.KEEP_PCT),
bf AS (
  SELECT START_TS, UNIFORM(1,50000,RANDOM()) AS CUSTOMER_ID,
    IFF(UNIFORM(1,100,RANDOM())<=55,1,UNIFORM(2,15,RANDOM())) AS STORE_ID,
    CASE WHEN P<=20 THEN DATEADD(minute, 24*60 + UNIFORM(0,179,RANDOM()), START_TS)          -- Black Friday 00:00-03:00 doorbusters
         WHEN P<=40 THEN DATEADD(minute, 4*24*60 + 19*60 + UNIFORM(0,239,RANDOM()), START_TS) -- Cyber Monday 19:00-23:00
         ELSE DATEADD(minute, UNIFORM(0,5*24*60-1,RANDOM()), START_TS) END AS ORDER_TS
  FROM bf_raw)
SELECT ROW_NUMBER() OVER (ORDER BY ORDER_TS) AS ORDER_ID, CUSTOMER_ID, STORE_ID, ORDER_TS, CAMPAIGN
FROM (
  SELECT CUSTOMER_ID, STORE_ID, ORDER_TS, CAMPAIGN FROM regular
  UNION ALL
  SELECT CUSTOMER_ID, STORE_ID, ORDER_TS,
    CASE DATEDIFF(day, START_TS, ORDER_TS) WHEN 0 THEN 'BF_Early_Access' WHEN 4 THEN 'Cyber_Monday' ELSE 'BF_Doorbusters' END
  FROM bf);

CREATE OR REPLACE TABLE ORDER_LINES AS
SELECT o.ORDER_ID, l.value::INT AS LINE_NO, p.PRODUCT_ID, UNIFORM(1,3,RANDOM()) AS QTY,
  p.UNIT_PRICE_USD,
  -- Promo depth: doorbusters 40-60% (below cost), Cyber Monday 25-40%, loyalty early access 15-25%
  CASE o.CAMPAIGN WHEN 'BF_Doorbusters' THEN UNIFORM(40,60,RANDOM())/100
                  WHEN 'Cyber_Monday' THEN UNIFORM(25,40,RANDOM())/100
                  WHEN 'BF_Early_Access' THEN UNIFORM(15,25,RANDOM())/100
       ELSE ROUND(UNIFORM(0,30,RANDOM())/100*IFF(UNIFORM(1,10,RANDOM())<=3,1,0),2) END AS DISCOUNT_PCT
FROM ORDERS o, LATERAL FLATTEN(ARRAY_GENERATE_RANGE(1, 1+UNIFORM(1,4,RANDOM()))) l
JOIN PRODUCTS p ON p.PRODUCT_ID = UNIFORM(1,200,RANDOM());

-- Clickstream as raw JSON (VARIANT), like the Azure/web source would deliver
USE SCHEMA UNIQUE_DB.RAW;
CREATE OR REPLACE TABLE CLICKSTREAM_RAW (V VARIANT, LOAD_TS TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP);
INSERT INTO CLICKSTREAM_RAW (V)
SELECT OBJECT_CONSTRUCT('event_id',UUID_STRING(),
  'ts',DATEADD(second,-UNIFORM(0,86400*60,RANDOM()),CURRENT_TIMESTAMP)::STRING,
  'customer_id',UNIFORM(1,50000,RANDOM()),
  'event_type',GET(ARRAY_CONSTRUCT('page_view','page_view','page_view','search','add_to_cart','add_to_cart','purchase','email_open','push_open'),UNIFORM(0,8,RANDOM())::INT),
  'device',OBJECT_CONSTRUCT('type',GET(ARRAY_CONSTRUCT('ios','android','web'),UNIFORM(0,2,RANDOM())::INT),'os_version',UNIFORM(10,17,RANDOM())::STRING),
  'product_id',UNIFORM(1,200,RANDOM()),
  'campaign',GET(ARRAY_CONSTRUCT('SS_Warmtech','AIRist_Summer','Loyalty_Gold','none','none'),UNIFORM(0,4,RANDOM())::INT),
  'channel',GET(ARRAY_CONSTRUCT('email','app_push','sms','search_ad','organic'),UNIFORM(0,4,RANDOM())::INT))
FROM TABLE(GENERATOR(ROWCOUNT=>1000000));

-- Black Friday 2026 traffic surge: 1.2M extra events over 5 days, heavy cart adds, more abandonment
INSERT INTO CLICKSTREAM_RAW (V)
SELECT OBJECT_CONSTRUCT('event_id',UUID_STRING(),
  'ts',TS::STRING,
  'customer_id',UNIFORM(1,50000,RANDOM()),
  'event_type',GET(ARRAY_CONSTRUCT('page_view','page_view','page_view','search','add_to_cart','add_to_cart','add_to_cart','purchase','push_open'),UNIFORM(0,8,RANDOM())::INT),
  'device',OBJECT_CONSTRUCT('type',GET(ARRAY_CONSTRUCT('ios','android','web','web'),UNIFORM(0,3,RANDOM())::INT),'os_version',UNIFORM(10,17,RANDOM())::STRING),
  'product_id',UNIFORM(1,200,RANDOM()),
  'campaign',CASE DATEDIFF(day,'2026-11-26'::TIMESTAMP_NTZ,TS) WHEN 0 THEN 'BF_Early_Access' WHEN 4 THEN 'Cyber_Monday' ELSE 'BF_Doorbusters' END,
  'channel',GET(ARRAY_CONSTRUCT('email','app_push','app_push','sms','search_ad','organic'),UNIFORM(0,5,RANDOM())::INT))
FROM (
  SELECT CASE WHEN P<=25 THEN DATEADD(second, 86400 + UNIFORM(0,3*3600-1,RANDOM()), '2026-11-26'::TIMESTAMP_NTZ)
              WHEN P<=45 THEN DATEADD(second, 4*86400 + 19*3600 + UNIFORM(0,4*3600-1,RANDOM()), '2026-11-26'::TIMESTAMP_NTZ)
              ELSE DATEADD(second, UNIFORM(0,5*86400-1,RANDOM()), '2026-11-26'::TIMESTAMP_NTZ) END AS TS
  FROM (SELECT UNIFORM(1,100,RANDOM()) AS P FROM TABLE(GENERATOR(ROWCOUNT=>1200000))));

-- Simulated third-party audience (stands in for LiveRamp / Bond via Marketplace)
USE SCHEMA UNIQUE_DB.MARKETING;
CREATE OR REPLACE TABLE EXTERNAL_AUDIENCE_SIM AS
SELECT CUSTOMER_ID, GET(ARRAY_CONSTRUCT('Outdoor Enthusiast','Urban Commuter','Trend Seeker','Value Shopper','Premium Loyalist'),UNIFORM(0,4,RANDOM())::INT)::STRING AS LIVERAMP_SEGMENT,
  ROUND(UNIFORM(1,100,RANDOM())/100,2) AS BOND_LOYALTY_PROPENSITY
FROM UNIQUE_DB.CORE.CUSTOMERS;

-- Customer reviews (templated, varied) for Cortex AI
USE SCHEMA UNIQUE_DB.AI;
CREATE OR REPLACE TABLE REVIEWS AS
SELECT SEQ4()+1 AS REVIEW_ID, UNIFORM(1,200,RANDOM()) AS PRODUCT_ID, UNIFORM(1,50000,RANDOM()) AS CUSTOMER_ID,
  GET(ARRAY_CONSTRUCT(
   'The WARMTECH jacket keeps me warm on my commute, great value but sizing runs small.',
   'Fabric pilled after two washes. Disappointed for the price.',
   'AIRist is so light and breathable, perfect for summer. Delivery was quick too.',
   'Love the fit of the ULDown vest, but the app checkout kept crashing.',
   'Ordered online, item arrived late and the return process was painful.',
   'Best everyday tee ever, I bought five colors. Will buy again.',
   'Colors look different from the photos. Quality is fine for the price.',
   'Loyalty points did not apply to my order, customer service was unhelpful.',
   'Stylish and affordable, got many compliments on the denim.',
   'La qualité est excellente et la livraison rapide.',
   'このジャケットはとても暖かくて軽いです。'), UNIFORM(0,10,RANDOM())::INT)::STRING AS REVIEW_TEXT
FROM TABLE(GENERATOR(ROWCOUNT=>400));
