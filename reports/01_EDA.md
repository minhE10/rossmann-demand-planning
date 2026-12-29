# Task 1 — Exploratory Data Analysis

Date: 08/10/2026 (DD/MM/YYYY). Code: `src/eda.py`; notebook: `notebooks/01_eda.ipynb`.

## Objective and scope

Explore daily store-level turnover, trends, seasonality, autocorrelation, promotions, and differences between stores. Sales statistics and charts use data through **2015-05-08** (923,549 rows). Validation and holdout Sales are excluded from feature/model selection. Raw data remains unchanged; store metadata defines comparison groups.

A fixed panel of 30 stores is sampled by StoreType and Assortment using seed 20261008, requiring complete training-period coverage. It contains 25,740 rows. Keeping the same stores avoids apparent trends caused by changes in daily store coverage. Store list: `reports/tables/selected_stores.csv`.

## Distribution and descriptive statistics

| index | Sales | Customers |
| --- | --- | --- |
| count | 923,549.000 | 923,549.000 |
| mean | 5,759.579 | 634.055 |
| std | 3,848.616 | 465.191 |
| min | 0.000 | 0.000 |
| 1% | 0.000 | 0.000 |
| 25% | 3,709.000 | 404.000 |
| 50% | 5,723.000 | 610.000 |
| 75% | 7,837.000 | 839.000 |
| 99% | 17,174.520 | 2,267.000 |
| max | 38,722.000 | 7,388.000 |

![Distribution](figures/01_distribution.png)

Closed days account for **16.99%** of training rows. The large mass at zero must be distinguished from open days with no sales. The log1p chart helps inspect positive turnover; it does not justify removing large values.

## Trends and seasonality

![Trend](figures/01_trend.png)

![Stores and months](figures/01_stores_months.png)

The 28-day rolling mean highlights changes beyond the weekly cycle. Monthly averages are normalized by row count but can still reflect holidays, closures, and promotion mix. EDA covers only January–May in 2015, so annual totals are not directly comparable.

## Promotions, stores, and holidays

![Weekday and promotion](figures/01_weekday_promo.png)

Mean turnover on open days with Promo=1 is **38.90%** higher than with Promo=0 in training data. This is an observed association, not a causal effect; store characteristics, weekdays, and customer mix may confound the comparison. Weekday-specific charts reduce some calendar differences.

| StoreType | stores | rows | mean_sales | median_sales |
| --- | --- | --- | --- | --- |
| a | 602 | 415183 | 6,916.191 | 6,273.000 |
| b | 17 | 14135 | 10,154.764 | 9,056.000 |
| c | 148 | 102688 | 6,925.583 | 6,393.000 |
| d | 348 | 234631 | 6,789.627 | 6,360.000 |

| StateHoliday | Open | rows | mean_sales |
| --- | --- | --- | --- |
| 0 | 0 | 129616 | 0.000 |
| 0 | 1 | 765879 | 6,936.570 |
| a | 0 | 16722 | 0.000 |
| a | 1 | 542 | 8,404.493 |
| b | 0 | 6545 | 0.000 |
| b | 1 | 145 | 9,887.890 |
| c | 0 | 4029 | 0.000 |
| c | 1 | 71 | 9,743.746 |

Product categories and regions are unavailable; comparisons use StoreType. Assortment describes assortment breadth, not a product category. Open-day Sales–Customers correlation is **0.826**, but same-day Customers is unavailable at forecast time and is excluded from predictors.

## Seasonal decomposition and autocorrelation

![STL](figures/01_stl.png)

![ACF](figures/01_acf.png)

STL uses a 7-day period and robust=True for store 856, selected by median mean turnover within the training panel. ACF at lag 7 is **0.583**, and at lag 14 is **0.743**, supporting weekly lags and a seasonal-naive baseline. Raw-series ACF includes trends and closures; ±1.96/sqrt(n) bounds are approximate references, not a complete test for a nonstationary series. Weekly STL does not establish annual seasonality.

## Outlier candidates and implications

Identify **6,326** anomaly candidates using log1p(Sales) residuals from the median within Store–weekday–Promo–Open groups. The robust-score threshold is >5, with the MAD clipped to a minimum of 0.05 before scaling. This is an exploratory flag, not proof of an incorrect record. High values may represent real events and low values may reflect disruptions. No automatic removal or winsorization is applied.

| Store | Date | Sales | Open | Promo | robust_score |
| --- | --- | --- | --- | --- | --- |
| 1017 | 2014-06-04 00:00:00 | 0 | 1 | 1 | 109.272 |
| 887 | 2014-07-23 00:00:00 | 0 | 1 | 0 | 107.544 |
| 1017 | 2014-06-05 00:00:00 | 0 | 1 | 1 | 105.048 |
| 835 | 2014-09-10 00:00:00 | 0 | 1 | 0 | 100.718 |
| 661 | 2014-04-04 00:00:00 | 0 | 1 | 1 | 96.941 |
| 699 | 2015-02-05 00:00:00 | 0 | 1 | 1 | 95.955 |
| 665 | 2013-06-28 00:00:00 | 0 | 1 | 0 | 92.638 |
| 303 | 2014-07-24 00:00:00 | 0 | 1 | 0 | 88.628 |
| 548 | 2014-09-05 00:00:00 | 0 | 1 | 1 | 85.894 |
| 674 | 2015-03-26 00:00:00 | 0 | 1 | 0 | 85.634 |

Transformation implications: retain closure schedules; create calendar features, 7/14/28-day lags, and rolling statistics using only past data. Keep zero-sales and anomaly flags for investigation, but exclude flags derived from same-day Sales from predictors. Descriptive findings do not establish causality or model performance.

## Outputs

- Executed notebook and reproducible Python code.
- Six PNG figures in `reports/figures/01_*.png`.
- Descriptive, weekday, promotion, store-type, holiday, monthly, ACF, and anomaly tables in `reports/tables/eda_*.csv`.
- No forecasting model is trained. Task 4 generates synthetic context, keeping observed-data EDA distinct from simulation assumptions.
