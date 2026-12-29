# Kịch bản bảo vệ Rossmann V4

## Luồng trình bày khoảng 10 phút

| Thời lượng | Slide | Nội dung |
|---|---|---|
| 0–1 phút | 1–2 | Mở bằng hai quyết định. Giao đúng lịch ưu tiên Q90, giao trễ cần kiểm tra dự trữ. Nêu đơn vị chi phí giả lập |
| 1–3 phút | 3–5 | Dùng ví dụ thứ Hai có Promo. Trình bày dữ liệu sẵn có tại thời điểm chốt và mốc chia theo ngày |
| 3–5 phút | 6–10 | Nêu MAE, WAPE, giới hạn khoảng ngày 13. So sánh mô hình trên cùng kỳ, tách nghiên cứu mở rộng |
| 5–7 phút | 11–16 | Nhóm AZ, đơn fresh cửa hàng 69, ngưỡng 3,125, độ trễ và tỷ lệ hủy. Dùng slide 15–16 khi giải thích rủi ro |
| 7–8 phút | 17–19 | Hai cửa sổ lỗi, PSI, điều kiện thay mô hình và kiến trúc |
| 8–10 phút | Demo | Chuyển qua bốn thao tác dưới đây, sau đó kết luận bằng đề xuất thí điểm |

## Thao tác demo

Mở [dashboard](https://rossmann-supply-dashboard.onrender.com) và [API](https://rossmann-supply-api.onrender.com/docs) trước giờ trình bày. Nếu mạng gián đoạn, dùng [demo cục bộ](../DEMO.md) đã cài sẵn hoặc mở các bảng bằng chứng đi kèm.

1. **Đơn đặt theo cửa hàng**. Chọn 69, 19/06/2015 và q90. Chỉ vào phần lịch sử, dự báo và khoảng bao phủ. Đơn toàn cửa hàng là 2.035,86 đơn vị quy đổi. Tăng tồn để thấy đơn giảm tới 0.
2. **Điều hành và nhóm hàng**. Chọn cùng ngày, hạn 8 ngày và cửa hàng 69. Đơn là 526,34 đơn vị fresh. Thiếu 66,05 trước lúc nhận nên đề nghị điều chuyển. Mở [JSON](https://rossmann-supply-api.onrender.com/planning?origin=2015-06-19&store=69&category=fresh) hoặc [bảng kế hoạch](tables/v4_cards.csv) để đối chiếu.
3. **Hòa vốn và ROI**. Đổi mức phạt từ 3 sang 5 khi giữ kinh phí 5.000. So sánh đúng hai đường Q90 và Q95. Nếu còn thời gian, vào **Rủi ro giao hàng**, giữ phí 25, đổi tỷ lệ trễ 15% sang 35% và chỉ ra P05 còn 94,37%.
4. **Giám sát và cảnh báo**. Chọn 1088, đưa ngày về 03/07 rồi tiến tới 26/07. Kiểm tra sự kiện từ 22/07, sai số lớn nhất ở cửa sổ đầu và lịch Promo. Nêu lý do chưa đổi mô hình. [Notebook có kết quả](../notebooks/08_monitoring.ipynb).

## Câu hỏi thường gặp

**Vì sao dùng 30 cửa hàng?** Mẫu phân tầng đủ lịch để kiểm tra cả dự báo, lô hàng và giải thích. Mô hình LightGBM trên 1.115 cửa hàng là thí nghiệm riêng. Chưa có bằng chứng CatBoost trên toàn mạng đạt 7,83%.

**Tại sao không điền 0 vào ngày vắng?** Vắng bản ghi có thể do lỗi thu thập. Số 0 có ý nghĩa kinh doanh khác. Cửa sổ huấn luyện cần đủ 84 ngày lịch sử và 14 ngày đích.

**Vì sao ngày đóng cửa vẫn có mặt?** Cần duy trì lịch liên tục cho lô tồn và thời gian giao. Open bằng 0 đưa dự báo về 0. MAPE loại mẫu số bằng 0. Bao phủ tính riêng ngày mở.

**Có rò rỉ dữ liệu qua Promo?** Giả định cửa hàng biết lịch Promo và mở cửa trước khi chốt. Lịch thay đổi ngoài dự kiến sẽ làm giảm hiệu năng. Customers cùng ngày không được dùng.

**Vì sao có 5 mốc dự báo nhưng chỉ chấm 3?** Đặt hàng mỗi tuần cần năm mốc. Chấm dự báo dùng cách tuần để tránh nhân đôi cùng một ngày đích.

**Q90 có bảo đảm phục vụ 90%?** Q90 là phân vị sai số tích lũy để tính đệm. Fill rate đo tỷ lệ nhu cầu được phục vụ từ sổ kho, còn khoảng dự báo đo bao phủ theo ngày. Ba đại lượng có mẫu số khác nhau.

**Có thể cộng hai đơn nhóm để ra đơn toàn cửa hàng?** Chỉ doanh thu phải khớp. Giá, thời hạn, lô đầu kỳ và hiệu chỉnh đệm riêng làm thay đổi lượng mỗi nhóm.

**ROI 233,1% có phải lợi nhuận Rossmann?** Đây là mô phỏng 35 ngày trên validation, hệ số phạt 3, vốn 5.000 điểm. Cần chi phí thực, biên lợi nhuận, thời gian vận chuyển, tồn cuối và chi phí vận hành để lập ngân sách.

**Chỉ số giám sát tăng có tự động huấn luyện lại?** Cần kiểm tra lịch, nhãn và bất thường trước. Nếu sai số kéo dài sau khi xác minh dữ liệu, huấn luyện ứng viên trên dữ liệu đã có nhãn, giữ kỳ mới để so sánh sai số và chi phí trước khi thay mô hình.

**Nhóm phân công các phần ra sao?** Xem vai trò từng thành viên trên bìa báo cáo và phần trình bày được giao trong ghi chú của slide. Khi trả lời, nêu công việc mình trực tiếp thực hiện và kết quả kiểm tra chéo.
