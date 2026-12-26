"""Rebuild everything: python run.py <folder with the unzipped dataset>"""
import sys, sqlite3, re, pandas as pd
src = sys.argv[1] if len(sys.argv) > 1 else 'data/raw'
db = sqlite3.connect(':memory:')
for table, f in {'raw_orders':'orders','stores':'stores','experiment':'experiment_assignment',
                 'rider_cost':'cost_rider_by_hour','customers':'customers'}.items():
    pd.read_csv(f'{src}/{f}.csv').to_sql(table, db, index=False)
db.executescript(open('sql/01_clean.sql').read())
answers = {}
for block in open('sql/02_questions.sql').read().split('-- name: ')[1:]:
    name, q = block.split('\n', 1)
    answers[name] = (pd.read_sql(q, db), q.strip())
    print(name, '\n', answers[name][0].to_string(index=False))
with open('answers.md', 'w') as f:
    for k, (d, q) in answers.items():
        f.write(f'## {k.upper()}\n\n```\n{d.to_string(index=False)}\n```\n\n```sql\n{q}\n```\n\n')
cols = 'order_id customer_id store_id city day hour period post grp gmv discount delivery_fee refund net_revenue rider_cost packaging store_cost promised_minutes delivered_minutes'.split()
clean = pd.read_sql('select * from clean', db)
clean[cols].round(2).to_csv('data/clean_orders.csv.gz', index=False)
pd.read_sql('select * from empty_nights', db).to_csv('data/empty_nights.csv', index=False)
