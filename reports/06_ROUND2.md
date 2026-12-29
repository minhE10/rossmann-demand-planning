# Vòng 2 • Dự báo, tồn kho và kiểm định cuối

**CatBoost đạt WAPE 7,83% trên holdout 30 cửa hàng.** Khi giao đúng lịch, q90 giảm 23,53% chi phí mô phỏng so với quy tắc trung bình 28 ngày cộng 20% dự trữ. Khi mọi đơn mới đều trễ hai ngày, q90 chỉ đáp ứng 90,11% nhu cầu. Kết quả này ủng hộ việc theo dõi thời gian giao cùng với sai số dự báo.

[Demo](../DEMO.md) · [Phương pháp vòng đầu](../CAPSTONE.md) · [Mã benchmark](../src/round2.py) · [Mã đánh giá cuối](../src/holdout.py)

## Chọn mô hình trên validation

Dùng cùng 30 cửa hàng, 19 đặc trưng và ba origin thứ Sáu 08/05, 22/05, 05/06/2015. Mỗi mô hình dự báo 14 ngày tại mỗi origin, tổng cộng 1.260 dòng không trùng ngày theo cửa hàng. Giả định biết trước lịch mở, lễ và khuyến mãi. Lịch sử cập nhật đến hết origin. Chỉ huấn luyện trên ngày mở, dự báo 0 ngày đóng. Tiêu chí chọn là MAE thấp nhất. Các cấu hình cố định trong src/round2.py.

| Mô hình | MAE | RMSE | MAPE | WAPE |
|---|---:|---:|---:|---:|
| CatBoost | 511,82 | 778,95 | 8,23% | 7,84% |
| Trung bình 3 mô hình cây mới | 514,49 | 800,60 | 8,20% | 7,89% |
| LightGBM | 524,60 | 830,24 | 8,36% | 8,04% |
| XGBoost | 525,12 | 820,22 | 8,35% | 8,05% |
| GB_match vòng trước | 525,13 | 829,44 | 8,35% | 8,05% |
| ResidualMLP | 563,28 | 868,58 | 8,98% | 8,63% |

CatBoost thắng GB_match ở cả [ba cửa sổ](tables/round2_origins.csv). MLP có ba lớp ẩn 96/48/24, học phần lệch của Sales so với trung vị theo thứ và Promo, chia cho trung bình 28 ngày chặn dưới ở 1. Mọi lượt chạy dùng CPU. Chưa thử TFT, NHITS hay PatchTST.

**Giải thích.** Trên 1.038 ngày-cửa hàng mở, trung bình trị tuyệt đối của đóng góp TreeSHAP cho CatBoost lớn nhất ở trung vị theo thứ và Promo (1.648), trung bình 28 ngày (329), Promo (294) và ngày trong tháng (263). Điểm nền cộng các đóng góp khớp dự báo. Không suy ra tác động nhân quả của khuyến mãi. [Bảng tổng hợp](tables/round2_shap.csv) · [Từng dự báo](tables/round2_shap_local.csv).

## Holdout 20/06–31/07/2015

Giữ trọng số fit đến 08/05, không refit sau validation. Sau khi chọn [CatBoost và q90](tables/round2_selection.json), lưu [hash lần chạy](tables/round2_holdout_run.json). Mỗi lần replay dùng lịch sử thực đã có tại 19/06, 03/07, 17/07. 156 ngày-cửa hàng Sales bằng 0 được giữ trong MAE, RMSE và loại khỏi MAPE. Các lần cải tiến sau cần dữ liệu độc lập mới để đánh giá ngoài mẫu.

| Mô hình | MAE | RMSE | MAPE | WAPE |
|---|---:|---:|---:|---:|
| CatBoost | 523,74 | 761,62 | 8,46% | 7,83% |
| GB_match | 555,80 | 814,06 | 9,00% | 8,30% |
| Trung vị theo thứ và Promo | 679,60 | 1.001,31 | 10,71% | 10,15% |
| Lặp tuần gần nhất | 1.456,39 | 2.215,73 | 24,72% | 21,76% |

MAE giảm 5,77% so với GB_match. CatBoost dự báo dư bình quân 58,92 đơn vị tiền/ngày-cửa hàng. Khoảng 90% hiệu chỉnh trên 24 tuần cuối train bao phủ 94,47% ngày mở. Riêng horizon 13 chỉ bao phủ 77,78% trên 90 điểm. Với origin luôn vào thứ Sáu, horizon và thứ trong tuần có liên hệ cố định. Cần đánh giá ở nhiều origin trước khi thay đổi cách hiệu chỉnh. [Phân đoạn](tables/holdout_segments.csv).

**Monitoring.** WAPE 14 ngày cuối toàn mạng là 7,86%, dưới ngưỡng 11,46%. Cửa hàng 83, 869 và 1088 có lần vượt ngưỡng riêng ở hai cửa sổ không giao nhau. Điều tra lịch Promo, ngày mở và chất lượng dữ liệu trước khi retrain. [Nhật ký](tables/holdout_monitoring.csv).

## Đánh đổi tồn kho trên holdout

Cùng trạng thái sau 84 ngày khởi động, 5 lần đặt từ 20/06 đến 18/07. Chấm 35 ngày đến 24/07 để mỗi đơn đều có 14 ngày dự báo. Chi phí quy ước bằng 0,02 mỗi đơn vị tồn cuối ngày, 3 mỗi đơn vị thiếu và 1 mỗi đơn vị hủy. Không cộng giá trị thanh lý. Đơn vị quy đổi từ doanh số chia giá giả lập.

| Chính sách | Fill đúng lịch | Chi phí đúng lịch | Fill trễ 2 ngày | Chi phí trễ |
|---|---:|---:|---:|---:|
| Trung bình 28 ngày + 20% | 99,78% | 54.285 | 96,27% | 85.861 |
| GB_match + q90 | 99,73% | 43.041 | 90,46% | 160.113 |
| CatBoost + q90 | 99,77% | 41.513 | 90,11% | 164.444 |
| CatBoost + q95 | 99,88% | 42.385 | 91,49% | 146.562 |
| CatBoost + q90 và hai ngày dự trữ | 99,96% | 55.363 | 97,98% | 65.204 |

q90 là cấu hình đã khóa. Lượng thiếu tăng từ 1.004 lên 1.067 so với trung bình 28 ngày dù giảm chi phí. Nếu ưu tiên dịch vụ, q95 tốn thêm 872 điểm nhưng giảm khoảng 507 đơn vị thiếu so với q90 khi đúng lịch. Khi giao trễ liên tục, dự trữ thêm hai ngày giúp đạt mục tiêu 95%. Hai kịch bản chưa cung cấp xác suất trễ của nhà cung cấp. [Số liệu chi tiết](tables/holdout_inventory.csv).

## Mở rộng quy mô và nhóm hàng trên validation

**Toàn mạng.** Dùng LightGBM để kiểm tra khả năng mở rộng, riêng biệt với holdout CatBoost. Giữ 30 cửa hàng gốc, thêm 70 ngẫu nhiên với seed 20261008 rồi mở rộng đủ 1.115. Loại từng cửa sổ thiếu bất kỳ ngày nào trong 84 ngày trước và 14 ngày đích. Tập lớn có 1.327.737 dòng train ngày mở và 46.830 điểm validation.

| Nhóm | LightGBM WAPE | Trung vị theo thứ và Promo |
|---|---:|---:|
| 1.115 cửa hàng | 8,65% | 9,77% |
| 934 đủ lịch | 8,34% | 9,69% |
| 181 có khoảng trống | 10,39% | 10,17% |

Trên cùng 30 cửa hàng gốc, mở rộng tập fit 30 → 100 → 1.115 làm WAPE thay đổi từ 8,04% lên 8,08% rồi 8,26%. Chưa đủ cơ sở thay model gốc bằng model toàn mạng. [Chi tiết](tables/round2_scale.csv) · [Lỗi từng cửa hàng](tables/round2_store_errors.csv).

**Hai nhóm hàng giả lập.** Phân bổ cả doanh số và dự báo theo cùng lịch tỷ trọng, kiểm tra tổng khớp ở từng dòng. Mục đích là kiểm tra chính sách dưới giả định hạn dùng. Không có nhãn SKU để xác minh độ chính xác theo sản phẩm. Tại tỷ trọng cơ sở 25%, q90 đạt 86,60% fill cho nhóm ngắn hạn và 99,65% cho nhóm dài hạn. q90_plus2 nâng nhóm ngắn hạn lên 97,49% nhưng tăng lượng hủy từ 20.017 lên 21.909. Cần thử giao lô nhỏ thường xuyên hơn nếu chi phí hủy lớn.

| Trường ở bảng nhóm | Kiểu và miền | Giả định và đơn vị |
|---|---|---|
| category | chuỗi fresh hoặc shelf | Nhóm giả lập ngắn hoặc dài hạn |
| base_share | số thực 0,15 / 0,25 / 0,35 | Tỷ lệ doanh thu fresh khi không Promo |
| share_sim | số thực 0,15–0,85 | fresh bằng base_share cộng 0,10 khi Promo, shelf nhận phần còn lại |
| Sales, forecast | số thực ≥0 | Doanh thu và dự báo cửa hàng nhân tỷ trọng, đơn vị tiền của bộ dữ liệu |
| avg_unit_price_sim | số thực >0 | Giá cơ sở trong bảng ngày nhân 1,30 cho fresh hoặc 0,85 cho shelf |
| units_sim | số thực ≥0 | Lượng dự báo bằng forecast nhóm chia giá nhóm |
| shelf_life_days_sim | số nguyên 8 / 45 | Số ngày dùng từ lúc nhận của fresh / shelf |
| initial_stock_units_sim | số thực ≥0 | Tồn ban đầu nhân tỷ trọng cơ sở nhóm rồi chia hệ số giá |

Mỗi nhóm có sổ lô và tỷ lệ dự trữ hiệu chỉnh riêng. [36 kết quả độ nhạy](tables/round2_category_costs.csv) · [Phân bổ 25%](tables/round2_categories.csv) · [Đơn từng nhóm](tables/round2_category_orders.csv).

## Tái chạy

Dùng dữ liệu đã chuẩn bị và môi trường vòng đầu. Cài mới bằng `python -m pip install -r requirements-round2.txt` hoặc trong workspace hiện tại dùng `$env:PYTHONPATH=(Resolve-Path .runtime/boost).Path`. Lệnh holdout tái tạo kết quả từ lựa chọn đã cố định. Tránh chọn lại cấu hình dựa trên holdout.

```powershell
python -m src.validation
python -m src.round2
python -m src.scale
python -m src.categories
python -m src.holdout
python -m pytest -q tests
python prepare_demo.py
```

Demo chạy độc lập với raw ZIP. Chưa có live link công khai. Đề yêu cầu nhóm tự viết code, cần bảo đảm quy định của môn học khi dùng bản thử nghiệm có hỗ trợ AI.
