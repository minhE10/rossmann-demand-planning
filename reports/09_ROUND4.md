# Vòng 4 • Từ dự báo đến quyết định đặt hàng

**Bản kỹ thuật ngày 29/12/2026.** [Dashboard](https://rossmann-supply-dashboard.onrender.com) · [API](https://rossmann-supply-api.onrender.com/docs) · [Báo cáo](Rossmann_V4.pdf) · [Slide](Rossmann_V4.pptx) · [Hướng dẫn bảo vệ](DEFENSE.md) · [Từ điển](DATA_DICTIONARY_V4.md)

## 1. Phạm vi nghiệm thu

| Yêu cầu | Bằng chứng | Giới hạn cần nêu |
|---|---|---|
| Dữ liệu và nghiệp vụ | [Từ điển hợp nhất](DATA_DICTIONARY_V4.md), 21 cột giả lập, 2 nhóm, 30 cửa hàng | Sales là doanh số, thiếu nhãn lượng bán và tồn kho thật theo SKU |
| EDA | [Notebook 01](../notebooks/01_eda.ipynb), hình STL và ACF trong PDF | Promo có liên hệ với doanh số, chưa xác định tác động nhân quả |
| Làm sạch | [02](../notebooks/02_data_quality.ipynb), [03](../notebooks/03_data_cleaning.ipynb), [18 kiểm tra](tables/validation_checks.csv) | Phân biệt vắng dòng với mở cửa bán bằng 0 |
| Đặc trưng | [04](../notebooks/04_data_transformation.ipynb), [cấu hình chốt](tables/round2_selection.json) | 75 biến chuẩn bị, CatBoost dùng 19 biến, lịch được coi là đã biết |
| Mô hình | [05](../notebooks/05_model_development.ipynb), [06](../notebooks/06_model_evaluation.ipynb), [so sánh](06_ROUND2.md) | Giữ nguyên mô hình, chưa có kỳ kiểm định độc lập tiếp theo |
| Triển khai | [Mã demo](https://github.com/minhE10/rossmann-demand-planning/tree/bc3dd014e0476f8df452c7d364d8bdc9376d03b4), [kiểm thử Linux và Docker](https://github.com/minhE10/rossmann-demand-planning/actions/runs/52429884221) | Hai dịch vụ dùng chung phiên bản và dữ liệu lịch sử. GitHub Actions và Render khởi chạy độc lập sau push |
| Giám sát | [08](../notebooks/08_monitoring.ipynb), [sự kiện](tables/v4_incidents.csv), [thử huấn luyện lại](tables/v4_challenge.csv) | Phát lại nhãn theo ngày, dừng ở đề nghị điều tra |
| Đặt hàng và trình bày | [07](../notebooks/07_inventory.ipynb), [đơn](tables/v4_cards.csv), PDF 22 trang, PPTX 19 slide có ghi chú | Cần xác nhận thông tin nhóm, quy định AI và quyền truy cập của người chấm |

## 2. Kết quả quan trọng

**Mô hình đã khóa.** Trên 1.260 quan sát không lặp ngày-cửa hàng, MAE 523,74, RMSE 761,62, MAPE 8,46% với 1.104 mẫu dương, WAPE 7,83%. Kết quả thuộc holdout vòng 2. Dù bao phủ ngày mở đạt 94,47%, riêng ngày thứ 13 chỉ đạt 77,78%. [So sánh trên validation](tables/v4_intervals.csv) cho thấy khoảng đang dùng có pinball loss 104,35 so với 104,47 cho conformal và 106,58 cho hai biên bất đối xứng.

**Tồn kho.** Giao đúng lịch, Q90 giảm 23,53% chi phí mô phỏng so với trung bình 28 ngày cộng đệm 20% trên 35 ngày holdout. Lượng thiếu tăng từ 1.004 lên 1.067 đơn vị. Nếu mục tiêu là giảm thiếu, Q95 giảm thêm khoảng 507 đơn vị so với Q90 với chi phí tăng 872 điểm. Khi mọi đơn trễ hai ngày, Q90 chỉ đáp ứng 90,11%, thêm hai ngày dự trữ đạt 97,98%.

**Điểm hòa vốn.** Tại validation giữ nguyên luồng tồn, đổi hệ số thiếu hàng. Hai đường Q90 và Q95 cắt nhau ở 3,125. Mặc định 3, Q90 tiết kiệm 16.655 điểm so với mốc. Giả sử kinh phí 5.000 điểm trong 35 ngày, ROI là 233,1%. Đây là phép tính theo giả định. So sánh cặp này chưa tối ưu mọi phương án. [Dữ liệu độ nhạy](tables/v4_costs.csv).

**Cửa hàng và nhóm.** Có 300 kế hoạch và 4.200 dòng ngày với từng nhóm. AX 2, AY 13, AZ 2, BY 8, CX 3, CY 2. Hai cửa hàng AZ là 123 và 299. Đơn fresh của cửa hàng 69 ngày 19/06/2015 là 526,34 đơn vị. Cần xử lý riêng 66,05 đơn vị có nguy cơ thiếu trước khi nhận. [API ví dụ](https://rossmann-supply-api.onrender.com/planning?origin=2015-06-19&store=69&category=fresh).

**Giám sát.** Cửa hàng 83, 869 và 1088 có cảnh báo ở hai cửa sổ độc lập về ngày. SchoolHoliday có PSI ≥ 0,20 tại 16/29 mốc chồng lấn. Kiểm tra lịch và nhãn trước khi đề nghị huấn luyện lại. Mô hình mới thắng 1/3 kỳ hồi cứu, WAPE gộp từ 9,006% xuống 8,986%. Giữ mô hình hiện hành.

## 3. Chạy lại

Mở [nhánh submission](https://github.com/minhE10/rossmann-demand-planning/tree/submission) hoặc giải nén ROSSMANN_SUBMISSION_V4.zip. Chạy tại thư mục gốc. Dùng môi trường Python riêng cho mỗi mục đích. Máy kiểm thử huấn luyện dùng Windows, Python 3.14.3. Demo CI và Docker dùng Python 3.12. [Môi trường chuẩn bị dữ liệu](tables/environment.json).

### Kiểm tra với mô hình đã lưu

Không cần raw. Cài thêm nbclient, nbformat và ipykernel nếu chạy notebook. Lệnh cuối tạo lại các tệp 05–08, nên lưu riêng thay đổi cá nhân trước khi chạy.

```powershell
python -m pip install -r requirements-demo.txt pytest httpx nbformat nbclient ipykernel
python -m pytest -q tests/test_round4.py
python make_round4_notebooks.py
```

Xem [DEMO](../DEMO.md) để khởi động tại máy. Đặt ROSSMANN_FINAL=1 cho dashboard V4. Kiểm tra dịch vụ công khai bằng hai lệnh sau.

```powershell
python check_deployment.py --api https://rossmann-supply-api.onrender.com --dashboard https://rossmann-supply-dashboard.onrender.com
python -X utf8 check_dashboard.py https://rossmann-supply-dashboard.onrender.com
```

### Tạo lại từ đầu

Dùng bản sao riêng vì các bước sẽ ghi lại bảng kết quả, notebook và trọng số. Tải [Rossmann Store Sales](https://www.kaggle.com/competitions/rossmann-store-sales/data) theo quyền của bạn, đặt rossmann-store-sales.zip ở thư mục gốc. ZIP có train.csv, test.csv, store.csv, sample_submission.csv ở cấp đầu. So với [hash bản gốc](tables/raw_manifest.json) trước khi chạy. Bước kiểm định cuối chỉ đánh giá cấu hình đã khóa. Không dùng để chọn lại tham số.

```powershell
python -m pip install -r requirements-round4.txt
$env:PYTHONUTF8='1'
$env:OMP_NUM_THREADS='3'
python run_assignment.py
python -m src.validation
python -m src.round2
python -m src.scale
python -m src.categories
python -m src.holdout
python -m src.r3_routing
python -m src.r3_neural
python -m src.r3_supply
python -m src.round4
python make_round4_notebooks.py
python make_dictionary.py
python -m pytest -q tests
python make_final.py
python prepare_demo.py
```

Các kiểm thử đời đầu cần bảng và mô hình trung gian tạo trên máy. Không nạp joblib không rõ nguồn. PDF và slide dùng nội dung biên tập theo số liệu đã chốt nên cần rà lại khi thay thí nghiệm. Xem [phạm vi vòng 3](07_ROUND3.md) cho thí nghiệm 1.115 cửa hàng và giao trễ.

## 4. Điều kiện trước khi nộp

Đề yêu cầu mã do thành viên viết. Bộ này có phần do AI tạo. Cần xác nhận quy định của giảng viên và ghi đúng đóng góp. Nếu chỉ cho phép mã tự viết, thành viên cần tự triển khai các phần liên quan. Chưa có xác nhận quy đổi hai nhóm được chấp nhận thay cho số lượng theo sản phẩm. Nếu cần nhãn thật, phải dùng nguồn có dữ liệu theo sản phẩm. Repo riêng cần cấp quyền đọc cho người chấm được chỉ định. Các tài liệu trước vòng 4 mô tả trạng thái tại thời điểm viết.

## 5. Nhật ký tái lập ngày 29/12/2026

- Bản sao sạch từ mã huấn luyện 333b766 dùng ZIP gốc trên máy và các thư viện Python đã cài. Chạy lại run_assignment.py, src.validation, src.round2, src.holdout và src.round4. Bốn notebook đầu có 43 ô mã. Bốn notebook sau có 14 ô mã, gồm đối chiếu 899 dòng monitoring và 1.740 dòng cửa hàng–nhóm–ngày theo cửa sổ 14 ngày.
- So sánh trực tiếp 16 CSV với bản chốt. Cả round2_metrics.csv, 6 bảng holdout và 9 bảng V4 đều giống từng byte. Hash nhị phân round2_models.joblib giữa hai lần huấn luyện có khác. Chỉ dùng hash của tệp gốc để xác thực đúng phiên bản đã lưu, dùng dự báo và bảng điểm để đánh giá tính tái lập. Các thử nghiệm quy mô và Monte Carlo dùng kết quả đã lưu ở vòng trước.
- API và sáu trang Streamlit đã được kiểm tra bằng HTTP và phiên WebSocket trên bản main bc3dd01. Script kiểm tra không tạo đơn thật. Thời điểm kiểm tra không bảo đảm uptime liên tục.
- Tập tin [bằng chứng tái lập](tables/reproduction_v4.json) liệt kê các tệp đã so với bản huấn luyện lại và số ô đã chạy từng notebook.
