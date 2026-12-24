# Answers to the 12 business questions

Queries: `sql/12_questions.sql`. Run with `python notebooks/03_answers.py`.

## Q1. Delivered orders after cleaning (all 16 weeks)

| delivered_orders |
|---|
| 316981 |

```sql
SELECT count(*) AS delivered_orders FROM delivered;
```

## Q2. Net GMV by city since launch, ranked

| city_rank | city | gmv | refunds | net_gmv |
|---|---|---|---|---|
| 1 | Bengaluru | 32768928.7 | 645156.96 | 32123771.74 |
| 2 | Mumbai | 29750190.0 | 586162.51 | 29164027.49 |
| 3 | Gurugram | 17351666.92 | 334294.26 | 17017372.66 |
| 4 | Hyderabad | 17133019.82 | 317167.3 | 16815852.52 |

```sql
WITH g AS (SELECT city, sum(gmv) AS gmv FROM delivered WHERE since_launch GROUP BY city),
     r AS (SELECT city, sum(refund_amount) AS refunded FROM refunds WHERE since_launch GROUP BY city)
SELECT rank() OVER (ORDER BY gmv - coalesce(refunded, 0) DESC) AS city_rank, city,
       round(gmv, 2) AS gmv, round(coalesce(refunded, 0), 2) AS refunds,
       round(gmv - coalesce(refunded, 0), 2) AS net_gmv
FROM g LEFT JOIN r USING (city) ORDER BY city_rank;
```

## Q3. Share of orders since launch that are night orders

| night_orders | all_orders | night_share_pct |
|---|---|---|
| 29343 | 173726 | 16.89 |

```sql
SELECT count(*) FILTER (WHERE is_night) AS night_orders, count(*) AS all_orders,
       round(100.0 * count(*) FILTER (WHERE is_night) / count(*), 2) AS night_share_pct
FROM delivered WHERE since_launch;
```

## Q4. Average order value (GMV), night and day, since launch

| period | orders | aov |
|---|---|---|
| Night | 29343 | 475.08 |
| Day | 144383 | 575.3 |

```sql
SELECT if(is_night, 'Night', 'Day') AS period, count(*) AS orders, round(avg(gmv), 2) AS aov
FROM delivered WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

## Q5. On-time % (delivered within the promised minutes), since launch

| period | on_time_pct |
|---|---|
| Night | 80.31 |
| Day | 66.58 |

```sql
SELECT if(is_night, 'Night', 'Day') AS period,
       round(100.0 * avg((delivered_minutes <= promised_minutes)::INT), 2) AS on_time_pct
FROM delivered WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

## Q6. Contribution margin per order, since launch

| period | orders | net_revenue | rider | packaging | store_cost | margin_per_order |
|---|---|---|---|---|---|---|
| Night | 29343 | 113.71 | 58.0 | 7.0 | 70.23 | -21.52 |
| Day | 144383 | 138.99 | 34.81 | 7.0 | 0.0 | 97.17 |

```sql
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
```

## Q7. Contribution margin per night order by city, worst first

| city | night_orders | before_store_cost | store_cost | margin_per_order |
|---|---|---|---|---|
| Hyderabad | 5061 | 49.65 | 101.8 | -52.14 |
| Gurugram | 5239 | 47.68 | 98.34 | -50.65 |
| Mumbai | 8973 | 48.01 | 57.42 | -9.41 |
| Bengaluru | 10070 | 49.39 | 51.16 | -1.77 |

```sql
WITH nights AS (SELECT date_diff('day', DATE '2026-09-28', max(created_ist)::DATE) + 1 AS n FROM delivered),
     sc AS (SELECT city, 2300.0 * count(*) * (SELECT n FROM nights) AS total
            FROM stores WHERE night_enabled GROUP BY city)
SELECT m.city, count(*) AS night_orders,
       round(avg(net_revenue - rider_cost - packaging), 2) AS before_store_cost,
       round(any_value(sc.total) / count(*), 2) AS store_cost,
       round(avg(net_revenue - rider_cost - packaging) - any_value(sc.total) / count(*), 2) AS margin_per_order
FROM margin m JOIN sc USING (city) WHERE is_night GROUP BY m.city ORDER BY margin_per_order;
```

## Q8. Night repeat rate since launch

| night_customers | repeat_customers | repeat_rate_pct |
|---|---|---|
| 8968 | 7687 | 85.72 |

```sql
WITH c AS (SELECT customer_id, count(*) AS n FROM delivered WHERE since_launch AND is_night GROUP BY 1)
SELECT count(*) AS night_customers, count(*) FILTER (WHERE n >= 2) AS repeat_customers,
       round(100.0 * count(*) FILTER (WHERE n >= 2) / count(*), 2) AS repeat_rate_pct
FROM c;
```

## Q9. Refund rate (refunded GMV as % of GMV), since launch

| period | gmv | refunded | refund_rate_pct |
|---|---|---|---|
| Night | 13940154.26 | 378998.28 | 2.72 |
| Day | 83063651.18 | 1503782.75 | 1.81 |

```sql
WITH g AS (SELECT is_night, sum(gmv) AS gmv FROM delivered WHERE since_launch GROUP BY 1),
     r AS (SELECT is_night, sum(refund_amount) AS refunded FROM refunds WHERE since_launch GROUP BY 1)
SELECT if(is_night, 'Night', 'Day') AS period, round(gmv, 2) AS gmv,
       round(coalesce(refunded, 0), 2) AS refunded,
       round(100.0 * coalesce(refunded, 0) / gmv, 2) AS refund_rate_pct
FROM g LEFT JOIN r USING (is_night) ORDER BY 1 DESC;
```

## Q10. Duplicate order rows removed (same order_id and status)

| duplicate_rows |
|---|
| 3702 |

```sql
SELECT count(*) - (SELECT count(*) FROM (SELECT DISTINCT order_id, status FROM raw)) AS duplicate_rows FROM raw;
```

## Q11. Raw rows with timestamps in UTC (stamp ends in Z)

| utc_rows |
|---|
| 102224 |

```sql
SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z';
```

## Q12. Night orders per ASSIGNED user since launch, including users with zero orders

| experiment_group | assigned_users | night_orders | per_user | lift_vs_control_pct |
|---|---|---|---|---|
| control | 20902 | 13589 | 0.6501 | 0.0 |
| free_delivery | 21098 | 15754 | 0.7467 | 14.85 |

```sql
WITH n AS (SELECT customer_id, count(*) AS orders FROM delivered WHERE since_launch AND is_night GROUP BY 1),
     g AS (SELECT experiment_group, count(*) AS assigned_users, sum(coalesce(orders, 0)) AS night_orders,
                  avg(coalesce(orders, 0)) AS per_user
           FROM assignment LEFT JOIN n USING (customer_id) GROUP BY 1)
SELECT experiment_group, assigned_users, night_orders::BIGINT AS night_orders, round(per_user, 4) AS per_user,
       round(100.0 * (per_user / (SELECT per_user FROM g WHERE experiment_group = 'control') - 1), 2) AS lift_vs_control_pct
FROM g ORDER BY 1;
```
