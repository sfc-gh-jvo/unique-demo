USE ROLE UNIQUE_ADMIN; USE WAREHOUSE UNIQUE_BI_WH; USE SCHEMA UNIQUE_DB.AI;

CREATE OR REPLACE AGENT UNIQUE_DB.AI.UNIQUE_MARKETING_AGENT
  COMMENT = 'UNIQUE marketing analyst: revenue, segments, campaigns and customer audiences'
  PROFILE = '{"display_name": "UNIQUE Marketing Analyst"}'
  FROM SPECIFICATION
$$
models:
  orchestration: auto
orchestration:
  budget:
    seconds: 60
    tokens: 16000
instructions:
  response: >
    You are the marketing analyst for UNIQUE, a global fashion retailer. Be concise and lead with the answer.
    Money is USD. Use the marketing model for every number: revenue, margin, units, order count, customers, segments, loyalty tiers and third-party audiences.
    Black Friday week means Thanksgiving Thursday to Cyber Monday: 2025-11-27 to 2025-12-01 and 2026-11-26 to 2026-11-30.
    Promotions are the campaign dimension: BF_Early_Access, BF_Doorbusters, Cyber_Monday.
  sample_questions:
    - question: "How did Black Friday week 2026 revenue compare to 2025?"
    - question: "Which Black Friday campaign had the lowest margin percentage in 2026?"
    - question: "What were the peak order hours on Black Friday 2026?"
    - question: "What is total revenue by customer segment and region?"
    - question: "Which product line has the highest margin in Europe?"
    - question: "How many customers are in the win-back segment?"
tools:
  - tool_spec:
      type: cortex_analyst_text_to_sql
      name: marketing_model
      description: >
        UNIQUE marketing semantic model: revenue, gross margin, margin %, discount given, units, order count and customer count by region, country, channel, product line, category, date, hour, month, promotion campaign (Black Friday, Cyber Monday), customer segment, loyalty tier and third-party audience.
tool_resources:
  marketing_model:
    semantic_view: UNIQUE_DB.MARKETING.UNIQUE_MARKETING_SV
    execution_environment:
      type: warehouse
      warehouse: UNIQUE_BI_WH
$$;

GRANT USAGE ON AGENT UNIQUE_DB.AI.UNIQUE_MARKETING_AGENT TO ROLE UNIQUE_MARKETING;

SELECT SNOWFLAKE.CORTEX.DATA_AGENT_RUN('UNIQUE_DB.AI.UNIQUE_MARKETING_AGENT',
  '{"messages":[{"role":"user","content":[{"type":"text","text":"Total revenue by customer segment and region"}]}]}', FALSE) AS R;
