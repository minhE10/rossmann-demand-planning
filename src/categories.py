"""Illustrative two-category revenue allocation, with separate FEFO ledgers."""
import json
import pandas as pd
import numpy as np
from .common import PROCESSED, TABLES, table
from .forecast import panel, calibrate
from .inventory import replay, summarize, POLICIES

CATEGORIES = {'fresh': (1.3, 8), 'shelf': (.85, 45)}


def allocate(frame, category, base_share=.25):
    out = frame.copy()
    factor, life = CATEGORIES[category]
    fresh = base_share+.1*out.Promo
    share = fresh if category == 'fresh' else 1-fresh
    assert share.between(0,1,inclusive='neither').all()
    out['category'] = category
    out['share_sim'] = share
    out['Sales'] = out.Sales*share
    if 'forecast' in out:
        out['forecast'] *= share
    out['avg_unit_price_sim'] *= factor
    out['shelf_life_days_sim'] = life
    if 'initial_stock_units_sim' in out:
        initial = base_share if category == 'fresh' else 1-base_share
        out['initial_stock_units_sim'] *= initial/factor
    return out


def run():
    frame = panel()
    selected = json.loads((TABLES/'round2_selection.json').read_text())['model']
    cal = pd.read_parquet(PROCESSED/'round2_calibration.parquet')
    cal['forecast'] = cal[selected]
    weekly = pd.read_csv(TABLES/'round2_weekly.csv', parse_dates=['OriginDate','TargetDate'])
    results, orders, allocations = [], [], []
    for base in [.15,.25,.35]:
        layers = [allocate(weekly, category, base) for category in CATEGORIES]
        for col in ['Sales','forecast']:
            np.testing.assert_allclose(sum(g[col] for g in layers), weekly[col])
        for g in layers:
            category = g.category.iloc[0]
            daily = allocate(frame, category, base)
            _, ratios = calibrate(allocate(cal, category, base), 'forecast')
            if base == .25:
                allocations.append(g.drop(columns=['lower','upper']).assign(
                    units_sim=g.forecast/g.avg_unit_price_sim))
            for policy in POLICIES:
                ledger = replay(daily, g, ratios, policy)
                results.append(dict(base_share=base,category=category,policy=policy,**summarize(ledger)))
                if base == .25:
                    orders.append(ledger[ledger.review].assign(category=category,policy=policy))
    table(pd.concat(allocations, ignore_index=True), 'round2_categories.csv')
    table(pd.DataFrame(results), 'round2_category_costs.csv')
    table(pd.concat(orders,ignore_index=True), 'round2_category_orders.csv')


if __name__ == '__main__':
    run()
