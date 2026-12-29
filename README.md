# Rossmann · Nhóm 24 · Dự báo doanh số và bổ sung hàng

**Bộ nộp** · [24.zip](https://github.com/minhE10/rossmann-demand-planning/blob/submission/Teams/24.zip) · [Báo cáo 22 trang](Teams/Detailed_Report.pdf) · [Bài trình bày 9 slide](Teams/Presentation.pptx) · [Phân công và rà soát mã](TEAM.md)

Chạy tại thư mục gốc của nhánh `submission` hoặc thư mục `Source` sau khi giải nén `24.zip`. Gói có sẵn dữ liệu đã xử lý của 30 cửa hàng. Lệnh có `--refit` huấn luyện lại CatBoost. Lệnh còn lại dùng mô hình đã lưu.

```powershell
python -m pip install -r requirements-replay.txt
python rerun.py --refit
python rerun.py
```

Hai lần chạy đối chiếu 1.260 dự báo, 899 dòng giám sát và 8 kịch bản tồn kho. Kết quả được lưu trong `results/refit` và `results/replay`. Hướng dẫn chạy lại từ ZIP Kaggle gốc cho 1.115 cửa hàng nằm trong tài liệu vòng 4.

## Tài liệu nghiên cứu mở rộng

**Vòng 4 · 29/12/2026** · [Kết quả và hướng dẫn chạy lại](reports/09_ROUND4.md) · [PDF 22 trang](reports/Rossmann_V4.pdf) · [19 slide](reports/Rossmann_V4.pptx) · [Từ điển](reports/DATA_DICTIONARY_V4.md) · [Kịch bản bảo vệ](reports/DEFENSE.md)

Nhánh [submission](https://github.com/minhE10/rossmann-demand-planning/tree/submission) cung cấp mã huấn luyện, tám [notebook](notebooks), kết quả và tài liệu. Nhánh [main](https://github.com/minhE10/rossmann-demand-planning/tree/main) phục vụ demo trên Render. [Chạy demo tại máy](DEMO.md) với ROSSMANN_FINAL=1. Xem [giám sát](notebooks/08_monitoring.ipynb) và [đơn fresh cửa hàng 69](https://rossmann-supply-api.onrender.com/planning?store=69&origin=2015-06-19&category=fresh).

CatBoost đạt WAPE 7,83% trên 30 cửa hàng trong 42 ngày holdout. Giao đúng lịch, chi phí mô phỏng 35 ngày giảm 23,53% so với mốc trung bình 28 ngày. Bản demo phát lại dữ liệu năm 2015. Hai nhóm hàng là phân bổ giả định. Nhóm 24 đã rà soát mã và kiểm tra các yêu cầu chức năng của dự án.

**Bản công khai đã kiểm tra trên Render** · [Dashboard](https://rossmann-supply-dashboard.onrender.com) · [Tài liệu API](https://rossmann-supply-api.onrender.com/docs) · [Ví dụ dự báo 14 ngày](https://rossmann-supply-api.onrender.com/forecast?store=69&origin=2015-06-19&days=14) · [Mô phỏng](https://rossmann-supply-api.onrender.com/scenarios)

## Lịch sử các vòng và bài chuẩn bị dữ liệu

**Vòng 3 • 28/12/2026** · [Kết quả và tái chạy](reports/07_ROUND3.md) · [PDF](reports/Rossmann_V3.pdf) · [Slide](reports/Rossmann_V3.pptx)

Đã chạy Monte Carlo với 24 phương án, kiểm tra chọn mô hình trên 1.115 cửa hàng và so sánh ba mạng PyTorch. Trên máy phát triển, [dashboard V3](http://127.0.0.1:8503) và [API V3](http://127.0.0.1:8002/docs) chạy tách biệt với bản cũ.

**Vòng 2 • 28/12/2026.** CatBoost đạt WAPE 7,83% trên holdout của 30 cửa hàng. Đã chạy riêng LightGBM trên validation đủ 1.115 cửa hàng. [Kết quả, giả định và tái chạy](reports/06_ROUND2.md) · [Hướng dẫn demo](DEMO.md) · ZIP demo riêng (archive).

**Vòng 1** · [Hướng dẫn chạy, thiết kế và giả định](CAPSTONE.md) · [Báo cáo](reports/05_VALIDATION.md) · [Biểu đồ](reports/figures/05_validation.png). Sau bước chuẩn bị dữ liệu, dùng `python -m src.validation` rồi `python -m pytest -q tests/test_validation.py`. Dashboard và API dùng chung mô hình, chạy độc lập ở localhost.

## Bài tập chuẩn bị dữ liệu

Phạm vi: **EDA → Data Quality Assessment → Data Cleaning → Data Transformation**. Mỗi task có Python code, notebook và tài liệu Markdown/HTML. Tài liệu tổng hợp: [reports/ASSIGNMENT_SUMMARY.md](reports/ASSIGNMENT_SUMMARY.md). Tiến độ capstone: [PROJECT_PROGRESS.md](PROJECT_PROGRESS.md).

Gói artifact: `CAPSTONE_DATA_PREPARATION.zip`, có code, notebook đã chạy, tài liệu, bảng/biểu đồ và dữ liệu processed. Không chứa bản sao raw Kaggle ZIP; khi giải nén để tái chạy, đặt `rossmann-store-sales.zip` vào project root. Dùng `python prepare_submission.py` để cập nhật gói sau khi thay đổi.

## Chạy project

Yêu cầu Python 3.11+ và file `rossmann-store-sales.zip` tại project root. Môi trường đã chạy dùng Python và phiên bản thư viện được lưu trong `reports/tables/environment.json`.

```powershell
python -m pip install -r requirements.txt
python run_assignment.py
```

Lệnh trên thực thi cả 4 notebook, lưu output và xuất tài liệu HTML có ảnh nhúng. Notebook client có thể cần Python kernel/loopback được phép trên môi trường của bạn.

Chạy code không khởi tạo notebook kernel:

```powershell
python run_assignment.py --code-only
```

Chạy từng task, theo thứ tự:

```powershell
python -m src.eda
python -m src.data_quality
python -m src.data_cleaning
python -m src.data_transformation
```

Sau khi chạy từng task, dùng `python run_assignment.py --export-only` để cập nhật HTML/tài liệu tổng hợp. Task 4 cần `prototype_clean.parquet` từ Task 3. Toàn bộ raw được đọc/giải nén từ ZIP có allowlist và lưu hash; không sửa nhãn nguồn.

## Cấu trúc

```text
Project/
  PROJECT_PROGRESS.md
  README.md
  requirements.txt
  run_assignment.py
  rossmann-store-sales.zip
  src/                    # Code riêng cho mỗi task + helpers/synthetic
  notebooks/              # 4 notebook có output khi chạy mặc định
  data/raw/               # 4 CSV nguyên gốc, gitignored
  data/processed/         # Cleaned, synthetic, direct-feature và model-ready Parquet
  reports/                # 4 tài liệu task + dictionary + summary, Markdown/HTML
    figures/              # PNG standalone
    tables/               # CSV/json: thống kê, audits, manifests, splits, environment
```

## Dữ liệu và phạm vi

- Toàn bộ 1.017.209 dòng train và 41.088 dòng test được kiểm tra/làm sạch.
- Prototype 30 cửa hàng chọn phân tầng StoreType/Assortment bằng dữ liệu trước 09/05/2015, seed 20261008.
- Target là **Sales (doanh số)**, cấp cửa hàng–ngày, horizon 14 ngày; lượng hàng là proxy từ giá bình quân synthetic.
- Train target đến 08/05/2015; validation 09/05–19/06; holdout 20/06–31/07. Kaggle test không có nhãn để tính accuracy.
- EDA doanh số chỉ dùng phần train. Quality assessment kiểm tra full schema/coverage và nhãn bất thường, không chọn model bằng holdout.
- Không tự gán Sales=0 cho ngày thiếu; không xóa ngày đóng cửa hoặc stockout giả định; không winsorize outlier tự động.
- Dictionary: [reports/DATA_DICTIONARY.md](reports/DATA_DICTIONARY.md). Synthetic supply-chain là scenario có giả định công khai.

## Dùng output cho modeling sau này

`prototype_transformed.parquet` là bảng phân tích, có Sales và history_last của cùng ngày nên **không lấy cả bảng làm X**. Dùng `direct_features.parquet` hoặc `model_train/validation/holdout.parquet` với OriginDate/TargetDate/Horizon rõ ràng.

Trong model-ready files, chỉ chọn `encoded_feature_names` từ `reports/tables/feature_manifest.json` làm predictors. Các cột Store/OriginDate/TargetDate/Horizon/Sales/SalesLog1p ở đầu file là metadata/labels. Preprocessor đã fit train, lưu ở `data/processed/preprocessor.joblib`; dùng lại để transform, không fit trên validation/holdout.

Features lịch sử dùng dữ liệu đến **cuối ngày origin** cho toàn bộ horizon, phù hợp direct multi-step. Các target-day Open/Promo/giá dùng giả định đã biết lịch; Customers cùng ngày, synthetic weather thực hiện ngẫu nhiên, demand proxy và tồn kho/outcome không được dùng làm predictor.

## Kiểm chứng

Kiểm tra bảo toàn nhãn, khóa và many-to-one join, chronological split, cửa sổ đầy đủ 14 ngày, finite encoded features, positive prices, cân bằng tồn kho và ngày nguồn của lag. Thêm can thiệp Sales tương lai, cắt bỏ tương lai và chạy lại cùng seed để phát hiện leakage/không tái lập. Kết quả: `reports/tables/validation_checks.csv` và `notebook_execution.json`.

Các task dừng nếu gặp bất thường schema hoặc duplicate khóa xung đột. Đây là pipeline cho dataset đã kiểm tra, chưa phải hệ thống ingest tự động mọi biến thể dữ liệu.
