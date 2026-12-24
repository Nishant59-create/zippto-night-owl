"""Step 7: build the small file that the dashboard reads (dashboard/orders.parquet)."""
import json
import duckdb

con = duckdb.connect()
cost = json.load(open("data/cost_sheet.json"))
con.sql(f"""COPY (
SELECT dense_rank() OVER (ORDER BY c.customer_id)::INT AS customer, c.store_id, c.city, c.created_ist::DATE AS day,
  c.hour_ist::TINYINT AS hour, c.is_night, c.since_launch, (date_diff('day', DATE '2026-08-03', c.created_ist::DATE) // 7 + 1)::TINYINT AS week,
  a.experiment_group AS grp, c.gmv::FLOAT AS gmv,
  ({cost['gross_margin_on_goods']} * (c.gmv - c.discount) + c.delivery_fee - r.rider_cost_per_order - {cost['packaging_cost_per_order']})::FLOAT AS before_store,
  if(c.is_night AND c.since_launch, {cost['night_store_cost_per_store_per_night_inr']} / count(*) OVER (PARTITION BY c.store_id, c.created_ist::DATE, c.is_night), 0)::FLOAT AS store_share,
  c.delivered_minutes <= c.promised_minutes AS on_time, coalesce(f.refund, 0)::FLOAT AS refund
FROM 'data/clean_orders.parquet' c JOIN read_csv('data/cost_rider_by_hour.csv') r ON r.hour = c.hour_ist
LEFT JOIN read_csv('data/experiment_assignment.csv') a USING (customer_id)
LEFT JOIN (SELECT replace(order_id, '-R', '') AS order_id, -gmv AS refund FROM 'data/clean_orders.parquet' WHERE status = 'REFUNDED') f USING (order_id)
WHERE c.status = 'DELIVERED' ORDER BY c.city, c.store_id, c.created_ist
) TO 'dashboard/orders.parquet' (FORMAT parquet, COMPRESSION zstd)""")
n, m = con.execute("""SELECT count(*), round(avg(before_store - store_share) FILTER (WHERE is_night AND since_launch), 2)
  FROM 'dashboard/orders.parquet'""").fetchall()[0]
con.sql("""COPY (SELECT experiment_group, count(*) AS customers FROM read_csv('data/experiment_assignment.csv') GROUP BY 1 ORDER BY 1)
TO 'dashboard/groups.csv' (HEADER)""")
print(f"Saved dashboard/orders.parquet: {n:,} delivered orders, night margin per order Rs {m}")
