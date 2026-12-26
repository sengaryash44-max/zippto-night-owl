## Q01

```
 delivered_orders
           316981
```

```sql
SELECT count(*) delivered_orders FROM clean;
```

## Q02

```
     city         gmv   refunds     net_gmv
Bengaluru 32768928.70 645156.96 32123771.74
   Mumbai 29750190.00 586162.51 29164027.49
 Gurugram 17351666.92 334294.26 17017372.66
Hyderabad 17133019.82 317167.30 16815852.52
```

```sql
SELECT city, round(sum(gmv),2) gmv, round(sum(refund),2) refunds, round(sum(gmv-refund),2) net_gmv FROM clean WHERE post GROUP BY city ORDER BY net_gmv DESC;
```

## Q03

```
 night_share_pct  night_orders  orders
           16.89         29343  173726
```

```sql
SELECT round(100.0*avg(period='night'),2) night_share_pct, sum(period='night') night_orders, count(*) orders FROM clean WHERE post;
```

## Q04

```
period    aov
   day 575.30
 night 475.08
```

```sql
SELECT period, round(avg(gmv),2) aov FROM clean WHERE post GROUP BY period;
```

## Q05

```
period  on_time_pct
   day        66.58
 night        80.31
```

```sql
SELECT period, round(100.0*avg(delivered_minutes<=promised_minutes),2) on_time_pct FROM clean WHERE post GROUP BY period;
```

## Q06

```
period  orders  cm_per_order
   day  144383         97.17
 night   29343        -21.52
```

```sql
WITH t AS (SELECT period, count(*) orders, sum(net_revenue-rider_cost-packaging-store_cost) cm FROM clean WHERE post GROUP BY period)
SELECT period, orders, round((cm - CASE WHEN period='night' THEN (SELECT coalesce(sum(cost),0) FROM empty_nights) ELSE 0 END)/orders,2) cm_per_order FROM t;
```

## Q07

```
     city  night_orders  cm_per_night_order
Hyderabad          5061              -52.14
 Gurugram          5239              -50.65
   Mumbai          8973               -9.41
Bengaluru         10070               -1.77
```

```sql
SELECT city, count(*) night_orders, round((sum(net_revenue-rider_cost-packaging-store_cost)
 - coalesce((SELECT sum(cost) FROM empty_nights e WHERE e.city=clean.city),0))/count(*),2) cm_per_night_order
FROM clean WHERE post AND period='night' GROUP BY city ORDER BY 3;
```

## Q08

```
 repeat_pct  repeaters  night_customers
      85.72       7687             8968
```

```sql
WITH t AS (SELECT customer_id, count(*) n FROM clean WHERE post AND period='night' GROUP BY 1)
SELECT round(100.0*avg(n>=2),2) repeat_pct, sum(n>=2) repeaters, count(*) night_customers FROM t;
```

## Q09

```
period  refund_rate_pct
   day             1.81
 night             2.72
```

```sql
SELECT period, round(100.0*sum(refund)/sum(gmv),2) refund_rate_pct FROM clean WHERE post GROUP BY period;
```

## Q10

```
 duplicate_rows_removed
                   3702
```

```sql
SELECT (SELECT count(*) FROM s1)-(SELECT count(*) FROM s2) duplicate_rows_removed;
```

## Q11

```
 utc_rows
   102224
```

```sql
SELECT count(*) utc_rows FROM raw_orders WHERE created_at LIKE '%Z';
```

## Q12

```
            g  users  orders  per_user  lift_pct
      control  20902   13589    0.6501      0.00
free_delivery  21098   15754    0.7467     14.85
```

```sql
WITH a AS (SELECT experiment_group g, count(*) users FROM experiment GROUP BY 1),
 n AS (SELECT grp g, count(*) orders FROM clean WHERE post AND period='night' GROUP BY 1)
SELECT g, users, orders, round(1.0*orders/users,4) per_user,
 round(100*((1.0*orders/users)/(SELECT 1.0*orders/users FROM a JOIN n USING(g) WHERE g='control')-1),2) lift_pct
FROM a JOIN n USING(g);
```

