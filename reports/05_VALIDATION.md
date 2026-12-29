# Validation • 30 stores • 9 May – 19 June 2015

![Forecast and inventory results](figures/05_validation.png)

## Forecast selection

| model | n | excluded_MAPE | MAE | RMSE | MAPE_pct | WAPE_pct | bias |
| --- | --- | --- | --- | --- | --- | --- | --- |
| GB_match | 1260 | 222 | 525.129 | 829.437 | 8.346 | 8.049 | -130.080 |
| GB_price | 1260 | 222 | 528.459 | 831.076 | 8.390 | 8.100 | -142.152 |
| GB_base | 1260 | 222 | 584.888 | 870.092 | 9.446 | 8.965 | -86.185 |
| weekday_promo | 1260 | 222 | 628.633 | 1,005.838 | 9.759 | 9.635 | -296.140 |
| weekday | 1260 | 222 | 933.430 | 1,485.267 | 15.204 | 14.307 | 100.106 |
| HW7 | 1260 | 222 | 1,174.504 | 1,716.589 | 18.879 | 18.002 | -9.833 |
| weekly | 1260 | 222 | 1,386.679 | 2,242.199 | 23.440 | 21.254 | 528.019 |
| lag14 | 1260 | 222 | 1,463.239 | 2,545.945 | 24.467 | 22.427 | -222.539 |

The lowest validation MAE selects **GB_match**. Three Friday origins, 14 days each, give 1,260 distinct store-days. Open, holiday and promotion schedules are assumed known. Closed days receive zero forecasts. MAPE excludes zero sales. Bias is predicted minus actual. [Detailed results](tables/forecast_segments.csv) include errors by store, horizon, origin and event.

The nominal 90% band covers **93.35%** of open days (mean width 3,410.0) and 94.52% of all days. Coverage is empirical. The last 24 training weeks include holiday volatility.

## Weekly replenishment

| policy | fill_rate | stockout_rate | lost | expired | mean_stock | cost |
| --- | --- | --- | --- | --- | --- | --- |
| trailing20 | 0.998 | 0.006 | 757.688 | 0.000 | 2,553.536 | 55,897.324 |
| forecast20 | 0.999 | 0.002 | 401.572 | 0.000 | 2,028.443 | 43,802.009 |
| q80 | 0.992 | 0.027 | 3,567.664 | 0.000 | 1,505.235 | 42,312.927 |
| q90 | 0.996 | 0.012 | 1,532.227 | 0.000 | 1,638.668 | 39,008.712 |
| q95 | 0.998 | 0.004 | 814.414 | 0.000 | 1,758.606 | 39,373.964 |
| q90_plus2 | 0.999 | 0.001 | 263.036 | 0.000 | 2,419.574 | 51,600.165 |

Among policies meeting the 95% network fill target, select the lowest cost. If none qualify, maximize fill first. **q90** achieves 99.65% fill and 30.21% lower simulated cost than trailing20. Lost units change from 757.7 to 1,532.2. Fill declines in 5 stores. Closing inventory changes from 95,257 to 71,028 units. Final outstanding orders are 3,165 units for q90. No terminal salvage or backlog is charged.

### Sensitivity for q90

| scenario | fill_rate | lost | expired | cost |
| --- | --- | --- | --- | --- |
| normal | 0.996 | 1,532.227 | 0.000 | 39,008.712 |
| late | 0.881 | 52,043.002 | 0.000 | 181,984.780 |
| surge | 0.963 | 17,687.946 | 0.000 | 84,070.170 |
| short_life | 0.996 | 1,532.227 | 0.000 | 39,008.712 |
| lost_cost_x2 | 0.996 | 1,532.227 | 0.000 | 43,605.392 |
| combined | 0.827 | 82,445.940 | 0.000 | 518,735.157 |

### Unannounced two-day delivery delay

| policy | fill_rate | lost | expired | cost |
| --- | --- | --- | --- | --- |
| trailing20 | 0.965 | 15,086.275 | 0.000 | 82,422.287 |
| forecast20 | 0.926 | 32,178.297 | 0.000 | 126,529.419 |
| q80 | 0.861 | 60,742.572 | 0.000 | 206,758.239 |
| q90 | 0.881 | 52,043.002 | 0.000 | 181,984.780 |
| q95 | 0.897 | 45,014.759 | 0.000 | 162,117.990 |
| q90_plus2 | 0.972 | 12,154.378 | 0.000 | 70,907.592 |

The exploratory q90_plus2 adds two days of trailing demand to q90 after observing delivery risk on validation. See [all 36 combinations](tables/inventory_scenarios.csv) and [store-level results](tables/inventory_stores.csv). Units and costs are synthetic. Savings are scenario differences on validation, not observed business outcomes.

## Monitoring

The 14-day network WAPE exceeds its 11.95% warning level on 0 dates. 0 stores trigger investigation. Compare two non-overlapping windows before considering retraining. Inspect data quality, store closures and promotions first. [Rolling metrics](tables/monitoring.csv).

[Method, assumptions and instructions](../CAPSTONE.md). Holdout remains reserved.
