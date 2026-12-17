-- Realistic, session-based clickstream (replaces the random events in RAW.CLICKSTREAM_RAW).
-- Every online order gets a converting session that ends in a purchase event carrying its ORDER_ID.
-- Non-converting sessions drop off at product views, cart or checkout. At the Black Friday 00:00-03:00
-- doorbuster peak and the Cyber Monday 19:00-23:00 peak, mobile checkouts hit payment errors.
-- Window: last 60 days (includes Black Friday week 2026). Rerun safely: it truncates and rebuilds.
USE ROLE UNIQUE_ADMIN; USE WAREHOUSE UNIQUE_ETL_WH; USE SCHEMA UNIQUE_DB.RAW;

CREATE OR REPLACE TEMPORARY TABLE CLICK_SESSIONS AS
WITH conv AS (            -- online orders in the window -> converting sessions
  SELECT o.ORDER_ID, o.CUSTOMER_ID, o.ORDER_TS, o.CAMPAIGN,
    SUM(ROUND(ol.QTY*ol.UNIT_PRICE_USD*(1-ol.DISCOUNT_PCT),2)) REVENUE_USD, MIN(ol.PRODUCT_ID) PRODUCT_ID
  FROM UNIQUE_DB.CORE.ORDERS o JOIN UNIQUE_DB.CORE.ORDER_LINES ol ON ol.ORDER_ID = o.ORDER_ID
  WHERE o.STORE_ID = 1 AND o.ORDER_TS >= DATEADD(day,-60,CURRENT_TIMESTAMP)::TIMESTAMP_NTZ
  GROUP BY ALL),
base AS (
  SELECT ORDER_ID, CUSTOMER_ID, CAMPAIGN, REVENUE_USD, PRODUCT_ID, TRUE CONVERTED,
    DATEADD(second, -UNIFORM(240,1500,RANDOM()), ORDER_TS) START_TS
  FROM conv
  UNION ALL               -- browsing sessions that don't buy: regular days plus the Black Friday surge
  SELECT NULL, IFF(UNIFORM(1,100,RANDOM())<=30, NULL, UNIFORM(1,50000,RANDOM())), NULL, NULL, UNIFORM(1,200,RANDOM()), FALSE,
    CASE WHEN P<=820 THEN DATEADD(second,-UNIFORM(0,86400*60,RANDOM()),CURRENT_TIMESTAMP)::TIMESTAMP_NTZ          -- everyday traffic
         WHEN P<=832 THEN DATEADD(second, 86400 + UNIFORM(0,3*3600-1,RANDOM()), '2026-11-26'::TIMESTAMP_NTZ)            -- BF 00-03
         WHEN P<=848 THEN DATEADD(second, 4*86400 + 19*3600 + UNIFORM(0,4*3600-1,RANDOM()), '2026-11-26'::TIMESTAMP_NTZ) -- CM 19-23
         ELSE DATEADD(second, UNIFORM(0,5*86400-1,RANDOM()), '2026-11-26'::TIMESTAMP_NTZ) END
  FROM (SELECT UNIFORM(1,1000,RANDOM()) P FROM TABLE(GENERATOR(ROWCOUNT=>900000)))),
r AS (
  SELECT b.*, UNIFORM(1,100,RANDOM()) R_DEV, UNIFORM(1,100,RANDOM()) R_CART, UNIFORM(1,100,RANDOM()) R_CO,
    UNIFORM(1,100,RANDOM()) R_ERR, UNIFORM(0,4,RANDOM()) R_CH, UNIFORM(1,5,RANDOM()) NV, UNIFORM(1,100,RANDOM()) R_GEO
  FROM base b)
SELECT UUID_STRING() SESSION_ID, ORDER_ID, CUSTOMER_ID, REVENUE_USD, PRODUCT_ID, CONVERTED, START_TS, NV,
  CASE WHEN R_DEV<=42 THEN 'ios' WHEN R_DEV<=72 THEN 'android' ELSE 'web' END DEVICE,
  START_TS >= '2026-11-26'::TIMESTAMP_NTZ AND START_TS < '2026-12-01'::TIMESTAMP_NTZ IN_BF,
  (START_TS >= '2026-11-27 00:00'::TIMESTAMP_NTZ AND START_TS < '2026-11-27 03:00'::TIMESTAMP_NTZ)
    OR (START_TS >= '2026-11-30 19:00'::TIMESTAMP_NTZ AND START_TS < '2026-11-30 23:00'::TIMESTAMP_NTZ) IS_PEAK,
  COALESCE(CAMPAIGN, CASE WHEN IN_BF THEN DECODE(DATEDIFF(day,'2026-11-26'::TIMESTAMP_NTZ,START_TS),0,'BF_Early_Access',4,'Cyber_Monday','BF_Doorbusters')
                          WHEN R_CH = 0 THEN 'Loyalty_Gold' END) CAMP,
  IFF(CAMP IS NOT NULL, GET(ARRAY_CONSTRUCT('app_push','app_push','email','sms','search_ad'), R_CH),
                            GET(ARRAY_CONSTRUCT('organic','organic','search_ad','social','email'), R_CH))::STRING CHANNEL,
  GET(ARRAY_CONSTRUCT('US','US','CA','UK','FR','DE','SE','ES','JP','JP','CN','KR','SG','TH'), MOD(R_GEO,14))::STRING COUNTRY,
  CONVERTED OR R_CART <= 45 REACHED_CART,
  CONVERTED OR (REACHED_CART AND R_CO <= 55) REACHED_CHECKOUT,
  REACHED_CHECKOUT AND ((DEVICE <> 'web' AND IS_PEAK AND R_ERR <= IFF(CONVERTED, 18, 60)) OR R_ERR <= 2) HIT_ERROR
FROM r;

TRUNCATE TABLE UNIQUE_DB.RAW.CLICKSTREAM_RAW;

INSERT INTO UNIQUE_DB.RAW.CLICKSTREAM_RAW (V)
SELECT OBJECT_CONSTRUCT(
  'event_id', UUID_STRING(), 'session_id', SESSION_ID,
  'ts', DATEADD(second, STEP * 45 + UNIFORM(0,40,RANDOM()), START_TS)::STRING,
  'customer_id', CUSTOMER_ID, 'event_type', EVENT_TYPE,
  'page', CASE EVENT_TYPE WHEN 'page_view' THEN IFF(IN_BF,'/black-friday','/')
                          WHEN 'product_view' THEN '/p/' || VIEWED_PRODUCT WHEN 'add_to_cart' THEN '/cart'
                          WHEN 'begin_checkout' THEN '/checkout' WHEN 'checkout_error' THEN '/checkout/payment'
                          ELSE '/checkout/confirmation' END,
  'device', OBJECT_CONSTRUCT('type', DEVICE, 'os_version', UNIFORM(14,18,RANDOM())::STRING,
                             'app_build', IFF(DEVICE <> 'web', '5.12.' || UNIFORM(0,9,RANDOM()), NULL)),
  'geo', OBJECT_CONSTRUCT('country', COUNTRY),
  'product_id', IFF(EVENT_TYPE IN ('product_view','add_to_cart'), VIEWED_PRODUCT, NULL),
  'campaign', COALESCE(CAMP, 'none'), 'channel', CHANNEL,
  'referrer', DECODE(CHANNEL,'organic','google.com','search_ad','google.com/ads','social','instagram.com','email','mail','app_push','push','sms','sms'),
  'order_id', IFF(EVENT_TYPE = 'purchase', ORDER_ID, NULL),
  'revenue_usd', IFF(EVENT_TYPE = 'purchase', REVENUE_USD, NULL),
  'error_code', IFF(EVENT_TYPE = 'checkout_error', GET(ARRAY_CONSTRUCT('PAYMENT_TIMEOUT','PAYMENT_TIMEOUT','GATEWAY_503','CART_LOCKED'), UNIFORM(0,3,RANDOM()))::STRING, NULL))
FROM (
  SELECT s.*, f.index STEP,
    CASE WHEN f.index = 0 THEN 'page_view'
         WHEN f.index <= s.NV THEN 'product_view'
         WHEN f.index = s.NV + 1 THEN 'add_to_cart'
         WHEN f.index = s.NV + 2 THEN 'begin_checkout'
         WHEN f.index = s.NV + 3 AND s.HIT_ERROR THEN 'checkout_error'
         ELSE 'purchase' END EVENT_TYPE,
    IFF(f.index = s.NV OR f.index = s.NV + 1, s.PRODUCT_ID, UNIFORM(1,200,RANDOM())) VIEWED_PRODUCT
  FROM CLICK_SESSIONS s,
    LATERAL FLATTEN(ARRAY_GENERATE_RANGE(0, 1 + s.NV + IFF(s.REACHED_CART,1,0) + IFF(s.REACHED_CHECKOUT,1,0)
                                            + IFF(s.HIT_ERROR,1,0) + IFF(s.CONVERTED,1,0))) f);

-- Typed clicks now carry the session, page, order link and error code
CREATE OR REPLACE DYNAMIC TABLE UNIQUE_DB.CORE.DT_CLICKS
  TARGET_LAG='1 hour' WAREHOUSE=UNIQUE_ETL_WH REFRESH_MODE=INCREMENTAL AS
SELECT V:event_id::STRING EVENT_ID, V:session_id::STRING SESSION_ID, V:ts::TIMESTAMP_NTZ EVENT_TS,
  V:customer_id::NUMBER CUSTOMER_ID, V:event_type::STRING EVENT_TYPE, V:page::STRING PAGE,
  V:device.type::STRING DEVICE_TYPE, V:device.app_build::STRING APP_BUILD, V:geo.country::STRING COUNTRY,
  V:product_id::NUMBER PRODUCT_ID, NULLIF(V:campaign::STRING,'none') CAMPAIGN, V:channel::STRING CHANNEL,
  V:referrer::STRING REFERRER, V:order_id::NUMBER ORDER_ID, V:revenue_usd::NUMBER(12,2) REVENUE_USD,
  V:error_code::STRING ERROR_CODE
FROM UNIQUE_DB.RAW.CLICKSTREAM_RAW;

-- Proof
SELECT COUNT(*) EVENTS, COUNT(DISTINCT SESSION_ID) SESSIONS, COUNT_IF(EVENT_TYPE='purchase') PURCHASES,
  COUNT_IF(EVENT_TYPE='checkout_error') CHECKOUT_ERRORS FROM UNIQUE_DB.CORE.DT_CLICKS;
