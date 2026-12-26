import pandas as pd, plotly.express as px, streamlit as st
st.set_page_config(page_title='Zippto Night Owl', layout='wide')
@st.cache_data
def load():
    x = pd.read_csv('data/clean_orders.csv.gz', parse_dates=['day'])
    x['cm'] = x.net_revenue - x.rider_cost - x.packaging - x.store_cost
    x['band'] = pd.cut(x.hour, [-1,3,11,16,21,23], labels=['00-04 night','06-12','12-17','17-22','22-24']).astype(str)
    x['week'] = (x.day - pd.Timestamp('2026-08-03')).dt.days // 7 + 1
    x['on_time'] = (x.delivered_minutes <= x.promised_minutes) * 100
    return x
x = load()
st.title('Zippto Night Owl')
st.caption('Delivered orders, cleaned, IST. Week 9 (28 Sep 2026) is night launch. Margin includes night store cost allocated per order.')
f = x
for col, label in [('city','City'),('band','Hour band'),('grp','Experiment group')]:
    pick = st.sidebar.multiselect(label, sorted(x[col].unique()))
    if pick: f = f[f[col].isin(pick)]
lo, hi = st.sidebar.slider('Week', 1, int(x.week.max()), (9, int(x.week.max())))
f = f[f.week.between(lo, hi)]
if f.empty: st.warning('No orders match these filters.'); st.stop()
k = st.columns(6)
for c, (n, v) in zip(k, {'Orders':f'{len(f):,}', 'GMV':f'₹{f.gmv.sum()/1e7:.2f} Cr', 'AOV':f'₹{f.gmv.mean():.0f}',
    'Margin/order':f'₹{f.cm.mean():.2f}', 'Repeat rate':f'{(f.customer_id.value_counts()>=2).mean()*100:.1f}%',
    'On time':f'{f.on_time.mean():.1f}%'}.items()): c.metric(n, v)
metric = st.selectbox('Chart metric', ['Orders','GMV','AOV','Margin per order','Repeat rate %','On-time %'])
def agg(g):
    a = g.agg(Orders=('gmv','size'), GMV=('gmv','sum'), AOV=('gmv','mean'), margin=('cm','mean'), on=('on_time','mean'))
    r = g.customer_id.apply(lambda s: (s.value_counts()>=2).mean()*100)
    return a.assign(**{'Repeat rate %':r}).rename(columns={'margin':'Margin per order','on':'On-time %'}).reset_index()
st.plotly_chart(px.line(agg(f.groupby(['week','period'])), x='week', y=metric, color='period', markers=True), use_container_width=True)
a, b = st.columns(2)
a.plotly_chart(px.bar(agg(f.groupby('city')), x='city', y=metric), use_container_width=True)
b.plotly_chart(px.bar(agg(f.groupby('band')), x='band', y=metric), use_container_width=True)
st.subheader('Drill down: city → store → orders')
city = st.selectbox('City', sorted(f.city.unique()))
cf = f[f.city == city]
st.dataframe(agg(cf.groupby('store_id')).round(2), hide_index=True)
store = st.selectbox('Store', sorted(cf.store_id.unique()))
st.dataframe(cf[cf.store_id == store].sort_values('day', ascending=False).head(500)[['order_id','day','hour','grp','gmv','discount','delivery_fee','cm','delivered_minutes']], hide_index=True)
