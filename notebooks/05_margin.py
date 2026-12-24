"""Step 5: unit economics by hour band, city, store and week, and the 'everyone pays the fee' scenario.
Output: report/unit_economics.md"""
import json
import duckdb
import numpy as np

con = duckdb.connect()
cost = json.load(open("data/cost_sheet.json"))
GM, PACK = cost["gross_margin_on_goods"], cost["packaging_cost_per_order"]
STORE = cost["night_store_cost_per_store_per_night_inr"]
con.sql("CREATE VIEW s AS SELECT * FROM read_csv('data/stores.csv')")
con.sql("CREATE VIEW a AS SELECT * FROM read_csv('data/experiment_assignment.csv')")
# Store cost is spread over that store-night's orders, as the cost sheet says.
con.sql(f"""CREATE TABLE m AS
SELECT c.*, a.experiment_group, {GM} * gmv AS goods_margin, {GM} * discount AS discount_cost,
  r.rider_cost_per_order AS rider, {PACK} AS pack,
  {GM} * (gmv - discount) + delivery_fee - r.rider_cost_per_order - {PACK} AS before_store,
  if(is_night, {STORE} / count(*) OVER (PARTITION BY store_id, created_ist::DATE, is_night), 0) AS store_share,
  date_diff('day', DATE '2026-09-28', created_ist::DATE) // 7 + 1 AS week,
  CASE WHEN hour_ist < 4 THEN '00-04 Night' WHEN hour_ist < 8 THEN '04-08' WHEN hour_ist < 12 THEN '08-12'
       WHEN hour_ist < 16 THEN '12-16' WHEN hour_ist < 20 THEN '16-20' ELSE '20-24' END AS band
FROM 'data/clean_orders.parquet' c JOIN read_csv('data/cost_rider_by_hour.csv') r ON r.hour = c.hour_ist
LEFT JOIN a USING (customer_id) WHERE status = 'DELIVERED' AND since_launch""")
nights = con.execute("SELECT max(date_diff('day', DATE '2026-09-28', created_ist::DATE)) + 1 FROM m").fetchall()[0][0]
lines = ["# Unit economics since launch (Rs)", ""]

def say(s=""):
    print(s); lines.append(s)
def table(df):
    print(df.to_string(index=False))
    lines.extend(["| " + " | ".join(map(str, r)) + " |" for r in
                  [list(df.columns), ["---"] * len(df.columns)] + df.values.tolist()]); lines.append(""); print()
def q(sql):
    table(con.sql(sql).df())

say("## U0. Checks")
empty = con.execute(f"""SELECT (SELECT count(*) FROM s WHERE night_enabled) * {nights}
  - (SELECT count(DISTINCT (store_id, created_ist::DATE)) FROM m WHERE is_night)""").fetchall()[0][0]
say(f"Store-nights with no orders: {empty} (their cost, Rs {empty*STORE:,.0f}, cannot be shared per order, so it is missing from U1, U2 and U4 but included in U3 and U5)")
say()
say("## U1. Margin build-up per order")
build = """count(*) AS orders, round(avg(gmv), 2) AS gmv, round(avg(goods_margin), 2) AS margin_on_goods, round(-avg(discount_cost), 2) AS discount,
  round(avg(delivery_fee), 2) AS delivery_fee, round(-avg(rider), 2) AS rider, round(-avg(pack), 2) AS packaging,
  round(-avg(store_share), 2) AS store, round(avg(before_store - store_share), 2) AS final_margin"""
q(f"SELECT if(is_night, 'Night', 'Day') AS period, {build} FROM m GROUP BY 1 ORDER BY 1 DESC")
q(f"SELECT band AS hour_band, {build} FROM m GROUP BY 1 ORDER BY 1")
say("## U2. Final margin per order by city and hour band")
q("""SELECT band AS hour_band, """ + ", ".join(
  f"round(avg(before_store - store_share) FILTER (WHERE city = '{c}'), 2) AS {c}" for c in ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"])
  + " FROM m GROUP BY 1 ORDER BY 1")
say("Night, hour by hour:")
q("""SELECT hour_ist AS hour, count(*) AS orders, round(avg(before_store), 2) AS before_store_cost,
  round(avg(before_store - store_share), 2) AS final_margin FROM m WHERE is_night GROUP BY 1 ORDER BY 1""")
say("## U3. Night result by store (worst first)")
q(f"""SELECT s.store_id, s.city, count(m.order_id) AS orders, round(count(m.order_id) / {nights}, 1) AS orders_per_night,
  round(coalesce(avg(before_store), 0), 2) AS before_store_cost, round(coalesce(sum(before_store), 0) - {nights * STORE})::BIGINT AS night_result
  FROM s LEFT JOIN m ON m.store_id = s.store_id AND m.is_night WHERE night_enabled GROUP BY 1, 2 ORDER BY night_result""")
say("## U4. Night margin per order by week")
q("""SELECT week, count(*) AS night_orders, round(avg(before_store), 2) AS before_store_cost,
  round(avg(before_store - store_share), 2) AS final_margin FROM m WHERE is_night GROUP BY 1 ORDER BY 1""")

say("## U5. Night result by city if everyone pays the fee, or nobody does")
say("Each experiment group is scaled up to all assigned customers. City = the city where the order was placed.")
u = con.sql("SELECT customer_id, experiment_group FROM a").df()
total = len(u)
def scenario(where, group, col):
    x = con.execute(f"""SELECT coalesce(v, 0) FROM a LEFT JOIN (SELECT customer_id, {col} AS v FROM m
      WHERE is_night AND {where} GROUP BY 1) USING (customer_id) WHERE a.experiment_group = '{group}'""").fetchall()
    x = np.array(x, dtype=float).ravel()
    return x.mean() * total, x.std(ddof=1) / np.sqrt(len(x)) * total
rows = []
for c in ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad", "All"]:
    w = "true" if c == "All" else f"city = '{c}'"
    ns = con.execute(f"SELECT count(*) FROM s WHERE night_enabled AND {w}").fetchall()[0][0]
    fixed = ns * nights * STORE
    for label, g in [("Everyone pays", "control"), ("Free for all", "free_delivery")]:
        n, _ = scenario(w, g, "count(*)"); v, se = scenario(w, g, "sum(before_store)")
        per = v / n
        rows.append([c, label, f"{n:,.0f}", f"{n/ns/nights:.1f}", f"{STORE/per:.1f}" if per > 0 else "never",
                     f"{v-fixed:,.0f}", f"{v-1.96*se-fixed:,.0f} to {v+1.96*se-fixed:,.0f}"])
import pandas as pd
table(pd.DataFrame(rows, columns=["City", "Scenario", "Night orders", "Per store-night", "Break-even", "Night result", "95% interval"]))
open("report/unit_economics.md", "w").write("\n".join(lines))
print("Saved report/unit_economics.md")
