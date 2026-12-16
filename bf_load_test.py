"""Black Friday peak: many BI users hit the dashboards at once; UNIQUE_BI_WH scales out and back.

Run with the sf_onboarding conda python:  python bf_load_test.py [threads] [seconds]
"""
import sys, threading, time, statistics, snowflake.connector

THREADS = int(sys.argv[1]) if len(sys.argv) > 1 else 32
SECONDS = int(sys.argv[2]) if len(sys.argv) > 2 else 90
WH = "UNIQUE_BI_WH"
QUERIES = [
    "SELECT BF_YEAR, HOUR_OF_EVENT, SUM(ORDERS), SUM(REVENUE_USD) FROM UNIQUE_DB.MARKETING.V_BF_HOURLY GROUP BY ALL",
    "SELECT CAMPAIGN, MARGIN_PCT, AVG_DISCOUNT_PCT FROM UNIQUE_DB.MARKETING.V_BF_PROMO_ROI WHERE YR = 2026",
    "SELECT REGION, PRODUCT_LINE, SUM(NET_REVENUE_USD) FROM UNIQUE_DB.MARKETING.V_SALES WHERE CAMPAIGN IS NOT NULL GROUP BY ALL",
    "SELECT HOUR_TS, CART_TO_PURCHASE FROM UNIQUE_DB.MARKETING.V_BF_FUNNEL ORDER BY 1",
]

latencies, errors, peak = [], [], {"clusters": 0, "queued": 0}
lock, stop = threading.Lock(), time.time() + SECONDS


def connect(role):
    con = snowflake.connector.connect(connection_name="jvo_demo", role=role, warehouse=WH)
    con.cursor().execute("USE SECONDARY ROLES NONE")
    con.cursor().execute("ALTER SESSION SET USE_CACHED_RESULT = FALSE")
    return con


def user(i):
    cur = connect("UNIQUE_MARKETING").cursor()
    n = i
    while time.time() < stop:
        t0 = time.time()
        try:
            cur.execute(QUERIES[n % len(QUERIES)]).fetchall()
            with lock:
                latencies.append((time.time() - t0) * 1000)
        except Exception as e:  # keep the burst going; report at the end
            with lock:
                errors.append(str(e)[:120])
        n += 1


def monitor():
    cur = connect("UNIQUE_ADMIN").cursor()
    while time.time() < stop + 5:
        cur.execute(f"SHOW WAREHOUSES LIKE '{WH}'")
        row = dict(zip([d[0] for d in cur.description], cur.fetchone()))
        clusters, queued = int(row["started_clusters"]), int(row["queued"])
        peak["clusters"], peak["queued"] = max(peak["clusters"], clusters), max(peak["queued"], queued)
        print(f"{time.strftime('%H:%M:%S')}  clusters={clusters}/{row['max_cluster_count']}  running={row['running']}  queued={queued}  done={len(latencies)}", flush=True)
        time.sleep(5)


print(f"Black Friday burst: {THREADS} concurrent BI users for {SECONDS}s on {WH}")
workers = [threading.Thread(target=user, args=(i,)) for i in range(THREADS)]
mon = threading.Thread(target=monitor)
mon.start()
for w in workers:
    w.start()
for w in workers:
    w.join()
mon.join()

lat = sorted(latencies)
if lat:
    p95 = lat[int(len(lat) * 0.95) - 1]
    print(f"\nqueries={len(lat)}  per_sec={len(lat)/SECONDS:.1f}  p50={statistics.median(lat):.0f} ms  p95={p95:.0f} ms  errors={len(errors)}")
print(f"peak clusters={peak['clusters']}  peak queued={peak['queued']}")
for e in errors[:3]:
    print("error:", e)
