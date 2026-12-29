# Task 4 — Data Transformation

Date: 08/10/2026 (DD/MM/YYYY). Code: `src/data_transformation.py`, `src/synthetic.py`; notebook: `notebooks/04_data_transformation.ipynb`.

## Scope and objective

Transform the **28,260**-row panel of 30 stores into synthetic supply-chain context, calendar/history features, and a direct 14-day forecasting dataset. Observed Sales remains the primary target. Equivalent units are Sales divided by simulated average price, not actual product quantities. The horizon, prototype scope, and synthetic configuration are implementation choices that can be adjusted in code.

## Synthetic context and simulation logic

Generate **21** `_sim` columns and demand_units_proxy with RNG seed 20261008, independently by Store. Prices have mild ±2% seasonality; discounts follow observed Promo and Promo2Active derived from ISO-week start dates and recurring months. Historical Sales is unchanged, and prices are not inferred from same-day Sales.

Lead times are 2–7 days, review occurs every 7 days, and initial stock is 1,500–2,500 equivalent units, independent of future demand. On review days, orders replenish inventory position toward trailing mean demand × (lead time + 7) × 1.2. The 20% buffer is an illustrative baseline, not an optimized policy or safety stock derived from prediction intervals. Track outstanding orders and lot expiry using FEFO. Missing demand stays unknown rather than being recorded as zero served units.

Temperature combines seasonality and noise; weather_sensitivity is assumed and does not alter observed Sales. Both fields, inventory states, and simulated outcomes are excluded from Sales predictors to avoid unsupported relationships and leakage.

![Synthetic context](figures/04_synthetic_context.png)

Additional synthetic-context EDA: average prices range from **7.94** to **24.98** monetary units per equivalent unit; **7/30** inventory pools are marked perishable. Store-level lead-time distributions and full descriptive statistics are saved in `synthetic_lead_time_distribution.csv` and `synthetic_descriptive_statistics.csv`. These distributions reflect simulation settings, not findings about Rossmann suppliers or weather.

![Inventory scenario](figures/04_inventory_scenario.png)

Full data dictionary: [DATA_DICTIONARY.md](DATA_DICTIONARY.md), with CSV `tables/synthetic_data_dictionary.csv`. Scenario quantities, costs, and service levels do not demonstrate real-world performance at Rossmann.

## Calendar, competition, and promotion schedules

Create weekday, month, day-of-month, ISO week, year, weekend, and weekly/monthly sine/cosine features. Compute competitor opening duration as of the target date rather than assuming the competitor was open throughout history. Derive Promo2Active from the ISO-week start and months in PromoInterval. Nonparticipants have elapsed weeks=0; unknown schedules retain NaN with indicators.

## Historical features and leakage prevention

OriginDate is the end of a day whose Sales is already known. history_last uses origin-day Sales; history_lag_7/14/28 use origin minus 7/14/28 days. The 7/28-day rolling means and 28-day standard deviation use only observations through origin. History features remain fixed across all 14 targets at origin + Horizon.

For example, forecasts for 9–22 May from an 8 May origin use Sales only through 8 May. Actual Sales on 9 May cannot become a lag for the 10 May forecast within that window. Target-day Open/Promo and prices rely on **assumed known schedules**; deployment must provide schedules or explicit scenarios.

## Chronological splits and preprocessing

| split | rows | origins | stores | features | target_start | target_end |
| --- | --- | --- | --- | --- | --- | --- |
| train | 342720 | 816 | 30 | 75 | 2013-01-30 | 2015-05-08 |
| validation | 12180 | 29 | 30 | 75 | 2015-05-09 | 2015-06-19 |
| holdout | 12180 | 29 | 30 | 75 | 2015-06-20 | 2015-07-31 |

Training targets end on 8 May 2015; validation covers 9 May–19 June, and holdout covers 20 June–31 July. Retain only origins with all 14 targets inside one partition. Consecutive training/rolling-origin windows overlap; later evaluation should report results by horizon and should not treat predictions as independent observations. Three origins spaced 14 days apart per evaluation partition support non-overlapping backtests.

Fit the median imputer, StandardScaler, and OneHotEncoder on **train only**, then transform validation/holdout with the fitted object. There are 33 numeric and 4 categorical predictors, producing **75 encoded features**. Unknown categories use handle_unknown='ignore' and should be monitored in deployment. Sales is not scaled; SalesLog1p is an alternative target for later modeling, not a feature.

Exclude same-day Customers, the Sales/price proxy, zero-sales warnings, and simulated outcomes from predictors. The full-calendar analysis table contains same-day history_last and must not be used directly as model input. Use `direct_features.parquet` or `model_*.parquet` with explicit OriginDate/TargetDate alignment.

## Validation

**18/18 checks passed.**

| check | passed | detail |
| --- | --- | --- |
| synthetic_dictionary_complete | True | Every synthetic column has type, unit, range and generation logic |
| sales_preserved_in_prototype | True | No synthetic modification of Rossmann Sales |
| positive_prices | True | Price cannot be zero/negative |
| lead_time_range | True | 2-7 calendar days |
| discount_range | True | 0-25% scenario cap |
| nonnegative_inventory | True | All simulated quantities nonnegative |
| inventory_mass_balance | True | Carry + receipts - expiry - served = end stock, every observed day |
| demand_decomposition | True | Served + lost scenario demand = demand proxy |
| chronological_target_partitions | True | Train/validation/holdout target date ranges disjoint |
| complete_14_day_windows | True | Every origin has 14 targets; partial windows excluded |
| feature_allowlist | True | Same-day outcomes are not predictors |
| future_perturbation_invariance | True | Add 1,000,000 to Sales after 2015-05-08: prior history/inventory unchanged |
| prefix_invariance | True | Truncate future records: all earlier synthetic states identical |
| synthetic_reproducible | True | Repeat same seed and inputs: identical outputs |
| lag_source_date_0 | True | Independent keyed lookup; source date <= origin < target date |
| lag_source_date_7 | True | Independent keyed lookup; source date <= origin < target date |
| lag_source_date_14 | True | Independent keyed lookup; source date <= origin < target date |
| lag_source_date_28 | True | Independent keyed lookup; source date <= origin < target date |

Adding 1,000,000 to Sales after the cutoff leaves prior history and inventory states unchanged. Truncating future records confirms that initialization and RNG do not depend on future data. Independent keyed lookups verify source dates for origin-minus-7/14/28 lags, without skipping missing calendar days.

## Outputs

- `prototype_transformed.parquet`: panel, synthetic context, and calendar/history features for analysis, not direct model input.
- `direct_features.parquet`: Store–OriginDate–Horizon supervision with labels at TargetDate.
- `model_train.parquet`, `model_validation.parquet`, `model_holdout.parquet`: encoded predictors plus metadata/labels. Select predictors using encoded_feature_names in the manifest, not every column.
- `preprocessor.joblib`: train-fitted preprocessing; load only trusted project artifacts.
- Feature manifest, schema, fit parameters, split summary, and validation checks in `reports/tables/`.
- Forecasting, deployment, and monitoring are not yet implemented. Synthetic scenarios do not replace actual inventory data.
