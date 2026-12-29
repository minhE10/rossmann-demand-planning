# Rossmann • Từ điển dữ liệu V4

Đọc theo thứ tự từ quan sát gốc đến mô phỏng và giám sát. Các giá trị tiền là đơn vị doanh số trong dữ liệu. Điểm chi phí là thang mô phỏng riêng. Các ngày ở định dạng YYYY-MM-DD. Trường có đuôi _sim hoặc kết quả kế hoạch do mô phỏng tạo ra.

[Schema biến đổi](tables/transformation_schema.csv) · [Định nghĩa 21 trường giả lập](tables/synthetic_data_dictionary.csv) · [Cấu hình mô hình](tables/round2_selection.json) · [Tra cứu API](https://rossmann-supply-api.onrender.com/docs)


Tất cả trường `_sim` là synthetic có seed **20261008** và RNG riêng theo Store. Chúng không phải dữ liệu chuỗi cung ứng thực của Rossmann. Giá dùng đơn vị tiền tệ nguyên gốc chưa xác nhận; không tự gán EUR/VND. Đơn vị tương đương là proxy cho một pool hàng giả định, không phải sản phẩm/SKU thực.

## Dữ liệu Rossmann gốc

| column | dtype | unit | meaning |
| --- | --- | --- | --- |
| Store | integer | ID | Khóa cửa hàng; không mang ý nghĩa thứ tự |
| Date | datetime | ngày | Ngày quan sát; khóa ghép Store-Date |
| Sales | numeric | đơn vị tiền tệ dataset | Doanh số thực; target chính; không phải units |
| Customers | integer | người/ngày | Khách thực; cùng ngày không có sẵn lúc dự báo |
| Open | 0/1 | boolean | Đóng/mở cửa; test có imputation indicator |
| Promo | 0/1 | boolean | Khuyến mãi gốc, không thay bằng synthetic |
| StateHoliday | string | category | 0=none, a=public, b=Easter, c=Christmas |
| SchoolHoliday | 0/1 | boolean | Ngày nghỉ trường học |
| StoreType | string | category | Loại cửa hàng a/b/c/d |
| Assortment | string | category | Mức đa dạng a/b/c, không phải category sản phẩm |
| CompetitionDistance | numeric | mét | Khoảng cách đối thủ, impute cùng indicator |
| CompetitionOpenSinceMonth/Year | numeric nullable | tháng/năm | Ngày mở đối thủ chưa biết thì giữ null |
| Promo2 | 0/1 | boolean | Có tham gia chương trình khuyến mãi dài hạn |
| Promo2SinceWeek/Year | numeric nullable | tuần ISO/năm | Mốc bắt đầu; không áp dụng khi Promo2=0 |
| PromoInterval | string nullable | danh sách tháng | Lịch recurring Promo2 |

Nguồn định nghĩa: [Kaggle Rossmann](https://www.kaggle.com/c/rossmann-store-sales/data).

## Cờ làm sạch

| column | dtype | unit/range | logic |
| --- | --- | --- | --- |
| IsObserved/TargetAvailable | boolean | 0/1 | Dòng được quan sát/có nhãn; ngày calendar thêm không có nhãn |
| DayOfWeekOriginal/DayOfWeek | integer | 1–7 | Giữ weekday gốc và weekday tính lại từ Date |
| CompetitionDistanceMissing/CompetitionOpeningUnknown | boolean | 0/1 | Unknown flags; missing date không đồng nghĩa không có đối thủ |
| Promo2NotApplicable/Promo2ScheduleUnknown | boolean | 0/1 | Phân biệt không áp dụng với chưa biết |
| OpenZeroSalesWarning/ClosedPositiveSalesWarning | boolean | 0/1 | Cờ dựa trên Sales hiện tại; cấm predictor |
| OpenImputed/OpenImputationSource/OpenImputationConfidence | boolean/string/float | 0/1, text, [0.5,1] | Audit impute test Open; confidence là tỷ lệ mode lịch sử |

## Các trường synthetic — đầy đủ

| column | dtype | unit | valid_range | generation_logic | availability |
| --- | --- | --- | --- | --- | --- |
| base_unit_price_sim | float64 | tiền/đơn vị tương đương | [10,25] | Uniform(10,25) cấp Store; seed theo Store; không dùng Sales | Scenario constant; known |
| discount_depth_sim | float64 | tỷ lệ | {0,0.10,0.12,...,0.20} | Nếu Promo hoặc Promo2Active: 0.10+0.02*(Store mod 6); ngoài ra 0 | Known only if future promotion calendar is known |
| avg_unit_price_sim | float64 | tiền/đơn vị tương đương | >0; khoảng [7.84,25.5] | base_price*(1+0.02*sin(2*pi*day_of_year/365.25))*(1-discount) | Advertised price scenario; known |
| lead_time_days_sim | int64 | ngày lịch | {2,...,7} | Uniform integer theo Store, cố định cho scenario; không giả vờ là lead time thực | Scenario known at order |
| initial_stock_units_sim | float64 | đơn vị tương đương | [1500,2500] | Uniform integer theo Store, độc lập Sales; bắt đầu ngày đầu panel | Scenario initialization |
| perishable_flag_sim | int64 | boolean | {0,1} | Bernoulli(0.35) cấp Store/pool hàng tương đương | Scenario constant |
| shelf_life_days_sim | float64 | ngày | {14,...,30} hoặc NaN | Uniform integer nếu perishable=1; NaN nghĩa không áp dụng nếu =0 | Scenario constant; not product-specific real shelf life |
| weather_sensitivity_sim | float64 | hệ số | [0,0.3] | Uniform(0,0.3) cấp Store, không ước lượng từ thời tiết thực | Scenario only; excluded from predictors |
| temperature_sim | float64 | °C | Real; noise không chặn | 10+10*cos(2*pi*(day_of_year-200)/365.25)+Normal(0,2) | Not known future weather; excluded from predictors |
| demand_units_proxy | float64 | đơn vị tương đương | >=0 hoặc NaN | Sales/avg_unit_price_sim; không làm tròn để tránh sai lệch quy đổi | Observed after day; excluded from predictors |
| stock_carry_units_sim | float64 | đơn vị tương đương | >=0 | Tồn cuối ngày trước; ngày đầu dùng initial stock | Inventory state |
| received_units_sim | float64 | đơn vị tương đương | >=0 | Đơn đã đặt đến hạn nhận, lead time tính theo ngày lịch | Inventory arrival |
| expired_units_sim | float64 | đơn vị tương đương | >=0 | Hủy lô có expiry <= ngày hiện tại trước phục vụ; theo dõi FEFO | Simulated spoilage |
| stock_on_hand_units_sim | float64 | đơn vị tương đương | >=0 | Carry+received-expired; tồn đầu ngày sau cập nhật hàng về/hủy | Inventory state; excluded from Sales predictors |
| stock_end_units_sim | float64 | đơn vị tương đương | >=0 | Stock on hand-served; cân bằng tồn kho từng ngày | End of day; excluded from predictors |
| on_order_units_sim | float64 | đơn vị tương đương | >=0 | Tổng đơn chưa nhận, có gồm đơn đặt đầu ngày hiện tại | Inventory position |
| order_qty_units_sim | float64 | đơn vị tương đương | >=0 | Review mỗi 7 ngày: max(0,1.2*trailing_mean*(lead+7)-stock-on_order_before) | Uses only prior observed demand; not optimized model recommendation |
| served_units_sim | float64 | đơn vị tương đương | >=0 hoặc NaN | min(demand proxy, stock on hand); FEFO | Simulated outcome; excluded from predictors |
| lost_sales_units_sim | float64 | đơn vị tương đương | >=0 hoặc NaN | max(demand proxy-stock on hand,0); proxy treated as scenario demand | Simulated outcome; not real Rossmann lost demand |
| stockout_flag_sim | float64 | boolean | {0,1} hoặc NaN | 1 nếu lost_sales_units_sim > 1e-8 | Simulated label; excluded from predictors |
| review_day_sim | int64 | boolean | {0,1} | Số ngày từ đầu panel mod 7 = 0 | Scenario calendar |
| expected_daily_units_sim | float64 | đơn vị tương đương/ngày | >=0 | Mean tối đa 28 demand proxy đã quan sát trước ngày hiện tại; fallback 100 | Prior history only |

Mùa vụ giá là giả định có thể biết trước; temperature_sim có noise không được coi là dự báo thời tiết. Hệ số weather_sensitivity_sim chỉ là context kịch bản và chưa dùng để sửa Sales thật. Không đánh giá mối liên hệ synthetic-weather với Sales như hiệu ứng thời tiết thực.

Inventory dùng review 7 ngày, lead time cố định 2–7 ngày, buffer 20% minh họa. Đây là quy tắc baseline để sinh trạng thái, chưa phải safety stock từ prediction intervals hay tối ưu service level. Khởi tạo stock độc lập Sales tương lai; expected demand dùng tối đa 28 ngày quá khứ. Missing demand giữ outcome null và không đưa vào trung bình. Expiry tính theo ngày lịch và FEFO theo lô. Historical Rossmann Sales không bị giảm khi scenario stockout.

## Trường biến đổi và model input

| column | dtype | unit/range | logic |
| --- | --- | --- | --- |
| Promo2Active | int8 | 0/1 | Promo2=1, Date>=start ISO week và tháng thuộc PromoInterval |
| CompetitionOpenMonths | float | tháng | max(0, chênh lệch tháng giữa TargetDate và ngày mở); unknown=NaN |
| CompetitionIsOpen | int | 0/1 | Đối thủ đã mở tại ngày target; unknown có indicator riêng |
| Promo2ElapsedWeeks | float | tuần | max(0, (TargetDate-start)/7); không tham gia=0, unknown=NaN |
| OriginDate/TargetDate/Horizon | datetime/datetime/int | ngày/ngày/1–14 | Origin là cuối ngày đã biết Sales; target luôn sau origin |
| history_last/history_lag_7/history_lag_14/history_lag_28 | float | doanh số | Sales tại origin, origin-7/-14/-28; không lấy Sales target làm feature |
| history_mean_7/history_mean_28/history_std_28 | float | doanh số | Rolling lịch sử đến hết origin, gồm origin; cần đủ 7/28 ngày |
| Month/DayOfMonth/WeekOfYear/Year/IsWeekend | integer | calendar | Calendar tại TargetDate |
| WeekdaySin/WeekdayCos/MonthSin/MonthCos | float | [-1,1] | Cyclic encoding weekday/month của TargetDate |
| SalesLog1p | float | log(1+Sales) | Target thay thế; không phải predictor; đảo bằng expm1 |
| Encoded features | float32 | scaled/one-hot | Numeric: median train + standard scaling; category: one-hot train, unknown ignored |

Schema từng cột đầu ra và lineage: `reports/tables/transformation_schema.csv`. Predictor allowlist và encoded names: `reports/tables/feature_manifest.json`. One-hot encoded Store/StoreType/Assortment/StateHoliday không có ý nghĩa ordinal. Không encode Customers hay stockout/outcome cùng ngày.

## Giới hạn và kiểm tra

- Chưa biết nhu cầu bị mất của Rossmann; Sales/price chỉ là lượng bán tương đương, được dùng làm demand giả định trong scenario.
- Không dùng KPI tồn kho giả lập làm bằng chứng hiệu quả thực tế tại Rossmann.
- Mọi mức giá, discount, lead time, initial stock, perishability và buffer phải được nhóm giải thích, hiệu chỉnh và kiểm tra sensitivity khi phát triển phần inventory.

## Sổ kho theo ngày

| Cột trong inventory_ledger.csv | Kiểu và miền | Đơn vị và cách tính |
|---|---|---|
| Store, Date, policy, review | int dương, ngày, chuỗi thuộc 6 chính sách, bool | Khóa cửa hàng, ngày, chính sách và cờ đặt mỗi 7 ngày |
| lead, mean28_units | int 2–7, float ≥0 hoặc trống | Số ngày giao dự kiến và lượng bình quân 28 ngày trước, chỉ lưu bình quân ngày review |
| stock, pending, received, expired | float ≥0 | Lượng đầu ngày sau nhận và hủy, đang về trước đơn mới, đã nhận và đã hết hạn |
| expected, buffer, order | float ≥0 | Lượng cần cho L+7 ngày, dự trữ, đơn bằng max(0, expected + buffer − stock − pending). Bằng 0 ngoài ngày review |
| demand, lost, end | float ≥0 | Nhu cầu quy đổi, lượng thiếu không chuyển ngày sau, tồn cuối bằng stock − demand + lost |
| holding_cost, lost_cost, waste_cost, cost | float ≥0 | Điểm chi phí giả lập, lần lượt 0,02 × end mỗi ngày, 3 × lost, 1 × expired và tổng ba phần |

trailing20 dùng trung bình 28 ngày nhân T. forecast20 dùng tổng dự báo quy đổi. Cả hai cộng 20%. q80, q90, q95 dùng dự trữ theo phân vị tương ứng. q90_plus2 cộng thêm hai ngày bình quân lịch sử vào q90. Đây là thử nghiệm bổ sung sau khi thấy rủi ro giao trễ. Kịch bản late trễ hai ngày, surge tăng 20% nhu cầu ngày Promo, short_life giảm 30% hạn dùng, lost_cost_x2 tăng hệ số thiếu từ 3 lên 6, combined kết hợp cả bốn. Không có hàng hủy ở kịch bản cơ sở nên chưa đủ bằng chứng về hiệu quả quản lý hạn dùng.

## Phân bổ nhóm hàng

| Trường ở bảng nhóm | Kiểu và miền | Giả định và đơn vị |
|---|---|---|
| category | chuỗi fresh hoặc shelf | Nhóm giả lập ngắn hoặc dài hạn |
| base_share | số thực 0,15 / 0,25 / 0,35 | Tỷ lệ doanh thu fresh khi không Promo |
| share_sim | số thực 0,15–0,85 | fresh bằng base_share cộng 0,10 khi Promo, shelf nhận phần còn lại |
| Sales, forecast | số thực ≥0 | Doanh thu và dự báo cửa hàng nhân tỷ trọng, đơn vị tiền của bộ dữ liệu |
| avg_unit_price_sim | số thực >0 | Giá cơ sở trong bảng ngày nhân 1,30 cho fresh hoặc 0,85 cho shelf |
| units_sim | số thực ≥0 | Lượng dự báo bằng forecast nhóm chia giá nhóm |
| shelf_life_days_sim | số nguyên 8 / 45 | Số ngày dùng từ lúc nhận của fresh / shelf |
| initial_stock_units_sim | số thực ≥0 | Tồn ban đầu nhân tỷ trọng cơ sở nhóm rồi chia hệ số giá |

## Monte Carlo

| Cột | Kiểu, miền và ý nghĩa |
|---|---|
| category, stage | Chuỗi fresh/shelf và selection/check, nhóm hàng và giai đoạn |
| delay_probability, order_fee | Xác suất trễ thuộc 0/0,15/0,35 và phí cố định thuộc 0/25/100 điểm mỗi đơn dương |
| review, q, extra | Số nguyên, chu kỳ ngày 1/2/4/7, phân vị 80/90/95/99 và số ngày thêm 0/1/2 |
| selected, paths | Cờ bool cho phương án chọn ở kỳ đầu và 200 lượt |
| cost, p95_cost, saving | Điểm chi phí trung bình và P95 không âm, mức tiết kiệm có dấu so với mốc 7 ngày Q90 không thêm dự trữ |
| fill, p05_fill, win_share | Số thực 0–1, bình quân và P05 tỷ lệ phục vụ, tỷ lệ lượt có chi phí thấp hơn mốc |
| lost, waste, holding, orders | Trung bình không âm tổng lượng thiếu, hủy, đơn vị-ngày lưu kho và số đơn dương mỗi kỳ |
| end, pending | Lượng cuối kỳ tại kho và đang về bình quân, số thực không âm |

## Luồng CatBoost và kiểm định

Bảng 75 biến mô tả khâu chuẩn bị. CatBoost dùng 19 cột trong holdout_inputs.parquet. Mỗi khóa Store, OriginDate, Horizon xác định duy nhất một dự báo. Lịch sử đã biết đến cuối OriginDate. Trong holdout_predictions.csv chỉ lấy ba mốc cách nhau 14 ngày để chấm.

| Trường | Kiểu, miền và ý nghĩa |
|---|---|
| Store, Horizon | Số nguyên, mã cửa hàng dạng số và số ngày từ 1 đến 14 |
| DayOfWeek, Month, DayOfMonth | Số nguyên 1–7, 1–12, 1–31 của TargetDate, thứ Hai bằng 1 |
| Promo, Promo2Active, SchoolHoliday, holiday | Cờ 0/1 kế hoạch khuyến mãi, chương trình dài hạn, nghỉ học và StateHoliday khác 0 |
| last, mean7, mean28, sd28 | Số thực không âm, doanh số gần nhất, bình quân 7 và 28 ngày, độ lệch chuẩn tổng thể 28 ngày |
| weekly, lag14, lag28 | Doanh số không âm cùng thứ gần nhất đã biết, 14 và 28 ngày trước TargetDate |
| weekday, weekday_promo, support | Trung vị ngày mở cùng thứ trong 12 tuần, trung vị khớp thêm Promo, số mẫu khớp 0–12. Nếu trống, lùi từ weekday_promo về weekday rồi lag14 |
| OriginDate, TargetDate, Open | Ngày chốt, ngày đích và cờ mở. Open dùng sau dự báo để đưa ngày đóng về 0 |
| forecast, lower, upper, covered | Dự báo và hai biên không âm theo doanh số, cờ Sales nằm trong khoảng kể cả hai biên |
| CatBoost, GB_match, weekday_promo_rule, weekly_rule | Dự báo theo mô hình chính, boosting vòng đầu, trung vị khớp và lặp lại tuần |
| n, excluded_MAPE | Số dòng và số mẫu Sales bằng 0 bị loại khỏi MAPE |
| MAE, RMSE, bias | Trung bình sai số tuyệt đối, căn quân phương, trung bình dự báo trừ thực tế có dấu |
| MAPE_pct, WAPE_pct | Phần trăm trung bình sai số tuyệt đối tương đối trên Sales dương và 100 × tổng sai số tuyệt đối / tổng Sales |

## Kế hoạch và ưu tiên

Các tệp dưới reports/tables. v4_history ghi Store, Date, Sales của 30 cửa hàng trong 70 ngày, bao gồm nhãn tương lai để đối chiếu sau kỳ dự báo. v4_lines có 4.200 dòng ngày theo Store, OriginDate, TargetDate, category. v4_cards có 300 dòng theo Store, OriginDate, category. v4_store có 30 dòng chấm điểm theo Store. Không dùng các cột kết quả để huấn luyện.

| Trường | Kiểu, miền và cách đọc |
|---|---|
| category, share_sim, avg_unit_price_sim, forecast | Theo quy tắc nhóm ở trên, tỷ lệ cơ sở fresh cố định 0,25. forecast ở v4_lines là doanh thu nhóm bằng forecast cửa hàng nhân share_sim |
| price_factor, life, lead | Hệ số giá 1,30 hoặc 0,85, hạn 8 hoặc 45 ngày và thời gian giao dự kiến 2–7 ngày |
| units, revenue | Lượng bằng doanh thu nhóm / giá nhóm theo từng ngày. v4_cards cộng lượng và doanh thu của 14 ngày |
| stock, pending, expected, buffer, order | Đơn vị quy đổi theo sổ nhóm. Thời gian bảo vệ là lead + 7. Q90 dùng sai số tích lũy theo thời gian bảo vệ |
| before_receipt, short_by_receipt, surplus | Lượng trong lead ngày đầu, phần thiếu sau trừ stock và pending, tồn vượt expected + buffer. Đều không âm. Chưa xét lịch hết hạn hoặc thời điểm nhận của pending do người dùng nhập |
| share, weekly_cv | Tỷ trọng doanh số train của cửa hàng trong mẫu, độ lệch chuẩn mẫu chia trung bình của 52 tổng doanh số tuần cuối train |
| ABC, XYZ, segment | Chuỗi A/B/C theo tỷ trọng tích lũy trước cửa hàng ở mốc 0,70 và 0,90. X khi CV ≤ 0,15, Y đến 0,25, Z cao hơn. segment ghép hai chữ |
| old_mae, open_coverage | MAE của GB_match và tỷ lệ bao phủ ngày mở của CatBoost, từ 0 đến 1 cho bao phủ |

## Chi phí, giám sát và hiệu chỉnh

| Bảng | Trường và ý nghĩa |
|---|---|
| v4_costs | phase là validation hoặc holdout. policy là tên phương án, penalty là điểm phạt một đơn vị thiếu, fixed là tổng lưu và hủy, lost là lượng thiếu, cost = fixed + penalty × lost. switch là điểm giao Q90 và Q95. Các trường số đều không âm trong thí nghiệm |
| holdout_monitoring | Store là mã hoặc all. TargetDate kết thúc 14 ngày. threshold_pct = 1,25 × WAPE hiệu chỉnh. warning cho WAPE cao hơn ngưỡng, investigate khi cả hôm nay và 14 ngày trước đều warning |
| v4_incidents | Store, start và end định danh sự kiện. peak_wape và threshold tính theo %. bias, worst_day, worst_error, promo và promo_abs_share là sai lệch trung bình, ngày sai nhiều nhất, sai số có dấu ngày đó, cờ Promo ngày đó và tỷ lệ lỗi tuyệt đối từ ngày Promo trong cửa sổ đầu sự kiện |
| v4_drift | date kết thúc 14 ngày, feature thuộc Sales, Promo, Open, SchoolHoliday. psi ≥ 0, warning khi psi ≥ 0,20. reference_mean và current_mean là bình quân gốc 84 ngày và hiện tại 14 ngày |
| v4_challenge | origin là ngày chốt hoặc all. model thuộc incumbent hoặc refit. Đọc chỉ số dự báo theo bảng CatBoost ở trên |
| v4_intervals | method thuộc Deployed, Conformal hoặc Asymmetric. segment là all, Horizon hoặc Promo, value là giá trị nhóm. n là số ngày-cửa hàng mở, coverage trong [0,1], width là độ rộng trung bình, pinball là trung bình tổn thất phân vị tại 0,05 và 0,95 theo đơn vị Sales |

