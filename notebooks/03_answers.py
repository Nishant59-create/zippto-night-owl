"""Step 3: run sql/12_questions.sql on the clean data and write report/answers.md."""
import json, re
import duckdb

con = duckdb.connect()
cost = json.load(open("data/cost_sheet.json"))
con.sql("CREATE VIEW raw AS SELECT * FROM read_csv('data/orders.csv', header=true, all_varchar=true)")
con.sql("CREATE VIEW clean AS SELECT * FROM 'data/clean_orders.parquet'")
con.sql("CREATE VIEW stores AS SELECT * FROM read_csv('data/stores.csv')")
con.sql("CREATE VIEW assignment AS SELECT * FROM read_csv('data/experiment_assignment.csv')")
con.sql("CREATE VIEW rider_cost AS SELECT * FROM read_csv('data/cost_rider_by_hour.csv')")
con.sql("CREATE VIEW delivered AS SELECT * FROM clean WHERE status = 'DELIVERED'")
con.sql("""CREATE VIEW refunds AS
SELECT d.order_id, d.city, d.is_night, d.since_launch, -r.gmv AS refund_amount,
       r.created_ist AS refund_time, d.gmv AS order_gmv
FROM clean r JOIN delivered d ON replace(r.order_id, '-R', '') = d.order_id
WHERE r.status = 'REFUNDED'""")
con.sql(f"""CREATE VIEW margin AS
SELECT d.*, {cost['gross_margin_on_goods']} * (gmv - discount) + delivery_fee AS net_revenue,
       c.rider_cost_per_order AS rider_cost, {cost['packaging_cost_per_order']} AS packaging
FROM delivered d JOIN rider_cost c ON c.hour = d.hour_ist WHERE since_launch""")
assert cost["night_store_cost_per_store_per_night_inr"] == 2300.0, "Store cost in the SQL needs updating"

def one(sql):
    return con.execute(sql).fetchall()[0]

print("===== SAFETY CHECKS =====")
def check(name, ok, detail):
    print(("PASS  " if ok else "FAIL  ") + name + ": " + detail)
a, b = one("SELECT (SELECT count(*) FROM clean WHERE status = 'REFUNDED'), (SELECT count(*) FROM refunds)")
check("Every refund links to exactly one order", a == b, f"{a} refunds, {b} linked")
a = one("SELECT count(*) FROM refunds WHERE refund_amount > order_gmv + 0.01")[0]
check("No refund is larger than its order", a == 0, f"{a} larger")
a, b = one("SELECT (SELECT count(*) FROM delivered WHERE since_launch), (SELECT count(*) FROM margin)")
check("Every order has a rider cost", a == b, f"{a} orders, {b} costed")
a = one("SELECT count(*) FROM delivered WHERE since_launch AND customer_id NOT IN (SELECT customer_id FROM assignment)")[0]
check("Every customer has an experiment group", a == 0, f"{a} orders without a group")
a = one("SELECT count(*) FROM delivered WHERE delivered_minutes IS NULL OR promised_minutes IS NULL")[0]
check("Every delivered order has its minutes", a == 0, f"{a} blank")
s, n, used = one("""SELECT (SELECT count(*) FROM stores WHERE night_enabled),
  (SELECT date_diff('day', DATE '2026-09-28', max(created_ist)::DATE) + 1 FROM delivered),
  (SELECT count(DISTINCT (store_id, created_ist::DATE)) FROM delivered WHERE is_night AND since_launch)""")
print(f"INFO  Store-nights: {s} stores x {n} nights = {s*n}; {s*n-used} had no orders; total cost Rs {s*n*2300:,}")
a, b = one("""SELECT count(*) FILTER (WHERE NOT since_launch AND refund_time >= TIMESTAMP '2026-09-28'),
  count(*) FILTER (WHERE is_night <> (hour(refund_time) < 4)) FROM refunds""")
print(f"INFO  Refunds paid after launch for orders placed before it: {a}; refunds whose own time gives a different day/night label: {b}")

print("\n===== ANSWERS =====")
text = open("sql/12_questions.sql").read()
blocks = re.findall(r"-- (Q\d+): (.*?)\n(.*?;)", text, flags=re.S)
assert len(blocks) == 12, f"Expected 12 queries, found {len(blocks)}"
out = ["# Answers to the 12 business questions", "", "Queries: `sql/12_questions.sql`. Run with `python notebooks/03_answers.py`.", ""]
for q, title, sql in blocks:
    df = con.sql(sql).df()
    print(f"\n{q}. {title}")
    print(df.to_string(index=False))
    out += [f"## {q}. {title}", "", "| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)]
    out += ["| " + " | ".join(str(v) for v in row) + " |" for row in df.itertuples(index=False)]
    out += ["", "```sql", sql.strip(), "```", ""]
open("report/answers.md", "w").write("\n".join(out))
print("\nSaved report/answers.md")
