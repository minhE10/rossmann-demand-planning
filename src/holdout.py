"""Frozen prototype evaluation. No fitting, tuning, or changing selection on test labels."""
import hashlib
import json
import joblib
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
from .common import PROCESSED, TABLES, VAL_END, table, save_json
from .forecast import DAY, MATCH, SCHEDULE, build_rows, intervals, score
from .inventory import replay, summarize
from .validation import monitor


def ratios(cfg):
    return {int(d): {int(q): v for q,v in row.items()} for d,row in cfg.items()}


def run():
    config = TABLES/'round2_selection.json'
    weights = PROCESSED/'round2_models.joblib'
    old = PROCESSED/'validation_model.joblib'
    baseline = TABLES/'validation_plan.json'
    cfg, prior = [json.loads(p.read_text()) for p in (config, baseline)]
    assert (cfg['model'],cfg['policy'],cfg['features']) == ('CatBoost','q90',MATCH)
    assert prior['model'] == 'GB_match'
    freeze = dict(model=cfg['model'], policy=cfg['policy'], fit_end=cfg['fit_end'],
                  evaluation='2015-06-20/2015-07-31', inventory_days=35,
                  hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in (config,weights,old,baseline)})
    save_json(freeze,TABLES/'round2_holdout_run.json')
    winner = joblib.load(weights)['CatBoost']
    ref = joblib.load(old)
    frame = pd.read_parquet(PROCESSED/'prototype_transformed.parquet',
                            columns=['Store','Date','Sales','initial_stock_units_sim']+SCHEDULE)
    frame = frame.sort_values(['Store','Date']).reset_index(drop=True)
    assert all(pd.DatetimeIndex(g.Date).equals(pd.date_range(frame.Date.min(),VAL_END+42*DAY))
               for _,g in frame.groupby('Store'))
    rows = build_rows(frame)
    weekly = rows[rows.OriginDate.ge(VAL_END)].copy()
    assert len(weekly) == 2100
    weekly['CatBoost'] = np.maximum(0,winner.predict(weekly[MATCH]))*weekly.Open
    weekly['GB_match'] = np.maximum(0,ref.predict(weekly[MATCH]))*weekly.Open
    weekly['weekday_promo_rule'] = weekly.weekday_promo*weekly.Open
    weekly['weekly_rule'] = weekly.weekly*weekly.Open
    weekly = intervals(weekly,'CatBoost',{int(k):v for k,v in cfg['radius'].items()})
    test = weekly[weekly.OriginDate.isin(pd.date_range(VAL_END,periods=3,freq='14D'))]
    assert len(test)==1260 and not test.duplicated(['Store','TargetDate']).any()
    names = ['CatBoost','GB_match','weekday_promo_rule','weekly_rule']
    metrics = table(pd.DataFrame([score(test,n) for n in names]),'holdout_metrics.csv')
    print(metrics.to_string(),flush=True)
    table(test[['Store','OriginDate','TargetDate','Horizon','Sales','Promo','Open',*names,
                'forecast','lower','upper','covered']], 'holdout_predictions.csv')
    table(pd.DataFrame([dict(segment=k,value=value,coverage=g.covered.mean(),**score(g,'CatBoost'))
                        for k in ['Store','OriginDate','Open','Horizon','Promo']
                        for value,g in test.groupby(k)]),'holdout_segments.csv')
    cal = pd.read_parquet(PROCESSED/'round2_calibration.parquet')
    reference = {str(k):score(g,'CatBoost')['WAPE_pct'] for k,g in [('all',cal),*cal.groupby('Store')]}
    table(monitor(test,reference),'holdout_monitoring.csv')
    costs, orders = [], []
    for model, policy in [('CatBoost','trailing20'),('GB_match','q90'),('CatBoost','q90'),
                          ('CatBoost','q95'),('CatBoost','q90_plus2')]:
        safety = ratios(cfg['ratios'] if model=='CatBoost' else prior['safety_ratios'])
        for delay in [0,2]:
            ledger = replay(frame,weekly.assign(forecast=weekly[model]),safety,policy,
                            delay=delay,origin=VAL_END)
            costs.append(dict(model=model,policy=policy,delay=delay,**summarize(ledger)))
            if model=='CatBoost' and delay==0:
                orders.append(ledger[ledger.review].assign(policy=policy))
    table(pd.DataFrame(costs),'holdout_inventory.csv')
    table(pd.concat(orders),'holdout_reviews.csv')
    winner.save_model(str(PROCESSED/'catboost.cbm'))
    weekly[MATCH+['OriginDate','TargetDate','avg_unit_price_sim','lead_time_days_sim','Open']].to_parquet(
        PROCESSED/'holdout_inputs.parquet',index=False)


if __name__=='__main__':
    with threadpool_limits(limits=3):
        run()
