-- Zippto Night Owl: the 12 business questions (DuckDB SQL)
-- Views come from notebooks/03_answers.py:
--   raw       = orders.csv exactly as received
--   clean     = de-duplicated, no test orders, city fixed, time in IST
--   delivered = clean delivered orders
--   refunds   = clean refund rows joined to their ORIGINAL order (O123-R -> O123),
--               so a refund counts as night/day and since launch by when the order was placed
--   margin    = delivered orders since launch with revenue and per-order costs (before store cost)

-- Q1: Delivered orders after cleaning (all 16 weeks)
SELECT count(*) AS delivered_orders FROM delivered;

-- Q2: Net GMV by city since launch, ranked
WITH g AS (SELECT city, sum(gmv) AS gmv FROM delivered WHERE since_launch GROUP BY city),
     r AS (SELECT city, sum(refund_amount) AS refunded FROM refunds WHERE since_launch GROUP BY city)
SELECT rank() OVER (ORDER BY gmv - coalesce(refunded, 0) DESC) AS city_rank, city,
       round(gmv, 2) AS gmv, round(coalesce(refunded, 0), 2) AS refunds,
       round(gmv - coalesce(refunded, 0), 2) AS net_gmv
FROM g LEFT JOIN r USING (city) ORDER BY city_rank;

-- Q3: Share of orders since launch that are night orders
SELECT count(*) FILTER (WHERE is_night) AS night_orders, count(*) AS all_orders,
       round(100.0 * count(*) FILTER (WHERE is_night) / count(*), 2) AS night_share_pct
FROM delivered WHERE since_launch;

-- Q4: Average order value (GMV), night and day, since launch
SELECT if(is_night, 'Night', 'Day') AS period, count(*) AS orders, round(avg(gmv), 2) AS aov
FROM delivered WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;

-- Q5: On-time % (delivered within the promised minutes), since launch
SELECT if(is_night, 'Night', 'Day') AS period,
       round(100.0 * avg((delivered_minutes <= promised_minutes)::INT), 2) AS on_time_pct
FROM delivered WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;

-- Q6: Contribution margin per order, since launch
-- Store cost = every night-enabled store x every night since launch, even with zero orders
WITH store_cost AS (
  SELECT 2300.0 * (SELECT count(*) FROM stores WHERE night_enabled)
       * (SELECT date_diff('day', DATE '2026-09-28', max(created_ist)::DATE) + 1 FROM delivered) AS total)
SELECT if(is_night, 'Night', 'Day') AS period, count(*) AS orders,
       round(avg(net_revenue), 2) AS net_revenue, round(avg(rider_cost), 2) AS rider,
       round(avg(packaging), 2) AS packaging,
       round(if(is_night, (SELECT total FROM store_cost), 0) / count(*), 2) AS store_cost,
       round(avg(net_revenue - rider_cost - packaging)
             - if(is_night, (SELECT total FROM store_cost), 0) / count(*), 2) AS margin_per_order
FROM margin GROUP BY is_night ORDER BY 1 DESC;

-- Q7: Contribution margin per night order by city, worst first
WITH nights AS (SELECT date_diff('day', DATE '2026-09-28', max(created_ist)::DATE) + 1 AS n FROM delivered),
     sc AS (SELECT city, 2300.0 * count(*) * (SELECT n FROM nights) AS total
            FROM stores WHERE night_enabled GROUP BY city)
SELECT m.city, count(*) AS night_orders,
       round(avg(net_revenue - rider_cost - packaging), 2) AS before_store_cost,
       round(any_value(sc.total) / count(*), 2) AS store_cost,
       round(avg(net_revenue - rider_cost - packaging) - any_value(sc.total) / count(*), 2) AS margin_per_order
FROM margin m JOIN sc USING (city) WHERE is_night GROUP BY m.city ORDER BY margin_per_order;

-- Q8: Night repeat rate since launch
WITH c AS (SELECT customer_id, count(*) AS n FROM delivered WHERE since_launch AND is_night GROUP BY 1)
SELECT count(*) AS night_customers, count(*) FILTER (WHERE n >= 2) AS repeat_customers,
       round(100.0 * count(*) FILTER (WHERE n >= 2) / count(*), 2) AS repeat_rate_pct
FROM c;

-- Q9: Refund rate (refunded GMV as % of GMV), since launch
WITH g AS (SELECT is_night, sum(gmv) AS gmv FROM delivered WHERE since_launch GROUP BY 1),
     r AS (SELECT is_night, sum(refund_amount) AS refunded FROM refunds WHERE since_launch GROUP BY 1)
SELECT if(is_night, 'Night', 'Day') AS period, round(gmv, 2) AS gmv,
       round(coalesce(refunded, 0), 2) AS refunded,
       round(100.0 * coalesce(refunded, 0) / gmv, 2) AS refund_rate_pct
FROM g LEFT JOIN r USING (is_night) ORDER BY 1 DESC;

-- Q10: Duplicate order rows removed (same order_id and status)
SELECT count(*) - (SELECT count(*) FROM (SELECT DISTINCT order_id, status FROM raw)) AS duplicate_rows FROM raw;

-- Q11: Raw rows with timestamps in UTC (stamp ends in Z)
SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z';

-- Q12: Night orders per ASSIGNED user since launch, including users with zero orders
WITH n AS (SELECT customer_id, count(*) AS orders FROM delivered WHERE since_launch AND is_night GROUP BY 1),
     g AS (SELECT experiment_group, count(*) AS assigned_users, sum(coalesce(orders, 0)) AS night_orders,
                  avg(coalesce(orders, 0)) AS per_user
           FROM assignment LEFT JOIN n USING (customer_id) GROUP BY 1)
SELECT experiment_group, assigned_users, night_orders::BIGINT AS night_orders, round(per_user, 4) AS per_user,
       round(100.0 * (per_user / (SELECT per_user FROM g WHERE experiment_group = 'control') - 1), 2) AS lift_vs_control_pct
FROM g ORDER BY 1;
