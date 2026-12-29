"""Build executable analysis notebooks using the frozen release and small evidence tables."""
from pathlib import Path
import os
import nbformat as nb
from nbclient import NotebookClient

root=Path(__file__).resolve().parent
for env,folder in [('IPYTHONDIR','ipython'),('JUPYTER_RUNTIME_DIR','jupyter')]:
    location=root/'.runtime'/folder
    location.mkdir(exist_ok=True,parents=True)
    os.environ.setdefault(env,str(location))
setup="""from pathlib import Path
import json, sys
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from io import BytesIO
from IPython.display import display, Image
root = Path.cwd()
if root.name == 'notebooks':
    root = root.parent
sys.path.insert(0,str(root))
tables = root/'reports/tables'
def read(name, **kw):
    return pd.read_csv(tables/(name+'.csv'), **kw)
def draw(series, ylabel, kind='bar'):
    fig, ax = plt.subplots(figsize=(9,3.6),layout='constrained')
    series.plot(ax=ax,kind=kind,rot=20,color=['#067969','#38678d','#bc5227','#716098'] if series.ndim==2 else '#067969')
    ax.set_ylabel(ylabel)
    ax.spines[['top','right']].set_visible(False)
    f=BytesIO()
    fig.savefig(f,format='png',dpi=105)
    plt.close(fig)
    display(Image(data=f.getvalue()))"""

def make(file,title,blocks):
    doc=nb.v4.new_notebook()
    doc.cells=[nb.v4.new_markdown_cell('# '+title),nb.v4.new_code_cell(setup)]
    for body in blocks:
        doc.cells.append((nb.v4.new_markdown_cell if body.startswith('#') else nb.v4.new_code_cell)(body))
    NotebookClient(doc,timeout=240,kernel_name='python3').execute(cwd=str(root))
    nb.write(doc, root/'notebooks'/(file+'.ipynb'))
    print(file,'OK',flush=True)

if __name__=='__main__':
    make('05_model_development','05 • Direct multi-horizon forecasting',[
    """## Selection before the test period
Use the 30-store pilot with weekly forecast origins and 14 direct horizons. Training code is in src/forecast.py and src/round2.py. For scoring, keep every other origin to avoid counting a target twice. Select by validation MAE. Keep newer retrospective neural comparisons separate.""",
    """scores=read('round2_metrics').sort_values('MAE').set_index('model')
cfg=json.loads((tables/'round2_selection.json').read_text())
assert scores.index[0]==cfg['model']=='CatBoost'
display(scores.round(3))
draw(scores.MAE,'Validation MAE (sales)')
display(read('r3_neural').round(3).head(8))""",
    """## Rebuild the production forecast
The frozen model sees calendar features known at the origin and historical sales summaries. Customers and target sales are excluded. Open is a schedule gate. Check all daily predictions on the three non-overlapping test origins.""",
    """from catboost import CatBoostRegressor
p=root/'data/processed'
x=pd.read_parquet(p/'holdout_inputs.parquet')
features=cfg['features']
assert len(features)==19 and not {'Sales','Customers'}.intersection(features)
assert ((x.TargetDate-x.OriginDate).dt.days==x.Horizon).all()
model=CatBoostRegressor().load_model(str(p/'catboost.cbm'))
x['yhat']=np.maximum(model.predict(x[features],thread_count=2),0)*x.Open
g=read('holdout_predictions',parse_dates=['OriginDate','TargetDate'])
z=g.merge(x[['Store','OriginDate','TargetDate','yhat']],validate='1:1')
assert len(z)==1260 and not z.duplicated(['Store','TargetDate']).any()
np.testing.assert_allclose(z.yhat,z.forecast)
print(features)
display(z.groupby('OriginDate').yhat.agg(['size','mean','max']))
display(read('round2_shap').head())""",
    """## Interpretation
The historical weekday and promotion match is the strongest mean absolute SHAP contributor on open validation days. This explains model behaviour. Estimating causal uplift would require a separate design."""])
    make('06_model_evaluation','06 • Frozen holdout and calibration',[
    """## Recalculate every baseline from individual sales observations
Exclude zero actuals only from MAPE. Use the pooled sales denominator for WAPE. Positive bias means overprediction.""",
    """h=read('holdout_predictions')
ref=read('holdout_metrics').set_index('model')
def metrics(pred):
    e=pred-h.Sales
    return pd.Series(dict(MAE=e.abs().mean(),RMSE=np.sqrt((e**2).mean()),
        MAPE_pct=100*(e.abs()/h.Sales.where(h.Sales>0)).mean(),
        WAPE_pct=100*e.abs().sum()/h.Sales.sum(),bias=e.mean()))
r=h[ref.index].apply(metrics).T
np.testing.assert_allclose(r,ref[r.columns])
print('Positive denominators:',h.Sales.gt(0).sum())
display(r.round(3))
draw(r.WAPE_pct,'Holdout WAPE (%)')""",
    """## Is a nominal 90% interval useful for every horizon?
Condition on open stores to avoid easy closed-day hits. Compare width and average pinball loss on validation separately. Time dependence and schedule changes can break exchangeability.""",
    """opened=h.query('Open==1')
by_h=opened.groupby('Horizon').covered.agg(['size','sum','mean'])
draw(100*by_h['mean'],'Open-day coverage (%)')
display(by_h.round(3))
display(opened.query('Horizon==13').groupby('TargetDate').covered.mean())
display(read('v4_intervals').query("segment=='all'"))
print('Stores losing to GB_match by MAE:',len(read('v4_store').query('MAE>old_mae')))""",
    """## Decision
Retain the frozen model. Investigate horizon 13 on additional periods. Three Thursdays with promotions do not separate weekday, horizon and promotion effects."""])
    make('07_inventory','07 • Replenishment, stock risk and cost',[
    """## From forecast revenue to simulated units
Trace the two allocations and the inventory balance at the weekly review. The protection period is lead time plus seven days. A normal order cannot cover already imminent demand.""",
    """g=read('v4_cards')
d=read('v4_lines')
assert np.allclose(d.groupby(['Store','OriginDate','TargetDate']).share_sim.sum(),1)
np.testing.assert_allclose(g.order,(g.expected+g.buffer-g.stock-g.pending).clip(lower=0))
display(g.query("Store==69 and OriginDate=='2015-06-19'").T)
display(pd.crosstab(read('v4_store').ABC,read('v4_store').XYZ))""",
    """## Fixed-policy sensitivity on validation only
Use identical inventory paths. Reprice lost units while holding storage and expiry charges constant. An illustrative project expense of 5,000 points is over the same 35 days.""",
    """c=read('v4_costs').query("phase=='validation'")
a=c.query('penalty==3').set_index('policy')
switch=(a.fixed.q95-a.fixed.q90)/(a.lost.q90-a.lost.q95)
assert np.allclose(c.switch,switch)
print('Switch',switch,'ROI (%)',100*((a.cost.trailing20-a.cost.q90)/5000-1))
draw(c.pivot(index='penalty',columns='policy',values='cost'),'Simulated cost (points)','line')
display(read('holdout_inventory').query("model=='CatBoost'")[['policy','delay','fill_rate','lost','cost']])
display(read('r3_selected').query('order_fee==25')[['category','delay_probability','review','q','extra','p05_fill','cost']])""",
    """## Decision
At penalty 3, Q90 costs less than Q95 on validation. With persistent delays the extra two days improve service. Review perishability and delivery reliability separately. These costs and category shares are simulated."""])
    make('08_monitoring','08 • Replay, alerts and retraining decision',[
    """## Verify rolling windows against saved alerts
At each target date include only the latest 14 days of arrived labels. Compare a second non-overlapping window 14 days earlier. Recalculate every metric and flag for 30 stores and the network.""",
    """from src.validation import monitor
h=read('holdout_predictions',parse_dates=['OriginDate','TargetDate'])
saved=read('holdout_monitoring',dtype={'Store':str},parse_dates=['TargetDate'])
reference=(saved.groupby('Store').threshold_pct.first()/1.25).to_dict()
replay=monitor(h,reference)
pd.testing.assert_frame_equal(saved,replay,check_exact=False,atol=1e-8)
print(len(replay),'checked rows')
display(read('v4_incidents'))
s=replay.loc[replay.Store=='1088'].set_index('TargetDate')
draw(s[['WAPE_pct','threshold_pct']],'Store 1088 (%)','line')""",
    """## Store and category diagnostic in equivalent units
Allocate observed and predicted revenue with identical scenario shares and prices. This lets us follow simulated unit errors for each store and category. MAPE cancels the common factor. It cannot validate category mix without observed product labels.""",
    """keys=['Store','OriginDate','TargetDate']
lines=read('v4_lines',parse_dates=keys[1:])
joined=lines.merge(h[keys+['Sales']],on=keys,validate='m:1')
assert len(joined)==2520
joined['actual_units_sim']=joined.Sales*joined.share_sim/joined.avg_unit_price_sim
joined['ae']=(joined.units-joined.actual_units_sim).abs()
joined['ape']=100*joined.ae/joined.actual_units_sim.where(joined.actual_units_sim>0)
by=joined.sort_values('TargetDate').set_index('TargetDate').groupby(['Store','category'])
rolling=by[['ae','ape']].rolling(14,min_periods=1).mean().reset_index()
rolling=rolling.loc[rolling.TargetDate>=saved.TargetDate.min()].rename(columns={'ae':'MAE_units','ape':'MAPE_pct'})
assert len(rolling)==2*30*29
check=rolling.merge(saved.loc[saved.Store!='all'].assign(Store=lambda x:x.Store.astype(int)),on=['Store','TargetDate'])
np.testing.assert_allclose(check.MAPE_pct_x,check.MAPE_pct_y,atol=1e-8)
display(rolling.loc[rolling.TargetDate==rolling.TargetDate.max()].nlargest(6,'MAE_units'))
draw(rolling.query('Store==1088').pivot(index='TargetDate',columns='category',values='MAE_units'),'Store 1088 • simulated unit MAE','line')""",
    """## Inject a forecast fault into a copy
Double every positive actual as a synthetic faulty forecast for one store. Two consecutive blocks must trigger investigation by day 28. Keep the original table unchanged.""",
    """bad=h.copy()
bad.loc[bad.Store==69,'forecast']=2*bad.Sales
alerts=monitor(bad,reference)
first=alerts.loc[(alerts.Store=='69') & alerts.investigate,'TargetDate'].min()
assert first==h.TargetDate.min()+pd.Timedelta(days=27)
print('First synthetic incident:',first.date())""",
    """## Distribution drift and shadow refit
PSI compares the last 14 days with an 84-day training reference. School holidays change with the calendar. Sales requires observed labels. Evaluate the refit on a separate historical window before the main validation period.""",
    """display(read('v4_drift').groupby('feature').agg(max_PSI=('psi','max'),warnings=('warning','sum')))
m=read('v4_challenge').pivot(index='origin',columns='model',values='WAPE_pct')
display(m)
print('Windows won:',(m.refit<m.incumbent).drop('all').sum())""",
    """## Response
Inspect missing labels, schedules and promotion data before retraining. A marginal pooled gain with one win in three periods does not justify automatic replacement. Validate costs, service and stability on new observations."""])
