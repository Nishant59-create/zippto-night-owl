"""Step 2: test the cleaning rules, then build the clean table.
Output: data/clean_orders.parquet (raw files are never changed)."""
import duckdb

con = duckdb.connect()

def show(title, sql):
    print("\n" + title)
    print(con.sql(sql).df().to_string(index=False))

# Rule 1: fix city spellings. Rule 2: convert UTC (ends in Z) to IST (+5:30).
con.sql(r"""
CREATE TABLE fixed AS
SELECT order_id, customer_id, store_id, rider_id, city AS city_raw,
  CASE lower(trim(city))
    WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
    WHEN 'mumbai' THEN 'Mumbai' WHEN 'bombay' THEN 'Mumbai'
    WHEN 'gurugram' THEN 'Gurugram' WHEN 'gurgaon' THEN 'Gurugram'
    WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad'
  END AS city,
  created_at AS created_raw,
  CASE WHEN created_at LIKE '%Z'
    THEN strptime(created_at, '%Y-%m-%dT%H:%M:%SZ') + INTERVAL 330 MINUTE
    ELSE strptime(created_at, '%Y-%m-%d %H:%M:%S') END AS created_ist,
  source_system, status, gmv::DOUBLE AS gmv, discount::DOUBLE AS discount,
  delivery_fee::DOUBLE AS delivery_fee, promo_code,
  promised_minutes::DOUBLE AS promised_minutes, delivered_minutes::DOUBLE AS delivered_minutes,
  lower(is_test) = 'true' AS is_test
FROM read_csv('data/orders.csv', header=true, all_varchar=true)
""")
con.sql("CREATE TABLE stores AS SELECT * FROM read_csv('data/stores.csv')")

print("===== PART A: TEST THE RULES =====")
show("A1. City after fixing: unmapped rows, and rows that disagree with the store's city (both should be 0)",
"""SELECT sum((f.city IS NULL)::INT) AS unmapped, sum((f.city <> s.city)::INT) AS differs_from_store,
   sum((s.store_id IS NULL)::INT) AS unknown_store FROM fixed f LEFT JOIN stores s USING (store_id)""")
show("A2. Repeated order ID + status: gap in seconds once both times are in IST",
"""SELECT gap_seconds, count(*) AS repeated_groups FROM (
   SELECT date_diff('second', min(created_ist), max(created_ist)) AS gap_seconds
   FROM fixed GROUP BY order_id, status HAVING count(*) > 1) GROUP BY 1 ORDER BY 2 DESC LIMIT 10""")
show("A3. Possible hidden repeats: same customer, store, IST time, GMV and status, but different order ID",
"""SELECT count(*) AS suspicious_groups FROM (SELECT 1 FROM fixed
   GROUP BY customer_id, store_id, created_ist, gmv, status HAVING count(DISTINCT order_id) > 1)""")
show("A4. Order ID patterns by status",
r"""SELECT status, regexp_replace(order_id, '[0-9]', '9', 'g') AS id_pattern, count(*) AS row_count,
   min(order_id) AS example FROM fixed GROUP BY 1, 2 ORDER BY 3 DESC""")
show("A5. Three refund rows",
"""SELECT order_id, customer_id, store_id, created_raw, gmv, discount, delivery_fee
   FROM fixed WHERE status = 'REFUNDED' ORDER BY order_id LIMIT 3""")
con.sql(r"""
CREATE TABLE link AS
SELECT r.order_id AS refund_id, d.order_id AS original_id, r.customer_id = d.customer_id AS same_customer,
  abs(r.gmv + d.gmv) < 0.01 AS full_refund, r.created_ist AS refund_time, d.created_ist AS order_time
FROM (SELECT DISTINCT ON (order_id) * FROM fixed WHERE status = 'REFUNDED' ORDER BY order_id, source_system) r
LEFT JOIN (SELECT DISTINCT ON (order_id) * FROM fixed WHERE status = 'DELIVERED' ORDER BY order_id, source_system) d
  ON regexp_extract(r.order_id, '[0-9]+') = regexp_extract(d.order_id, '[0-9]+')
""")
show("A6. Refunds linked to a delivered order by the NUMBER inside the order ID",
"""SELECT count(*) AS refunds, count(original_id) AS linked, sum(same_customer::INT) AS same_customer,
   sum(full_refund::INT) AS full_refunds, sum((refund_time = order_time)::INT) AS same_time FROM link""")
show("A7. Discount above GMV, and GMV of Rs 1 or less: are they test orders?",
"""SELECT is_test, status, count(*) AS row_count, sum((discount > gmv AND gmv > 0)::INT) AS discount_above_gmv,
   sum((gmv BETWEEN 0 AND 1)::INT) AS gmv_1_or_less, min(gmv) AS min_gmv FROM fixed GROUP BY 1, 2 ORDER BY 1, 2""")

print("\n===== PART B: CLEAN =====")
# Rule 3: one row per order ID + status (keep the app row if both exist). Rule 4: drop test orders.
con.sql("""
CREATE TABLE dedup AS SELECT * EXCLUDE rn FROM (
  SELECT *, row_number() OVER (PARTITION BY order_id, status ORDER BY source_system, created_raw, city_raw) AS rn
  FROM fixed) WHERE rn = 1
""")
con.sql("""
CREATE TABLE clean AS SELECT *,
  hour(created_ist) AS hour_ist, hour(created_ist) < 4 AS is_night,
  created_ist >= TIMESTAMP '2026-09-28 00:00:00' AS since_launch
FROM dedup WHERE NOT is_test
""")
show("B1. Rows left after each step",
"""SELECT * FROM (
  SELECT 1 AS step, 'Raw rows' AS stage, count(*) AS row_count FROM fixed UNION ALL
  SELECT 2, 'After removing duplicates', count(*) FROM dedup UNION ALL
  SELECT 3, 'After removing test orders', count(*) FROM clean UNION ALL
  SELECT 4, 'Delivered orders only', count(*) FROM clean WHERE status = 'DELIVERED') ORDER BY step""")
show("B2. Rows affected by each issue (raw data)",
"""SELECT count(*) FILTER (WHERE city_raw <> city) AS city_spelling_fixed,
   count(*) FILTER (WHERE created_raw LIKE '%Z') AS utc_converted,
   count(*) FILTER (WHERE is_test) AS test_rows,
   count(*) FILTER (WHERE created_raw LIKE '%Z' AND (hour(created_ist) < 4) <> (hour(created_ist - INTERVAL 330 MINUTE) < 4)) AS night_label_changed
   FROM fixed""")
show("B3. Delivered orders before and since launch",
"""SELECT since_launch, is_night, count(*) AS orders, min(created_ist) AS first_order, max(created_ist) AS last_order,
   count(DISTINCT created_ist::DATE) AS dates FROM clean WHERE status = 'DELIVERED' GROUP BY 1, 2 ORDER BY 1, 2""")
show("B4. Night orders since launch by store type",
"""SELECT s.night_enabled, count(*) AS night_orders, count(DISTINCT store_id) AS stores
   FROM clean c JOIN stores s USING (store_id)
   WHERE status = 'DELIVERED' AND is_night AND since_launch GROUP BY 1""")
con.sql("COPY clean TO 'data/clean_orders.parquet' (FORMAT parquet)")
print("\nSaved data/clean_orders.parquet")