-- Rubric: "Ingest data from an external stage" + "Data quality monitoring".
-- Story: the mobile app vendor drops a late Cyber Monday 2026 file into the landing zone.
-- LANDING_STAGE is an internal stage standing in for UNIQUE's Azure Blob container; in production this is
-- CREATE STAGE ... URL='azure://<account>.blob.core.windows.net/<container>' STORAGE_INTEGRATION=...
USE ROLE UNIQUE_ADMIN; USE WAREHOUSE UNIQUE_ETL_WH; USE SCHEMA UNIQUE_DB.RAW;

CREATE STAGE IF NOT EXISTS UNIQUE_DB.RAW.LANDING_STAGE
  FILE_FORMAT = (TYPE = JSON) DIRECTORY = (ENABLE = TRUE)
  COMMENT = 'Landing zone (stand-in for Azure Blob). Vendor files arrive here.';

-- Setup only (run before the demo): write the vendor's NDJSON file into the landing zone
COPY INTO @UNIQUE_DB.RAW.LANDING_STAGE/clickstream/mobile_vendor/cyber_monday_late
FROM (
  SELECT OBJECT_CONSTRUCT('event_id',UUID_STRING(),
    'ts',DATEADD(second, 4*86400 + 19*3600 + UNIFORM(0,4*3600-1,RANDOM()), '2026-11-26'::TIMESTAMP_NTZ)::STRING,
    'customer_id',UNIFORM(1,50000,RANDOM()),
    'event_type',GET(ARRAY_CONSTRUCT('page_view','page_view','add_to_cart','add_to_cart','purchase','push_open'),UNIFORM(0,5,RANDOM())::INT),
    'device',OBJECT_CONSTRUCT('type',GET(ARRAY_CONSTRUCT('ios','android'),UNIFORM(0,1,RANDOM())::INT),'os_version',UNIFORM(14,18,RANDOM())::STRING,'app_build','5.12.' || UNIFORM(0,9,RANDOM())),
    'product_id',UNIFORM(1,200,RANDOM()),
    'campaign','Cyber_Monday',
    'channel','app_push')
  FROM TABLE(GENERATOR(ROWCOUNT=>50000)))
FILE_FORMAT = (TYPE = JSON COMPRESSION = GZIP) SINGLE = TRUE MAX_FILE_SIZE = 100000000 OVERWRITE = TRUE;

-- ===== DEMO from here =====
-- 1) What landed?
LIST @UNIQUE_DB.RAW.LANDING_STAGE/clickstream/;

-- 2) Query the file in place, before loading it (note the new field app_build: no schema change needed)
SELECT $1:device.type::STRING DEVICE, $1:device.app_build::STRING APP_BUILD, $1:event_type::STRING EVENT_TYPE, $1:ts::TIMESTAMP_NTZ TS
FROM @UNIQUE_DB.RAW.LANDING_STAGE/clickstream/mobile_vendor/ LIMIT 5;

-- 3) Load it into the raw table (re-running is safe: COPY skips files it has already loaded)
COPY INTO UNIQUE_DB.RAW.CLICKSTREAM_RAW (V)
FROM (SELECT $1 FROM @UNIQUE_DB.RAW.LANDING_STAGE/clickstream/mobile_vendor/)
FILE_FORMAT = (TYPE = JSON);

-- 4) The pipeline picks it up (normally on its target lag; forced here)
ALTER DYNAMIC TABLE UNIQUE_DB.CORE.DT_CLICKS REFRESH;
SELECT EVENT_DAY, SUM(EVENTS) EVENTS FROM UNIQUE_DB.MARKETING.V_BF_FUNNEL GROUP BY 1 ORDER BY 2 DESC;

-- 5) Data quality: the checks attached to ORDERS run on every change
SELECT METRIC_NAME, ARGUMENT_NAMES, SCHEDULE_STATUS
FROM TABLE(UNIQUE_DB.INFORMATION_SCHEMA.DATA_METRIC_FUNCTION_REFERENCES(
  REF_ENTITY_NAME => 'UNIQUE_DB.CORE.ORDERS', REF_ENTITY_DOMAIN => 'table'));
SELECT SNOWFLAKE.CORE.DUPLICATE_COUNT(SELECT ORDER_ID FROM UNIQUE_DB.CORE.ORDERS) DUPLICATE_ORDER_IDS,
       SNOWFLAKE.CORE.NULL_COUNT(SELECT CUSTOMER_ID FROM UNIQUE_DB.CORE.ORDERS) NULL_CUSTOMER_IDS;
