"""Weekly direct forecasting on the complete prototype. No holdout labels."""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from threadpoolctl import threadpool_limits

from .common import PROCESSED, SEED, TRAIN_END, VAL_END, N_STORES, HORIZON

DAY = pd.Timedelta(days=1)
KEY = ['Store', 'OriginDate']
BASE = ['Store', 'Horizon', 'DayOfWeek', 'Month', 'DayOfMonth', 'Promo',
        'Promo2Active', 'SchoolHoliday', 'holiday', 'last', 'mean7', 'mean28', 'sd28']
MATCH = BASE + ['weekly', 'lag14', 'lag28', 'weekday', 'weekday_promo', 'support']
VARIANTS = {'GB_base': BASE, 'GB_match': MATCH,
            'GB_price': MATCH + ['avg_unit_price_sim', 'discount_depth_sim']}
RULES = ['weekly', 'lag14', 'weekday', 'weekday_promo', 'HW7']
MODELS = RULES + list(VARIANTS)
SCHEDULE = ['DayOfWeek', 'Month', 'DayOfMonth', 'Promo', 'Open', 'Promo2Active',
            'SchoolHoliday', 'StateHoliday', 'avg_unit_price_sim', 'discount_depth_sim',
            'lead_time_days_sim', 'shelf_life_days_sim']


def panel():
    frame = pd.read_parquet(PROCESSED / 'prototype_transformed.parquet',
                            columns=['Store', 'Date', 'Sales', 'initial_stock_units_sim'] + SCHEDULE,
                            filters=[('Date', '<=', VAL_END)]).sort_values(['Store', 'Date'])
    dates = pd.date_range(frame.Date.min(), VAL_END)
    assert frame.Store.nunique() == N_STORES and frame.Sales.notna().all()
    assert all(pd.DatetimeIndex(g.Date).equals(dates) for _, g in frame.groupby('Store'))
    return frame.reset_index(drop=True)


def build_rows(frame, schedule=None, weekday=4):
    """One row per origin/store/horizon. None selects daily origins for policy replay."""
    groups = list(frame.groupby('Store', sort=True))
    stores = np.array([s for s, _ in groups])
    dates = pd.DatetimeIndex(groups[0][1].Date)
    n = len(dates)
    origins = np.arange(83, n - HORIZON)
    if weekday is not None:
        origins = origins[dates[origins].weekday == weekday]
    s, o, h = [x.ravel() for x in np.meshgrid(np.arange(len(stores)), origins,
                                              np.arange(1, 15), indexing='ij')]
    # Accept an origin only if all 84 historical and 14 target days exist.
    missing = frame.Sales.isna().to_numpy().reshape(-1, n)
    counts = np.pad(missing.cumsum(axis=1), ((0,0),(1,0)))
    keep = counts[s, o+15] == counts[s, o-83]
    s, o, h = s[keep], o[keep], h[keep]
    t = o + h
    schedule = SCHEDULE if schedule is None else schedule
    rows = frame.iloc[s*n+t][['Store', 'Date', 'Sales'] + schedule].reset_index(drop=True)
    rows.rename(columns={'Date': 'TargetDate'}, inplace=True)
    rows['OriginDate'], rows['Horizon'] = dates[o], h
    rows['holiday'] = rows.StateHoliday.ne('0').astype(int)
    sales, opened, promo = [frame[c].to_numpy().reshape(-1, n) for c in ['Sales', 'Open', 'Promo']]
    hist = sales[s[:, None], o[:, None] - np.arange(28)]
    rows['last'] = hist[:, 0]
    rows['mean7'], rows['mean28'], rows['sd28'] = hist[:, :7].mean(1), hist.mean(1), hist.std(1)
    prior = t - 7 * ((h + 6)//7)
    indices = prior[:, None] - 7*np.arange(12)
    assert (indices <= o[:, None]).all() and (indices >= 0).all() and (t-14 <= o).all()
    rows['weekly'], rows['lag14'], rows['lag28'] = sales[s, prior], sales[s, t-14], sales[s, t-28]
    keys = (s[:, None], indices)
    valid = opened[keys] == 1
    same = valid & (promo[keys] == promo[s, t][:, None])
    rows['support'] = same.sum(1)
    for name, mask, fallback in [('weekday', valid, 'lag14'), ('weekday_promo', same, 'weekday')]:
        rows[name] = np.ma.median(np.ma.array(sales[keys], mask=~mask), axis=1).filled(np.nan)
        rows[name] = rows[name].fillna(rows[fallback])
    return rows


def classical(frame, rows):
    """Weekly additive seasonal smoothing, with fixed smoothing coefficients."""
    histories = {s: g for s, g in frame.groupby('Store')}
    out = pd.Series(index=rows.index, dtype=float)
    for (s, origin), g in rows.groupby(KEY):
        past = histories[s]
        y = past.loc[past.Date <= origin, 'Sales'].to_numpy(dtype=float)
        fit = ExponentialSmoothing(y, seasonal='add', seasonal_periods=7,
                                   initialization_method='heuristic').fit(
                                       smoothing_level=.08, smoothing_seasonal=.25, optimized=False)
        out.loc[g.index] = fit.forecast(14)[g.Horizon.to_numpy()-1]
    return out.clip(lower=0)


def fit_models(rows, cutoff):
    train = rows.loc[(rows.OriginDate <= cutoff-14*DAY) & rows.Open.eq(1)]
    assert train.TargetDate.max() <= cutoff
    models = {}
    with threadpool_limits(limits=3):
        for name, cols in VARIANTS.items():
            models[name] = HistGradientBoostingRegressor(
                max_iter=150, max_leaf_nodes=23, learning_rate=.075, l2_regularization=2,
                early_stopping=False, random_state=SEED).fit(train[cols], train.Sales)
    return models


def predict(frame, rows, models):
    out = rows.copy()
    out['HW7'] = classical(frame, rows)
    with threadpool_limits(limits=3):
        for name, model in models.items():
            out[name] = model.predict(rows[VARIANTS[name]])
    out[MODELS] = out[MODELS].clip(lower=0).mul(out.Open, axis=0)
    assert np.isfinite(out[MODELS]).all().all()
    return out


def backtest():
    frame = panel()
    rows = build_rows(frame)
    folds = []
    for weeks in [24, 12]:
        cutoff = TRAIN_END - weeks*7*DAY
        origins = pd.date_range(cutoff, periods=6, freq='14D')
        print('Calibration through', cutoff.date(), flush=True)
        folds.append(predict(frame, rows[rows.OriginDate.isin(origins)], fit_models(rows, cutoff)))
    calibration = pd.concat(folds, ignore_index=True)
    assert calibration.TargetDate.max() == TRAIN_END
    print('Validation', flush=True)
    models = fit_models(rows, TRAIN_END)
    validation = predict(frame, rows[rows.OriginDate >= TRAIN_END], models)
    assert validation.TargetDate.max() == VAL_END and len(validation) == 5*N_STORES*14
    return frame, calibration, validation, models


def score(g, name):
    err = g[name] - g.Sales
    pos = g.Sales.gt(0)
    return dict(model=name, n=len(g), excluded_MAPE=int((~pos).sum()),
                MAE=err.abs().mean(), RMSE=np.sqrt((err**2).mean()),
                MAPE_pct=100*(err[pos].abs()/g.Sales[pos]).mean(),
                WAPE_pct=100*err.abs().sum()/g.Sales.sum() if g.Sales.sum() else np.nan,
                bias=err.mean())


def calibrate(cal, model):
    """Empirical open-day absolute errors by horizon and protection-period signed errors."""
    daily = cal[cal.Open.eq(1)].copy()
    daily['error'] = (daily.Sales-daily[model]).abs()
    radius = daily.groupby('Horizon').error.quantile(.9, interpolation='higher')
    ratios = {}
    for days in range(9, 15):
        g = cal[cal.Horizon <= days].copy()
        g['forecast'] = g[model]/g.avg_unit_price_sim
        g['actual'] = g.Sales/g.avg_unit_price_sim
        total = g.groupby(KEY)[['forecast', 'actual']].sum()
        relative = (total.actual-total.forecast)/total.forecast.clip(lower=1)
        ratios[days] = {q: max(0., relative.quantile(q/100, interpolation='higher'))
                        for q in (80, 90, 95)}
    return radius, ratios


def intervals(rows, model, radius):
    out = rows.copy()
    out['forecast'] = out[model]
    width = out.Horizon.map(radius)*out.Open
    out['lower'] = (out.forecast-width).clip(lower=0)
    out['upper'] = out.forecast+width
    out['covered'] = out.Sales.between(out.lower, out.upper)
    return out
