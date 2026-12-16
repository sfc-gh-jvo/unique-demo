import sys, json, requests, snowflake.connector

ROLE = sys.argv[1] if len(sys.argv) > 1 else "UNIQUE_MARKETING"
Q = sys.argv[2] if len(sys.argv) > 2 else "What is total revenue by customer segment and region?"
SV = "UNIQUE_DB.MARKETING.UNIQUE_MARKETING_SV"

con = snowflake.connector.connect(connection_name="jvo_demo", role=ROLE, warehouse="UNIQUE_BI_WH")
con.cursor().execute("USE SECONDARY ROLES NONE")
host = f"https://{con.host}"
r = requests.post(f"{host}/api/v2/cortex/analyst/message",
    headers={"Authorization": f'Snowflake Token="{con.rest.token}"', "Content-Type": "application/json"},
    json={"messages": [{"role": "user", "content": [{"type": "text", "text": Q}]}], "semantic_view": SV})
print("HTTP", r.status_code)
body = r.json()
sql = None
for c in body.get("message", {}).get("content", []):
    if c["type"] == "text": print("TEXT:", c["text"])
    if c["type"] == "sql": sql = c["statement"]; print("SQL:", sql)
if sql:
    cur = con.cursor().execute(sql)
    print([d[0] for d in cur.description])
    for row in cur.fetchmany(10): print(row)
else:
    print(json.dumps(body)[:800])
