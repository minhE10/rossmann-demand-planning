# Rà soát trước khi nộp • 28/12/2026

**Demo trên Render đã hoạt động. Bộ nộp chưa đủ để người chấm tái tạo kết quả từ GitHub.** Nên tập trung vào nguồn bài nộp, cấp độ dự báo, monitoring và bản báo cáo chính thức trước khi bổ sung mô hình.

Căn cứ gồm PDF đề bài, trang 1–4 (Retail FMCG Demand Forecasting Project Announcement), [GitHub riêng](https://github.com/minhE10/rossmann-demand-planning/tree/edab759953dd8ae697605b7741fbf606d6c2923d), [dashboard](https://rossmann-supply-dashboard.onrender.com) và [API](https://rossmann-supply-api.onrender.com/docs). Đây là đánh giá mức đáp ứng dựa trên bằng chứng hiện có. Đề không công bố trọng số hay deadline cụ thể.

## 1. Điểm cần giải quyết trước khi nộp

| Ưu tiên | Khoảng trống | Điều kiện để đóng việc |
|---|---|---|
| 1 | Trang 1 và 4 yêu cầu mã do thành viên nhóm viết. Các vòng trước có mã do AI tạo. Không có bằng chứng giảng viên cho phép cách làm này. | Xác nhận quy định sử dụng AI, ghi nhận đóng góp thực tế. Nếu chỉ chấp nhận mã nhóm tự viết, thành viên cần tự triển khai các phần liên quan. Chạy lại hoặc giải thích được mã không tự đáp ứng điều kiện tác giả. |
| 2 | Repo riêng trên nhánh main có 26 tệp dùng cho demo. Thiếu 4 notebook, nguồn xử lý dữ liệu, huấn luyện, hiệu chỉnh, đánh giá, sinh mô phỏng, kiểm thử và dictionary. ZIP chuẩn bị dữ liệu và ZIP demo cũng chỉ chứa từng phần. | Chuẩn bị nguồn bài nộp trong repo hoặc nhánh riêng ổn định, cấp quyền đọc cho người chấm. Có hướng dẫn lấy raw từ Kaggle, phiên bản môi trường và lệnh tái chạy. Kiểm tra từ bản clone sạch và ghi mã commit. Không cần công khai raw. |
| 3 | Trang 1 và 3 hỏi lượng bán và đặt hàng theo sản phẩm hoặc nhóm tại từng cửa hàng. CatBoost dự báo Sales ở cấp cửa hàng. Hai nhóm fresh/shelf được phân bổ theo tỷ trọng giả định, chưa hiện đơn từng nhóm theo cửa hàng trong luồng demo chính. | Xác nhận giảng viên chấp nhận quy đổi. Cho chọn cửa hàng, ngày và nhóm, hiển thị doanh số phân bổ, giá, lượng, tồn, hàng đang về, dự trữ và đơn. Kiểm tra tổng doanh thu khớp dự báo gốc. Không cộng trực tiếp lượng của hai nhóm khác giá. Nếu cần nhãn nhóm hàng thực, phải bổ sung nguồn dữ liệu có nhãn tương ứng. |
| 4 | Trang 3 yêu cầu monitoring dashboard hoặc report và nêu định dạng Notebook hoặc Evidently. Dashboard hiện có đọc CSV tính sẵn. Không có notebook monitoring hoặc Evidently trong bộ nộp. | Xuất một notebook đã chạy, tái tạo chỉ số theo từng ngày khi nhãn về, minh họa cảnh báo, đối chiếu với CSV. Có thể dùng replay được ghi rõ thay cho dòng dữ liệu mới nếu phạm vi được chấp nhận. Không cần triển khai tự động huấn luyện lại để chứng minh trigger. |
| 5 | [PDF](Rossmann_V3.pdf) 5 trang và [PPTX](Rossmann_V3.pptx) 10 slide có link, phù hợp tóm tắt. Thiếu thành viên, phân công, phương pháp chi tiết, tổng hợp EDA và so sánh mô hình cổ điển với ML trên cùng kỳ trong báo cáo chính. | Thêm thông tin nhóm, nguồn và phương pháp, một biểu đồ STL/ACF, bảng làm sạch trước/sau, bảng validation, hạn chế, phụ lục giả định và đường dẫn mã. Kiểm tra demo lớp học. Video dự phòng là tùy chọn. |

## 2. Đối chiếu tám module

| Module | Kết luận | Bằng chứng và việc cần bổ sung |
|---|---|---|
| 1. Nghiệp vụ và dữ liệu | Một phần | 21 trường mô phỏng và proxy lượng hàng, 2 nhóm mô phỏng, KPI và chi phí. Hợp nhất [dictionary gốc](DATA_DICTIONARY.md), [sổ kho](../CAPSTONE.md), [nhóm hàng](06_ROUND2.md) và [Monte Carlo](07_ROUND3.md) thành một điểm tra cứu. Nêu căn cứ hoặc phân tích độ nhạy cho giả định. |
| 2. EDA | Có bằng chứng | [EDA](01_EDA.md) có STL, ACF, xu hướng, khuyến mãi, biến động theo cửa hàng. Nên chuyển biểu đồ quan trọng vào bản nộp chính. |
| 3. Làm sạch | Có bằng chứng | [Chất lượng](02_DATA_QUALITY.md) và [làm sạch](03_DATA_CLEANING.md) tách 33.121 ngày-cửa hàng thiếu khỏi 54 ngày mở có Sales bằng 0. Không có nhãn đủ để gọi 54 trường hợp này là hết hàng. |
| 4. Đặc trưng | Có bằng chứng | [Transformation](04_DATA_TRANSFORMATION.md) tạo 75 biến đã mã hóa. CatBoost thực dùng 19 biến trong [cấu hình](tables/round2_selection.json), Store được đưa vào dưới dạng số. Nêu rõ hai luồng, tránh nói CatBoost dùng 75 biến. |
| 5. Mô hình | Đạt ở cấp cửa hàng | Cùng validation, [HW7](tables/forecast_metrics.csv) đạt WAPE 18,00%, [CatBoost](tables/round2_metrics.csv) 7,84%. [Holdout](tables/holdout_metrics.csv) CatBoost 7,83%. Không trộn kết quả hồi cứu vòng 3 với hai kỳ này. |
| 6. Triển khai | Hoạt động | API tính dự báo 1–14 ngày cho 30 cửa hàng ở 5 mốc lịch sử. Dashboard so sánh dự báo với thực tế cùng kỳ. Có thể thêm 28 ngày trước origin làm ngữ cảnh. Không mô tả là dự báo từ ngày hiện tại hoặc phục vụ 1.115 cửa hàng. |
| 7. Monitoring | Một phần | [CSV](tables/holdout_monitoring.csv) có MAE, MAPE, WAPE, bias. Dashboard vẽ WAPE và ngưỡng. Nên bổ sung MAE/MAPE theo thời gian và notebook độc lập. Chưa có quy trình nhận nhãn mới sau triển khai. |
| 8. Báo cáo và demo | Có bản nháp | Link đã hoạt động và được gắn trong PDF/PPTX. Cần hoàn thiện nội dung và trình bày theo đề. |

## 3. Kết quả kiểm tra độc lập

- Đối chiếu mã commit main trên GitHub với bản local, cùng SHA edab759953dd8ae697605b7741fbf606d6c2923d. Repo đang ở chế độ riêng theo lần xác minh triển khai. Chưa xác nhận quyền đọc của giảng viên.
- Chạy lại 17 kiểm thử đều đạt, có một cảnh báo tương thích Starlette/httpx trong TestClient. Kiểm tra log lưu trước đó có 18/18 kiểm tra dữ liệu đạt, 43 ô code đã chạy trong 4 notebook. Không huấn luyện lại toàn bộ từ raw trong lần rà soát này.
- Bốn hash mô hình và cấu hình khớp [manifest lần đánh giá](tables/round2_holdout_run.json). Tính lại từ [1.260 dòng dự báo](tables/holdout_predictions.csv), không trùng Store–TargetDate. MAE 523,74, RMSE 761,62, MAPE 8,46% trên 1.104 dòng Sales dương, WAPE 7,83%.
- Chạy lại [kiểm tra HTTP](../check_deployment.py) và [phiên Streamlit](../check_dashboard.py) trên Render. Cả ba trang trả dữ liệu, API khớp đơn mẫu 2.035,86, giải thích SHAP và 24 chính sách. Đây là kiểm tra tại thời điểm rà soát, không chứng minh uptime liên tục.
- Mỗi trang PDF có hai liên kết. Chưa xác nhận tên nhóm hay thông tin người chấm. Kiểm tra quyền GitHub bằng tài khoản người xem trước khi nộp.

## 4. Ba phân tích nâng giá trị khi bảo vệ

**Giải thích đánh đổi Q90 với Q95.** Trên [validation](tables/round2_inventory.csv), khi giao đúng lịch, Q90 tốn 39.242,27 điểm và Q95 tốn 39.330,45 điểm. Chênh lệch chỉ 88,18 điểm. Nếu giữ nguyên các đơn, phí lưu kho và hủy, chi phí thiếu mỗi đơn vị khiến hai chính sách hòa nhau là (phí lưu và hủy Q95 trừ Q90) chia (lượng thiếu Q90 trừ Q95), xấp xỉ 3,125. Mặc định là 3. Khi hệ số vượt ngưỡng này, Q95 rẻ hơn Q90 trong phép so sánh cặp. Đây là giả định nhạy với chi phí. Không đổi lựa chọn gốc sau khi xem holdout. Trên [holdout](tables/holdout_inventory.csv), Q95 giảm thêm khoảng 507 đơn vị thiếu và tốn thêm 872 điểm. Mức giảm 23,53% của Q90 so với trailing20 là mô phỏng 35 ngày, không phải tiết kiệm thực tế của Rossmann.

**Khoảng dự báo có điểm yếu.** Độ bao phủ danh nghĩa 90% đạt 94,47% trên ngày mở, nhưng ngày dự báo thứ 13 chỉ đạt 70/90 điểm, tức 77,78%. Ba ngày đích 02/07, 16/07 và 30/07/2015 có mức bao phủ tương ứng 66,67%, 96,67% và 70,00%. Cả ba đều là thứ Năm có Promo. Vì chỉ có ba ngày đích, chưa thể kết luận do khuyến mãi hoặc do horizon. Kiểm tra lại bằng nhiều origin trên cửa sổ lịch sử khác, báo độ rộng và độ bao phủ theo thứ, Promo và horizon.

**Điều tra từng cửa hàng.** CatBoost có MAE cao hơn GB_match ở 8/30 cửa hàng. Trên holdout, cửa hàng 83 có 1 ngày kích hoạt điều tra 31/07, cửa hàng 869 có 1 ngày 17/07, cửa hàng 1088 có 5 ngày liên tiếp 22–26/07. WAPE trượt cao nhất trong những ngày kích hoạt lần lượt là 19,14%, 11,34%, 16,30%. Các ngày liên tiếp có cửa sổ chồng lấn nên cần gom theo sự kiện. Đối chiếu lịch mở, Promo, chất lượng nhãn và sai lệch trước khi kết luận có drift. Chỉ xem xét retraining khi sai số còn kéo dài sau kiểm tra dữ liệu. Đánh giá mô hình thay thế trên kỳ độc lập mới.

## 5. Trình tự hoàn thiện gợi ý

1. Làm rõ quy định tác giả, cấp độ nhóm hàng và quyền người chấm.
2. Hoàn thiện nguồn tái lập và dictionary, chạy từ môi trường sạch. Ghi rõ Python 3.14.3 của lần chạy đã lưu, môi trường Docker riêng cho demo và phụ thuộc font Arial Windows của make_brief.py.
3. Bổ sung notebook monitoring cùng ví dụ đơn theo nhóm tại một cửa hàng. Có thể dùng [đơn nhóm validation](tables/round2_category_orders.csv) với [dự báo cùng giai đoạn](tables/round2_categories.csv), tránh ghép vào ngày holdout khác.
4. Chốt PDF, slides và tập demo. Chỉ cân nhắc mô hình mới sau khi có cửa sổ đánh giá độc lập.
