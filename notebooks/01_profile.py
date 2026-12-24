"""Step 1: profile the raw orders. Nothing is changed or deleted here."""
import duckdb

con = duckdb.connect()
con.sql("""
CREATE VIEW o AS
SELECT *, gmv::DOUBLE AS gmv_n
FROM read_csv('data/orders.csv', header=true, all_varchar=true)
""")

checks = {
"1. Raw rows and unique order IDs":
    "SELECT count(*) AS raw_rows, count(DISTINCT order_id) AS unique_order_ids FROM o",
"2. Rows by status, with negative GMV":
    "SELECT status, count(*) AS row_count, sum((gmv_n < 0)::INT) AS negative_gmv FROM o GROUP BY 1 ORDER BY 2 DESC",
"3. City spellings":
    "SELECT '[' || coalesce(city, 'NULL') || ']' AS city_raw, count(*) AS row_count FROM o GROUP BY 1 ORDER BY 2 DESC",
"4. Timestamp format by source system":
    """SELECT source_system, regexp_replace(created_at, '[0-9]', '9', 'g') AS time_format,
       count(*) AS row_count, min(created_at) AS earliest, max(created_at) AS latest
       FROM o GROUP BY 1, 2 ORDER BY 3 DESC""",
"5. Test orders":
    "SELECT is_test, count(*) AS row_count FROM o GROUP BY 1 ORDER BY 2 DESC",
"6. Extra rows sharing the same order ID and status":
    """SELECT status, sum(n - 1) AS extra_rows, max(n) AS most_copies
       FROM (SELECT order_id, status, count(*) AS n FROM o GROUP BY 1, 2)
       GROUP BY 1 ORDER BY 2 DESC""",
"7. Extra rows that are exact copies in every column":
    """SELECT (SELECT count(*) FROM o) -
              (SELECT count(*) FROM (SELECT DISTINCT * FROM o)) AS exact_extra_rows""",
"8. Which columns differ inside repeated order ID + status groups":
    """SELECT count(*) AS repeated_groups,
       sum((ci > 1)::INT) AS city_differs, sum((ti > 1)::INT) AS time_differs,
       sum((si > 1)::INT) AS source_differs, sum((gi > 1)::INT) AS gmv_differs,
       sum((cu > 1)::INT) AS customer_differs
       FROM (SELECT count(*) AS n, count(DISTINCT city) AS ci, count(DISTINCT created_at) AS ti,
             count(DISTINCT source_system) AS si, count(DISTINCT gmv) AS gi,
             count(DISTINCT customer_id) AS cu
             FROM o GROUP BY order_id, status) WHERE n > 1""",
"9. Refund rows with no matching delivered order":
    """SELECT count(*) AS orphan_refund_rows FROM o r WHERE status = 'REFUNDED'
       AND NOT EXISTS (SELECT 1 FROM o d WHERE d.order_id = r.order_id AND d.status = 'DELIVERED')""",
"10. Blank values":
    """SELECT count(*) - count(customer_id) AS customer_id, count(*) - count(store_id) AS store_id,
       count(*) - count(rider_id) AS rider_id, count(*) - count(city) AS city,
       count(*) - count(created_at) AS created_at, count(*) - count(gmv) AS gmv,
       count(*) - count(discount) AS discount, count(*) - count(delivery_fee) AS delivery_fee,
       count(*) - count(delivered_minutes) AS delivered_minutes FROM o""",
"11. Delivered rows: odd values":
    """SELECT min(gmv_n) AS min_gmv, median(gmv_n) AS median_gmv, max(gmv_n) AS max_gmv,
       sum((discount::DOUBLE > gmv_n)::INT) AS discount_above_gmv,
       min(delivered_minutes::DOUBLE) AS min_minutes, max(delivered_minutes::DOUBLE) AS max_minutes
       FROM o WHERE status = 'DELIVERED'""",
}

for title, sql in checks.items():
    print("\n" + title)
    print(con.sql(sql).df().to_string(index=False))

print("\n12. Stores")
print(con.sql("SELECT city, night_enabled, count(*) AS stores FROM read_csv('data/stores.csv') GROUP BY 1, 2 ORDER BY 1, 2").df().to_string(index=False))
print("\n13. Experiment groups")
print(con.sql("""SELECT experiment_group, count(*) AS row_count, count(DISTINCT customer_id) AS customers,
min(assigned_at) AS first_date, max(assigned_at) AS last_date
FROM read_csv('data/experiment_assignment.csv') GROUP BY 1 ORDER BY 1""").df().to_string(index=False))
print("\n14. Rider cost by hour")
print(con.sql("SELECT * FROM read_csv('data/cost_rider_by_hour.csv') ORDER BY hour").df().to_string(index=False))
