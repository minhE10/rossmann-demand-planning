"""Retrospective test of a gap-based routing rule, before round 2 validation."""
import pandas as pd
import numpy as np
from threadpoolctl import threadpool_limits
from .common import TRAIN_END, PROCESSED, table
from .forecast import MATCH, DAY, score
from .scale import make_block
from .round2 import candidates

CUTOFF = TRAIN_END - 42*DAY


def adaptive(test):
    """Choose the lower cumulative MAE from fully observed blocks per store."""
    key = ['Store','OriginDate']
    err = test[['Tree','Median']].sub(test.Sales,axis=0).abs()
    blocks = err.groupby([test.Store,test.OriginDate]).sum().sort_index()
    prior = blocks.groupby(level=0).cumsum()-blocks
    use_median = (prior.Median < prior.Tree).reindex(pd.MultiIndex.from_frame(test[key]))
    return np.where(use_median.to_numpy(),test.Median,test.Tree)


def run():
    cols = ['Store','Date','Open','Sales','Promo','DayOfWeek','SchoolHoliday','StateHoliday',
            'Promo2','Promo2SinceYear','Promo2SinceWeek','PromoInterval']
    raw = pd.read_parquet(PROCESSED/'train_clean.parquet', columns=cols, filters=[('Date','<=',TRAIN_END)])
    dates = pd.date_range(raw.Date.min(), TRAIN_END)
    history = raw[raw.Date <= CUTOFF]
    gaps = history.groupby('Store').Date.nunique() < (CUTOFF-dates.min()).days+1
    stores = sorted(gaps.index)
    parts = []
    for i in range(0,len(stores),40):
        parts.append(make_block(raw,stores[i:i+40],dates))
    rows = pd.concat(parts,ignore_index=True)
    del parts
    fit = rows[rows.OriginDate.le(CUTOFF-14*DAY) & rows.Open.eq(1)]
    test = rows[rows.OriginDate.isin(pd.date_range(CUTOFF,periods=3,freq='14D'))].copy()
    print('Training',len(fit),'Testing',len(test),flush=True)
    assert fit.TargetDate.max() <= CUTOFF < test.TargetDate.min()
    assert not test.duplicated(['Store','TargetDate']).any()
    model = candidates()['LightGBM'].fit(fit[MATCH],fit.Sales)
    test['Tree'] = np.maximum(model.predict(test[MATCH]),0)*test.Open
    test['Median'] = test.weekday_promo*test.Open
    test['gap'] = test.Store.map(gaps)
    test['Router'] = np.where(test.gap,test.Median,test.Tree)
    test['HalfBlend'] = (test.Tree+test.Median)*.5
    test['Adaptive'] = adaptive(test)
    results = []
    for label,g in [('all',test),('gap',test[test.gap]),('full',test[~test.gap]),*test.groupby('OriginDate')]:
        for name in ['Tree','Median','Router','HalfBlend','Adaptive']:
            results.append(dict(group=str(label),stores=g.Store.nunique(),**score(g,name)))
    out = table(pd.DataFrame(results),'r3_routing.csv')
    print(out.iloc[:12].to_string(index=False))
    errors = test[['Tree','Median','Router','HalfBlend','Adaptive']].sub(test.Sales,axis=0).abs()
    means = errors.groupby(test.Store).mean().join(gaps.rename('gap')).reset_index()
    table(means,'r3_store_mae.csv')


if __name__ == '__main__':
    with threadpool_limits(limits=3):
        run()
