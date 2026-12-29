"""Task 2: completeness, uniqueness, validity, consistency and date coverage."""
import pandas as pd
import matplotlib.pyplot as plt
from .common import (read_raw, schema_checks, table, md_table, save_json,
                     REPORTS, TABLES, DATE_LABEL, save_figure)


def run():
    train, stores, test = read_raw()
    frames = {'train': train, 'store': stores, 'test': test}
    profiles = []
    missing = []
    for name, frame in frames.items():
        profiles.append({'file': name, 'rows': len(frame), 'columns': len(frame.columns),
                         'exact_duplicate_rows': int(frame.duplicated().sum())})
        for col in frame.columns:
            missing.append({'file': name, 'column': col, 'dtype': str(frame[col].dtype),
                            'missing': int(frame[col].isna().sum()),
                            'missing_pct': frame[col].isna().mean() * 100,
                            'unique_nonmissing': int(frame[col].nunique())})
    profiles = table(pd.DataFrame(profiles), 'quality_file_profiles.csv')
    missing = table(pd.DataFrame(missing), 'quality_column_profiles.csv')
    checks = schema_checks(train, stores, test)
    checks['severity'] = checks.check.map(lambda name: 'warning' if name in
                                         ['open_zero_sales', 'closed_positive_sales'] else 'error_if_present')
    table(checks, 'quality_checks.csv')

    start, end = train.Date.min(), train.Date.max()
    calendar = pd.date_range(start, end, freq='D')
    coverage = train.groupby('Store').agg(observed_days=('Date', 'nunique'),
                                         first_date=('Date', 'min'), last_date=('Date', 'max'))
    coverage['expected_global_days'] = len(calendar)
    coverage['unobserved_days'] = len(calendar) - coverage.observed_days
    coverage['coverage_pct'] = coverage.observed_days / len(calendar) * 100
    coverage = table(coverage.reset_index(), 'quality_store_coverage.csv')
    gaps = []
    for store, group in train.groupby('Store', sort=True):
        absent = calendar.difference(pd.DatetimeIndex(group.Date.unique()))
        if len(absent):
            segment = pd.Series(absent)
            ids = segment.diff().dt.days.ne(1).cumsum()
            for _, interval in segment.groupby(ids):
                gaps.append({'Store': int(store), 'gap_start': interval.min(),
                             'gap_end': interval.max(), 'days': len(interval)})
    gaps = table(pd.DataFrame(gaps, columns=['Store', 'gap_start', 'gap_end', 'days']),
                 'quality_missing_date_intervals.csv')
    day_counts = train.groupby('Date').Store.nunique()
    fig, ax = plt.subplots(figsize=(11, 4))
    ax.plot(day_counts.index, day_counts.values)
    ax.set(title='Raw train: observed stores per day', xlabel='Date', ylabel='Observed stores')
    save_figure('02_date_coverage.png')
    promo2_missing = table(stores.groupby('Promo2').agg(
        stores=('Store', 'size'), missing_start_week=('Promo2SinceWeek', lambda x: x.isna().sum()),
        missing_start_year=('Promo2SinceYear', lambda x: x.isna().sum()),
        missing_interval=('PromoInterval', lambda x: x.isna().sum())
    ).reset_index(), 'quality_promo2_missing_context.csv')
    missing_test_open = table(test.loc[test.Open.isna()], 'quality_test_missing_open.csv')
    summary = {'train_rows': len(train), 'test_rows': len(test), 'stores': len(stores),
               'missing_store_date_pairs': int(coverage.unobserved_days.sum()),
               'stores_with_missing_dates': int((coverage.unobserved_days > 0).sum()),
               'missing_intervals': len(gaps), 'test_open_missing': int(test.Open.isna().sum()),
               'zero_sales_open': int(((train.Sales == 0) & (train.Open == 1)).sum()),
               'zero_sales_closed': int(((train.Sales == 0) & (train.Open == 0)).sum()),
               'train_duplicate_keys': int(train.duplicated(['Store', 'Date']).sum()),
               'test_duplicate_keys': int(test.duplicated(['Store', 'Date']).sum()),
               'store_duplicate_keys': int(stores.duplicated('Store').sum()),
               'minimum_observed_stores_per_day': int(day_counts.min())}
    save_json(summary, TABLES / 'quality_summary.json')
    report = f'''# Task 2 — Data Quality Assessment

Date: {DATE_LABEL} (DD/MM/YYYY). Code: `src/data_quality.py`; notebook: `notebooks/02_data_quality.ipynb`.

## Scope and method

Assess all raw train, store, and test records for completeness, uniqueness, validity, consistency, referential integrity, and temporal coverage. Raw data remains unchanged. Structural and label-quality checks do not use holdout performance to select a model. Kaggle test has no Sales labels for local accuracy evaluation.

{md_table(profiles)}

## Missing values and missing dates

{md_table(missing.loc[missing.missing > 0])}

Train has no null cells, but **{summary['missing_store_date_pairs']:,}** Store–Date pairs are unobserved across **{summary['stores_with_missing_dates']}** stores within the common calendar {start.date()}–{end.date()}. This calendar assumes observation throughout the period. Gaps may reflect collection coverage or closures/refurbishment; CSV files do not establish the cause. Missing dates are not assigned Sales=0.

![Coverage](figures/02_date_coverage.png)

{md_table(gaps, 12)}

All missing intervals are listed in `reports/tables/quality_missing_date_intervals.csv`. Daily coverage falls to {day_counts.min()} stores, so raw total turnover can show apparent trends caused by changing coverage.

## Structural missingness in Promo2

{md_table(promo2_missing)}

Missing Promo2 schedules for nonparticipating stores can mean **not applicable**. Preserve this distinction instead of inventing median start dates. Missing competitor opening dates mean unknown, not no competitor. Missing CompetitionDistance is imputed separately with an indicator.

## Uniqueness, validity, and consistency

{md_table(checks, 40)}

**{summary['zero_sales_open']}** rows have Open=1 and Sales=0. These are business warnings, not confirmed stockouts. The **{summary['zero_sales_closed']:,}** zero-sales rows with Open=0 are observed closed days, distinct from missing dates.

## Test data and labels

**{summary['test_open_missing']}** test rows have missing Open. Impute using training-only rules and retain an indicator. `sample_submission.csv` is a submission template, not ground truth. Affected test rows are saved in `quality_test_missing_open.csv`.

## Cleaning decisions

1. Preserve raw files and source-verification hashes.
2. Remove exact duplicates only, if present; stop for investigation when duplicate keys have conflicting values.
3. Normalize Date/StateHoliday and recompute DayOfWeek from Date when needed.
4. Retain closed days, open-day zero sales, and genuine outliers; flag issues without automatic deletion or winsorization.
5. Preserve unknown/non-applicable competitor and Promo2 dates; add indicators and derive features as of each historical date.
6. Impute CompetitionDistance from metadata for training-period stores; infer test Open from training-only Store–weekday–holiday patterns.
7. Reindex the prototype calendar so row offsets cannot masquerade as day lags. Missing Sales stays NaN and is excluded from labels.

## Outputs

Notebook/code, this report, a coverage PNG, and CSV/JSON tables in `reports/tables/quality_*`. Warnings are distinguished from errors requiring correction; a warning count is not a count of rows to delete.
'''
    (REPORTS / '02_DATA_QUALITY.md').write_text(report, encoding='utf-8')
    print('Data quality completed:', summary)
    return summary


if __name__ == '__main__':
    run()
