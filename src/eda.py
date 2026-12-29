"""Task 1: training-period EDA with reproducible figures and Vietnamese report."""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from statsmodels.tsa.seasonal import STL
from statsmodels.tsa.stattools import acf

from .common import (TRAIN_END, REPORTS, TABLES, FIGURES, read_raw, select_stores,
                     table, md_table, save_figure, save_json, DATE_LABEL)


def run():
    train, stores, _ = read_raw()
    history = train.loc[train.Date <= TRAIN_END].merge(stores, on='Store', validate='many_to_one')
    selected = select_stores(train, stores)
    table(selected, 'selected_stores.csv')
    panel = history.loc[history.Store.isin(selected.Store)].copy()
    opened = history.loc[history.Open == 1]
    stats = history[['Sales', 'Customers']].describe(percentiles=[.01, .25, .5, .75, .99]).reset_index()
    table(stats, 'eda_descriptive_statistics.csv')
    weekday = table(history.groupby(['DayOfWeek', 'Open']).agg(
        rows=('Sales', 'size'), mean_sales=('Sales', 'mean'), median_sales=('Sales', 'median')
    ).reset_index(), 'eda_weekday.csv')
    promo = table(opened.groupby(['DayOfWeek', 'Promo']).agg(
        rows=('Sales', 'size'), mean_sales=('Sales', 'mean')
    ).reset_index(), 'eda_promotion.csv')
    types = table(opened.groupby('StoreType').agg(
        stores=('Store', 'nunique'), rows=('Sales', 'size'),
        mean_sales=('Sales', 'mean'), median_sales=('Sales', 'median')
    ).reset_index(), 'eda_store_types.csv')
    holidays = table(history.groupby(['StateHoliday', 'Open']).agg(
        rows=('Sales', 'size'), mean_sales=('Sales', 'mean')
    ).reset_index(), 'eda_holidays.csv')
    monthly = table(panel.assign(Month=panel.Date.dt.to_period('M').astype(str)).groupby('Month').agg(
        rows=('Sales', 'size'), mean_sales=('Sales', 'mean')
    ).reset_index(), 'eda_monthly_panel.csv')
    daily = panel.groupby('Date').Sales.mean().sort_index()

    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(daily.index, daily.values, alpha=.35, lw=.8, label='Daily mean: fixed 30-store panel')
    ax.plot(daily.index, daily.rolling(28, min_periods=28).mean(), lw=2, label='28-day rolling mean')
    ax.set(title='Training history: daily turnover and trend', xlabel='Date', ylabel='Sales / store / day')
    ax.legend()
    save_figure('01_trend.png')

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].hist(history.Sales, bins=80, color='#2c7fb8')
    axes[0].set(title='Sales including closed days', xlabel='Sales', ylabel='Rows')
    axes[1].hist(np.log1p(opened.Sales), bins=70, color='#41ab5d')
    axes[1].set(title='Open-day sales: log1p scale', xlabel='log(1 + Sales)', ylabel='Rows')
    save_figure('01_distribution.png')

    fig, ax = plt.subplots(figsize=(9, 4))
    promo.pivot(index='DayOfWeek', columns='Promo', values='mean_sales').plot.bar(ax=ax)
    ax.set(title='Open days: promotion association by weekday', xlabel='Weekday (Monday=1)', ylabel='Mean sales')
    ax.legend(['No promotion', 'Promotion'])
    save_figure('01_weekday_promo.png')

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    types.plot.bar(x='StoreType', y='mean_sales', ax=axes[0], legend=False)
    axes[0].set(title='Open-day turnover by store type', ylabel='Mean sales')
    monthly.plot.bar(x='Month', y='mean_sales', ax=axes[1], legend=False)
    axes[1].set(title='Fixed-panel monthly average', ylabel='Mean daily sales')
    axes[1].tick_params(axis='x', labelsize=7)
    save_figure('01_stores_months.png')

    store_means = panel.groupby('Store').Sales.mean().sort_values()
    representative = int(store_means.index[len(store_means) // 2])
    series = panel.loc[panel.Store == representative].set_index('Date').Sales.sort_index().asfreq('D')
    if series.isna().any():
        raise ValueError('Representative store must have complete training calendar for STL')
    decomposition = STL(series, period=7, robust=True).fit()
    fig = decomposition.plot()
    fig.set_size_inches(12, 8)
    fig.suptitle(f'Store {representative}: weekly STL, training period', y=1.01)
    save_figure('01_stl.png')
    values = acf(series, nlags=42, fft=True)
    acf_table = table(pd.DataFrame({'lag_days': np.arange(43), 'acf': values}), 'eda_acf.csv')
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.stem(acf_table.lag_days, acf_table.acf)
    bound = 1.96 / np.sqrt(len(series))
    ax.axhline(bound, color='gray', ls='--')
    ax.axhline(-bound, color='gray', ls='--')
    ax.set(title=f'Store {representative}: ACF (raw daily Sales)', xlabel='Lag in days', ylabel='ACF')
    save_figure('01_acf.png')

    anomaly = history[['Store', 'Date', 'Sales', 'Open', 'Promo', 'DayOfWeek', 'StateHoliday']].copy()
    anomaly['log_sales'] = np.log1p(anomaly.Sales)
    keys = ['Store', 'DayOfWeek', 'Promo', 'Open']
    center = anomaly.groupby(keys).log_sales.transform('median')
    anomaly['log_residual'] = anomaly.log_sales - center
    anomaly['abs_residual'] = anomaly.log_residual.abs()
    mad = anomaly.groupby(keys).abs_residual.transform('median')
    anomaly['robust_score'] = anomaly.abs_residual / (1.4826 * mad.clip(lower=.05))
    anomalies = anomaly.loc[anomaly.robust_score > 5].sort_values('robust_score', ascending=False)
    table(anomalies.drop(columns=['log_sales', 'abs_residual']), 'eda_anomaly_candidates.csv')

    promo_means = opened.groupby('Promo').Sales.mean()
    association_pct = (promo_means.loc[1] / promo_means.loc[0] - 1) * 100
    corr = float(opened[['Sales', 'Customers']].corr().iloc[0, 1])
    summary = {'training_rows': len(history), 'prototype_rows': len(panel),
               'selected_stores': len(selected), 'representative_store': representative,
               'training_end': str(TRAIN_END.date()), 'sales_customers_open_correlation': corr,
               'promo_mean_association_pct': association_pct,
               'acf_lag_7': values[7], 'acf_lag_14': values[14],
               'anomaly_candidates': len(anomalies),
               'closed_day_fraction': float((history.Open == 0).mean())}
    save_json(summary, TABLES / 'eda_summary.json')
    report = f'''# Task 1 — Exploratory Data Analysis

Date: {DATE_LABEL} (DD/MM/YYYY). Code: `src/eda.py`; notebook: `notebooks/01_eda.ipynb`.

## Objective and scope

Explore daily store-level turnover, trends, seasonality, autocorrelation, promotions, and differences between stores. Sales statistics and charts use data through **{TRAIN_END.date()}** ({len(history):,} rows). Validation and holdout Sales are excluded from feature/model selection. Raw data remains unchanged; store metadata defines comparison groups.

A fixed panel of 30 stores is sampled by StoreType and Assortment using seed 20261008, requiring complete training-period coverage. It contains {len(panel):,} rows. Keeping the same stores avoids apparent trends caused by changes in daily store coverage. Store list: `reports/tables/selected_stores.csv`.

## Distribution and descriptive statistics

{md_table(stats)}

![Distribution](figures/01_distribution.png)

Closed days account for **{summary['closed_day_fraction']:.2%}** of training rows. The large mass at zero must be distinguished from open days with no sales. The log1p chart helps inspect positive turnover; it does not justify removing large values.

## Trends and seasonality

![Trend](figures/01_trend.png)

![Stores and months](figures/01_stores_months.png)

The 28-day rolling mean highlights changes beyond the weekly cycle. Monthly averages are normalized by row count but can still reflect holidays, closures, and promotion mix. EDA covers only January–May in 2015, so annual totals are not directly comparable.

## Promotions, stores, and holidays

![Weekday and promotion](figures/01_weekday_promo.png)

Mean turnover on open days with Promo=1 is **{association_pct:.2f}%** higher than with Promo=0 in training data. This is an observed association, not a causal effect; store characteristics, weekdays, and customer mix may confound the comparison. Weekday-specific charts reduce some calendar differences.

{md_table(types)}

{md_table(holidays)}

Product categories and regions are unavailable; comparisons use StoreType. Assortment describes assortment breadth, not a product category. Open-day Sales–Customers correlation is **{corr:.3f}**, but same-day Customers is unavailable at forecast time and is excluded from predictors.

## Seasonal decomposition and autocorrelation

![STL](figures/01_stl.png)

![ACF](figures/01_acf.png)

STL uses a 7-day period and robust=True for store {representative}, selected by median mean turnover within the training panel. ACF at lag 7 is **{values[7]:.3f}**, and at lag 14 is **{values[14]:.3f}**, supporting weekly lags and a seasonal-naive baseline. Raw-series ACF includes trends and closures; ±1.96/sqrt(n) bounds are approximate references, not a complete test for a nonstationary series. Weekly STL does not establish annual seasonality.

## Outlier candidates and implications

Identify **{len(anomalies):,}** anomaly candidates using log1p(Sales) residuals from the median within Store–weekday–Promo–Open groups. The robust-score threshold is >5, with the MAD clipped to a minimum of 0.05 before scaling. This is an exploratory flag, not proof of an incorrect record. High values may represent real events and low values may reflect disruptions. No automatic removal or winsorization is applied.

{md_table(anomalies[['Store', 'Date', 'Sales', 'Open', 'Promo', 'robust_score']], 10)}

Transformation implications: retain closure schedules; create calendar features, 7/14/28-day lags, and rolling statistics using only past data. Keep zero-sales and anomaly flags for investigation, but exclude flags derived from same-day Sales from predictors. Descriptive findings do not establish causality or model performance.

## Outputs

- Executed notebook and reproducible Python code.
- Six PNG figures in `reports/figures/01_*.png`.
- Descriptive, weekday, promotion, store-type, holiday, monthly, ACF, and anomaly tables in `reports/tables/eda_*.csv`.
- No forecasting model is trained. Task 4 generates synthetic context, keeping observed-data EDA distinct from simulation assumptions.
'''
    (REPORTS / '01_EDA.md').write_text(report, encoding='utf-8')
    print('EDA completed:', summary)
    return summary


if __name__ == '__main__':
    run()
