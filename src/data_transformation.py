"""Task 4: synthetic context, calendar/history features and safe 14-day supervision."""
from datetime import date
import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .common import (PROCESSED, REPORTS, TABLES, TRAIN_END, VAL_END, HORIZON,
                     SEED, DATE_LABEL, setup, table, md_table, save_json, save_figure)
from .synthetic import generate, write_dictionary, SYNTHETIC_DICTIONARY

HISTORY = ['history_last', 'history_lag_7', 'history_lag_14', 'history_lag_28',
           'history_mean_7', 'history_mean_28', 'history_std_28']
NUMERIC = ['Horizon', 'DayOfWeek', 'Month', 'DayOfMonth', 'WeekOfYear', 'Year',
           'IsWeekend', 'WeekdaySin', 'WeekdayCos', 'MonthSin', 'MonthCos', 'Open',
           'Promo', 'SchoolHoliday', 'Promo2', 'Promo2Active', 'CompetitionDistance',
           'CompetitionDistanceMissing', 'CompetitionOpeningUnknown',
           'CompetitionOpenMonths', 'CompetitionIsOpen', 'Promo2ElapsedWeeks',
           'Promo2NotApplicable', 'Promo2ScheduleUnknown',
           'avg_unit_price_sim', 'discount_depth_sim'] + HISTORY
CATEGORICAL = ['Store', 'StoreType', 'Assortment', 'StateHoliday']
FEATURES = NUMERIC + CATEGORICAL


def daily_features(panel):
    d = panel.sort_values(['Store', 'Date']).copy().reset_index(drop=True)
    d['Month'] = d.Date.dt.month
    d['DayOfMonth'] = d.Date.dt.day
    d['WeekOfYear'] = d.Date.dt.isocalendar().week.astype('int16')
    d['Year'] = d.Date.dt.year
    d['IsWeekend'] = d.DayOfWeek.ge(6).astype('int8')
    d['WeekdaySin'] = np.sin(2 * np.pi * (d.DayOfWeek - 1) / 7)
    d['WeekdayCos'] = np.cos(2 * np.pi * (d.DayOfWeek - 1) / 7)
    d['MonthSin'] = np.sin(2 * np.pi * (d.Month - 1) / 12)
    d['MonthCos'] = np.cos(2 * np.pi * (d.Month - 1) / 12)
    comp_start = pd.to_datetime(dict(year=d.CompetitionOpenSinceYear,
                                     month=d.CompetitionOpenSinceMonth, day=1), errors='coerce')
    months = (d.Date.dt.year - comp_start.dt.year) * 12 + d.Date.dt.month - comp_start.dt.month
    d['CompetitionOpenMonths'] = months.clip(lower=0)
    d['CompetitionIsOpen'] = d.Date.ge(comp_start).astype('int8')
    p2_start = []
    for row in d.itertuples():
        if row.Promo2 == 1 and pd.notna(row.Promo2SinceYear) and pd.notna(row.Promo2SinceWeek):
            p2_start.append(pd.Timestamp(date.fromisocalendar(int(row.Promo2SinceYear), int(row.Promo2SinceWeek), 1)))
        else:
            p2_start.append(pd.NaT)
    start = pd.Series(p2_start, index=d.index, dtype='datetime64[ns]')
    d['Promo2ElapsedWeeks'] = ((d.Date - start).dt.days / 7).clip(lower=0)
    d.loc[d.Promo2.eq(0), 'Promo2ElapsedWeeks'] = 0.0
    grouped = d.groupby('Store', sort=False).Sales
    # These columns are origin-side state after origin day closes, not target-day lag features.
    d['history_last'] = d.Sales
    for lag in [7, 14, 28]:
        d[f'history_lag_{lag}'] = grouped.shift(lag)
    d['history_mean_7'] = grouped.transform(lambda s: s.rolling(7, min_periods=7).mean())
    d['history_mean_28'] = grouped.transform(lambda s: s.rolling(28, min_periods=28).mean())
    d['history_std_28'] = grouped.transform(lambda s: s.rolling(28, min_periods=28).std())
    return d


def make_direct(daily):
    origins = daily[['Store', 'Date'] + HISTORY].dropna(subset=HISTORY).rename(columns={'Date': 'OriginDate'})
    target_cols = [c for c in FEATURES if c not in HISTORY and c != 'Horizon']
    lookup = daily[['Date', 'Sales', 'TargetAvailable'] + target_cols].rename(columns={'Date': 'TargetDate'})
    end = daily.Date.max()
    blocks = []
    for horizon in range(1, HORIZON + 1):
        left = origins.copy()
        left['Horizon'] = horizon
        left['TargetDate'] = left.OriginDate + pd.Timedelta(days=horizon)
        block = left.merge(lookup, on=['Store', 'TargetDate'], validate='many_to_one')
        train_mask = block.OriginDate.le(TRAIN_END - pd.Timedelta(days=HORIZON))
        val_mask = (block.OriginDate.ge(TRAIN_END) &
                    block.OriginDate.le(VAL_END - pd.Timedelta(days=HORIZON)))
        holdout_mask = (block.OriginDate.ge(VAL_END) &
                        block.OriginDate.le(end - pd.Timedelta(days=HORIZON)))
        block['Split'] = np.select([train_mask, val_mask, holdout_mask],
                                   ['train', 'validation', 'holdout'], default='excluded')
        block = block.loc[block.Split.ne('excluded') & block.TargetAvailable & block.Sales.notna()].copy()
        block['SalesLog1p'] = np.log1p(block.Sales)
        blocks.append(block.drop(columns='TargetAvailable'))
    direct = pd.concat(blocks, ignore_index=True).sort_values(['Split', 'OriginDate', 'Store', 'Horizon']).reset_index(drop=True)
    assert direct.TargetDate.gt(direct.OriginDate).all()
    assert ((direct.TargetDate - direct.OriginDate).dt.days == direct.Horizon).all()
    assert not direct.duplicated(['Store', 'OriginDate', 'Horizon']).any()
    return direct


def feature_frame(direct):
    result = direct[FEATURES].copy()
    for col in CATEGORICAL:
        result[col] = result[col].astype(str)
    for col in NUMERIC:
        result[col] = pd.to_numeric(result[col], errors='raise').astype(float)
    return result


def verify(daily, direct, original_panel):
    checks = []
    def check(name, valid, detail):
        checks.append({'check': name, 'passed': bool(valid), 'detail': detail})
        if not valid:
            raise AssertionError(f'{name}: {detail}')
    check('synthetic_dictionary_complete',
          {c for c in daily if c.endswith('_sim') or c == 'demand_units_proxy'} == {r[0] for r in SYNTHETIC_DICTIONARY},
          'Every synthetic column has type, unit, range and generation logic')
    check('sales_preserved_in_prototype',
          np.array_equal(daily.Sales.to_numpy(), original_panel.sort_values(['Store', 'Date']).Sales.to_numpy(), equal_nan=True),
          'No synthetic modification of Rossmann Sales')
    check('positive_prices', daily.avg_unit_price_sim.gt(0).all(), 'Price cannot be zero/negative')
    check('lead_time_range', daily.lead_time_days_sim.between(2, 7).all(), '2-7 calendar days')
    check('discount_range', daily.discount_depth_sim.between(0, .25).all(), '0-25% scenario cap')
    nonnegative = ['stock_carry_units_sim', 'received_units_sim', 'expired_units_sim',
                   'stock_on_hand_units_sim', 'stock_end_units_sim', 'on_order_units_sim',
                   'order_qty_units_sim', 'served_units_sim', 'lost_sales_units_sim']
    check('nonnegative_inventory', (daily[nonnegative].dropna() >= -1e-8).all().all(), 'All simulated quantities nonnegative')
    observed = daily.served_units_sim.notna()
    balance = (daily.stock_carry_units_sim + daily.received_units_sim - daily.expired_units_sim - daily.served_units_sim)
    check('inventory_mass_balance', np.allclose(balance[observed], daily.loc[observed, 'stock_end_units_sim'], atol=1e-7),
          'Carry + receipts - expiry - served = end stock, every observed day')
    check('demand_decomposition', np.allclose(daily.loc[observed, 'demand_units_proxy'],
          (daily.served_units_sim + daily.lost_sales_units_sim)[observed], atol=1e-7),
          'Served + lost scenario demand = demand proxy')
    train = direct.loc[direct.Split == 'train']
    val = direct.loc[direct.Split == 'validation']
    hold = direct.loc[direct.Split == 'holdout']
    check('chronological_target_partitions', train.TargetDate.max() < val.TargetDate.min() and val.TargetDate.max() < hold.TargetDate.min(),
          'Train/validation/holdout target date ranges disjoint')
    check('complete_14_day_windows', direct.groupby(['Store', 'OriginDate']).Horizon.nunique().eq(HORIZON).all(),
          'Every origin has 14 targets; partial windows excluded')
    check('feature_allowlist', not set(FEATURES) & {'Sales', 'SalesLog1p', 'Customers', 'demand_units_proxy',
          'OpenZeroSalesWarning', 'stockout_flag_sim', 'served_units_sim', 'lost_sales_units_sim'},
          'Same-day outcomes are not predictors')
    # Future-perturbation audit: radically change later targets; earlier states must be identical.
    store = int(original_panel.Store.min())
    base = original_panel.loc[original_panel.Store == store].copy()
    changed = base.copy()
    changed.loc[changed.Date > TRAIN_END, 'Sales'] += 1_000_000
    a = daily_features(generate(base))
    b = daily_features(generate(changed))
    past = a.Date.le(TRAIN_END)
    cols = HISTORY + [r[0] for r in SYNTHETIC_DICTIONARY]
    check('future_perturbation_invariance', np.allclose(a.loc[past, cols].to_numpy(dtype=float),
          b.loc[past, cols].to_numpy(dtype=float), equal_nan=True),
          f'Add 1,000,000 to Sales after {TRAIN_END.date()}: prior history/inventory unchanged')
    # Reproducibility and prefix audit checks initialization did not use future average demand.
    prefix = base.loc[base.Date <= TRAIN_END]
    short = daily_features(generate(prefix))
    check('prefix_invariance', np.allclose(a.loc[past, cols].to_numpy(dtype=float),
          short[cols].to_numpy(dtype=float), equal_nan=True), 'Truncate future records: all earlier synthetic states identical')
    check('synthetic_reproducible', np.allclose(a[cols].to_numpy(dtype=float),
          daily_features(generate(base))[cols].to_numpy(dtype=float), equal_nan=True), 'Repeat same seed and inputs: identical outputs')
    # Audit origin-side lag against independently indexed raw source dates.
    sample = direct.sample(n=min(1000, len(direct)), random_state=SEED)
    source = original_panel.set_index(['Store', 'Date']).Sales
    for lag, col in [(0, 'history_last'), (7, 'history_lag_7'), (14, 'history_lag_14'), (28, 'history_lag_28')]:
        index = pd.MultiIndex.from_arrays([sample.Store, sample.OriginDate - pd.Timedelta(days=lag)])
        expected = source.reindex(index).to_numpy()
        check(f'lag_source_date_{lag}', np.allclose(expected, sample[col].to_numpy(), equal_nan=True),
              'Independent keyed lookup; source date <= origin < target date')
    return table(pd.DataFrame(checks), 'validation_checks.csv')


def run():
    setup()
    original = pd.read_parquet(PROCESSED / 'prototype_clean.parquet')
    daily = daily_features(generate(original))
    direct = make_direct(daily)
    checks = verify(daily, direct, original)
    numeric = Pipeline([('imputer', SimpleImputer(strategy='median', add_indicator=True, keep_empty_features=True)),
                        ('scaler', StandardScaler())])
    preprocessing = ColumnTransformer([
        ('numeric', numeric, NUMERIC),
        ('categorical', OneHotEncoder(handle_unknown='ignore', sparse_output=False), CATEGORICAL)
    ], remainder='drop', sparse_threshold=0)
    fit_mask = direct.Split.eq('train')
    preprocessing.fit(feature_frame(direct.loc[fit_mask]))
    names = preprocessing.get_feature_names_out().tolist()
    split_rows = []
    for split in ['train', 'validation', 'holdout']:
        subset = direct.loc[direct.Split == split].reset_index(drop=True)
        matrix = preprocessing.transform(feature_frame(subset)).astype('float32')
        if not np.isfinite(matrix).all():
            raise AssertionError('Encoded features must all be finite')
        # Persist explicit metadata and labels separately from the named predictor columns.
        output = pd.concat([subset[['Store', 'OriginDate', 'TargetDate', 'Horizon', 'Sales', 'SalesLog1p']],
                            pd.DataFrame(matrix, columns=names)], axis=1)
        output.to_parquet(PROCESSED / f'model_{split}.parquet', index=False)
        split_rows.append({'split': split, 'rows': len(subset), 'origins': subset.OriginDate.nunique(),
                           'stores': subset.Store.nunique(), 'features': len(names),
                           'target_start': subset.TargetDate.min().date(),
                           'target_end': subset.TargetDate.max().date()})
    split_summary = table(pd.DataFrame(split_rows), 'transformation_splits.csv')
    daily.to_parquet(PROCESSED / 'prototype_transformed.parquet', index=False)
    direct.to_parquet(PROCESSED / 'direct_features.parquet', index=False)
    joblib.dump(preprocessing, PROCESSED / 'preprocessor.joblib')
    manifest = {'numeric': NUMERIC, 'categorical': CATEGORICAL, 'encoded_feature_names': names,
                'label': 'Sales', 'alternative_label': 'SalesLog1p',
                'fit_target_date_max': str(direct.loc[fit_mask, 'TargetDate'].max().date()),
                'history_available_at': 'end of OriginDate',
                'known_future_assumption': ['calendar', 'Open schedule', 'Promo schedule',
                                            'Promo2 schedule', 'advertised synthetic prices'],
                'excluded_same_day_outcomes': ['Customers', 'demand_units_proxy',
                                               'OpenZeroSalesWarning', 'inventory outcomes', 'temperature_sim']}
    save_json(manifest, TABLES / 'feature_manifest.json')
    imputer = preprocessing.named_transformers_['numeric'].named_steps['imputer']
    scaler = preprocessing.named_transformers_['numeric'].named_steps['scaler']
    save_json({'train_only_fit': True, 'fit_rows': int(fit_mask.sum()),
               'fit_target_max': str(TRAIN_END.date()), 'numeric_columns': NUMERIC,
               'median_statistics': imputer.statistics_.tolist(),
               'scaled_feature_names': imputer.get_feature_names_out(NUMERIC).tolist(),
               'scaler_mean': scaler.mean_.tolist(), 'scaler_scale': scaler.scale_.tolist()},
              TABLES / 'preprocessing_fit.json')
    schema = pd.DataFrame([{'column': c, 'dtype': str(daily[c].dtype),
                            'role': 'synthetic' if c.endswith('_sim') else
                                    ('target-derived proxy, not predictor' if c == 'demand_units_proxy' else
                                     'origin-side history' if c in HISTORY else 'raw/cleaned/engineered'),
                            'direct_predictor': c in FEATURES}
                           for c in daily.columns])
    table(schema, 'transformation_schema.csv')
    write_dictionary(names)
    context_statistics = table(daily[[r[0] for r in SYNTHETIC_DICTIONARY]].describe().T.reset_index().rename(
        columns={'index': 'column'}), 'synthetic_descriptive_statistics.csv')
    store_context = daily.groupby('Store').first()[['lead_time_days_sim', 'perishable_flag_sim', 'base_unit_price_sim']]
    lead_distribution = table(store_context.groupby('lead_time_days_sim').size().reset_index(name='stores'),
                              'synthetic_lead_time_distribution.csv')
    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    axes[0].hist(daily.avg_unit_price_sim, bins=35, color='#2c7fb8')
    axes[0].set(title='Simulated average price', xlabel='Money / equivalent unit', ylabel='Rows')
    axes[1].bar(lead_distribution.lead_time_days_sim, lead_distribution.stores, color='#41ab5d')
    axes[1].set(title='Supplier scenario', xlabel='Lead time (calendar days)', ylabel='Stores')
    view_temp = daily.loc[daily.Store == daily.Store.min()].iloc[:365]
    axes[2].plot(view_temp.Date, view_temp.temperature_sim, lw=.8)
    axes[2].set(title='Synthetic seasonal weather', ylabel='Temperature (C)')
    axes[2].tick_params(axis='x', rotation=45)
    save_figure('04_synthetic_context.png')
    first_store = int(daily.Store.min())
    view = daily.loc[daily.Store == first_store].iloc[:120]
    fig, axes = plt.subplots(2, 1, figsize=(12, 7), sharex=True)
    axes[0].plot(view.Date, view.demand_units_proxy, label='Observed Sales / simulated price')
    axes[0].plot(view.Date, view.stock_on_hand_units_sim, label='Simulated stock available')
    axes[0].legend()
    axes[0].set(title=f'Store {first_store}: inventory scenario, first 120 days', ylabel='Equivalent units')
    axes[1].bar(view.Date, view.order_qty_units_sim, label='Orders', color='#2c7fb8')
    axes[1].bar(view.Date, view.lost_sales_units_sim, label='Lost demand (scenario)', color='#e34a33')
    axes[1].bar(view.Date, view.expired_units_sim, label='Expired (scenario)', color='#fdbb84')
    axes[1].legend()
    axes[1].set(xlabel='Date', ylabel='Equivalent units')
    save_figure('04_inventory_scenario.png')
    summary = {'prototype_rows': len(daily), 'direct_supervised_rows': len(direct),
               'encoded_features': len(names), 'checks_passed': int(checks.passed.sum()),
               'checks_total': len(checks), 'seed': SEED,
               'synthetic_columns': len(SYNTHETIC_DICTIONARY), 'horizon': HORIZON}
    save_json(summary, TABLES / 'transformation_summary.json')
    report = f'''# Task 4 — Data Transformation

Date: {DATE_LABEL} (DD/MM/YYYY). Code: `src/data_transformation.py`, `src/synthetic.py`; notebook: `notebooks/04_data_transformation.ipynb`.

## Scope and objective

Transform the **{len(daily):,}**-row panel of 30 stores into synthetic supply-chain context, calendar/history features, and a direct 14-day forecasting dataset. Observed Sales remains the primary target. Equivalent units are Sales divided by simulated average price, not actual product quantities. The horizon, prototype scope, and synthetic configuration are implementation choices that can be adjusted in code.

## Synthetic context and simulation logic

Generate **{len(SYNTHETIC_DICTIONARY)-1}** `_sim` columns and demand_units_proxy with RNG seed {SEED}, independently by Store. Prices have mild ±2% seasonality; discounts follow observed Promo and Promo2Active derived from ISO-week start dates and recurring months. Historical Sales is unchanged, and prices are not inferred from same-day Sales.

Lead times are 2–7 days, review occurs every 7 days, and initial stock is 1,500–2,500 equivalent units, independent of future demand. On review days, orders replenish inventory position toward trailing mean demand × (lead time + 7) × 1.2. The 20% buffer is an illustrative baseline, not an optimized policy or safety stock derived from prediction intervals. Track outstanding orders and lot expiry using FEFO. Missing demand stays unknown rather than being recorded as zero served units.

Temperature combines seasonality and noise; weather_sensitivity is assumed and does not alter observed Sales. Both fields, inventory states, and simulated outcomes are excluded from Sales predictors to avoid unsupported relationships and leakage.

![Synthetic context](figures/04_synthetic_context.png)

Additional synthetic-context EDA: average prices range from **{daily.avg_unit_price_sim.min():.2f}** to **{daily.avg_unit_price_sim.max():.2f}** monetary units per equivalent unit; **{int(store_context.perishable_flag_sim.sum())}/30** inventory pools are marked perishable. Store-level lead-time distributions and full descriptive statistics are saved in `synthetic_lead_time_distribution.csv` and `synthetic_descriptive_statistics.csv`. These distributions reflect simulation settings, not findings about Rossmann suppliers or weather.

![Inventory scenario](figures/04_inventory_scenario.png)

Full data dictionary: [DATA_DICTIONARY.md](DATA_DICTIONARY.md), with CSV `tables/synthetic_data_dictionary.csv`. Scenario quantities, costs, and service levels do not demonstrate real-world performance at Rossmann.

## Calendar, competition, and promotion schedules

Create weekday, month, day-of-month, ISO week, year, weekend, and weekly/monthly sine/cosine features. Compute competitor opening duration as of the target date rather than assuming the competitor was open throughout history. Derive Promo2Active from the ISO-week start and months in PromoInterval. Nonparticipants have elapsed weeks=0; unknown schedules retain NaN with indicators.

## Historical features and leakage prevention

OriginDate is the end of a day whose Sales is already known. history_last uses origin-day Sales; history_lag_7/14/28 use origin minus 7/14/28 days. The 7/28-day rolling means and 28-day standard deviation use only observations through origin. History features remain fixed across all 14 targets at origin + Horizon.

For example, forecasts for 9–22 May from an 8 May origin use Sales only through 8 May. Actual Sales on 9 May cannot become a lag for the 10 May forecast within that window. Target-day Open/Promo and prices rely on **assumed known schedules**; deployment must provide schedules or explicit scenarios.

## Chronological splits and preprocessing

{md_table(split_summary)}

Training targets end on 8 May 2015; validation covers 9 May–19 June, and holdout covers 20 June–31 July. Retain only origins with all 14 targets inside one partition. Consecutive training/rolling-origin windows overlap; later evaluation should report results by horizon and should not treat predictions as independent observations. Three origins spaced 14 days apart per evaluation partition support non-overlapping backtests.

Fit the median imputer, StandardScaler, and OneHotEncoder on **train only**, then transform validation/holdout with the fitted object. There are {len(NUMERIC)} numeric and {len(CATEGORICAL)} categorical predictors, producing **{len(names)} encoded features**. Unknown categories use handle_unknown='ignore' and should be monitored in deployment. Sales is not scaled; SalesLog1p is an alternative target for later modeling, not a feature.

Exclude same-day Customers, the Sales/price proxy, zero-sales warnings, and simulated outcomes from predictors. The full-calendar analysis table contains same-day history_last and must not be used directly as model input. Use `direct_features.parquet` or `model_*.parquet` with explicit OriginDate/TargetDate alignment.

## Validation

**{int(checks.passed.sum())}/{len(checks)} checks passed.**

{md_table(checks, 40)}

Adding 1,000,000 to Sales after the cutoff leaves prior history and inventory states unchanged. Truncating future records confirms that initialization and RNG do not depend on future data. Independent keyed lookups verify source dates for origin-minus-7/14/28 lags, without skipping missing calendar days.

## Outputs

- `prototype_transformed.parquet`: panel, synthetic context, and calendar/history features for analysis, not direct model input.
- `direct_features.parquet`: Store–OriginDate–Horizon supervision with labels at TargetDate.
- `model_train.parquet`, `model_validation.parquet`, `model_holdout.parquet`: encoded predictors plus metadata/labels. Select predictors using encoded_feature_names in the manifest, not every column.
- `preprocessor.joblib`: train-fitted preprocessing; load only trusted project artifacts.
- Feature manifest, schema, fit parameters, split summary, and validation checks in `reports/tables/`.
- Forecasting, deployment, and monitoring are not yet implemented. Synthetic scenarios do not replace actual inventory data.
'''
    (REPORTS / '04_DATA_TRANSFORMATION.md').write_text(report, encoding='utf-8')
    print('Transformation completed:', summary)
    return summary


if __name__ == '__main__':
    run()
