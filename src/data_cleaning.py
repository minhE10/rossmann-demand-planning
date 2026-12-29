"""Task 3: non-destructive cleaning with explicit before/after evidence."""
import numpy as np
import pandas as pd
from .common import (read_raw, select_stores, schema_checks, table, md_table,
                     PROCESSED, REPORTS, TABLES, TRAIN_END, save_json, DATE_LABEL)


def _deduplicate(frame, keys):
    result = frame.drop_duplicates().copy()
    if result.duplicated(keys).any():
        raise ValueError(f'Conflicting duplicate keys {keys}: manual resolution required')
    return result


def run():
    train, stores, test = read_raw()
    raw_lengths = {'train': len(train), 'store': len(stores), 'test': len(test)}
    raw_sales = train[['Store', 'Date', 'Sales']].sort_values(['Store', 'Date']).reset_index(drop=True)
    before_store_missing = int(stores.CompetitionDistance.isna().sum())
    before_open_missing = int(test.Open.isna().sum())
    train = _deduplicate(train, ['Store', 'Date'])
    stores = _deduplicate(stores, ['Store'])
    test = _deduplicate(test, ['Store', 'Date'])
    checks = schema_checks(train, stores, test)
    permitted = {'train_weekday_mismatch', 'test_weekday_mismatch', 'open_zero_sales',
                 'closed_positive_sales'}
    fatal = checks.loc[(checks.violations > 0) & ~checks.check.isin(permitted)]
    if len(fatal):
        raise ValueError('Unexpected schema issue:\n' + fatal.to_string(index=False))
    for frame in [train, test]:
        frame['DayOfWeekOriginal'] = frame.DayOfWeek
        frame['DayOfWeek'] = (frame.Date.dt.dayofweek + 1).astype('int8')
        frame['StateHoliday'] = frame.StateHoliday.str.strip().str.lower()
        frame['IsObserved'] = True

    stores['CompetitionDistanceMissing'] = stores.CompetitionDistance.isna()
    fitting_stores = train.loc[train.Date <= TRAIN_END, 'Store'].unique()
    reference = stores.loc[stores.Store.isin(fitting_stores)]
    medians = reference.groupby('StoreType').CompetitionDistance.median()
    global_median = float(reference.CompetitionDistance.median())
    stores['CompetitionDistance'] = stores.CompetitionDistance.fillna(
        stores.StoreType.map(medians)).fillna(global_median)
    stores['CompetitionOpeningUnknown'] = stores[['CompetitionOpenSinceMonth', 'CompetitionOpenSinceYear']].isna().any(axis=1)
    stores['Promo2NotApplicable'] = stores.Promo2.eq(0)
    stores['Promo2ScheduleUnknown'] = stores.Promo2.eq(1) & stores[
        ['Promo2SinceWeek', 'Promo2SinceYear', 'PromoInterval']].isna().any(axis=1)
    # Do not invent start dates. Missing event dates stay missing until feature construction.

    test['OpenImputed'] = test.Open.isna()
    test['OpenImputationSource'] = 'observed'
    test['OpenImputationConfidence'] = 1.0
    history = train.loc[train.Date <= TRAIN_END]
    keys = ['Store', 'DayOfWeek', 'StateHoliday']
    schedule = history.groupby(keys).Open.agg(['mean', 'count'])
    fallback = history.groupby(['Store', 'DayOfWeek']).Open.agg(['mean', 'count'])
    audit = []
    for idx, row in test.loc[test.Open.isna()].iterrows():
        key = (row.Store, row.DayOfWeek, row.StateHoliday)
        if key in schedule.index:
            record, source = schedule.loc[key], 'train_store_weekday_holiday_mode'
        elif (row.Store, row.DayOfWeek) in fallback.index:
            record, source = fallback.loc[(row.Store, row.DayOfWeek)], 'train_store_weekday_mode'
        else:
            record = pd.Series({'mean': history.Open.mean(), 'count': len(history)})
            source = 'train_global_mode'
        imputed = int(record['mean'] >= .5)
        confidence = float(max(record['mean'], 1 - record['mean']))
        test.loc[idx, 'Open'] = imputed
        test.loc[idx, 'OpenImputationSource'] = source
        test.loc[idx, 'OpenImputationConfidence'] = confidence
        audit.append({'Id': int(row.Id), 'Store': int(row.Store), 'Date': row.Date,
                      'Open_imputed': imputed, 'source': source,
                      'support_rows': int(record['count']), 'empirical_majority_fraction': confidence})
    table(pd.DataFrame(audit), 'cleaning_open_imputation.csv')
    test['Open'] = test.Open.astype('int8')
    train['OpenZeroSalesWarning'] = train.Open.eq(1) & train.Sales.eq(0)
    train['ClosedPositiveSalesWarning'] = train.Open.eq(0) & train.Sales.gt(0)
    train['TargetAvailable'] = train.Sales.notna()
    train = train.sort_values(['Store', 'Date']).reset_index(drop=True)
    test = test.sort_values(['Store', 'Date']).reset_index(drop=True)
    merged_train = train.merge(stores, on='Store', how='left', validate='many_to_one')
    merged_test = test.merge(stores, on='Store', how='left', validate='many_to_one')
    assert len(merged_train) == len(train) and len(merged_test) == len(test)
    assert merged_train.StoreType.notna().all() and merged_test.StoreType.notna().all()
    assert raw_sales.equals(train[['Store', 'Date', 'Sales']])

    selected = select_stores(train, stores)
    table(selected, 'selected_stores.csv')
    subset = train.loc[train.Store.isin(selected.Store)].copy()
    calendar = pd.date_range(train.Date.min(), train.Date.max(), freq='D')
    index = pd.MultiIndex.from_product([selected.Store, calendar], names=['Store', 'Date'])
    panel = subset.set_index(['Store', 'Date']).reindex(index).reset_index()
    added = int(panel.IsObserved.isna().sum())
    panel['IsObserved'] = panel.IsObserved.fillna(False).astype(bool)
    panel['TargetAvailable'] = panel.Sales.notna()
    panel['DayOfWeek'] = (panel.Date.dt.dayofweek + 1).astype('int8')
    panel = panel.merge(stores, on='Store', how='left', validate='many_to_one')
    # Missing calendar entries retain unknown Open/Promo/Sales; no fake zero targets.
    merged_train.to_parquet(PROCESSED / 'train_clean.parquet', index=False)
    merged_test.to_parquet(PROCESSED / 'kaggle_test_clean.parquet', index=False)
    stores.to_parquet(PROCESSED / 'store_clean.parquet', index=False)
    panel.to_parquet(PROCESSED / 'prototype_clean.parquet', index=False)
    effects = pd.DataFrame([
        ['train rows', raw_lengths['train'], len(train), 'Retain closed days and outliers'],
        ['train missing Sales', int(raw_sales.Sales.isna().sum()), int(train.Sales.isna().sum()), 'Do not impute labels'],
        ['store missing CompetitionDistance', before_store_missing, int(stores.CompetitionDistance.isna().sum()), 'Median by StoreType with missing indicator'],
        ['test missing Open', before_open_missing, int(test.Open.isna().sum()), 'Training Store–weekday–holiday mode with provenance'],
        ['train open with zero Sales', int(train.OpenZeroSalesWarning.sum()), int(train.OpenZeroSalesWarning.sum()), 'Retain and flag for review'],
        ['prototype rows', len(subset), len(panel), 'Reindex calendar; do not invent labels for missing dates'],
    ], columns=['item', 'before', 'after', 'decision'])
    table(effects, 'cleaning_before_after.csv')
    summary = {'clean_train_rows': len(train), 'clean_test_rows': len(test),
               'prototype_rows': len(panel), 'prototype_added_calendar_rows': added,
               'distance_imputed_stores': before_store_missing, 'test_open_imputed': before_open_missing,
               'sales_preserved_exactly': True, 'global_distance_median': global_median,
               'type_distance_medians': medians.to_dict(),
               'fit_reference_end': str(TRAIN_END.date())}
    save_json(summary, TABLES / 'cleaning_summary.json')
    report = f'''# Task 3 — Data Cleaning

Date: {DATE_LABEL} (DD/MM/YYYY). Code: `src/data_cleaning.py`; notebook: `notebooks/03_data_cleaning.ipynb`.

## Objective and principles

Prepare consistent data for time-series analysis while preserving observed Sales labels. Raw ZIP/CSV files remain unchanged. The pipeline stops on conflicting duplicate keys, negative labels, invalid dates, or invalid foreign keys rather than choosing values without evidence.

## Before-and-after evidence

{md_table(effects)}

All **{len(train):,}** Sales labels are matched by Store–Date and preserved exactly. Closed-day zeros remain in the data, and promotional spikes are not clipped solely because turnover is high.

## Cleaning decisions

- Parse Date and normalize StateHoliday to strings 0/a/b/c. Recompute DayOfWeek from Date and retain DayOfWeekOriginal.
- Remove exact duplicates only; check conflicting keys and many-to-one joins. The current data requires no duplicate removal.
- Impute {before_store_missing} CompetitionDistance values using StoreType medians from metadata for training-period stores, with global median **{global_median:,.1f}** as fallback. Retain CompetitionDistanceMissing to distinguish imputed values.
- Keep unknown competitor opening dates and non-applicable Promo2 schedules when Promo2=0. Add CompetitionOpeningUnknown, Promo2NotApplicable, and Promo2ScheduleUnknown; do not invent event dates.
- Retain {int(train.OpenZeroSalesWarning.sum())} open-day zero-sales rows with OpenZeroSalesWarning. They are not confirmed stockouts, and the warning is excluded from same-day predictors.
- Impute {before_open_missing} test Open values using the Store–weekday–StateHoliday mode through {TRAIN_END.date()}, falling back to Store–weekday and then the global mode. Record provenance, supporting rows, and the empirical majority fraction; this fraction is not a calibrated probability.

{md_table(pd.DataFrame(audit), 15)}

## Calendar and prototype

Select 30 stores with complete training coverage using seeded stratified sampling. The full-calendar prototype contains **{len(panel):,}** rows, including **{added}** added rows for missing dates. Unobserved Sales/Open/Promo are not set to zero; TargetAvailable=False and IsObserved=False identify unobserved records. Subsequent lags use calendar days, not offsets across missing rows.

Full-train gaps remain documented in the coverage report without fabricated labels. The 30-store prototype is the scope for synthetic generation and transformation in this assignment.

## Validation and outputs

- Compare Sales before/after using DataFrame.equals on sorted keys.
- Verify that joins preserve row counts and match every store to metadata.
- `data/processed/train_clean.parquet`: full train, metadata, and quality flags.
- `data/processed/kaggle_test_clean.parquet`: normalized test data with imputed Open.
- `data/processed/store_clean.parquet`: metadata and indicators.
- `data/processed/prototype_clean.parquet`: full-calendar panel of 30 stores.
- Before/after tables, imputation audit, and summary in `reports/tables/cleaning_*`.

Rossmann provides no actual inventory or stockout records. Cleaning therefore does not infer lost demand from Sales=0. These limitations are retained in the data dictionary and transformation report.
'''
    (REPORTS / '03_DATA_CLEANING.md').write_text(report, encoding='utf-8')
    print('Cleaning completed:', summary)
    return summary


if __name__ == '__main__':
    run()
