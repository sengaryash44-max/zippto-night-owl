-- 1. Parse time (rows ending in Z are UTC: add 5h30m) and standardise city
CREATE TABLE s1 AS SELECT *,
 CASE WHEN created_at LIKE '%Z' THEN datetime(created_at,'+330 minutes') ELSE datetime(created_at) END AS ts_ist,
 CASE lower(trim(city)) WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai'
  WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
  WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
  WHEN 'hyd' THEN 'Hyderabad' WHEN 'hyderabad' THEN 'Hyderabad' END AS city_std
FROM raw_orders;

-- 2. One row per order_id (copies differ only in city spelling / source / time zone)
CREATE TABLE s2 AS SELECT * FROM (SELECT *, row_number() OVER (PARTITION BY order_id ORDER BY source_system) rn FROM s1) WHERE rn=1;

-- 3. Remove test orders
CREATE TABLE s3 AS SELECT * FROM s2 WHERE upper(is_test) NOT IN ('TRUE','1');
CREATE INDEX i3 ON s3(order_id);

-- 4. Delivered orders, with their refunds (refund order_id = parent id + '-R')
CREATE TABLE refunds AS SELECT substr(order_id,1,length(order_id)-2) order_id, -sum(gmv) refund FROM s3 WHERE status='REFUNDED' GROUP BY 1;
CREATE INDEX ir ON refunds(order_id);
CREATE TABLE base AS SELECT o.order_id,o.customer_id,o.store_id,o.city_std city,o.ts_ist,
 CAST(strftime('%H',o.ts_ist) AS INT) hour, date(o.ts_ist) day,
 CASE WHEN CAST(strftime('%H',o.ts_ist) AS INT)<4 THEN 'night' ELSE 'day' END period,
 o.ts_ist>='2026-09-28' post, o.gmv,o.discount,o.delivery_fee,o.promised_minutes,o.delivered_minutes,
 coalesce(r.refund,0) refund, e.experiment_group grp
FROM s3 o LEFT JOIN refunds r USING(order_id) LEFT JOIN experiment e USING(customer_id)
WHERE o.status='DELIVERED';

-- 5. Contribution margin. Night store cost = 2300 x night-enabled store x night since launch,
--    shared over that store-night's orders (empty store-nights are added separately in q06/q07)
CREATE TABLE clean AS WITH n AS (SELECT store_id,day,count(*) n FROM base WHERE post AND period='night' GROUP BY 1,2)
SELECT b.*, 0.22*(gmv-discount)+delivery_fee net_revenue, c.rider_cost_per_order rider_cost, 7.0 packaging,
 CASE WHEN b.post AND b.period='night' THEN 2300.0/n.n ELSE 0 END store_cost
FROM base b JOIN rider_cost c USING(hour) LEFT JOIN n ON n.store_id=b.store_id AND n.day=b.day;
CREATE TABLE empty_nights AS
WITH RECURSIVE d(day) AS (SELECT '2026-09-28' UNION ALL SELECT date(day,'+1 day') FROM d WHERE day<(SELECT max(day) FROM base))
SELECT s.city, s.store_id, d.day, 2300.0 cost FROM stores s CROSS JOIN d
WHERE upper(s.night_enabled) IN ('TRUE','1')
 AND NOT EXISTS (SELECT 1 FROM clean c WHERE c.post AND c.period='night' AND c.store_id=s.store_id AND c.day=d.day);
