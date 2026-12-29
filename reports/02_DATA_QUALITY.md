# Task 2 — Data Quality Assessment

Date: 08/10/2026 (DD/MM/YYYY). Code: `src/data_quality.py`; notebook: `notebooks/02_data_quality.ipynb`.

## Scope and method

Assess all raw train, store, and test records for completeness, uniqueness, validity, consistency, referential integrity, and temporal coverage. Raw data remains unchanged. Structural and label-quality checks do not use holdout performance to select a model. Kaggle test has no Sales labels for local accuracy evaluation.

| file | rows | columns | exact_duplicate_rows |
| --- | --- | --- | --- |
| train | 1017209 | 9 | 0 |
| store | 1115 | 10 | 0 |
| test | 41088 | 8 | 0 |

## Missing values and missing dates

| file | column | dtype | missing | missing_pct | unique_nonmissing |
| --- | --- | --- | --- | --- | --- |
| store | CompetitionDistance | float64 | 3 | 0.269 | 654 |
| store | CompetitionOpenSinceMonth | float64 | 354 | 31.749 | 12 |
| store | CompetitionOpenSinceYear | float64 | 354 | 31.749 | 23 |
| store | Promo2SinceWeek | float64 | 544 | 48.789 | 24 |
| store | Promo2SinceYear | float64 | 544 | 48.789 | 7 |
| store | PromoInterval | string | 544 | 48.789 | 3 |
| test | Open | float64 | 11 | 0.027 | 2 |

Train has no null cells, but **33,121** Store–Date pairs are unobserved across **181** stores within the common calendar 2013-01-01–2015-07-31. This calendar assumes observation throughout the period. Gaps may reflect collection coverage or closures/refurbishment; CSV files do not establish the cause. Missing dates are not assigned Sales=0.

![Coverage](figures/02_date_coverage.png)

| Store | gap_start | gap_end | days |
| --- | --- | --- | --- |
| 13 | 2014-07-01 00:00:00 | 2014-12-31 00:00:00 | 184 |
| 20 | 2014-07-01 00:00:00 | 2014-12-31 00:00:00 | 184 |
| 22 | 2014-07-01 00:00:00 | 2014-12-31 00:00:00 | 184 |
| 32 | 2014-07-01 00:00:00 | 2014-12-31 00:00:00 | 184 |
| 36 | 2014-07-01 00:00:00 | 2014-12-31 00:00:00 | 184 |
| 41 | 2014-07-01 00:00:00 | 2014-12-31 00:00:00 | 184 |
| 46 | 2014-07-01 00:00:00 | 2014-12-31 00:00:00 | 184 |
| 51 | 2014-07-01 00:00:00 | 2014-12-31 00:00:00 | 184 |
| 52 | 2014-07-01 00:00:00 | 2014-12-31 00:00:00 | 184 |
| 58 | 2014-07-01 00:00:00 | 2014-12-31 00:00:00 | 184 |
| 72 | 2014-07-01 00:00:00 | 2014-12-31 00:00:00 | 184 |
| 76 | 2014-07-01 00:00:00 | 2014-12-31 00:00:00 | 184 |

All missing intervals are listed in `reports/tables/quality_missing_date_intervals.csv`. Daily coverage falls to 935 stores, so raw total turnover can show apparent trends caused by changing coverage.

## Structural missingness in Promo2

| Promo2 | stores | missing_start_week | missing_start_year | missing_interval |
| --- | --- | --- | --- | --- |
| 0 | 544 | 544 | 544 | 544 |
| 1 | 571 | 0 | 0 | 0 |

Missing Promo2 schedules for nonparticipating stores can mean **not applicable**. Preserve this distinction instead of inventing median start dates. Missing competitor opening dates mean unknown, not no competitor. Missing CompetitionDistance is imputed separately with an indicator.

## Uniqueness, validity, and consistency

| check | violations | interpretation | severity |
| --- | --- | --- | --- |
| train_duplicate_key | 0 | Store-Date must be unique; conflicting labels require investigation | error_if_present |
| train_unknown_store | 0 | Foreign key must match store.csv | error_if_present |
| train_invalid_date | 0 | Dates must be parseable | error_if_present |
| train_weekday_mismatch | 0 | Monday=1 | error_if_present |
| train_Open_invalid | 0 | Only 0/1 allowed; missing values reported separately | error_if_present |
| train_Promo_invalid | 0 | Only 0/1 allowed; missing values reported separately | error_if_present |
| train_SchoolHoliday_invalid | 0 | Only 0/1 allowed; missing values reported separately | error_if_present |
| train_StateHoliday_invalid | 0 | 0/holiday a,b,c | error_if_present |
| test_duplicate_key | 0 | Store-Date must be unique; conflicting labels require investigation | error_if_present |
| test_unknown_store | 0 | Foreign key must match store.csv | error_if_present |
| test_invalid_date | 0 | Dates must be parseable | error_if_present |
| test_weekday_mismatch | 0 | Monday=1 | error_if_present |
| test_Open_invalid | 0 | Only 0/1 allowed; missing values reported separately | error_if_present |
| test_Promo_invalid | 0 | Only 0/1 allowed; missing values reported separately | error_if_present |
| test_SchoolHoliday_invalid | 0 | Only 0/1 allowed; missing values reported separately | error_if_present |
| test_StateHoliday_invalid | 0 | 0/holiday a,b,c | error_if_present |
| store_duplicate_key | 0 | Store must be unique | error_if_present |
| negative_sales | 0 | Invalid for the current forecasting task | error_if_present |
| negative_customers | 0 | Invalid negative count | error_if_present |
| closed_positive_sales | 0 | Inconsistency requiring investigation | warning |
| open_zero_sales | 54 | Warning, not a confirmed stockout; do not automatically delete | warning |
| negative_competition_distance | 0 | Invalid negative distance | error_if_present |
| store_type_invalid | 0 | a/b/c/d | error_if_present |
| assortment_invalid | 0 | a/b/c | error_if_present |
| promo2_invalid | 0 | 0/1 | error_if_present |

**54** rows have Open=1 and Sales=0. These are business warnings, not confirmed stockouts. The **172,817** zero-sales rows with Open=0 are observed closed days, distinct from missing dates.

## Test data and labels

**11** test rows have missing Open. Impute using training-only rules and retain an indicator. `sample_submission.csv` is a submission template, not ground truth. Affected test rows are saved in `quality_test_missing_open.csv`.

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
