-- name: q01
SELECT count(*) delivered_orders FROM clean;

-- name: q02
SELECT city, round(sum(gmv),2) gmv, round(sum(refund),2) refunds, round(sum(gmv-refund),2) net_gmv FROM clean WHERE post GROUP BY city ORDER BY net_gmv DESC;

-- name: q03
SELECT round(100.0*avg(period='night'),2) night_share_pct, sum(period='night') night_orders, count(*) orders FROM clean WHERE post;

-- name: q04
SELECT period, round(avg(gmv),2) aov FROM clean WHERE post GROUP BY period;

-- name: q05
SELECT period, round(100.0*avg(delivered_minutes<=promised_minutes),2) on_time_pct FROM clean WHERE post GROUP BY period;

-- name: q06
WITH t AS (SELECT period, count(*) orders, sum(net_revenue-rider_cost-packaging-store_cost) cm FROM clean WHERE post GROUP BY period)
SELECT period, orders, round((cm - CASE WHEN period='night' THEN (SELECT coalesce(sum(cost),0) FROM empty_nights) ELSE 0 END)/orders,2) cm_per_order FROM t;

-- name: q07
SELECT city, count(*) night_orders, round((sum(net_revenue-rider_cost-packaging-store_cost)
 - coalesce((SELECT sum(cost) FROM empty_nights e WHERE e.city=clean.city),0))/count(*),2) cm_per_night_order
FROM clean WHERE post AND period='night' GROUP BY city ORDER BY 3;

-- name: q08
WITH t AS (SELECT customer_id, count(*) n FROM clean WHERE post AND period='night' GROUP BY 1)
SELECT round(100.0*avg(n>=2),2) repeat_pct, sum(n>=2) repeaters, count(*) night_customers FROM t;

-- name: q09
SELECT period, round(100.0*sum(refund)/sum(gmv),2) refund_rate_pct FROM clean WHERE post GROUP BY period;

-- name: q10
SELECT (SELECT count(*) FROM s1)-(SELECT count(*) FROM s2) duplicate_rows_removed;

-- name: q11
SELECT count(*) utc_rows FROM raw_orders WHERE created_at LIKE '%Z';

-- name: q12
WITH a AS (SELECT experiment_group g, count(*) users FROM experiment GROUP BY 1),
 n AS (SELECT grp g, count(*) orders FROM clean WHERE post AND period='night' GROUP BY 1)
SELECT g, users, orders, round(1.0*orders/users,4) per_user,
 round(100*((1.0*orders/users)/(SELECT 1.0*orders/users FROM a JOIN n USING(g) WHERE g='control')-1),2) lift_pct
FROM a JOIN n USING(g);
