"""Run the full CPU validation experiment and publish local replay artifacts."""
import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from .common import PROCESSED, TABLES, REPORTS, md_table, save_json, setup, table
from .forecast import (TRAIN_END, MODELS, VARIANTS, backtest, calibrate, intervals, score)
from .inventory import compare, summarize, SERVICE


def monitor(rows, reference):
    """Trailing 14 target dates, with independent checks separated by 14 days."""
    result = []
    for store, g in [('all', rows), *rows.groupby('Store')]:
        g = g.sort_values('TargetDate')
        err = g.forecast-g.Sales
        daily = pd.DataFrame(dict(abs_err=err.abs(), err=err, sales=g.Sales,
                                  percentage=err.abs()/g.Sales.where(g.Sales > 0),
                                  positive=g.Sales.gt(0), n=1))
        totals = daily.groupby(g.TargetDate).sum().rolling(14).sum().dropna()
        out = pd.DataFrame(index=totals.index)
        out['Store'] = str(store)
        out['WAPE_pct'] = 100*totals.abs_err/totals.sales.replace(0, np.nan)
        out['MAE'] = totals.abs_err/totals.n
        out['MAPE_pct'] = 100*totals.percentage/totals.positive.replace(0, np.nan)
        out['bias'] = totals.err/totals.n
        out['threshold_pct'] = 1.25*reference[str(store)]
        out['warning'] = out.WAPE_pct > out.threshold_pct
        out['investigate'] = out.warning & out.warning.shift(14, fill_value=False)
        result.append(out.reset_index())
    return pd.concat(result, ignore_index=True)


def plots(metrics, costs, monitoring, forecasts):
    fig, ax = plt.subplots(2, 2, figsize=(13, 8.5), layout='constrained')
    fig.suptitle('Rossmann    /    Validation     •     30 stores     •     May–June 2015',
                 x=.04, ha='left', fontsize=16, weight='bold')
    teal, navy, orange = '#007e76', '#203c58', '#d26b29'
    a, b, c, d = ax.flat
    a.barh(metrics.model, metrics.WAPE_pct, color=[teal]+[navy]*(len(metrics)-1))
    a.invert_yaxis()
    a.set_title('Forecast error   /   WAPE (%)')
    first = forecasts[forecasts.Store == forecasts.Store.min()].sort_values('TargetDate')
    b.fill_between(first.TargetDate, first.lower, first.upper, alpha=.16, color=teal)
    b.plot(first.TargetDate, first.Sales, color=navy, label='Observed')
    b.plot(first.TargetDate, first.forecast, color=teal, label='Forecast')
    b.set_title(f'Store {first.Store.iloc[0]}   /   Sales with nominal 90% band')
    b.tick_params(axis='x', labelrotation=25)
    b.legend(frameon=False, ncol=2, fontsize=8)
    c.bar(costs.policy, costs.holding_cost/1000, color=navy, label='Holding')
    c.bar(costs.policy, costs.lost_cost/1000, bottom=costs.holding_cost/1000, color=orange, label='Lost')
    c.bar(costs.policy, costs.waste_cost/1000, bottom=(costs.holding_cost+costs.lost_cost)/1000,
          color=teal, label='Waste')
    c.set_title('Simulated cost   /   thousands of cost units')
    c.legend(frameon=False, fontsize=8)
    network = monitoring[monitoring.Store.eq('all')]
    d.plot(network.TargetDate, network.WAPE_pct, color=teal, label='Network')
    d.plot(network.TargetDate, network.threshold_pct, color=orange, ls='--', label='Warning')
    d.set_title('14-day rolling WAPE (%)')
    d.tick_params(axis='x', labelrotation=25)
    d.legend(frameon=False, fontsize=8)
    for axis in ax.flat:
        axis.spines[['top', 'right']].set_visible(False)
        axis.grid(axis='y', alpha=.14)
    from .common import FIGURES
    fig.savefig(FIGURES / '05_validation.png', dpi=150)
    plt.close(fig)


def publish(frame, cal, val, models):
    origins = pd.date_range(TRAIN_END, periods=3, freq='14D')
    test = val[val.OriginDate.isin(origins)]
    assert len(test) == 1260 and not test.duplicated(['Store', 'TargetDate']).any()
    metrics = table(pd.DataFrame([score(test, k) for k in MODELS]).sort_values('MAE'),
                    'forecast_metrics.csv')
    winner = metrics.model.iloc[0]
    radius, ratios = calibrate(cal, winner)
    weekly = intervals(val, winner, radius)
    fixed = weekly[weekly.OriginDate.isin(origins)]
    opened = fixed[fixed.Open.eq(1)]
    breakdown = []
    for col in ['Store', 'Horizon', 'OriginDate', 'Promo', 'Open', 'holiday']:
        for value, g in fixed.groupby(col):
            breakdown.append(dict(group=col, value=value, coverage=g.covered.mean(),
                                  width=(g.upper-g.lower).mean(), **score(g, winner)))
    table(pd.DataFrame(breakdown), 'forecast_segments.csv')
    table(fixed[['Store','OriginDate','TargetDate','Horizon','Open','Promo','Sales',
                 *MODELS,'forecast','lower','upper','covered']], 'validation_predictions.csv')
    reference = {str(k): score(g, winner)['WAPE_pct'] for k, g in [('all', cal), *cal.groupby('Store')]}
    monitoring = table(monitor(fixed, reference), 'monitoring.csv')
    costs, ledger, policy = compare(frame, weekly, ratios)
    table(costs, 'inventory_scenarios.csv')
    table(ledger, 'inventory_ledger.csv')
    detail = pd.DataFrame([dict(policy=p, Store=s, **summarize(g))
                           for (p, s), g in ledger.groupby(['policy','Store'])])
    table(detail, 'inventory_stores.csv')
    fills = detail.pivot(index='Store', columns='policy', values='fill_rate')
    affected = int((fills[policy] < fills.trailing20-1e-9).sum())
    normal = costs[costs.scenario.eq('normal')]
    base = normal.iloc[0]
    best = normal[normal.policy.eq(policy)].iloc[0]
    decline = 100*(1-best.cost/base.cost)
    save_json(dict(model=winner, policy=policy, fill_target=SERVICE,
                   radius=radius.to_dict(), safety_ratios=ratios, reference=reference,
                   origins=sorted(weekly.OriginDate.dt.strftime('%Y-%m-%d').unique()),
                   stores=sorted(weekly.Store.unique().tolist())), TABLES/'validation_plan.json')
    # Frozen inference inputs contain no sales labels or simulated future outcomes.
    cols = list(dict.fromkeys(['Store','OriginDate','TargetDate','Horizon','Open',
                               'avg_unit_price_sim','lead_time_days_sim'] + VARIANTS.get(winner,[winner])))
    weekly[cols].to_parquet(PROCESSED/'replay_inputs.parquet', index=False)
    joblib.dump(models.get(winner), PROCESSED/'validation_model.joblib')
    plots(metrics, normal, monitoring, fixed)
    stress = costs[costs.policy.eq(policy)][['scenario','fill_rate','lost','expired','cost']]
    text = f"""# Validation • 30 stores • 9 May – 19 June 2015

![Forecast and inventory results](figures/05_validation.png)

## Forecast selection

{md_table(metrics)}

The lowest validation MAE selects **{winner}**. Three Friday origins, 14 days each, give 1,260 distinct store-days. Open, holiday and promotion schedules are assumed known. Closed days receive zero forecasts. MAPE excludes zero sales. Bias is predicted minus actual. [Detailed results](tables/forecast_segments.csv) include errors by store, horizon, origin and event.

The nominal 90% band covers **{opened.covered.mean():.2%}** of open days (mean width {(opened.upper-opened.lower).mean():,.1f}) and {fixed.covered.mean():.2%} of all days. Coverage is empirical. The last 24 training weeks include holiday volatility.

## Weekly replenishment

{md_table(normal[['policy','fill_rate','stockout_rate','lost','expired','mean_stock','cost']])}

Among policies meeting the {SERVICE:.0%} network fill target, select the lowest cost. If none qualify, maximize fill first. **{policy}** achieves {best.fill_rate:.2%} fill and {decline:.2f}% lower simulated cost than trailing20. Lost units change from {base.lost:,.1f} to {best.lost:,.1f}. Fill declines in {affected} stores. Closing inventory changes from {base.final_stock:,.0f} to {best.final_stock:,.0f} units. Final outstanding orders are {best.final_pending:,.0f} units for {policy}. No terminal salvage or backlog is charged.

### Sensitivity for {policy}

{md_table(stress)}

### Unannounced two-day delivery delay

{md_table(costs[costs.scenario.eq('late')][['policy','fill_rate','lost','expired','cost']])}

The exploratory q90_plus2 adds two days of trailing demand to q90 after observing delivery risk on validation. See [all {len(costs)} combinations](tables/inventory_scenarios.csv) and [store-level results](tables/inventory_stores.csv). Units and costs are synthetic. Savings are scenario differences on validation, not observed business outcomes.

## Monitoring

The 14-day network WAPE exceeds its {1.25*reference['all']:.2f}% warning level on {monitoring.query("Store == 'all'").warning.sum()} dates. {monitoring.query("Store != 'all' and investigate").Store.nunique()} stores trigger investigation. Compare two non-overlapping windows before considering retraining. Inspect data quality, store closures and promotions first. [Rolling metrics](tables/monitoring.csv).

[Method, assumptions and instructions](../CAPSTONE.md). Holdout remains reserved.
"""
    (REPORTS/'05_VALIDATION.md').write_text(text, encoding='utf-8')
    print(winner, policy, best.fill_rate, decline)


if __name__ == '__main__':
    setup()
    publish(*backtest())
