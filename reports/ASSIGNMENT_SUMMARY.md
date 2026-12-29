# Bài tập Capstone — EDA, Data Quality, Cleaning và Transformation

Ngày: 08/10/2026. Nguồn yêu cầu: ảnh bài tập và PDF Retail Demand Forecasting for Inventory Optimization.

## Phạm vi đã thực hiện

Đã thực hiện đủ 4 task, có code, notebook được chạy và tài liệu cho từng task. Dữ liệu raw Rossmann được giữ nguyên; full train/test được kiểm tra và làm sạch; prototype 30 cửa hàng dùng cho synthetic và feature engineering. Forecast horizon 14 ngày, target Sales cấp store–day. Chưa huấn luyện forecasting model, deployment hay monitoring vì chưa thuộc bài tập hiện tại.

| Task | Notebook | Code | Tài liệu |
|---|---|---|---|
| EDA | `notebooks/01_eda.ipynb` | `src/eda.py` | [01_EDA.md](01_EDA.md) / HTML |
| Quality | `notebooks/02_data_quality.ipynb` | `src/data_quality.py` | [02_DATA_QUALITY.md](02_DATA_QUALITY.md) / HTML |
| Cleaning | `notebooks/03_data_cleaning.ipynb` | `src/data_cleaning.py` | [03_DATA_CLEANING.md](03_DATA_CLEANING.md) / HTML |
| Transformation | `notebooks/04_data_transformation.ipynb` | `src/data_transformation.py` + `src/synthetic.py` | [04_DATA_TRANSFORMATION.md](04_DATA_TRANSFORMATION.md) / HTML |

## Kết quả quan trọng

- Raw train: 1,017,209 dòng, 1115 cửa hàng; duplicate khóa: 0.
- Có 33,121 ngày–cửa hàng chưa quan sát ở 181 cửa hàng; không gán nhãn zero cho ngày thiếu.
- Giữ 172,817 ngày đóng cửa có Sales=0; gắn warning cho 54 ngày mở cửa nhưng Sales=0.
- Impute 3 khoảng cách đối thủ và 11 Open test bằng reference train, kèm indicator/audit.
- Giữ nguyên toàn bộ Sales thực. Prototype 28,260 dòng; không có ngày thiếu trong mẫu đã chọn.
- Sinh 21 cột synthetic `_sim` cùng demand proxy có dictionary đầy đủ; price, discount, lead time, stock, shelf life và weather đều gắn nhãn giả lập.
- Tạo 367,080 dòng supervision trực tiếp 14 ngày và 75 predictor encoded; preprocessing chỉ fit train.
- 18/18 audit checks đạt, gồm bảo toàn nhãn, cân bằng tồn kho, chronological splits, ngày nguồn của lag, future perturbation, prefix invariance và reproducibility.

## Cách xem và tái chạy

Mở 4 notebook để xem code và output. Mở 4 HTML tài liệu trong trình duyệt để đọc/in; biểu đồ được nhúng vào HTML nên không cần đường dẫn ảnh riêng. Markdown là bản dễ sửa. Data dictionary nằm ở [DATA_DICTIONARY.md](DATA_DICTIONARY.md). README ở project root mô tả các lệnh chạy và cấu trúc output.

Chạy `python run_assignment.py` từ project root để tái tạo toàn bộ output và notebook đã thực thi; `--code-only` để chạy các task không khởi tạo kernel. Mỗi notebook có thể chạy lại task tương ứng; Tasks 3–4 cần dữ liệu của bước trước.

## Giới hạn cần trình bày khi nộp

Sales là doanh số, không phải units thực. Inventory/reorder là scenario trên lượng hàng tương đương, chưa chứng minh tối ưu tồn kho tại Rossmann. Không có SKU/category/region thực. Open/Promo/price tương lai được giả định biết lịch. Thời tiết synthetic không được đưa vào model như tín hiệu đo lường thực. Buffer tồn kho 20% chỉ là baseline, chưa dùng forecast uncertainty. Các bước model/backtesting thực tế, deployment và monitoring vẫn còn trong capstone đầy đủ.

Đề yêu cầu code do thành viên nhóm viết. Nhóm cần nắm rõ logic xử lý và các giả định để giải thích khi trình bày.
