"""Generate decision tables without changing the frozen CatBoost or the original scores."""
import math
import numpy as np
import pandas as pd
from catboost import CatBoostRegressor
from .common import PROCESSED, TABLES, TRAIN_END, VAL_END, SEED, table
from .forecast import build_rows, MATCH, calibrate, DAY, score
from .inventory import replay, summarize
from .categories import allocate, CATEGORIES


def abcxyz(frame):
    """ABC by cumulative train revenue, XYZ by CV on last 52 full 7-day blocks."""
    hist = frame[frame.Date.le(TRAIN_END)].copy()
    s = hist.groupby('Store').Sales.sum().sort_values(ascending=False)
    last = hist[hist.Date.gt(TRAIN_END-364*DAY)].copy()
    last['week'] = (TRAIN_END-last.Date).dt.days//7
    sums = last.groupby(['Store','week']).Sales.sum().unstack()
    assert sums.shape == (30,52) and not sums.isna().any().any()
    cv = sums.std(axis=1)/sums.mean(axis=1)
    prev = (s.cumsum()-s)/s.sum()
    result = pd.DataFrame({'share':s/s.sum(),'weekly_cv':cv,'ABC':pd.cut(prev,[-1,.7,.9,2],
                         labels=list('ABC'),right=False),'XYZ':pd.cut(cv,[-1,.15,.25,np.inf],labels=list('XYZ'))})
    result['segment'] = result.ABC.astype(str)+result.XYZ.astype(str)
    return result.reset_index()


def decisions(frame, cal):
    x = pd.read_parquet(PROCESSED/'holdout_inputs.parquet').sort_values(['Store','OriginDate','Horizon'])
    model = CatBoostRegressor()
    model.load_model(str(PROCESSED/'catboost.cbm'))
    x['forecast'] = np.maximum(model.predict(x[MATCH],thread_count=2),0)*x.Open
    x['Sales'] = np.nan  # no target labels in the inference rows
    cards, lines = [], []
    for cat,(factor,life) in CATEGORIES.items():
        g = allocate(x,cat)
        _,ratios = calibrate(allocate(cal,cat),'forecast')
        ledger = replay(allocate(frame,cat),g,ratios,'q90',origin=VAL_END)
        state = ledger.loc[ledger.review,['Store','Date','lead','stock','pending','expected','buffer','order']].copy()
        state['OriginDate'] = state.pop('Date')-DAY
        g['units'] = g.forecast/g.avg_unit_price_sim
        g['before_receipt'] = g.units.where(g.Horizon<=g.lead_time_days_sim,0.)
        totals = g.groupby(['Store','OriginDate']).agg(revenue=('forecast','sum'),units=('units','sum'),
                    before_receipt=('before_receipt','sum')).reset_index()
        state = state.merge(totals,on=['Store','OriginDate'],validate='one_to_one')
        state['short_by_receipt'] = (state.before_receipt-state.stock-state.pending).clip(lower=0)
        state['surplus'] = (state.stock+state.pending-state.expected-state.buffer).clip(lower=0)
        state['life'] = life
        state['category'] = cat
        state['price_factor'] = factor
        cards.append(state)
        lines.append(g[['Store','OriginDate','TargetDate','category','share_sim','avg_unit_price_sim','forecast','units']])
    a = pd.concat(cards,ignore_index=True).merge(abcxyz(frame),on='Store',validate='many_to_one')
    d = pd.concat(lines,ignore_index=True)
    keys = ['Store','OriginDate','TargetDate']
    np.testing.assert_allclose(d.groupby(keys).forecast.sum(),x.set_index(keys).forecast.sort_index())
    assert len(a)==300 and len(d)==4200 and (a.pending.abs()<1e-6).all()
    table(a,'v4_cards.csv')
    table(d,'v4_lines.csv')
    table(frame[frame.Date.between(VAL_END-27*DAY,VAL_END+42*DAY)][['Store','Date','Sales']],'v4_history.csv')


def cost_analysis():
    result=[]
    for phase,name in [('validation','round2_inventory'),('holdout','holdout_inventory')]:
        cost = pd.read_csv(TABLES/(name+'.csv'))
        cost = (cost.query("scenario=='normal'") if phase=='validation' else
                cost.query("model=='CatBoost' and delay==0")).set_index('policy')
        fixed = cost.holding_cost+cost.waste_cost
        switch = (fixed.q95-fixed.q90)/(cost.lost.q90-cost.lost.q95)
        for price in (0.,1.,2.,3.,4.,5.,6.,9.,12.):
            for p in ['trailing20','q90','q95','q90_plus2']:
                result.append(dict(phase=phase,policy=p,penalty=price,fixed=fixed[p],lost=cost.lost[p],
                                   cost=fixed[p]+price*cost.lost[p],switch=switch))
    table(pd.DataFrame(result),'v4_costs.csv')


def psi(reference, sample):
    # Discrete support for binary schedules, reference deciles for numeric features.
    ref = np.asarray(reference)
    edges = [.5] if set(np.unique(ref)).issubset({0,1}) else np.unique(np.quantile(ref,np.arange(.1,1,.1)))
    def shares(x):
        counts = np.histogram(x,bins=[-np.inf,*edges,np.inf])[0]+.5
        return counts/counts.sum()
    a,b=shares(ref),shares(sample)
    return float(((a-b)*np.log(a/b)).sum())


def diagnostics(frame):
    g = pd.read_csv(TABLES/'holdout_predictions.csv',parse_dates=['TargetDate'])
    ref = frame[frame.Date.between(TRAIN_END-83*DAY,TRAIN_END)]
    rows=[]
    for end in pd.date_range(VAL_END+14*DAY,VAL_END+42*DAY):
        current = frame[frame.Date.between(end-13*DAY,end)]
        for col in ['Promo','Open','SchoolHoliday','Sales']:
            value=psi(ref[col],current[col])
            rows.append(dict(date=end,feature=col,psi=value,warning=value>=.2,
                             reference_mean=ref[col].mean(),current_mean=current[col].mean()))
    table(pd.DataFrame(rows),'v4_drift.csv')
    log=pd.read_csv(TABLES/'holdout_monitoring.csv',dtype={'Store':str},parse_dates=['TargetDate'])
    flags=log[(log.Store!='all') & log.investigate].copy()
    flags['episode']=flags.groupby('Store').TargetDate.diff().dt.days.ne(1).cumsum()
    incidents=[]
    for _,a in flags.groupby('episode'):
        s=int(a.Store.iloc[0])
        start=a.TargetDate.min()
        b=g[(g.Store==s)&g.TargetDate.between(start-13*DAY,start)].copy()
        b['error']=b.forecast-b.Sales
        worst=b.loc[b.error.abs().idxmax()]
        incidents.append(dict(Store=s,start=start,end=a.TargetDate.max(),peak_wape=a.WAPE_pct.max(),
            threshold=a.threshold_pct.iloc[0],bias=b.error.mean(),worst_day=worst.TargetDate,
            worst_error=worst.error,promo=int(worst.Promo),promo_abs_share=b.loc[b.Promo.eq(1),'error'].abs().sum()/b.error.abs().sum()))
    table(pd.DataFrame(incidents),'v4_incidents.csv')
    segments=[]
    for store,b in g.groupby('Store'):
        segments.append(dict(Store=store,**score(b,'CatBoost'),old_mae=(b.GB_match-b.Sales).abs().mean(),
                             open_coverage=b.loc[b.Open.eq(1),'covered'].mean()))
    table(pd.DataFrame(segments).merge(abcxyz(frame),on='Store'),'v4_store.csv')


def uncertainty(cal):
    """Historical residual quantiles vs finite-sample split conformal, no refit."""
    validation = pd.read_csv(TABLES/'round2_weekly.csv',parse_dates=['OriginDate'])
    validation = validation[validation.OriginDate.isin(pd.date_range(TRAIN_END,periods=3,freq='14D'))]
    pred=validation[validation.Open.eq(1)].copy()
    ref=cal[cal.Open.eq(1)].copy()
    outputs=[]
    for method in ['Deployed','Conformal','Asymmetric']:
        p=pred.copy()
        for h,g in p.groupby('Horizon'):
            c=ref[ref.Horizon==h]
            resid=c.Sales-c.forecast
            if method=='Conformal':
                k=min(len(c),math.ceil((len(c)+1)*.9))
                radius=np.sort(resid.abs())[k-1]
                lo,hi=-radius,radius
            elif method=='Asymmetric':
                lo,hi=np.quantile(resid,[.05,.95])
            else:
                continue
            p.loc[g.index,'lower']=(g.forecast+lo).clip(lower=0)
            p.loc[g.index,'upper']=(g.forecast+hi).clip(lower=0)
        p['covered']=p.Sales.between(p.lower,p.upper)
        p['width']=p.upper-p.lower
        for q,col in [(.05,'lower'),(.95,'upper')]:
            err=p.Sales-p[col]
            p[col+'_loss']=np.maximum(q*err,(q-1)*err)
        for col in ['all','Horizon','Promo']:
            for key,b in ([('all',p)] if col=='all' else p.groupby(col)):
                outputs.append(dict(method=method,segment=col,value=key,n=len(b),coverage=b.covered.mean(),
                                    width=b.width.mean(),pinball=(b.lower_loss+b.upper_loss).mean()/2))
    table(pd.DataFrame(outputs),'v4_intervals.csv')


def challenge(frame):
    """Simulate scheduled retraining on historical windows, never replace the live model."""
    rows=build_rows(frame[frame.Date<=TRAIN_END])
    start=TRAIN_END-42*DAY
    target=rows[rows.OriginDate.isin(pd.date_range(start,periods=3,freq='14D'))].copy()
    for name,cut in [('incumbent',start-84*DAY),('refit',start)]:
        fit=rows[rows.OriginDate.le(cut-14*DAY)&rows.Open.eq(1)]
        assert fit.TargetDate.max()<=cut<target.TargetDate.min()
        model=CatBoostRegressor(iterations=450,depth=7,learning_rate=.065,l2_leaf_reg=3,
            thread_count=3,random_seed=SEED,verbose=False,allow_writing_files=False)
        target[name]=np.maximum(model.fit(fit[MATCH],fit.Sales).predict(target[MATCH]),0)*target.Open
    table(pd.DataFrame([dict(origin=str(o),**score(g,n)) for o,g in [('all',target),*target.groupby('OriginDate')]
                       for n in ['incumbent','refit']]),'v4_challenge.csv')


if __name__=='__main__':
    frame=pd.read_parquet(PROCESSED/'prototype_transformed.parquet').sort_values(['Store','Date'])
    cal=pd.read_parquet(PROCESSED/'round2_calibration.parquet')
    cal['forecast']=cal.CatBoost
    assert cal.TargetDate.max()==TRAIN_END
    decisions(frame,cal)
    cost_analysis()
    diagnostics(frame)
    uncertainty(cal)
    challenge(frame)
