"""Consolidate the original and scenario dictionaries without duplicating field definitions in code."""
from pathlib import Path
root=Path(__file__).resolve().parent
docs=root/'reports'
def section(file,start,end):
    body=(root/file).read_text(encoding='utf8')
    return body[body.index(start):body.index(end,body.index(start))].strip()
sections=[
"""# Rossmann • Từ điển dữ liệu V4

Đọc theo thứ tự từ quan sát gốc đến mô phỏng và giám sát. Các giá trị tiền là đơn vị doanh số trong dữ liệu. Điểm chi phí là thang mô phỏng riêng. Các ngày ở định dạng YYYY-MM-DD. Trường có đuôi _sim hoặc kết quả kế hoạch do mô phỏng tạo ra.

[Schema biến đổi](tables/transformation_schema.csv) · [Định nghĩa 21 trường giả lập](tables/synthetic_data_dictionary.csv) · [Cấu hình mô hình](tables/round2_selection.json) · [Tra cứu API](https://rossmann-supply-api.onrender.com/docs)
""",
(docs/'DATA_DICTIONARY.md').read_text(encoding='utf8').split('\n',1)[1].strip(),
'## Sổ kho theo ngày',
section('CAPSTONE.md','| Cột trong inventory_ledger','Fill rate ='),
'## Phân bổ nhóm hàng',
section('reports/06_ROUND2.md','| Trường ở bảng nhóm','Mỗi nhóm có sổ'),
'## Monte Carlo',
section('reports/07_ROUND3.md','| Cột | Kiểu, miền','[Bảng đầy đủ]'),
"""## Luồng CatBoost và kiểm định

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
"""]
(docs/'DATA_DICTIONARY_V4.md').write_text('\n\n'.join(sections)+'\n',encoding='utf8')
