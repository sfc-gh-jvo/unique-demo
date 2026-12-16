USE ROLE UNIQUE_ADMIN; USE WAREHOUSE UNIQUE_ETL_WH; USE SCHEMA UNIQUE_DB.MARKETING;

-- Python UDF: same engine, no cluster to manage
CREATE OR REPLACE FUNCTION CLEAN_PHONE(P STRING) RETURNS STRING
LANGUAGE PYTHON RUNTIME_VERSION='3.11' HANDLER='f' AS
$$
import re
def f(p):
    if p is None: return None
    d = re.sub(r'\D', '', p)
    return ('+' + d) if d else None
$$;

-- Snowpark DataFrame procedure: RFM scoring (what Spark engineers would write in PySpark)
CREATE OR REPLACE PROCEDURE BUILD_RFM()
RETURNS STRING LANGUAGE PYTHON RUNTIME_VERSION='3.11' PACKAGES=('snowflake-snowpark-python') HANDLER='run'
EXECUTE AS CALLER AS
$$
from snowflake.snowpark import functions as F, Window

def run(session):
    c = session.table('UNIQUE_DB.MARKETING.DT_CUSTOMER_360')
    w = lambda col: Window.order_by(F.col(col))
    df = (c.filter(F.col('ORDERS') > 0)
           .with_column('R', F.ntile(5).over(w('LAST_ORDER_DATE')))
           .with_column('F', F.ntile(5).over(w('ORDERS')))
           .with_column('M', F.ntile(5).over(w('SPEND_USD')))
           .with_column('RFM_SCORE', F.col('R') + F.col('F') + F.col('M'))
           .select('CUSTOMER_ID', 'SEGMENT', 'R', 'F', 'M', 'RFM_SCORE'))
    df.write.mode('overwrite').save_as_table('UNIQUE_DB.MARKETING.CUSTOMER_RFM')
    return 'rows: ' + str(session.table('UNIQUE_DB.MARKETING.CUSTOMER_RFM').count())
$$;

CALL BUILD_RFM();
GRANT SELECT ON TABLE UNIQUE_DB.MARKETING.CUSTOMER_RFM TO ROLE UNIQUE_MARKETING;
GRANT USAGE ON FUNCTION UNIQUE_DB.MARKETING.CLEAN_PHONE(STRING) TO ROLE UNIQUE_MARKETING;

SELECT CLEAN_PHONE('+1 (555) 123-4567') CLEANED;
SELECT SEGMENT, ROUND(AVG(RFM_SCORE),1) AVG_RFM, COUNT(*) N FROM CUSTOMER_RFM GROUP BY 1 ORDER BY 2 DESC;
