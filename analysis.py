"""Unit economics, experiment, day-order check and forecast. Run after run.py."""
import sys, pandas as pd, numpy as np
from scipy import stats
src = sys.argv[1] if len(sys.argv) > 1 else 'data/raw'
x = pd.read_csv('data/clean_orders.csv.gz', parse_dates=['day'])
x['cm'] = x.net_revenue - x.rider_cost - x.packaging - x.store_cost
x['vcm'] = x.net_revenue - x.rider_cost - x.packaging
p = x[x.post == 1]; night = p[p.period == 'night']
band = pd.cut(x.hour, [-1,3,11,16,21,23], labels=['00-04 night','06-12','12-17','17-22','22-24'])
cols = ['gmv','discount','net_revenue','rider_cost','packaging','store_cost','cm']
print(p.groupby(band[p.index], observed=True)[cols].mean().round(2))
print(p.assign(b=band[p.index]).pivot_table(index='city', columns='b', values='cm', observed=True).round(2))
print('CM totals', p.groupby('period').cm.sum().round())
for share in (0.22, 1.0):
    print('CM/order if refunds deducted x', share, (p.cm - share*p.refund).groupby(p.period).mean().round(2).to_dict())
print('night by group\n', night.groupby('grp')[['gmv','delivery_fee','vcm','store_cost','cm']].mean().round(2))

e = pd.read_csv(f'{src}/experiment_assignment.csv'); c = pd.read_csv(f'{src}/customers.csv')
u = e.merge(c, on='customer_id').set_index('customer_id')
pre = x[x.post == 0].groupby('customer_id')
u['pre_orders'] = pre.size(); u['pre_gmv'] = pre.gmv.sum()
u['night_orders'] = night.groupby('customer_id').size(); u['night_gmv'] = night.groupby('customer_id').gmv.sum()
u['night_vcm'] = night.groupby('customer_id').vcm.sum(); u['total_vcm'] = p.groupby('customer_id').vcm.sum()
u['day_orders'] = p[p.period == 'day'].groupby('customer_id').size()
u['total_orders'] = p.groupby('customer_id').size()
u = u.fillna({k:0 for k in ['pre_orders','pre_gmv','night_orders','night_gmv','night_vcm','total_vcm','day_orders','total_orders']})
u['converted'] = (u.night_orders > 0).astype(float)
u['signup'] = (pd.to_datetime(u.signup_date) - pd.Timestamp('2025-01-01')).dt.days
C, F = u[u.experiment_group=='control'], u[u.experiment_group=='free_delivery']
print('SRM p', stats.chisquare([len(C), len(F)]).pvalue)
print('city balance p', stats.chi2_contingency(pd.crosstab(u.city, u.experiment_group))[1])
def test(name, a, b):
    d = b.mean()-a.mean(); se = np.sqrt(a.var()/len(a)+b.var()/len(b))
    print(f'{name}: C={a.mean():.4f} F={b.mean():.4f} diff={d:.4f} CI=[{d-1.96*se:.4f},{d+1.96*se:.4f}] lift={100*d/a.mean():.2f}% p={2*stats.norm.sf(abs(d/se)):.3g}')
for m in ['pre_orders','pre_gmv','signup','converted','night_orders','day_orders','total_orders','night_vcm','total_vcm']:
    test(m, C[m], F[m])
def ratio(g, num):   # per-order mean with users as the unit (delta method)
    n = g.night_orders; y = g[num]; r = y.sum()/n.sum()
    return r, ((y-r*n)/n.mean()).var()/len(g)
for num, label in [('night_gmv','night AOV'), ('night_vcm','night variable CM/order')]:
    (a,va),(b,vb) = ratio(C,num), ratio(F,num); d=b-a; se=np.sqrt(va+vb)
    print(f'{label}: C={a:.2f} F={b:.2f} diff={d:.2f} CI=[{d-1.96*se:.2f},{d+1.96*se:.2f}] p={2*stats.norm.sf(abs(d/se)):.3g}')
night = night.assign(week=(night.day - pd.Timestamp('2026-09-28')).dt.days//7 + 1)
w = night.groupby(['customer_id','week']).size().unstack(fill_value=0).reindex(u.index, fill_value=0)
lifts = []
for k in w:
    a, b = w.loc[C.index,k], w.loc[F.index,k]; r = b.mean()/a.mean()
    se = np.sqrt(a.var()/len(a)/a.mean()**2 + b.var()/len(b)/b.mean()**2)
    lifts.append([k, a.sum(), b.sum(), 100*(r-1), 100*(r*np.exp(-1.96*se)-1), 100*(r*np.exp(1.96*se)-1)])
lifts = pd.DataFrame(lifts, columns='week control free lift lo hi'.split()); print(lifts.round(2).to_string(index=False))
print('lift slope pts/week', stats.linregress(lifts.week, lifts.lift))
lifts.to_csv('data/weekly_lift.csv', index=False)

# cannibalisation
wk = x.assign(w=(x.day-pd.Timestamp('2026-08-03')).dt.days//7+1).groupby(['w','period']).size().unstack(); print(wk)
u['adopter'] = u.converted
print('day orders/user pre vs post, by night adopter\n', u.groupby('adopter')[['pre_orders','day_orders']].mean())
# scenarios per 8 weeks
store = 2300*16*56; k = night.groupby('grp').vcm.agg(['sum','size'])
for g in ['control','free_delivery']:
    scale = len(u)/(len(C) if g=='control' else len(F)); n=k.loc[g,'size']*scale; v=k.loc[g,'sum']*scale
    print('scenario all', g, 'orders', round(n), 'CM', round(v-store), 'per order', round((v-store)/n,2), 'store/order', round(store/n,2))
print('break-even orders per store-night at control fee', store/(k.loc['control','sum']/k.loc['control','size'])/(16*56), 'actual', len(night)/(16*56))
ns = night.groupby('store_id').agg(n=('cm','size'), cm=('cm','mean'), city=('city','first')); print(ns.sort_values('cm').round(1))
# 4-week forecast: last-28-day weekday mean; backtest on the final 14 days
d = x[x.period=='night'].query('post==1').groupby('day').size()
def fc(hist, days):
    m = hist.tail(28).groupby(hist.tail(28).index.dayofweek).mean(); return pd.Series(m.reindex(days.dayofweek).values, index=days)
test_days = d.index[-14:]; err = fc(d[:-14], test_days)-d[-14:]
print('backtest MAPE', (err.abs()/d[-14:]).mean(), 'bias', err.mean())
f = fc(d, pd.date_range(d.index[-1]+pd.Timedelta('1D'), periods=28)); f.round().rename('forecast_night_orders').to_csv('data/forecast.csv', index_label='day')
print(f.resample('7D').sum().round(), d.resample('7D').sum())
