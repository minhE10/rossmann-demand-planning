# Task 3 — Data Cleaning

Date: 08/10/2026 (DD/MM/YYYY). Code: `src/data_cleaning.py`; notebook: `notebooks/03_data_cleaning.ipynb`.

## Objective and principles

Prepare consistent data for time-series analysis while preserving observed Sales labels. Raw ZIP/CSV files remain unchanged. The pipeline stops on conflicting duplicate keys, negative labels, invalid dates, or invalid foreign keys rather than choosing values without evidence.

## Before-and-after evidence

| item | before | after | decision |
| --- | --- | --- | --- |
| train rows | 1017209 | 1017209 | Retain closed days and outliers |
| train missing Sales | 0 | 0 | Do not impute labels |
| store missing CompetitionDistance | 3 | 0 | Median by StoreType with missing indicator |
| test missing Open | 11 | 0 | Training Store–weekday–holiday mode with provenance |
| train open with zero Sales | 54 | 54 | Retain and flag for review |
| prototype rows | 28260 | 28260 | Reindex calendar; do not invent labels for missing dates |

All **1,017,209** Sales labels are matched by Store–Date and preserved exactly. Closed-day zeros remain in the data, and promotional spikes are not clipped solely because turnover is high.

## Cleaning decisions

- Parse Date and normalize StateHoliday to strings 0/a/b/c. Recompute DayOfWeek from Date and retain DayOfWeekOriginal.
- Remove exact duplicates only; check conflicting keys and many-to-one joins. The current data requires no duplicate removal.
- Impute 3 CompetitionDistance values using StoreType medians from metadata for training-period stores, with global median **2,325.0** as fallback. Retain CompetitionDistanceMissing to distinguish imputed values.
- Keep unknown competitor opening dates and non-applicable Promo2 schedules when Promo2=0. Add CompetitionOpeningUnknown, Promo2NotApplicable, and Promo2ScheduleUnknown; do not invent event dates.
- Retain 54 open-day zero-sales rows with OpenZeroSalesWarning. They are not confirmed stockouts, and the warning is excluded from same-day predictors.
- Impute 11 test Open values using the Store–weekday–StateHoliday mode through 2015-05-08, falling back to Store–weekday and then the global mode. Record provenance, supporting rows, and the empirical majority fraction; this fraction is not a calibrated probability.

| Id | Store | Date | Open_imputed | source | support_rows | empirical_majority_fraction |
| --- | --- | --- | --- | --- | --- | --- |
| 480 | 622 | 2015-09-17 00:00:00 | 1 | train_store_weekday_holiday_mode | 116 | 1.000 |
| 1336 | 622 | 2015-09-16 00:00:00 | 1 | train_store_weekday_holiday_mode | 120 | 1.000 |
| 2192 | 622 | 2015-09-15 00:00:00 | 1 | train_store_weekday_holiday_mode | 122 | 1.000 |
| 3048 | 622 | 2015-09-14 00:00:00 | 1 | train_store_weekday_holiday_mode | 117 | 1.000 |
| 4760 | 622 | 2015-09-12 00:00:00 | 1 | train_store_weekday_holiday_mode | 122 | 1.000 |
| 5616 | 622 | 2015-09-11 00:00:00 | 1 | train_store_weekday_holiday_mode | 117 | 1.000 |
| 6472 | 622 | 2015-09-10 00:00:00 | 1 | train_store_weekday_holiday_mode | 116 | 1.000 |
| 7328 | 622 | 2015-09-09 00:00:00 | 1 | train_store_weekday_holiday_mode | 120 | 1.000 |
| 8184 | 622 | 2015-09-08 00:00:00 | 1 | train_store_weekday_holiday_mode | 122 | 1.000 |
| 9040 | 622 | 2015-09-07 00:00:00 | 1 | train_store_weekday_holiday_mode | 117 | 1.000 |
| 10752 | 622 | 2015-09-05 00:00:00 | 1 | train_store_weekday_holiday_mode | 122 | 1.000 |

## Calendar and prototype

Select 30 stores with complete training coverage using seeded stratified sampling. The full-calendar prototype contains **28,260** rows, including **0** added rows for missing dates. Unobserved Sales/Open/Promo are not set to zero; TargetAvailable=False and IsObserved=False identify unobserved records. Subsequent lags use calendar days, not offsets across missing rows.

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
