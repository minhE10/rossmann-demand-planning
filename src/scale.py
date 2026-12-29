"""Network validation. Same Friday cutoffs, real calendar only, no gap filling."""
import numpy as np
import pandas as pd
from time import perf_counter
from threadpoolctl import threadpool_limits
from .common import PROCESSED, TRAIN_END, VAL_END, SEED, table
from .forecast import MATCH, DAY, SCHEDULE, build_rows, panel, score
from .round2 import candidates
from .synthetic import promo2_active


def make_block(raw, stores, dates):
    block = raw[raw.Store.isin(stores)].copy()
    block['Promo2Active'] = promo2_active(block)
    index = pd.MultiIndex.from_product([stores,dates], names=['Store','Date'])
    block = block.set_index(['Store','Date']).reindex(index).reset_index()
    block['Month'] = block.Date.dt.month
    block['DayOfMonth'] = block.Date.dt.day
    # build_rows also supports the inventory prototype. Pass no inventory inputs here.
    rows = build_rows(block, schedule=[s for s in SCHEDULE if not s.endswith('_sim')])
    valid = block.Sales.notna().astype(int).groupby(block.Store).transform(
        lambda v: v.rolling(98,min_periods=98).sum().eq(98))
    ends = block.loc[valid & block.Date.dt.weekday.eq(4), ['Store','Date']].copy()
    ends['OriginDate'] = ends.Date-14*DAY
    out = rows.merge(ends[['Store','OriginDate']], on=['Store','OriginDate'], validate='many_to_one')
    numeric = MATCH+['Open','Sales']
    assert not out[numeric].isna().any().any()
    return out[['OriginDate','TargetDate']+numeric].astype({c:'float32' for c in numeric if c!='Store'})


def run():
    cols = ['Store','Date','Open','Sales','Promo','DayOfWeek','SchoolHoliday','StateHoliday',
            'Promo2','Promo2SinceYear','Promo2SinceWeek','PromoInterval']
    raw = pd.read_parquet(PROCESSED/'train_clean.parquet', columns=cols, filters=[('Date','<=',VAL_END)])
    dates = pd.date_range(raw.Date.min(),VAL_END)
    train = raw[raw.Date <= TRAIN_END]
    gapped = train.groupby('Store').size().lt((TRAIN_END-dates.min()).days+1)
    prototype = list(panel().Store.unique())
    rest = np.random.default_rng(SEED).permutation(sorted(set(train.Store)-set(prototype)))
    order = prototype+list(rest)
    output = []
    pieces = []
    previous = 0
    for size in [30,100,len(order)]:
        for i in range(previous,size,40):
            pieces.append(make_block(raw, order[i:min(i+40,size)], dates))
        previous = size
        rows = pd.concat(pieces, ignore_index=True)
        fit = rows[rows.OriginDate.le(TRAIN_END-14*DAY) & rows.Open.eq(1)]
        test = rows[rows.OriginDate.isin(pd.date_range(TRAIN_END,periods=3,freq='14D'))].copy()
        assert len(test) == 42*size and fit.TargetDate.max() <= TRAIN_END
        start = perf_counter()
        model = candidates()['LightGBM']
        model.fit(fit[MATCH], fit.Sales)
        runtime = perf_counter()-start
        test['LightGBM'] = np.maximum(0,model.predict(test[MATCH]))*test.Open
        test['weekday_promo'] *= test.Open
        test['gap'] = test.Store.map(gapped)
        for segment, g in [('all',test), ('original30',test[test.Store.isin(prototype)]),
                           ('gaps',test[test.gap]), ('complete',test[~test.gap])]:
            if len(g):
                for name in ['LightGBM','weekday_promo']:
                    output.append(dict(size=size,segment=segment,n_stores=g.Store.nunique(),
                                       training_rows=len(fit),fit_seconds=runtime if name=='LightGBM' else 0,
                                       **score(g,name)))
        table(pd.DataFrame(output),'round2_scale.csv')
        print(size, len(fit), runtime, flush=True)
        if size == len(order):
            table(pd.DataFrame([dict(Store=s, gap=g.gap.iloc[0], **score(g,'LightGBM'))
                                for s,g in test.groupby('Store')]),'round2_store_errors.csv')
        del rows, fit, test, model


if __name__ == '__main__':
    with threadpool_limits(limits=3):
        run()
