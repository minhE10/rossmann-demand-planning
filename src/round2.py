"""Challengers on exactly the prototype origins. Never load holdout here."""
from time import perf_counter
import joblib
import numpy as np
import pandas as pd
import lightgbm as lgb
import xgboost as xgb
from catboost import CatBoostRegressor, Pool
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from threadpoolctl import threadpool_limits

from .common import PROCESSED, TABLES, SEED, TRAIN_END, save_json, table
from .forecast import DAY, MATCH, panel, build_rows, score, calibrate, intervals
from .inventory import compare

TREES = ['LightGBM', 'XGBoost', 'CatBoost']
CANDIDATES = TREES + ['ResidualMLP', 'Blend']
KEYS = ['Store','OriginDate','TargetDate','Horizon']


def candidates():
    return {
        'LightGBM': lgb.LGBMRegressor(n_estimators=260, learning_rate=.055, num_leaves=31,
                   min_child_samples=35, reg_lambda=3, random_state=SEED, n_jobs=3,
                   deterministic=True, force_col_wise=True, verbosity=-1),
        'XGBoost': xgb.XGBRegressor(n_estimators=260, learning_rate=.055, max_depth=6,
                   min_child_weight=15, reg_lambda=3, random_state=SEED, n_jobs=3, tree_method='hist'),
        'CatBoost': CatBoostRegressor(iterations=450, depth=7, learning_rate=.065,
                   l2_leaf_reg=3, thread_count=3, random_seed=SEED, verbose=False, allow_writing_files=False),
        'ResidualMLP': make_pipeline(StandardScaler(), MLPRegressor(
                   hidden_layer_sizes=(96,48,24), batch_size=256, alpha=.05, max_iter=60,
                   tol=.0001, n_iter_no_change=6, random_state=SEED))
    }


def forecast(models, rows):
    g = rows.copy()
    for name, model in models.items():
        y = np.asarray(model.predict(rows[MATCH])).ravel()
        if name == 'ResidualMLP':
            y = rows.weekday_promo + y*rows.mean28.clip(lower=1)
        g[name] = np.maximum(0., y)*rows.Open
    g['Blend'] = g[TREES].mean(axis=1)
    assert np.isfinite(g[CANDIDATES]).all().all()
    return g


def fit(rows, end):
    train = rows[rows.OriginDate.le(end-14*DAY) & rows.Open.eq(1)]
    assert train.TargetDate.max() == end
    models = candidates()
    for name, model in models.items():
        start = perf_counter()
        y = train.Sales
        if name == 'ResidualMLP':
            y = (train.Sales-train.weekday_promo)/train.mean28.clip(lower=1)
        model.fit(train[MATCH], y)
        print(end.date(), name, round(perf_counter()-start, 2), flush=True)
    return models


def explain(models, test):
    """Exact native TreeSHAP before clipping for open days only."""
    g = test[test.Open.eq(1)]
    x = g[MATCH]
    values = {
        'LightGBM': models['LightGBM'].booster_.predict(x, pred_contrib=True, num_threads=3),
        'XGBoost': models['XGBoost'].get_booster().predict(xgb.DMatrix(x), pred_contribs=True),
        'CatBoost': models['CatBoost'].get_feature_importance(Pool(x), type='ShapValues', thread_count=3)
    }
    values['Blend'] = np.mean(list(values.values()), axis=0)
    records = []
    for name, contrib in values.items():
        assert np.allclose(contrib.sum(axis=1), g[name], rtol=2e-5, atol=.05), name
        local = g[KEYS].copy()
        local['model'] = name
        local[['shap_'+c for c in MATCH]+['base_value']] = contrib
        records.append(local)
    table(pd.concat(records), 'round2_shap_local.csv')
    importance = pd.DataFrame({k: np.abs(v[:,:-1]).mean(axis=0) for k,v in values.items()},
                              index=MATCH).rename_axis('feature').reset_index()
    table(importance.sort_values('Blend',ascending=False), 'round2_shap.csv')


def evaluate():
    frame = panel()
    rows = build_rows(frame)
    parts = []
    for weeks in (24,12,0):
        end = TRAIN_END-weeks*7*DAY
        models = fit(rows, end)
        if weeks:
            part = rows[rows.OriginDate.isin(pd.date_range(end, periods=6, freq='14D'))]
            parts.append(forecast(models, part))
    cal = pd.concat(parts, ignore_index=True)
    weekly = forecast(models, rows[rows.OriginDate.ge(TRAIN_END)])
    assert cal.TargetDate.max() == TRAIN_END and len(cal)==5040 and len(weekly)==2100
    old = pd.read_csv(TABLES/'validation_predictions.csv', parse_dates=['OriginDate','TargetDate'])
    test = weekly.merge(old[KEYS+['Sales','GB_match']], on=KEYS+['Sales'], validate='one_to_one')
    assert len(test)==1260 and not test.duplicated(['Store','TargetDate']).any()
    names = ['GB_match']+CANDIDATES
    metrics = table(pd.DataFrame([score(test,n) for n in names]).sort_values('MAE'), 'round2_metrics.csv')
    print(metrics.to_string(index=False), flush=True)
    table(pd.DataFrame([dict(origin=d,**score(g,n)) for d,g in test.groupby('OriginDate')
                        for n in names]),'round2_origins.csv')
    table(test[KEYS+['Sales','Open','Promo']+names], 'round2_predictions.csv')
    explain(models, test)
    winner = metrics.iloc[0].model
    if winner == 'GB_match':
        raise ValueError('Keep the existing reference. No challenger won validation.')
    radius, ratios = calibrate(cal, winner)
    selected = intervals(weekly, winner, radius)
    snapshot = selected[selected.OriginDate.isin(test.OriginDate.unique()) & selected.Open.eq(1)]
    costs, ledger, policy = compare(frame, selected, ratios)
    table(costs, 'round2_inventory.csv')
    table(ledger[ledger.review], 'round2_reviews.csv')
    table(selected[KEYS+['Sales','Open','Promo','forecast','lower','upper','avg_unit_price_sim']],
          'round2_weekly.csv')
    joblib.dump(models, PROCESSED/'round2_models.joblib')
    cal.to_parquet(PROCESSED/'round2_calibration.parquet',index=False)
    save_json(dict(model=winner, policy=policy, features=MATCH, fit_end=str(TRAIN_END.date()),
                   open_coverage=snapshot.covered.mean(), radius=radius.to_dict(), ratios=ratios),
              TABLES/'round2_selection.json')


if __name__ == '__main__':
    with threadpool_limits(limits=3):
        evaluate()
