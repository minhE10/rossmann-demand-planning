# Tiến độ project — Retail Demand Forecasting for Inventory Optimization

[Rà soát trước khi nộp](reports/08_SUBMISSION_AUDIT.md) đối chiếu tám module, các tệp còn thiếu trong repo, yêu cầu tác giả, monitoring và phân tích bổ sung.

Cập nhật gần nhất **29/12/2026** (Asia/Jakarta). Xem [vòng 4](reports/09_ROUND4.md) để biết kết quả sau lần rà soát.

Tài liệu này theo dõi yêu cầu, quyết định, công việc và kết quả của project. Sau mỗi bước tiếp theo, cập nhật trạng thái module, sản phẩm đã tạo, kết quả kiểm tra, việc còn lại và nhật ký ở cuối file.

## 1. Mục tiêu và yêu cầu từ đề bài

- Dự báo nhu cầu bán lẻ/FMCG và chuyển dự báo thành khuyến nghị bổ sung hàng.
- Bắt buộc kết hợp Rossmann Store Sales với dữ liệu synthetic do nhóm sinh bằng Python.
- Mỗi trường synthetic phải có data dictionary: tên, kiểu dữ liệu, đơn vị, miền giá trị, logic sinh và giả định nghiệp vụ.
- Có EDA, làm sạch, feature engineering, so sánh hướng dự báo cổ điển với ML, backtesting theo thời gian, MAE/RMSE/MAPE và khoảng dự báo.
- Có API FastAPI/Flask, dashboard Streamlit, deployment với live link và monitoring có điều kiện retraining.
- Nộp GitHub source code, data dictionary, live API/dashboard, monitoring report/dashboard, báo cáo PDF và slides PPTX; trình bày kèm demo.
- Nhóm 4–5 người; code do thành viên nhóm viết, không dùng nền tảng no-code/AutoML.
- Đề gợi ý 8 tuần nhưng chưa điền deadline. Chưa có quy định cụ thể về số dòng/cửa hàng/cột synthetic tối thiểu.

Nguồn: PDF đề bài (Retail FMCG Demand Forecasting Project Announcement), 4 trang.

## 2. Trạng thái hiện tại

**Vòng 4 đã triển khai và kiểm tra trên Render.** [Dashboard](https://rossmann-supply-dashboard.onrender.com), [API](https://rossmann-supply-api.onrender.com/docs), [Báo cáo](reports/09_ROUND4.md), [PDF](reports/Rossmann_V4.pdf), [PPTX](reports/Rossmann_V4.pptx), [GitHub riêng](https://github.com/minhE10/rossmann-demand-planning/tree/submission). Đã đạt 22/22 kiểm thử local.

Điểm bắt đầu để xem bài: [reports/ASSIGNMENT_SUMMARY.md](reports/ASSIGNMENT_SUMMARY.md) hoặc [bản HTML](reports/ASSIGNMENT_SUMMARY.html). Hướng dẫn chạy: [README.md](README.md).

| Module | Trạng thái | Đã làm | Việc còn lại / điều kiện hoàn thành |
|---|---|---|---|
| 1. Business Understanding & Data Generation | Đang thực hiện | Store–day, 21 cột `_sim`, nhu cầu quy đổi, fill rate mục tiêu 95%, thử chi phí và rủi ro | Xác nhận phạm vi nhóm hàng và hệ số chi phí |
| 2. EDA | Hoàn thành phạm vi bài tập | Trend, seasonality, promotion, store comparison, weekly STL, ACF, anomaly candidates; bổ sung EDA context synthetic | Mở rộng phạm vi khi mô hình/nghiệp vụ yêu cầu |
| 3. Data Cleaning | Hoàn thành phạm vi bài tập | Full quality assessment; schema/duplicate/coverage; impute có audit; giữ nguyên Sales, zero-sales và outlier; lưu Parquet | Điều tra nghiệp vụ các cảnh báo nếu có thêm thông tin nguồn |
| 4. Feature Engineering | Hoàn thành phần chuẩn bị dữ liệu | Calendar, lag/rolling, direct 14-day supervision, split thời gian, one-hot/scaling fit train; 18/18 audit đạt | Kiểm chứng feature và chính sách lịch tương lai qua modeling/backtesting |
| 5. Model Development | Đã kiểm định | CatBoost MAE 523,74, WAPE 7,83%, khoảng 90% bao phủ 94,47% ngày mở trên holdout | Dùng dữ liệu mới nếu tiếp tục tinh chỉnh |
| 6. Deployment | Đã xác minh công khai | Render, 6 trang, API gồm /planning, CI dựng Docker và kiểm tra hai dịch vụ | Kiểm tra lại trước khi thuyết trình |
| 7. Monitoring | Replay holdout | Notebook 08, PSI, cảnh báo 83, 869, 1088 và thử huấn luyện lại | Xác minh trên luồng dữ liệu mới nếu có |
| 8. Final Report & Presentation | Gói nộp nhóm 24 | PDF 22 trang, PPTX 9 slide có ghi chú, mã chạy lại và bảng phân công | Kiểm tra quyền truy cập repo nếu cần xem lịch sử phát triển |

## 3. Dữ liệu đã có và kết quả kiểm tra sơ bộ

File gốc: `rossmann-store-sales.zip`, giữ nguyên. Đã giải nén 4 CSV vào `data/raw/`, lưu SHA256 trong `reports/tables/raw_manifest.json`.

| File trong ZIP | Số dòng dữ liệu | Phạm vi | Vai trò |
|---|---:|---|---|
| `train.csv` | 1.017.209 | 1.115 cửa hàng; 01/01/2013–31/07/2015; 942 ngày khác nhau | Dữ liệu có nhãn để train, validation và đánh giá cuối |
| `store.csv` | 1.115 | Thông tin cửa hàng | Join với dữ liệu ngày qua `Store` |
| `test.csv` | 41.088 | 856 cửa hàng; 01/08/2015–17/09/2015; 48 ngày | Dữ liệu tương lai theo cuộc thi, không có `Sales` |
| `sample_submission.csv` | 41.088 | Cột `Id`, `Sales` | Mẫu submission Kaggle; không phải nhãn thật |

Các cột đã xác nhận:

- `train.csv`: `Store`, `DayOfWeek`, `Date`, `Sales`, `Customers`, `Open`, `Promo`, `StateHoliday`, `SchoolHoliday`.
- `store.csv`: `Store`, `StoreType`, `Assortment`, `CompetitionDistance`, `CompetitionOpenSinceMonth`, `CompetitionOpenSinceYear`, `Promo2`, `Promo2SinceWeek`, `Promo2SinceYear`, `PromoInterval`.
- `test.csv`: `Id`, `Store`, `DayOfWeek`, `Date`, `Open`, `Promo`, `StateHoliday`, `SchoolHoliday`.

Phát hiện ban đầu:

- Chưa thấy ô trống trong `train.csv`; điều này không chứng minh chuỗi mỗi cửa hàng đủ ngày hoặc không có bất thường.
- `Sales` nằm trong khoảng 0–41.551. Có 172.871 dòng `Sales = 0`: 172.817 dòng có `Open = 0`, 54 dòng có `Open = 1`.
- Không tự gán 54 dòng mở cửa nhưng doanh số bằng 0 là stockout: chưa có dữ liệu tồn kho thực để kết luận nguyên nhân.
- `test.csv` có 11 dòng thiếu `Open`.
- `store.csv` thiếu `CompetitionDistance` ở 3 dòng; tháng/năm mở đối thủ ở 354 dòng; các trường thời gian/lịch `Promo2` ở 544 dòng. Cần phân biệt giá trị không áp dụng với giá trị chưa biết.
- Đã kiểm tra duplicate khóa train/test/store: **0**; không có ngày sai weekday, nhãn âm hoặc Store thiếu metadata. Full report: `reports/02_DATA_QUALITY.md`.
- Có **33.121** cặp Store–Date chưa quan sát trên lịch chung, ở **181** cửa hàng; không impute zero Sales cho các ngày này. Số cửa hàng quan sát mỗi ngày thấp nhất: **935**.
- Cleaning đã impute 3 CompetitionDistance theo median StoreType và 11 Open test theo mode lịch sử đến 08/05/2015, kèm indicators/provenance. Missing lịch Promo2 và ngày mở đối thủ được giữ đúng ý nghĩa unknown/không áp dụng.
- Đã đối chiếu **1.017.209** Sales trước/sau và giữ nguyên chính xác. Prototype 30 cửa hàng có **28.260** dòng, đủ lịch cả kỳ.

Theo [mô tả chính thức trên Kaggle](https://www.kaggle.com/c/rossmann-store-sales/data), `Sales` là doanh số của ngày, `Customers` là số khách hàng, `Assortment` là mức độ đa dạng danh mục. `Assortment` không phải category sản phẩm; `Customers` không phải số lượng sản phẩm bán ra.

CSV không có SKU/category, lượng bán theo sản phẩm, đơn giá, tồn kho hay lead time thực tế. Không tự gán EUR/VND khi chưa xác nhận đơn vị tiền tệ từ tài liệu nguồn.

## 4. Phạm vi dùng cho bài tập hiện tại

Theo yêu cầu thực hiện bài tập dựa trên các đề xuất hiện tại, đã dùng cấu hình sau để triển khai. Đây là phạm vi prototype của bài tập, có thể thay đổi khi mở rộng capstone.

| Nội dung | Đề xuất | Lý do |
|---|---|---|
| Cấp độ dự báo | **Cửa hàng × ngày**; khóa `(Store, Date)` | Phù hợp cấp độ dữ liệu gốc, giữ được mùa vụ theo tuần và tác động của khuyến mãi/ngày đóng cửa |
| Biến đích chính | **`Sales` — doanh số ngày** | Có nhãn thực để huấn luyện và đánh giá |
| Đơn vị dự báo chính | Đơn vị tiền tệ của dataset, giữ nguyên thang đo `Sales` | Tránh mặc định doanh số là số sản phẩm |
| Đơn vị dùng cho mô phỏng tồn kho | **Đơn vị hàng tương đương**, quy đổi bằng giá bình quân synthetic | Cho phép tính reorder; phải ghi rõ đây là proxy theo giả định, không phải lượng bán thực |
| Kỳ hạn dự báo | **14 ngày lịch**, xuất kết quả từng ngày và tổng 7/14 ngày | Bao phủ 2 chu kỳ tuần, hỗ trợ lịch bổ sung hàng |
| Phạm vi prototype | **30 cửa hàng**, chọn có phân tầng theo `StoreType`/`Assortment` và đủ lịch sử trong phần train | Giảm thời gian thử nghiệm; mở rộng sau khi pipeline ổn định |
| Lịch review tồn kho | 7 ngày; lead time minh họa 2–7 ngày lịch | Tổng lead time + review period không vượt quá horizon 14 ngày |
| Service level | Fill rate toàn mạng tối thiểu 95% trong mô phỏng | Tỷ trọng nhu cầu quy đổi được phục vụ |

Không chọn cửa hàng dựa trên doanh số của giai đoạn đánh giá cuối. Số cửa hàng cuối cùng và cách dùng proxy lượng hàng cần thống nhất với phạm vi môn học; đề chưa làm rõ cách chuyển doanh số Rossmann thành sales volume.

Không khuyến nghị tạo SKU/category ở bước đầu. Nếu mở rộng sau này, tỷ trọng category và đơn giá category đều phải được công bố là synthetic và kiểm tra tổng doanh số sau phân bổ khớp dữ liệu gốc.

## 5. Cách kết hợp Rossmann và synthetic đề xuất

### 5.1. Luồng dữ liệu

1. Giữ nguyên raw ZIP; khi bắt đầu pipeline, giải nén vào `data/raw/`.
2. Parse `Date`, kiểm tra `(Store, Date)` và sắp xếp thời gian theo cửa hàng.
3. Join `train.csv` với `store.csv` bằng `Store`, kiểm tra quan hệ nhiều-ngày/một-cửa-hàng và tránh tăng số dòng ngoài ý muốn.
4. Tạo bảng synthetic cấp cửa hàng/ngày với cùng khóa `(Store, Date)`; cấu hình cấp cửa hàng có thể nằm trong bảng riêng.
5. Join để tạo dữ liệu phân tích; giữ nguyên `Sales` và các cột Rossmann, đặt tên synthetic có hậu tố `_sim`.
6. Dự báo `Sales`, quy đổi sang hàng tương đương, sau đó chạy mô phỏng tồn kho và tính reorder.

### 5.2. Các trường synthetic nên xây dựng

Bảng dưới là thiết kế đề xuất ban đầu để tham khảo. Phiên bản **đã triển khai** và miền giá trị thực tế nằm trong `reports/DATA_DICTIONARY.md` và `reports/tables/synthetic_data_dictionary.csv`: 21 cột `_sim` cùng `demand_units_proxy`, seed 20261008, RNG riêng từng cửa hàng. Initial stock độc lập doanh số tương lai; inventory theo lô/FEFO và cân bằng từng ngày; review 7 ngày, buffer 20% là baseline minh họa, chưa phải safety stock theo model.

| Trường dự kiến | Cấp độ / đơn vị | Logic dự kiến và mục đích |
|---|---|---|
| `discount_depth_sim` | Store–Date; tỷ lệ 0–1 | Dựa trên `Promo` thực và lịch `Promo2` được diễn giải theo thời gian; bằng 0 khi không có khuyến mãi, khoảng minh họa 5–25% khi có. Không thay thế `Promo` gốc |
| `avg_unit_price_sim` | Store–Date; tiền/đơn vị tương đương | Giá cơ sở dương theo loại cửa hàng và cấu hình synthetic, điều chỉnh theo discount. Không suy ra từ `Sales` của chính ngày cần dự báo |
| `lead_time_days_sim` | Store hoặc đơn đặt hàng; ngày lịch | Cấu hình nhà cung cấp và biến động có seed; phân biệt lead time dự kiến khi đặt hàng với lead time thực nhận |
| `initial_stock_units_sim` | Store; đơn vị tương đương | Khởi tạo từ phần lịch sử có sẵn trước thời điểm bắt đầu mô phỏng và số ngày tồn kho mục tiêu |
| `stock_on_hand_units_sim` | Store–Date; đơn vị tương đương | Cập nhật tuần tự từ tồn đầu ngày, hàng về, nhu cầu phục vụ và hàng hủy; không sinh ngẫu nhiên độc lập mỗi ngày |
| `on_order_units_sim` | Store–Date; đơn vị tương đương | Theo dõi đơn đã đặt nhưng chưa nhận, để tránh đặt trùng lượng hàng đang vận chuyển |
| `perishable_flag_sim`, `shelf_life_days_sim` | Store/pool hàng mô phỏng; boolean/ngày | Giả định đặc tính của pool hàng tương đương. Nếu mô phỏng hủy hàng do hết hạn phải theo dõi lô và ngày hết hạn |
| `weather_sensitivity_sim` | Store; hệ số | Cấu hình mức độ nhạy cảm synthetic; không khẳng định là ước lượng từ thời tiết thật |
| `temperature_sim` | Store–Date; °C | Mùa vụ theo ngày trong năm và nhiễu có seed; dùng cho kịch bản, không mặc định biết thời tiết thực trong tương lai |
| `demand_units_proxy` | Store–Date; đơn vị tương đương | `Sales / avg_unit_price_sim`; chỉ là lượng bán tương đương theo giả định quy đổi |

Các trường context có thể bổ sung vào model nếu có sẵn tại thời điểm dự báo và cải thiện validation. Tồn kho, lead time và shelf life chủ yếu phục vụ tầng quyết định replenishment. Thời tiết giả lập độc lập với doanh số thật không có bằng chứng mang tín hiệu dự báo; cần đánh giá có/không dùng và báo cáo đúng giới hạn.

### 5.3. Quy đổi và tính bổ sung hàng

```text
Actual equivalent sales[t] = Sales[t] / avg_unit_price_sim[t]
Forecast equivalent sales[t] = ForecastSales[t] / avg_unit_price_sim[t]

Inventory position = Stock on hand + On order - Backorders
Target stock = Expected equivalent demand over (lead time + review period)
               + Safety stock
Suggested order = max(0, Target stock - Inventory position)
```

- Tính tổng nhu cầu bằng dự báo từng ngày, có xét lịch đóng cửa; không mặc định ngày nào cũng có cùng nhu cầu.
- Giá của các ngày tương lai phải là giá/lịch khuyến mãi đã biết hoặc một kịch bản được công bố.
- Safety stock cần dựa trên phân phối sai số tích lũy của horizon tương ứng; không tự cộng khoảng dự báo ngày rồi xem đó là khoảng dự báo tổng có mức bao phủ chuẩn.
- Tồn đầu ngày là thông tin có trước bán hàng; tồn cuối ngày chỉ có sau khi xử lý ngày đó.
- Replenishment mô phỏng dùng dự báo và thông tin đã biết, không dùng doanh số thực của tương lai để đặt hàng.
- Khi replay, dùng lượng bán quy đổi từ Rossmann làm **proxy nhu cầu cho kịch bản**. Doanh số quan sát không cho biết đầy đủ nhu cầu bị mất do hết hàng.
- Tỷ lệ thiếu hàng, fill rate, holding cost và waste cost từ mô phỏng phải gắn nhãn **KPI mô phỏng**. Không diễn giải thành mức cải thiện tồn kho đã chứng minh tại Rossmann.

## 6. Nguyên tắc chia dữ liệu và đánh giá đề xuất

- Chia từ `train.csv` vì `test.csv` Kaggle không có nhãn `Sales` để tính lỗi tại workspace.
- Khung minh họa: train đến **08/05/2015**; validation **09/05/2015–19/06/2015**; holdout cuối **20/06/2015–31/07/2015**.
- Validation và holdout mỗi phần 42 ngày, có thể đánh giá 3 cửa sổ không chồng lấn dài 14 ngày bằng walk-forward. Khi refit, chỉ dùng dữ liệu trước forecast origin; không dùng holdout để chọn model/hyperparameter.
- Đã tạo split từ 30 cửa hàng đủ lịch: **342.720** dòng train, **12.180** validation, **12.180** holdout; tổng **367.080** dòng supervision với cửa sổ đầy đủ 14 ngày.
- Dùng direct multi-step: OriginDate là cuối ngày đã biết Sales, lịch sử cố định cho 14 target tiếp theo. Có **75** encoded predictors; imputer/scaler/one-hot chỉ fit train. Manifest chỉ rõ predictor allowlist.
- Đã đạt **18/18** audit: bảo toàn Sales, physical ranges, inventory mass balance, splits thời gian, đầy đủ 14 target, lag đúng ngày, future perturbation, prefix invariance và synthetic reproducibility. Kết quả: `reports/tables/validation_checks.csv`.
- Lag và rolling features phải shift trước khi tính. Dự báo nhiều bước không được lấy `Sales` thật của các ngày tương lai trong cùng cửa sổ làm lag.
- Không dùng `Customers` cùng ngày làm feature nếu lúc dự báo chưa biết số khách. Có thể nghiên cứu lag của `Customers` với chính sách nhiều bước phù hợp.
- Các trường `Open`, `Promo`, ngày lễ tương lai chỉ dùng khi lịch đã biết hoặc giả định lịch được công bố. Các thông tin mở đối thủ/Promo2 phải được áp dụng đúng thời điểm lịch sử.
- Với `Sales = 0`, MAPE không xác định: ghi chính sách tính, số dòng bị loại và báo cáo MAE/RMSE trên tập phù hợp. Không âm thầm loại ngày đóng cửa hay gán zero thành missing.
- Đã so sánh 4 baseline, HW7 và 3 biến thể HistGradientBoosting. Cấu hình tạm chọn là GB_match và q90 theo chi phí cơ sở. Thử q90_plus2 nếu có rủi ro giao trễ.
- Monitoring dùng replay theo thời gian của dữ liệu holdout để mô phỏng dữ liệu mới; đây không phải dữ liệu Rossmann phát sinh trong năm 2026.

## 7. Checklist bài tập và việc tiếp theo

- [x] Dùng phạm vi store–day, target `Sales`, horizon 14 ngày, lượng hàng tương đương cho bài tập hiện tại.
- [x] Xác định KPI và giả định mô phỏng ban đầu trong CAPSTONE.md.
- [x] Tạo `data/raw`, `data/processed`, `src`, `notebooks`, `reports`; giữ nguyên raw. `app` sẽ tạo khi bắt đầu deployment.
- [x] Tạo script kiểm tra dữ liệu tái lập: schema, missing, duplicate, date coverage và join.
- [x] Chọn 30 cửa hàng prototype bằng tiêu chí train-only, lưu danh sách và seed.
- [x] Sinh synthetic và lập data dictionary đầy đủ.
- [x] Thực hiện EDA, quality assessment, cleaning và transformation; có code/tài liệu từng task.
- [x] Chạy 4 notebook: 43 code cells, 0 error outputs; kiểm tra nbformat và tài liệu HTML có ảnh nhúng.
- [x] Baseline, model cổ điển vs ML, backtesting 14 ngày, MAE/RMSE/MAPE và prediction intervals trên validation.
- [x] Đã thử hai nhóm hàng mô phỏng, khóa CatBoost và q90 trước khi chấm holdout.
- [x] Đã triển khai và xác minh hai dịch vụ Render.
- [ ] Xác nhận phạm vi nhóm hàng với giảng viên.

## 8. Sản phẩm hiện có

| Sản phẩm | Trạng thái |
|---|---|
| PDF đề bài | Có trong workspace |
| ZIP Rossmann từ Kaggle | Giữ nguyên; 4 CSV đã giải nén và lưu hash |
| `PROJECT_PROGRESS.md` | Đã cập nhật sau bài tập chuẩn bị dữ liệu |
| Code từng task và runner | `src/eda.py`, `src/data_quality.py`, `src/data_cleaning.py`, `src/data_transformation.py`, `src/synthetic.py`, `run_assignment.py` |
| Tài liệu từng task | `reports/01_EDA.md`, `02_DATA_QUALITY.md`, `03_DATA_CLEANING.md`, `04_DATA_TRANSFORMATION.md`; có bản HTML ảnh nhúng |
| Dictionary/synthetic/cleaned/model-ready data | `reports/DATA_DICTIONARY.md`; Parquet trong `data/processed/` |
| 4 notebooks | Đã thực thi và lưu output; 43 code cells, 0 lỗi; audit ở `reports/tables/notebook_execution.json` |
| README, requirements, figures/tables/audits | Đã tạo |
| Forecasting model | data/processed/validation_model.joblib, replay_inputs.parquet, reports/tables/validation_plan.json |
| Dashboard, API, monitoring | dashboard.py, src/api.py, src/service.py, reports/tables/monitoring.csv |
| GitHub, cloud, báo cáo và slides | Repo demo riêng đã có main và render.yaml. PDF và slide V3 tại reports có link Render |

## 9. Quy ước cập nhật và nhật ký

Sau mỗi bước, cập nhật file hiện tại thay vì tạo một file tiến độ mới. Phân biệt **đề xuất**, **quyết định đã chốt**, **đang làm** và **đã kiểm chứng**. Chỉ đánh dấu hoàn thành khi có sản phẩm và kiểm tra tương ứng; ghi tên file/link và các vấn đề còn mở.

| Ngày | Công việc / kết quả | Quyết định và việc còn mở |
|---|---|---|
| 08/10/2026 | Đọc PDF 4 trang; xác định 8 module, yêu cầu dataset và deliverables | Đề chưa có deadline và chưa làm rõ cách quy đổi doanh số sang lượng hàng |
| 08/10/2026 | Người dùng đã tải `rossmann-store-sales.zip`; kiểm tra các file, cột, số dòng, date range, missing và zero Sales | Chưa giải nén/làm sạch; test không có nhãn; cần kiểm tra duplicate và coverage |
| 08/10/2026 | Tạo file tiến độ; đề xuất store–day, forecast Sales 14 ngày, prototype 30 cửa hàng và tầng tồn kho synthetic | Các lựa chọn vẫn là đề xuất; chưa sinh dữ liệu hoặc train model |
| 08/10/2026 | Thực hiện bài tập EDA, quality assessment, cleaning và transformation theo yêu cầu mới | Áp dụng cấu hình đề xuất cho prototype; giữ forecasting/deployment/monitoring cho bước capstone tiếp theo |
| 08/10/2026 | Audit full raw: 0 duplicate khóa; 33.121 cặp store–date thiếu; giữ zero-sales và outlier; impute có provenance | Không suy diễn zero-sales là stockout hoặc ngày thiếu là doanh số 0 |
| 08/10/2026 | Sinh synthetic/dictionary; tạo 367.080 direct-horizon rows, 75 encoded features; 18/18 checks đạt | Tồn kho là scenario; preprocessing train-only; đang kiểm tra 4 notebook có output |
| 08/10/2026 | Hoàn thành 4 notebook có output (43 code cells, 0 lỗi), 4 tài liệu task Markdown/HTML, dictionary, summary và README | Raw ZIP/4 CSV khớp hash; artifact Parquet đọc được; HTML nhúng ảnh; bài tập chuẩn bị dữ liệu đã hoàn thành |
| 08/10/2026 | Chuyển toàn bộ 16 Markdown cells trong 4 notebook sang tiếng Anh, rút gọn mô tả và đồng bộ template trong runner | Giữ code/output đã thực thi; cập nhật gói ZIP bài tập |
| 08/10/2026 | Chuyển 4 báo cáo theo task sang tiếng Anh, gồm nội dung phân tích và bảng giải thích; đồng bộ template sinh báo cáo và HTML | Giữ kết quả phân tích và cấu hình pipeline; cập nhật gói ZIP bài tập |
| 28/12/2026 | Đối chiếu PDF và tài liệu, thử 4 quy tắc trên 2.520 điểm trong train. [Đề xuất mở rộng](reports/EXTENSION_PLAN.md) và [kết quả](reports/tables/train_only_weekday_pilot.csv) | Chưa chọn model hay chính sách. Cần chốt cấp nhóm hàng, KPI và kiểm định ngoài mẫu |
| 28/12/2026 | Chạy src.validation trên CPU. GB_match đạt WAPE 8,05% trên 1.260 điểm. q90 giảm 30,21% chi phí mô phỏng nhưng tăng lượng thiếu. Thử thêm q90_plus2 khi giao trễ | [Báo cáo](reports/05_VALIDATION.md), [hướng dẫn](CAPSTONE.md). 6/6 tests đạt, HTTP localhost hoạt động. Chưa dùng holdout để chấm, chưa có live link |
| 28/12/2026 | Vòng 2 chạy CPU, benchmark boosting/MLP/ensemble, SHAP, scale, nhóm hàng, chọn CatBoost + q90. Holdout giảm MAE 5,77% so với GB_match và giảm chi phí 23,53% so với trailing20 khi giao đúng hạn | 12/12 kiểm thử đạt, [demo V2](DEMO.md) kiểm tra qua localhost và bản giải nén. Chưa dùng GPU, chưa kiểm tra Docker hay triển khai public |
| 28/12/2026 | Vòng 3 chạy 3 mạng PyTorch gọn, benchmark chọn mô hình trên 46.830 điểm, 24 chính sách và 200 lượt mô phỏng mỗi mức trễ. Đã tạo repo riêng minhE10/rossmann-demand-planning và đẩy bộ demo trên main | 17/17 kiểm thử đạt. Không thay CatBoost đã chốt. P05 hàng ngắn hạn giảm xuống 94,37% khi trễ 35%. Đã có PDF, slide, ZIP và cấu hình Render. Chưa có cloud live link |
| 28/12/2026 | GitHub xác nhận hai deployment thành công. check_deployment.py xác minh 30 cửa hàng, 5 origin, đơn 2.035,86, SHAP và 24 phương án. check_dashboard.py xác minh ba trang Streamlit công khai | Đã gắn link vào PDF, PPTX và tài liệu. Đây là replay lịch sử, không phát sinh đơn hàng thật |
| 28/12/2026 | Rà soát trước nộp, chạy lại 17 kiểm thử và hai kiểm tra Render, tính lại metric holdout, đối chiếu SHA của repo và 4 hash model/cấu hình | Repo demo thiếu nguồn huấn luyện và notebook. Cần chốt quy định tác giả, cấp nhóm hàng, báo cáo monitoring và tài liệu chính thức. Xem reports/08_SUBMISSION_AUDIT.md |
| 29/12/2026 | Vòng 4 thêm 300 kế hoạch nhóm hàng, ABC–XYZ, hòa vốn Q90/Q95, so sánh khoảng dự báo, PSI và thử huấn luyện lại. Hoàn thiện notebook 05–08, từ điển, PDF, PPTX và kịch bản demo | 22 kiểm thử đạt. Đã sửa lỗi đường dẫn Streamlit trên Linux. CI trên main và hai dịch vụ Render đạt ở bc3dd01. Xem reports/09_ROUND4.md |
