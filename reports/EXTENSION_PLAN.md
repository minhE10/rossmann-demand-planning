# Từ dự báo doanh số đến quyết định đặt hàng

Đề xuất ngày 28/12/2026 dựa trên đề bài, trang 1–4 (Retail FMCG Demand Forecasting Project Announcement), [tiến độ](../PROJECT_PROGRESS.md), [EDA](01_EDA.md), [biến đổi dữ liệu](04_DATA_TRANSFORMATION.md) và [dictionary](DATA_DICTIONARY.md). Chỉ thử nghiệm ở mục 1 đã chạy. Các phần còn lại là thiết kế để nhóm cân nhắc và tự triển khai theo yêu cầu tác giả mã nguồn của môn học.

## 1. Thử nghiệm sơ bộ trên tập train

30 cửa hàng × 6 cửa sổ liên tiếp × 14 ngày = 2.520 điểm dự báo từ 14/02 đến 08/05/2015. Mỗi lần dự báo dùng dữ liệu đến hết thứ Sáu trước cửa sổ. Giả định biết Open và Promo tương lai, đặt dự báo bằng 0 khi đóng cửa. Không đọc nhãn validation hoặc holdout cho thử nghiệm này.

| Quy tắc | MAE | WAPE | Sai lệch trung bình |
|---|---:|---:|---:|
| Lặp tuần gần nhất cho cả hai tuần | 1.679,1 | 25,56% | −1.241,9 |
| Lấy Sales đúng 14 ngày trước ngày đích | 1.139,9 | 17,35% | −365,2 |
| Trung vị cùng cửa hàng và thứ | 1.171,1 | 17,82% | −87,0 |
| Trung vị cùng cửa hàng, thứ và Promo | **677,7** | **10,31%** | −160,9 |

Hai trung vị dùng ngày mở cửa trong 84 ngày gần nhất tính đến ngày lập dự báo. Nếu thiếu nhóm Promo thì dùng trung vị cùng thứ, nếu vẫn thiếu thì lấy Sales ngày đích trừ 14 ngày. WAPE bằng tổng sai số tuyệt đối chia tổng Sales. Sai lệch bằng dự báo trừ thực tế, tính trên mọi ngày. [CSV từng cửa sổ](tables/train_only_weekday_pilot.csv) lưu tổng để tính lại.

Thêm Promo giảm MAE 42,1% so với trung vị cùng thứ và thắng cách lấy trễ 14 ngày ở 5/6 cửa sổ. Tuy nhiên, dự báo trung bình hụt nhiều hơn cách dùng trung vị cùng thứ. Nên kiểm tra liệu cách giảm sai số này có làm tăng thiếu hàng. Riêng cửa sổ bắt đầu 28/03 có MAE tới 1.291,5 ngay cả với Promo. Tách lỗi theo ngày lễ, ngày liền kề và lịch mở cửa trước khi giải thích nguyên nhân. Đây là phân tích thăm dò trên train, chưa dùng để công bố hiệu quả ngoài mẫu.

## 2. Các điểm cần chốt để bám sát đề

- **Cấp sản phẩm.** Đề trang 1 và 3 hỏi lượng hàng theo sản phẩm hoặc nhóm hàng tại cửa hàng. Rossmann chỉ có doanh số. Xác nhận với giảng viên việc dùng đơn vị tương đương theo cửa hàng. Để demo sát đề hơn, thử hai nhóm giả lập có hạn dùng ngắn và dài. Sinh tỷ trọng doanh thu theo lịch và cấu hình cửa hàng, tổng bằng 1. Phân bổ dự báo bằng tỷ trọng biết tại thời điểm đặt, chia từng phần cho giá nhóm dương. Đối chiếu tổng doanh thu nhóm với Sales gốc. Cập nhật dictionary và thử nhiều tỷ trọng. Chỉ đánh giá độ chính xác thực ở cấp cửa hàng. Không dùng Assortment làm nhãn nhóm hàng.
- **KPI.** Đề xuất mục tiêu minh họa fill rate 95% = tổng lượng phục vụ / tổng nhu cầu quy đổi. Báo cáo riêng tỷ lệ ngày thiếu hàng trong các ngày có nhu cầu và tỷ lệ chu kỳ không thiếu hàng. Phân vị 95% của nhu cầu không tự đảm bảo fill rate 95%.
- **Thời điểm đặt.** Mã mô phỏng đặt đầu ngày trước bán hàng. Dùng dự báo lập cuối hôm trước, lấy ngày đặt làm h=1. Với lịch review 7 ngày và lead time L từ 2 đến 7 ngày, cộng nhu cầu từ h=1 đến h=L+7. Tính tồn khả dụng sau nhận và loại hàng hết hạn, cộng hàng đang về đúng một lần.
- **Phần bắt buộc còn lại.** So sánh ETS theo cửa hàng với mô hình cây dùng chung như LightGBM, chạy walk-forward, MAE/RMSE/MAPE và khoảng dự báo. MAPE chỉ tính Sales dương và công bố số dòng loại. Hoàn thiện API, Streamlit có khoảng dự báo và reorder, live link, monitoring có trigger, GitHub, PDF, PPTX và demo. Đề chưa ghi deadline.

## 3. Thử nghiệm mở rộng theo thứ tự ưu tiên

### P1 — Đo giá trị của từng nhóm đặc trưng

Giữ nguyên cửa hàng và ngày đánh giá. So sánh bốn quy tắc trên, ETS và các phiên bản ML sau.

1. Lịch, cửa hàng và lịch sử tại origin như hiện tại, bỏ các trường giá và giảm giá giả lập.
2. Thêm Sales tại ngày đích trừ 14 và 28 ngày, trung vị cùng thứ và Promo trong 12 tuần, số quan sát hỗ trợ và cờ thiếu. Chỉ dùng trễ 7 ngày đích với h ≤ 7. Kiểm tra ngày nguồn ≤ origin trên mọi dòng.
3. Thêm số ngày trước/sau lễ và lúc bắt đầu/kết thúc Promo nếu lịch đã biết. Thêm riêng giá và giảm giá giả lập ở lượt sau để đo đóng góp. Kiểm tra khi không biết trước Promo và khi thay seed. Tránh suy luận tác động nhân quả của giá lên Sales.

Validation dùng các origin 08/05, 22/05, 05/06/2015. Báo cáo riêng h=1–7 và 8–14, ngày mở cửa, Promo, ngày lễ và 10% cửa hàng lỗi cao nhất. Tách riêng đánh giá hằng tuần phục vụ đặt hàng. Các cửa sổ chồng lấn có chung nhãn. Dùng các lần dự báo ngoài mẫu trong train để hiệu chỉnh khoảng, fit lại tiền xử lý trong mỗi fold. Khóa cấu hình trước đánh giá cuối tại origin 19/06, 03/07, 17/07. Không chọn lại theo holdout.

### P2 — Thử chính sách đặt hàng trên cùng kịch bản

| Chính sách | Mục đích |
|---|---|
| Trung bình 28 ngày × (L+7) × 1,2 hiện có | Mốc chi phí và dịch vụ |
| Dự báo cộng dồn × 1,2 | Tách lợi ích của dự báo khi giữ buffer |
| Dự báo cộng dồn + dự trữ theo sai số | Đo lợi ích của thay đổi dự trữ |

Tính sai số bằng tổng nhu cầu quy đổi trừ tổng dự báo quy đổi trên đúng L+7 ngày của mỗi lần backtest đã có đủ nhãn. Thử các phân vị 80/90/95% của sai số tích lũy, chặn dự trữ dưới ở 0. Khi ít mẫu, gộp cửa hàng cùng kỳ hạn sau chuẩn hóa theo quy mô. Đánh giá độ bao phủ và độ rộng khoảng riêng cho từng ngày và tổng kỳ. Chỉ sử dụng sai số đã quan sát đủ tại lúc quyết định.

Chạy lại từng chính sách từ cùng trạng thái ban đầu, lô hàng, lịch nhận và nhu cầu. Mỗi chính sách tự cập nhật tồn, đơn chờ và hạn dùng theo FEFO. Không tái sử dụng tồn hằng ngày của chính sách cũ. So sánh chi phí giữ hàng theo đơn vị-ngày, thiếu hàng theo đơn vị mất và hủy hàng theo đơn vị hết hạn. Công khai hệ số giả định và tồn cuối kỳ. Chọn phương án chi phí thấp nhất đạt mục tiêu trên validation. Nếu không đạt, báo khoảng thiếu hụt. Vẽ đường đánh đổi chi phí với fill rate và báo số cửa hàng bị giảm dịch vụ.

### P3 — Kiểm tra sức chịu đựng và demo quyết định

- Thử giao trễ 2 ngày ngoài dự kiến, nhu cầu quy đổi tăng 20% trong tuần Promo, hạn dùng giảm 30% và chi phí thiếu hàng tăng gấp đôi. Thử riêng từng yếu tố rồi kết hợp, dùng cùng seed giữa chính sách. Giao trễ bất ngờ chỉ thay ngày nhận thực tế. Nếu biết trước L+7 vượt 14 ngày, cần mở rộng horizon trước khi tính đơn.
- Trên Streamlit, chọn cửa hàng và ngày review, hiển thị từng thành phần của đơn đặt, số hàng có nguy cơ hết hạn và chênh lệch chi phí so với baseline. Cho phép thay đổi mục tiêu dịch vụ và so sánh hai chính sách trên cùng biểu đồ.
- Replay theo ngày. Khi nhãn về, đối chiếu dự báo đúng origin và horizon. Ví dụ cảnh báo khi WAPE 14 ngày cao hơn mốc validation 25% trong hai kỳ liên tiếp. Kiểm tra lịch và dữ liệu trước khi huấn luyện lại. Chỉ thay mô hình nếu thắng backtest và không giảm dịch vụ. Đo thời gian phát hiện và số cảnh báo giả trên kịch bản có và không có biến động.

### P4 — Mở rộng quy mô nếu còn thời gian

Thử 30 → 100 → toàn bộ cửa hàng đủ điều kiện theo lịch sử train. Báo độ phủ và lỗi riêng ở cửa hàng có khoảng trống lịch. Với 33.121 cặp cửa hàng–ngày thiếu, dùng lag theo ngày lịch và cờ thiếu. Đo RAM, thời gian huấn luyện và độ trễ API p95. Ưu tiên CPU cho prototype. Chỉ cân nhắc Kaggle Manager v2 khi đo được nút thắt tính toán và mô hình hỗ trợ GPU.

**Nếu thời gian hạn chế**, ưu tiên P1 và P2 cùng các đầu ra bắt buộc. Sản phẩm thuyết trình chính là bảng so sánh sai số, fill rate, hàng hủy và chi phí mô phỏng của từng phương án. Mọi kết luận tiết kiệm đều phụ thuộc giả định mô phỏng.
