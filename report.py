import pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, sys, re, sqlite3
from reportlab.platypus import *; from reportlab.lib.styles import getSampleStyleSheet as S; from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
src = sys.argv[1]; o = pd.read_csv(f'{src}/orders.csv')
utc = o.created_at.str.endswith('Z'); t = pd.to_datetime(o.created_at.str[:19].str.replace('T',' '))
moved = ((t.dt.hour<4) != ((t+pd.to_timedelta(utc*330,unit='min')).dt.hour<4)) & utc
bad_city = (~o.city.isin(['Mumbai','Bengaluru','Gurugram','Hyderabad'])).sum()
d = o.drop_duplicates('order_id'); test = d.is_test.sum(); d = d[~d.is_test]; n = d.status.value_counts()
w = pd.read_csv('data/weekly_lift.csv')
plt.figure(figsize=(7,2.6)); plt.errorbar(w.week, w.lift, [w.lift-w.lo, w.hi-w.lift], marker='o', capsize=3)
plt.axhline(0,color='grey',lw=1); plt.xlabel('Week since launch'); plt.ylabel('Lift in night orders/user %'); plt.tight_layout(); plt.savefig('data/novelty.png', dpi=160)
s = S(); B = s['BodyText']; B.fontSize = 9.5; B.leading = 12.5; code = s['Code']; code.fontSize = 6; code.leading = 7; code.leftIndent = 0
story = []
def H(x): story.append(Paragraph(x, s['Heading2']))
def P(*xs): story.extend(Paragraph(x, B) for x in xs)
def T(rows, widths=None):
    tb = Table([[c if not isinstance(c,str) else Paragraph(c,B) for c in r] for r in rows], colWidths=widths, repeatRows=1)
    tb.setStyle([('GRID',(0,0),(-1,-1),.4,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e8e8e8')),('VALIGN',(0,0),(-1,-1),'TOP')]); story.extend([tb, Spacer(1,6)])
H('CFO memo: Night Owl (28 Sep to 22 Nov 2026)')
P('<b>Decision:</b> do not continue nights in their current form. Keep them for an 8-week fix-it trial: (1) end free night delivery, (2) cut night stores in Hyderabad and Gurugram from 4 to 2 each, (3) close night delivery in any city still below zero contribution at week 8.')
H('Evidence')
P('1. <b>Nights lose money.</b> Contribution is Rs -21.52 per night order against Rs +97.17 by day: Rs -6.3 lakh in 8 weeks (about Rs 41 lakh a year at this run rate). Night store cost is Rs 70 per order. Hyderabad (-52) and Gurugram (-51) cause most of it; Mumbai (-9) and Bengaluru (-2) are near break-even.',
  '2. <b>Free delivery buys a fading lift at a real cost.</b> Night orders per user rose 14.9% (95% CI about 10 to 20%), but the weekly lift fell from 37% to 0% by week 8. Variable margin per assigned user, day and night, fell Rs 7.47 (CI 1.2 to 13.8). Night margin per order was Rs -8 for paying users and Rs -33 for free users.',
  '3. <b>Demand is real and looks additional, but it is not growing.</b> Day orders stayed near 18,000 a week after launch, and 86% of night customers ordered at night twice or more. Night orders were flat to slightly down (3,946 in week 1, 3,538 in week 8).')
H('What the fix is worth, per 8 weeks (scenarios, not proven)')
P('Charging everyone Rs 25, using the paying group\'s demand: about Rs -3.7 lakh instead of Rs -6.3 lakh. Also halving night stores in the two weak cities saves Rs 5.2 lakh of store cost, giving about Rs +1.5 lakh <b>if no orders are lost</b>.')
H('Risks')
P('Orders may be lost when night stores close (longer distances, slower delivery, higher rider cost); about 12% demand loss would wipe out the gain in a weak city. The experiment tested fee against no fee, not night against no night, so "additional demand" rests on a before/after comparison. Eight weeks may miss festive or seasonal effects. Refunds are not in the margin formula given; deducting them in full makes night Rs -34.44 per order.')
story.append(PageBreak())
H('1. Data quality')
T([['Issue','Rows affected (raw)','Fix'],
 ['Duplicate order_id rows',f'{len(o)-o.order_id.nunique():,}','Keep one per order_id'],
 ['City spellings, case, trailing spaces (13 variants)',f'{bad_city:,}','Mapped to 4 cities'],
 ['Timestamps in UTC (legacy_pos)',f'{utc.sum():,}',f'Added 5h30m. {moved.sum():,} rows would otherwise be on the wrong side of the night window'],
 ['Test orders (customer C_TEST_QA, GMV 1)',f'{o.is_test.sum():,} ({test} after de-duplication)','Removed'],
 ['Refunds as negative rows',f'{(o.status=="REFUNDED").sum():,} ({n["REFUNDED"]:,} unique)','Linked to parent order; not counted as orders'],
 ['Cancelled orders',f'{(o.status=="CANCELLED").sum():,} ({n["CANCELLED"]:,} unique, non-test)','Excluded']],[175,105,240])
P(f'Before: {len(o):,} raw rows. After de-duplication: {o.order_id.nunique():,}. Without test rows: {len(d):,}. Delivered orders: {n["DELIVERED"]:,}.')
H('2. The 12 questions')
db = open('answers.md').read().split('## Q')[1:]
rows = [['#','Answer','Query (runs after sql/01_clean.sql)']]
for blk in db:
    num = blk.split('\n')[0]; res, q = re.findall(r'```(?:sql)?\n(.*?)\n```', blk, re.S)
    rows.append([num, Preformatted('\n'.join(res.split('\n')), code, maxLineLength=52, newLineChars=''), Preformatted(q, code, maxLineLength=78, newLineChars='')])
T(rows,[28,196,296])
story.append(PageBreak()); H('3. Unit economics (since launch, Rs per order)')
T([['Hour band','GMV','Net revenue','Rider','Packaging','Night store','Contribution'],
 ['00-04','475','113.71','58','7','70.23','-21.52'],['06-12','574','138.61','34.00','7','0','97.61'],['12-17','579','139.88','34.00','7','0','98.88'],['17-22','573','138.58','34.00','7','0','97.58'],['22-24','576','139.02','42','7','0','90.02']])
T([['City','00-04','06-12','12-17','17-22','22-24'],['Bengaluru','-1.77','97.70','99.50','96.97','88.85'],['Gurugram','-50.65','98.12','99.33','98.04','90.26'],['Hyderabad','-52.14','96.94','98.11','97.99','91.37'],['Mumbai','-9.41','97.62','98.39','97.74','90.41']])
P('Net revenue = 22% x (GMV - discount) + delivery fee. Night store cost = Rs 2,300 x 16 stores x 56 nights, shared over each store-night\'s orders; there were no empty store-nights. Night orders are <b>not</b> margin-positive. Before store cost they earn about Rs 49.')
H('4. Experiment: free night delivery (Rs 0) vs control (Rs 25)')
P('<b>Randomisation:</b> 20,902 control and 21,098 free (sample-ratio p=0.34); city mix p=0.49; pre-launch orders p=0.83 and GMV p=0.53. Signup date differs by 3 days (p=0.009): tiny, but reported.')
T([['Per assigned user unless stated','Control','Free','Difference (95% CI)','p'],
 ['Converted to a night order','21.18%','21.53%','+0.35 pts (-0.43 to 1.14)','0.38'],
 ['Night orders','0.650','0.747','+0.097 (0.067 to 0.126)','&lt;0.001'],
 ['Night AOV (Rs, per order)','474.54','475.54','+0.99 (-4.21 to 6.19)','0.71'],
 ['Day orders','3.421','3.454','+0.033 (-0.026 to 0.091)','0.28'],
 ['Night variable margin (Rs)','40.30','27.82','-12.48 (-14.16 to -10.80)','&lt;0.001'],
 ['All-day variable margin (Rs)','371.84','364.37','-7.47 (-13.77 to -1.16)','0.020']],[160,60,60,175,55])
story.append(Image('data/novelty.png', width=480, height=178))
P('<b>Novelty:</b> lift falls about 4.3 points per week (linear fit, p=0.002); weeks 7 and 8 are not distinguishable from zero. AOV intervals use users as the unit. Margins exclude fixed store cost. Several metrics were tested without multiple-comparison correction. One experiment over 8 weeks cannot show long-term behaviour.')
H('5. Bonus: day ordering and forecast')
P('Night adopters placed 3.45 day orders per user before launch and 3.44 after; non-adopters 3.40 and 3.44. No sign that night users order more (or much less) by day. Adopters chose themselves, so this is not causal.',
  'Forecast: about 3,570 night orders a week for the next 4 weeks (weekday average of the last 28 days; 14-day backtest error 3.7%). It assumes current fees and stores, and ignores holidays.')
H('6. AI judgment')
P('<b>Where AI helped:</b> Claude (AI) profiled the data, wrote the SQL, Python, dashboard and a first draft of this report.',
  '<b>How it was checked:</b> AOV and margin were re-aggregated in pandas from the exported table and matched the SQL (this checks aggregation, not the cleaning rules); duplicate pairs were inspected to confirm the 5h30m offset; row counts were reconciled above.',
  '<b>Where it was wrong:</b> the first duplicate check looked only at non-refund rows and found 3,579. The full count is 3,702, because 123 refund rows are also duplicated.')
SimpleDocTemplate('report.pdf', pagesize=A4, leftMargin=36, rightMargin=36, topMargin=30, bottomMargin=30).build(story)
