# Rossmann • Dự báo và đặt hàng trên validation

Tài liệu lưu vòng 1. Xem [vòng 2 và holdout](reports/06_ROUND2.md) và [demo CatBoost](DEMO.md) cho phiên bản mới.

[Đọc kết quả](reports/05_VALIDATION.md) · [Xem biểu đồ](reports/figures/05_validation.png) · [Tiến độ](PROJECT_PROGRESS.md)

Bản chạy 28/12/2026 dùng CPU, Python 3.14.3, scikit-learn 1.8.0, pandas 2.3.3 và statsmodels 0.14.6. Phạm vi gồm 30 cửa hàng đủ lịch. Đề yêu cầu thành viên nhóm tự viết code. Đây là bản thử nghiệm có hỗ trợ AI để nhóm đánh giá phương pháp. Cần tuân thủ quy định tác giả của môn học khi xây dựng bài nộp.

## Chạy từ thư mục project

Nếu đã có artifact trong workspace, có thể mở ngay hai ứng dụng. Để tái tạo từ đầu, đặt rossmann-store-sales.zip tại root rồi chạy

```powershell
python -m pip install -r requirements.txt
python run_assignment.py --code-only
python -m src.validation
python -m pytest -q tests/test_validation.py
```

Bỏ qua run_assignment nếu đã có data/processed/prototype_transformed.parquet. Khởi động lại cả hai ứng dụng sau khi chạy lại validation để nạp model và bảng mới. Chỉ dùng joblib do dự án tự tạo trong cùng môi trường. Dùng hai terminal riêng, Ctrl+C để dừng.

```powershell
python -m uvicorn src.api:app --host 127.0.0.1 --port 8000
```

```powershell
python -m streamlit run dashboard.py --server.address=127.0.0.1 --server.headless=true --server.port=8501 --browser.gatherUsageStats=false
```

- [Dashboard](http://127.0.0.1:8501) và [API docs](http://127.0.0.1:8000/docs). Hai giao diện dùng chung src/service.py và có thể chạy độc lập.
- [Các lựa chọn](http://127.0.0.1:8000/options) gồm 30 Store, 5 ngày lập dự báo, 6 chính sách. [Ví dụ cửa hàng 69](http://127.0.0.1:8000/forecast?store=69&origin=2015-05-08&days=14).
- API suy luận trên đặc trưng đã chụp tại từng origin. days từ 1 đến 14 chỉ giới hạn độ dài trả về. Đơn luôn dùng đủ L+7 ngày. lead từ 2 đến 7 ngày, stock và pending theo đơn vị quy đổi. demand_factor điều chỉnh lượng quy đổi khi đặt theo dự báo. trailing20 chỉ dùng lịch sử. Các tham số này không thay đổi dự báo doanh số. Mặc định dùng trạng thái đầu ngày của chính sách được chọn.
- Thử tăng nhu cầu 20% tại Store 69 ngày 08/05, sau đó so sánh giao đúng hạn và trễ hai ngày tại tab chi phí. Tab theo dõi hiển thị chỉ số toàn kỳ validation. Dữ liệu là replay lịch sử, chưa có nguồn mới tự cập nhật.

## Thiết kế kiểm định

1. src/forecast.py chỉ đọc dữ liệu đến hết 19/06/2015. Lập dự báo cuối thứ Sáu cho 14 ngày tiếp. Dự báo trực tiếp từng horizon, chỉ dùng Sales đến origin và lịch đã biết. Không dùng Customers, tồn kho hay nhãn tương lai. Dùng lịch đầy đủ để đánh chỉ số ngày và kiểm tra không thiếu ngày. Tạo riêng ma trận theo tuần từ bảng ngày, không nạp toàn bộ 75 biến đã mã hóa ở bước chuẩn bị. Store là mã số được cây chia theo ngưỡng, cần so sánh với mã hóa phân loại khi mở rộng.
2. weekly lặp tuần gần nhất, lag14 lấy ngày đích trừ 14 ngày. weekday và weekday_promo dùng trung vị ngày mở cùng thứ trong 84 ngày, phương án sau khớp thêm Promo. Thiếu nhóm thì lần lượt lùi về weekday và lag14. HW7 dùng san bằng mũ mùa vụ cộng chu kỳ 7, hệ số mức 0,08 và mùa vụ 0,25, cập nhật từ lịch sử mỗi cửa hàng tại từng origin.
3. HistGradientBoostingRegressor dùng chung cửa hàng, chỉ fit ngày mở, dự báo 0 khi đóng. GB_base dùng lịch, sự kiện, Store, horizon, bán gần nhất và thống kê 7/28 ngày. GB_match thêm lag đúng thứ, trung vị, số ngày khớp Promo. GB_price thêm giá và chiết khấu giả lập. Fit đến 08/05 rồi giữ trọng số cố định, cập nhật lịch sử theo từng origin. Chọn MAE thấp nhất tại 08/05, 22/05, 05/06. GB_match giảm MAE khoảng 10,2% so với GB_base. Giá giả lập không cải thiện trong lần thử này.
4. Hiệu chỉnh qua hai khối 12 tuần có mốc fit 21/11/2014 và 13/02/2015. Mỗi khối 6 cửa sổ 14 ngày không trùng. Khoảng dự báo lấy phân vị 90% sai số tuyệt đối ngày mở của từng horizon, chặn dưới ở 0. Dự trữ dùng sai số tổng lượng quy đổi theo kỳ T = L+7. Lấy phân vị của (thực tế − dự báo) / max(1, dự báo) trên 360 cặp cửa hàng và origin cho từng T. Chặn tỷ lệ âm ở 0. Phân vị không đảm bảo fill rate tương ứng.
5. Monitoring tính theo ngày đích đã có nhãn, dùng 14 ngày gần nhất, đối chiếu WAPE với 1,25 lần WAPE hiệu chỉnh của cửa hàng hoặc toàn mạng. Hai cửa sổ cách nhau 14 ngày cùng cảnh báo thì kiểm tra dữ liệu và lịch. Khi sai số tăng kéo dài sau khi loại lỗi dữ liệu, huấn luyện lại ứng viên trên dữ liệu có nhãn, chỉ thay thế sau khi thắng backtest và giữ mức phục vụ. Chưa kích hoạt huấn luyện tự động. Kiểm thử có bơm sai số nhân tạo để kiểm tra cảnh báo.

## Mô phỏng và từ điển bổ sung

[Dữ liệu nguồn và biến synthetic](reports/DATA_DICTIONARY.md). Không có số lượng SKU thực tế. Tất cả đơn vị hàng dưới đây đều là Sales chia cho giá giả lập từng ngày. Chưa phân bổ nhóm hàng. Phải xác nhận cấp độ này trước khi chốt bài.

Mỗi chính sách bắt đầu từ cùng 84 ngày chạy khởi động bằng trailing20. Mỗi thứ Bảy nhận hàng đến hạn, loại lô hết hạn, đặt trước bán, rồi phục vụ lô hết hạn sớm trước. Dùng 5 lần đặt từ 09/05 đến 06/06 và chấm đến 12/06. Bỏ tuần cuối vì lần đặt thứ sáu sẽ cần lịch ngoài validation. Giao trễ ngoài dự kiến chỉ thay ngày nhận của đơn mới. Chưa tính giá trị thanh lý hay nhu cầu tồn đọng cuối kỳ.

| Cột trong inventory_ledger.csv | Kiểu và miền | Đơn vị và cách tính |
|---|---|---|
| Store, Date, policy, review | int dương, ngày, chuỗi thuộc 6 chính sách, bool | Khóa cửa hàng, ngày, chính sách và cờ đặt mỗi 7 ngày |
| lead, mean28_units | int 2–7, float ≥0 hoặc trống | Số ngày giao dự kiến và lượng bình quân 28 ngày trước, chỉ lưu bình quân ngày review |
| stock, pending, received, expired | float ≥0 | Lượng đầu ngày sau nhận và hủy, đang về trước đơn mới, đã nhận và đã hết hạn |
| expected, buffer, order | float ≥0 | Lượng cần cho L+7 ngày, dự trữ, đơn bằng max(0, expected + buffer − stock − pending). Bằng 0 ngoài ngày review |
| demand, lost, end | float ≥0 | Nhu cầu quy đổi, lượng thiếu không chuyển ngày sau, tồn cuối bằng stock − demand + lost |
| holding_cost, lost_cost, waste_cost, cost | float ≥0 | Điểm chi phí giả lập, lần lượt 0,02 × end mỗi ngày, 3 × lost, 1 × expired và tổng ba phần |

trailing20 dùng trung bình 28 ngày nhân T. forecast20 dùng tổng dự báo quy đổi. Cả hai cộng 20%. q80, q90, q95 dùng dự trữ theo phân vị tương ứng. q90_plus2 cộng thêm hai ngày bình quân lịch sử vào q90. Đây là thử nghiệm bổ sung sau khi thấy rủi ro giao trễ. Kịch bản late trễ hai ngày, surge tăng 20% nhu cầu ngày Promo, short_life giảm 30% hạn dùng, lost_cost_x2 tăng hệ số thiếu từ 3 lên 6, combined kết hợp cả bốn. Không có hàng hủy ở kịch bản cơ sở nên chưa đủ bằng chứng về hiệu quả quản lý hạn dùng.

Fill rate = 1 − tổng thiếu / tổng nhu cầu. Stockout rate = số ngày-cửa hàng thiếu chia số ngày-cửa hàng có nhu cầu. Chọn chi phí thấp nhất trong nhóm đạt fill rate toàn mạng 95%. Hệ số chi phí và ngưỡng 95% là giả định minh họa. Nếu ưu tiên giảm thiếu, q95 chỉ tốn thêm khoảng 365 điểm so với q90 ở kịch bản cơ sở và giảm khoảng 718 đơn vị thiếu. Khi có nguy cơ giao trễ, so sánh thêm q90_plus2 trước khi chọn.

## Phạm vi còn mở

Các kết quả dùng để lựa chọn trên validation. Giữ kín holdout 20/06–31/07/2015 cho đánh giá cuối sau khi khóa cấu hình. Chưa có dự báo tùy ý cho ngày mới, cloud live link, GitHub, PDF tổng kết hoặc slide. Bộ ZIP cũ chỉ phục vụ bài chuẩn bị dữ liệu.
