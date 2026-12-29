"""Rebuild the 30-store evaluation locally. No downloads or API calls."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from catboost import CatBoostRegressor

from src.common import SEED, TABLES, PROCESSED, TRAIN_END, VAL_END
from src.forecast import MATCH, DAY, SCHEDULE, build_rows, score, intervals
from src.holdout import ratios
from src.inventory import replay, summarize
from src.validation import monitor


def run(refit):
    config = json.loads((TABLES/'round2_selection.json').read_text(encoding='utf8'))
    assert config['features'] == MATCH and config['fit_end'] == str(TRAIN_END.date())
    frame = pd.read_parquet(PROCESSED/'prototype_transformed.parquet',
                            columns=['Store', 'Date', 'Sales', 'initial_stock_units_sim'] + SCHEDULE)
    frame = frame.sort_values(['Store','Date']).reset_index(drop=True)
    assert frame.Store.nunique() == 30 and not frame.duplicated(['Store','Date']).any()
    rows = build_rows(frame)
    if refit:
        fit = rows.loc[(rows.OriginDate <= TRAIN_END-14*DAY) & (rows.Open == 1)]
        assert fit.TargetDate.max() == TRAIN_END
        model = CatBoostRegressor(iterations=450, depth=7, learning_rate=.065, l2_leaf_reg=3,
                                  thread_count=3, random_seed=SEED, verbose=False, allow_writing_files=False)
        print('Fitting CatBoost on',len(fit),'open-day examples through',TRAIN_END.date(),flush=True)
        model.fit(fit[MATCH], fit.Sales)
    else:
        model = CatBoostRegressor().load_model(str(PROCESSED/'catboost.cbm'))
    weekly = rows.loc[rows.OriginDate >= VAL_END].copy()
    assert len(weekly) == 2100 and weekly.TargetDate.min() > VAL_END
    weekly['CatBoost'] = np.maximum(0,model.predict(weekly[MATCH],thread_count=2))*weekly.Open
    weekly = intervals(weekly,'CatBoost',{int(k):v for k,v in config['radius'].items()})
    dates = pd.date_range(VAL_END,periods=3,freq='14D')
    test = weekly.loc[weekly.OriginDate.isin(dates)].copy()
    keys = ['Store','OriginDate','TargetDate']
    expected = pd.read_csv(TABLES/'holdout_predictions.csv',parse_dates=keys[1:])
    joined = test.merge(expected[keys+['forecast']],on=keys,validate='1:1',suffixes=('','_saved'))
    assert len(joined)==1260 and not joined.duplicated(['Store','TargetDate']).any()
    np.testing.assert_allclose(joined.forecast,joined.forecast_saved,atol=.01,rtol=1e-6)
    result = pd.DataFrame([score(test,'CatBoost')])
    print(result.round(4).to_string(index=False))
    cal = pd.read_parquet(PROCESSED/'round2_calibration.parquet',columns=['Store','Sales','TargetDate','CatBoost'])
    assert cal.TargetDate.max() == TRAIN_END
    ref = {str(k):score(g,'CatBoost')['WAPE_pct'] for k,g in [('all',cal),*cal.groupby('Store')]}
    monitoring = monitor(test,ref)
    saved = pd.read_csv(TABLES/'holdout_monitoring.csv',dtype={'Store':str},parse_dates=['TargetDate'])
    pd.testing.assert_frame_equal(monitoring,saved,check_exact=False,atol=1e-5,rtol=1e-6,check_dtype=False)
    costs = []
    for policy in ('trailing20','q90','q95','q90_plus2'):
        for delay in (0,2):
            ledger = replay(frame,weekly,ratios(config['ratios']),policy,delay=delay,origin=VAL_END)
            costs.append(dict(policy=policy,delay=delay,**summarize(ledger)))
    costs = pd.DataFrame(costs)
    saved_costs = pd.read_csv(TABLES/'holdout_inventory.csv').query("model=='CatBoost'")
    k = ['policy','delay']
    for col in ['cost','fill_rate','lost']:
        np.testing.assert_allclose(costs.set_index(k).sort_index()[col],
                                   saved_costs.set_index(k).sort_index()[col],atol=.02 if col!='fill_rate' else 1e-6)
    normal = costs.loc[costs.delay==0].set_index('policy')
    saving = 100*(1-normal.cost.q90/normal.cost.trailing20)
    print('Simulated cost reduction, on-time Q90 vs trailing20: %.2f%%' % saving)
    out = Path(__file__).resolve().parent/'results'/('refit' if refit else 'replay')
    out.mkdir(parents=True, exist_ok=True)
    for name,g in [('predictions',test[keys+['Horizon','Sales','forecast','lower','upper']]),
                   ('metrics',result),('monitoring',monitoring),('inventory',costs)]:
        g.to_csv(out/(name+'.csv'),index=False)
    print('PASS | 1,260 forecasts, 899 monitoring rows, 8 inventory scenarios |',out)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--refit',action='store_true',help='Re-train CatBoost using the fixed pre-holdout configuration')
    run(parser.parse_args().refit)
