# Vòng 3 • Rủi ro giao hàng, tần suất đặt và chọn mô hình

**Demo công khai trên Render** · [Dashboard](https://rossmann-supply-dashboard.onrender.com) · [FastAPI](https://rossmann-supply-api.onrender.com/docs). Đã kiểm tra ba trang, dự báo 14 ngày, giải thích SHAP và 24 phương án qua kết nối công khai.

[Báo cáo PDF](Rossmann_V3.pdf) · [Slide PowerPoint](Rossmann_V3.pptx) · Gói demo (archive) · [GitHub riêng](https://github.com/minhE10/rossmann-demand-planning)

## Quyết định

- Giữ CatBoost vòng 2 làm mô hình demo. WAPE 7,83% là kết quả holdout **vòng 2**. Các thử nghiệm mới đều hồi cứu trên dữ liệu trước 09/05/2015. Không coi các ngày cũ là holdout mới.
- Không tự chuyển sang trung vị chỉ vì cửa hàng từng thiếu ngày. Lợi thế của quy tắc này không ổn định qua các giai đoạn.
- Khi giả định 15% đơn giao trễ hai ngày và 25 điểm phí mỗi đơn, thử rà soát 4 ngày với Q90 và hai ngày dự trữ cho cả hai nhóm hàng. Theo dõi lượng hủy của hàng hạn ngắn.
- Nếu 35% đơn trễ, nhóm hạn 8 ngày không duy trì ngưỡng P05 của fill rate ở 95% trong kỳ kiểm tra. Cần thử phương án vận tải hoặc nhà cung cấp dự phòng trước khi triển khai thực tế.

## 1. Chọn mô hình theo cửa hàng

Lập dự báo tại 27/03, 10/04, 24/04/2015, mỗi lần 14 ngày, không chồng lấn. Huấn luyện đến 27/03, giữ mô hình cố định và cập nhật lịch sử. Biết trước lịch mở, Promo và ngày nghỉ. Đầu vào cần đủ 84 ngày lịch sử và 14 ngày có nhãn để chấm. Các dòng thiếu không được biến thành số 0.

| Phương pháp | WAPE 1.115 cửa hàng | WAPE 181 cửa hàng từng thiếu ngày |
|---|---:|---:|
| LightGBM | 10,68% | 10,09% |
| Trung vị cùng thứ và Promo | 12,59% | 11,79% |
| Dùng trung vị tại cửa hàng thiếu ngày, còn lại dùng LightGBM | 10,94% | 11,79% |
| Trung bình hai dự báo | 11,10% | 10,43% |
| Chọn theo MAE cộng dồn những kỳ đã biết tại từng cửa hàng | 10,96% | 10,40% |

Phương án cuối dùng LightGBM khi hòa hoặc chưa có lịch sử chấm. Trên ba kỳ, WAPE của LightGBM lần lượt 15,22%, 9,70% và 7,49%. Quy tắc trung vị thắng ở kỳ thứ hai nhưng thua ở hai kỳ còn lại. [Điểm từng kỳ](tables/r3_routing.csv) · [MAE từng cửa hàng](tables/r3_store_mae.csv).

## 2. Benchmark PyTorch

Trên 30 cửa hàng gốc, cùng mốc và 1.260 dòng, CatBoost đạt 8,99% WAPE, trung vị 12,02%, TFT 13,81%, PatchTST 15,26%, NHITS 16,84%. Đây là ba phiên bản gọn tự triển khai, không đại diện cho mức tối ưu của kiến trúc. Không dùng AutoML. Thư viện NeuralForecast 0.1.0 sẵn có lỗi khi import với Lightning hiện tại. Kaggle Manager V2 phản hồi trên localhost nhưng cấu hình đang dùng cho Flash OPW. Đã chạy CPU, không gửi dữ liệu lên Kaggle hay thay đổi phiên OPW.

Mỗi mạng dùng chuỗi 84 ngày chuẩn hóa theo trung bình và độ lệch chuẩn riêng của lịch sử, 12 epoch, AdamW, batch 128, sai số tuyệt đối trên ngày mở, seed 20261008. NHITS gồm ba khối phần dư với pooling 7/2/1 và nội suy 2/7/14 nút. PatchTST dùng patch 14, bước 7 và hai lớp encoder. TFT giản lược dùng lựa chọn biến, LSTM encoder/decoder và attention có mặt nạ thời gian. TFT thêm thông tin mở cửa, Promo, nghỉ học và thứ trong tuần. Không có biến tĩnh trong bản TFT này. CatBoost có thêm đặc trưng lịch và thống kê cùng thứ. Khác biệt đầu vào là một hạn chế khi so sánh. [Metrics](tables/r3_neural.csv) · [Dự báo](tables/r3_neural_predictions.csv) · [Loss](tables/r3_training.csv).

## 3. Monte Carlo và chính sách bổ sung hàng

Huấn luyện một CatBoost riêng bằng origin hàng ngày tới 21/11/2014 để hỗ trợ chu kỳ khác thứ Sáu. Hiệu chỉnh sai số trên các origin từ 21/11/2014 đến 16/01/2015 có nhãn hết 30/01. Các cửa sổ hiệu chỉnh có chồng lấn. Khởi động mô phỏng từ 31/01 đến 27/02 bằng tồn ban đầu tương đương 9 ngày bình quân quá khứ. Chọn cấu hình trên 28/02–27/03 rồi giữ nguyên để xem hiệu quả 28/03–24/04, không đặt lại tồn. Đây là so sánh các chính sách chạy liên tục, không mô phỏng việc đổi chính sách ngay tại biên hai kỳ.

Mỗi nhóm có hai loại giả định, theo [từ điển vòng 2](06_ROUND2.md). Hạn dùng 8 hoặc 45 ngày. Tỷ trọng doanh số hàng ngắn hạn 25%, tăng lên 35% khi Promo. Nhóm dài hạn nhận phần còn lại. Sử dụng giá giả lập, nhu cầu quy đổi và phí theo nhóm. Không có dữ liệu hàng hóa theo SKU hay lô thực tế.

- Thử chu kỳ rà soát 1, 2, 4, 7 ngày. Mỗi chu kỳ thử Q80, Q90, Q95, Q99, Q90 thêm 1 hoặc 2 ngày bình quân của 28 ngày trước. Tổng 24 phương án. Hai cấu hình dự trữ bổ sung được thêm sau khi xem đợt thử đầu, vì thế toàn bộ kết quả vòng 3 mang tính thăm dò.
- Với T bằng thời gian giao dự kiến cộng chu kỳ, dự trữ cơ sở bằng phân vị không âm của sai số tương đối tích lũy T ngày nhân dự báo quy đổi T ngày chặn dưới ở 1. Đơn đặt bằng phần thiếu của mức mục tiêu sau khi trừ tồn và đơn đang về. Không dùng ngày giao thực tế tương lai. Phục vụ lô sắp hết hạn trước, hàng thiếu không chuyển ngày sau. Kiểm tra cân bằng tồn và hàng đang về.
- Mỗi xác suất trễ 0%, 15%, 35% có 200 đường mô phỏng. Sinh số đều độc lập theo ngày, cửa hàng và lượt chạy. So sánh các chính sách trên cùng số ngẫu nhiên. Đơn trễ chỉ về muộn 2 ngày. Khi xác suất bằng 0, các lượt giống nhau. Không mô phỏng cú sốc chung giữa các cửa hàng. Chỉ thay đổi giao hàng, giữ nguyên nhu cầu lịch sử quy đổi.
- Mỗi điểm chi phí là đơn vị quy ước. Tổng bằng 0,02 × tồn cuối ngày cộng 3 × lượng thiếu cộng 1 × lượng hủy cộng phí × số đơn dương. Phí mỗi đơn là 0, 25 hoặc 100. Chưa tính giá trị thanh lý cuối kỳ và ghép nhiều nhóm vào cùng chuyến xe.
- Chọn phương án có chi phí bình quân thấp nhất trong nhóm có phân vị 5% tỷ lệ đáp ứng toàn mạng đạt ít nhất 95%. P05 mô tả rủi ro giữa các lượt mô phỏng, không phải khoảng tin cậy của hiệu quả kinh doanh thật.

### Kỳ kiểm tra khi mỗi đơn tốn 25 điểm

| Hạn dùng | Trễ | Chu kỳ, phân vị, ngày thêm | Chi phí chọn | Mốc 7 ngày Q90 | Fill TB | P05 fill |
|---|---:|---|---:|---:|---:|---:|
| 8 ngày | 0% | 4, Q95, 0 | 13.517 | 15.408 | 98,20% | 98,20% |
| 8 ngày | 15% | 4, Q90, 2 | 19.180 | 28.438 | 97,72% | 96,35% |
| 8 ngày | 35% | 1, Q90, 2 | 31.139 | 43.088 | 95,78% | **94,37%** |
| 45 ngày | 0% | 2, Q95, 0 | 32.080 | 42.704 | 98,34% | 98,34% |
| 45 ngày | 15% | 4, Q90, 2 | 37.610 | 72.357 | 98,73% | 98,02% |
| 45 ngày | 35% | 4, Q90, 2 | 47.224 | 99.524 | 97,46% | 96,64% |

Với hàng hạn ngắn và 15% đơn trễ, lượng thiếu giảm từ 6.097 xuống 1.954 nhưng lượng hủy tăng từ 1.782 lên 2.377. Khi phí lên 100 và 35% đơn trễ, phương án được chọn cho hàng ngắn hạn còn tốn hơn mốc 30.290 điểm trong kỳ kiểm tra. Không áp dụng một lịch chung cho mọi điều kiện.

### Từ điển kết quả Monte Carlo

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

[Bảng đầy đủ](tables/r3_supply.csv) · [Chính sách được chọn](tables/r3_selected.csv) · [Mã mô phỏng](../src/r3_supply.py).

## Tái chạy và demo

Dùng dữ liệu đã xử lý vòng 2. Môi trường mới cài requirements-round3.txt. Tại máy hiện tại có thể dùng lệnh sau. make_brief.py dùng Arial của Windows và phần diễn giải số liệu đã chốt, cần cập nhật nếu đổi kết quả thí nghiệm.

```powershell
$env:PYTHONPATH=(Resolve-Path .runtime/boost).Path + ';' + (Resolve-Path .runtime/slides).Path
$env:LOKY_MAX_CPU_COUNT='4'
python -m src.r3_routing
python -m src.r3_neural
python -m src.r3_supply
python -m pytest -q tests
python make_brief.py
python prepare_demo.py
```

Demo V3 đang chạy [dashboard](http://127.0.0.1:8503) và [API](http://127.0.0.1:8002/docs) trên máy làm việc. [Hướng dẫn](../DEMO.md) dùng cổng tùy chọn khi khởi động lại. Mở Rủi ro giao hàng, giữ 15% và phí 25, sau đó đổi sang 35% để minh họa cảnh báo P05. Trang So sánh mô hình hiển thị hai benchmark riêng.

[Repo demo](https://github.com/minhE10/rossmann-demand-planning) chỉ chứa bộ triển khai đã lọc. Mã thí nghiệm và kết quả đầy đủ ở workspace. Cần bổ sung thông tin nhóm, kiểm tra quy định tự viết mã và xác nhận live link trước khi nộp.
