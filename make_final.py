"""Render a Vietnamese decision report and editable slides for the frozen V4 results."""
import json
import pandas as pd
import make_brief as b
from make_brief import OUT, LIVE, navy,teal,amber,ink,muted,pale,white,canvas,HexColor,wrap,fmt
from reportlab.lib.utils import ImageReader

def slide(section,title,desc,items,unit,num,caption,body,source):
    return (section,title,desc,items,unit,num,caption,body,source)
p=b.pages
promo=slide('MÙA VỤ','Thứ Hai có khuyến mãi khác thế nào?',
 'Doanh số trung bình ngày mở cửa trong tập huấn luyện',
 [('Thứ Hai thường',6205),('Thứ Hai có Promo',9744),('Thứ Sáu thường',6320),('Thứ Sáu có Promo',7723)],'đồng quy ước',
 '38,90%','Chênh lệch doanh số bình quân giữa ngày có và không có Promo trên các ngày mở cửa.',
 'Tại cửa hàng 856, hệ số tự tương quan ở độ trễ 7 và 14 ngày lần lượt là 0,583 và 0,743. Khi lập dự báo cho một thứ Hai có khuyến mãi, mô hình tham khảo các thứ Hai có khuyến mãi trước đó. Chênh lệch doanh số trong biểu đồ còn chịu ảnh hưởng của lịch và cơ cấu cửa hàng.',
 'eda_promotion.csv • eda_summary.json')
features=slide('THIẾT KẾ','Mô hình biết gì khi cửa hàng chốt đơn?',
 'Mỗi dòng dự báo gắn với một cửa hàng, một ngày chốt và một ngày đích',
 [('Khóa lịch sử','Dùng Sales đến hết ngày chốt'),('Lập lịch','Biết trước Open, Promo và kỳ nghỉ'),('Tạo 19 biến','Tổng hợp lịch sử và độ trễ theo thứ'),('Dự báo trực tiếp','14 ngày, đặt bằng 0 khi đóng cửa')],'flow',
 '19 biến','CatBoost dùng mã Store dạng số và 18 biến còn lại. Bộ 75 biến mã hóa là đầu ra chuẩn bị dữ liệu riêng.',
 'Chọn 30 cửa hàng đủ lịch huấn luyện, phân tầng theo loại và danh mục. Mỗi thứ Sáu là một mốc lập kế hoạch. Khi tính điểm, dùng ba mốc cách nhau 14 ngày để mỗi ngày đích chỉ xuất hiện một lần.',
 'src/forecast.py • round2_selection.json • transformation_splits.csv')
bench=slide('LỰA CHỌN','Kiểm định trên cùng ba cửa sổ thời gian',
 'WAPE trên 1.260 quan sát từ 09/05 đến 19/06/2015',
 [('Lặp lại tuần',21.25),('Holt–Winters 7 ngày',18.00),('Cùng thứ và Promo',9.64),('LightGBM',8.04),('CatBoost',7.84)],'%',
 '511,82','MAE của CatBoost thấp nhất trên validation. Phối hợp mô hình đạt 514,49.',
 'Ưu tiên MAE vì đơn vị doanh số dễ diễn giải. Dùng WAPE để chuẩn hóa theo quy mô. CatBoost gồm 450 vòng, độ sâu 7 và tốc độ học 0,065. Chốt mô hình và chính sách trước khi mở kỳ kiểm định cuối.',
 'forecast_metrics.csv • round2_metrics.csv')
interval=slide('KHOẢNG DỰ BÁO','Ngày thứ 13 dễ vượt khoảng dự báo',
 'Tỷ lệ quan sát nằm trong khoảng danh nghĩa 90% trên các ngày mở cửa',
 [('Toàn bộ holdout',94.47),('Horizon 13',77.78),('02/07',66.67),('16/07',96.67),('30/07',70.00)],'%',
 '70 / 90','Số dự báo ngày thứ 13 nằm trong khoảng. Ba ngày đích đều là thứ Năm có khuyến mãi.',
 'Mỗi ngày dự báo từ 1 đến 14 có biên sai số riêng, tính từ phân vị 90% của sai số tuyệt đối trên tập hiệu chỉnh. Trên tập chọn mô hình, khoảng này bao phủ 93,55% số quan sát và rộng trung bình 3.345 đơn vị doanh số.',
 'holdout_predictions.csv • v4_intervals.csv')
abc=slide('PHÂN NHÓM','Cửa hàng nào cần ưu tiên theo dõi?',
 'Số cửa hàng theo tỷ trọng doanh số và độ biến động doanh số tuần',
 [('AY',13),('BY',8),('CX',3),('AZ',2),('AX',2),('CY',2)],'cửa hàng',
 '2 cửa hàng','Nhóm AZ có đóng góp lớn và hệ số biến thiên trên 25%. Ưu tiên xem lịch khuyến mãi và rủi ro giao trễ.',
 'Xếp ABC theo tỷ trọng doanh số tích lũy trước mỗi cửa hàng với hai mốc 70% và 90%. X, Y, Z dùng hệ số biến thiên của 52 tuần với hai mốc 15% và 25%. Chỉ tính từ lịch sử đến 08/05/2015.',
 'v4_store.csv • 30 cửa hàng')
order=slide('ĐƠN THEO NHÓM','Cửa hàng 69 cần đặt bao nhiêu hàng tươi?',
 'Đơn vị quy đổi của nhóm fresh tại ngày chốt 19/06/2015',
 [('Cần trong 9 ngày',477.12),('Dự trữ Q90',49.22),('Tồn và đang về',0),('Đề nghị đặt',526.34),('Thiếu trước khi nhận',66.05)],'đơn vị',
 '526,34','Đơn hàng mới về sau hai ngày. Cần kiểm tra điều chuyển sớm để bù khoảng thiếu trước lúc nhận.',
 'Phân bổ cho fresh 25% doanh thu, tăng lên 35% vào ngày Promo. Phần còn lại thuộc shelf. Doanh thu 14 ngày của hai nhóm cộng lại bằng 108.045,48. Giá và hạn dùng khác nhau nên quản lý hai sổ kho riêng.',
 'v4_cards.csv • v4_lines.csv • số trên cột đã làm tròn')
roi=slide('HÒA VỐN','Khi nào Q95 có lợi hơn Q90?',
 'Điểm chi phí trên validation khi một đơn vị thiếu chịu phạt 3 hoặc 5 điểm',
 [('Q90 · phạt 3',39242),('Q95 · phạt 3',39330),('Q90 · phạt 5',42741),('Q95 · phạt 5',41418)],'điểm',
 '3,125','Mức phạt hòa vốn trên mỗi đơn vị thiếu khi so sánh hai chính sách với các luồng tồn kho cố định.',
 'Với hệ số 3, Q90 tiết kiệm 16.655 điểm so với mốc trung bình 28 ngày trên validation. Giả sử triển khai tốn 5.000 điểm trong cùng 35 ngày, lợi ích ròng là 11.655 và ROI là 233,1%. Đây là kịch bản giả định.',
 'round2_inventory.csv • v4_costs.csv • giao đúng lịch')
drift=slide('HUẤN LUYỆN LẠI','Lịch nghỉ thay đổi có cần thay mô hình?',
 'Số cửa sổ 14 ngày có chỉ số PSI từ 0,20 trở lên trong 29 lần kiểm tra',
 [('Nghỉ học',16),('Khuyến mãi',0),('Mở cửa',0),('Doanh số',0)],'cửa sổ',
 '1 / 3','Mô hình huấn luyện lại chỉ thắng một trong ba kỳ hồi cứu. WAPE gộp giảm từ 9,006% xuống 8,986%.',
 'Tỷ lệ ngày-cửa hàng nghỉ học tăng từ 12,78% ở kỳ tham chiếu lên 64,52% trong 14 ngày cuối. Đây là thay đổi lịch. Kiểm tra sai số, dữ liệu và chi phí phục vụ trước khi quyết định thay mô hình.',
 'v4_drift.csv • v4_challenge.csv')
arch=slide('KIẾN TRÚC','Từ tệp Rossmann đến hai dịch vụ Render',
 'Tách huấn luyện ngoại tuyến khỏi phục vụ dự báo lịch sử',
 [('Chuẩn bị','ZIP → kiểm tra → bảng Parquet'),('Huấn luyện','Backtest → CatBoost → hiệu chỉnh'),('Phát hành','GitHub main → Docker → Render'),('Sử dụng','Streamlit và FastAPI dùng chung mô hình')],'flow',
 '6 trang','Demo phục vụ 30 cửa hàng tại 5 ngày chốt lịch sử. Mỗi dự báo có tối đa 14 ngày.',
 'Thử cửa hàng 69, sau đó xem nhóm fresh, đổi chi phí thiếu từ 3 lên 5 và kiểm tra cảnh báo cửa hàng 1088. Để áp dụng thực tế, cần số lượng bán, lô tồn, đơn đang giao và chi phí được xác minh.',
 'Dockerfile • render.yaml • check_deployment.py • check_dashboard.py')
items=[p[0],p[1],promo,features,bench,p[2],p[3],interval,p[4],p[5],abc,order,roi,p[6],p[7],p[8],p[9],drift,arch]
b.pages=[(f'{i:02d}   '+row[0].split('   ')[-1],*row[1:]) for i,row in enumerate(items,1)]
detail=[
('Đề xuất thử nghiệm','Thử Q90 ở các cửa hàng thường nhận hàng đúng lịch. Với nhà cung cấp thường giao trễ hai ngày, so sánh chi phí giữ thêm hai ngày hàng với chi phí mất doanh số do thiếu hàng. Khi tăng tần suất đặt, cần tính cả phí mỗi đơn và lượng hàng hết hạn.',
 'Tách ba thước đo. WAPE đo sai số doanh số trên 42 ngày. Chi phí và tỷ lệ đáp ứng dùng sổ kho 35 ngày. Mô phỏng giao trễ ngẫu nhiên dùng 28 ngày khác. Chỉ so sánh hai chính sách trong cùng kịch bản.'),
('Dữ liệu bị thiếu và giá trị 0','Khóa Store và Date phải duy nhất. Nối store.csv theo quan hệ nhiều dòng ngày với một cửa hàng. Bảo toàn Sales và gắn cờ thiếu thay vì điền 0 cho ngày vắng. Ba cửa hàng thiếu khoảng cách đối thủ được điền theo nhóm loại cửa hàng.',
 'Điền 11 giá trị Open thiếu trong test.csv và đánh dấu để kiểm tra. Kỳ có nhãn để chấm điểm được trích từ train.csv. Tập test của cuộc thi thiếu Sales, do đó không dùng để báo MAE.'),
('Cách đọc chu kỳ','Chọn cửa hàng 856 theo trung vị mức doanh thu bình quân trên mẫu huấn luyện. STL bền vững với chu kỳ 7 ngày tách xu thế, mùa vụ tuần và phần dư. ACF của chuỗi thô chịu ảnh hưởng đóng cửa và xu thế.',
 'Bước sàng lọc đánh dấu 6.326 quan sát cần xem xét. Một đợt khuyến mãi hoặc kỳ nghỉ cũng có thể làm doanh số thay đổi mạnh. Quy trình giữ nguyên các giá trị Sales để đối chiếu với lịch mở cửa và doanh số cùng thứ.'),
('Kiểm soát rò rỉ thông tin','Lấy mẫu với seed 20261008. Học phép biến đổi từ quá khứ. Khi dự báo ngày t+h, biến lịch có thể lấy từ lịch kế hoạch. Dữ liệu bán thực tế chỉ được dùng đến t. Dự báo tuần sau có thể tận dụng những ngày đã quan sát kể từ mốc trước.',
 'Bảng chuẩn bị 75 biến có 342.720 dòng train vì dùng các mốc hằng ngày. Luồng CatBoost dùng các mốc thứ Sáu và chỉ học trên ngày mở. Hai tập dòng có mục đích khác nhau.'),
('Đọc kết quả theo từng kỳ','Mốc chốt 08/05, 22/05 và 05/06 cho WAPE CatBoost lần lượt 8,44%, 8,69% và 6,45%. Mỗi kỳ có 420 điểm. Mô hình hỗn hợp đạt WAPE 7,89% trên toàn validation, chưa cải thiện so với CatBoost.',
 'Trên cùng kỳ, Holt–Winters với chu kỳ 7 ngày có WAPE 18,00%. Dùng trung vị của các ngày cùng thứ và cùng trạng thái khuyến mãi giảm WAPE xuống 9,64%. XGBoost có MAE 525,12 và ResidualMLP có MAE 563,28.'),
('Cách tính và giới hạn','Đặt e = dự báo − thực tế. MAE là trung bình |e|. RMSE là căn bậc hai của trung bình e². WAPE bằng tổng |e| chia tổng Sales. MAPE trung bình hóa |e| / Sales trên 1.104 quan sát dương.',
 'Sai lệch trung bình +58,92 thể hiện xu hướng dự báo cao. CatBoost có MAE cao hơn GB_match tại 8/30 cửa hàng. Xem từng cửa hàng trước khi quyết định triển khai rộng hơn.'),
('Diễn giải một dự báo','Giá trị cơ sở cộng tổng đóng góp SHAP cho dự báo thô. API cho phép đối chiếu theo ngày với số dự báo sau xử lý. Mức đóng góp tuyệt đối cho biết độ lớn. Muốn biết hướng tăng giảm, xem các đóng góp có dấu cho ngày cụ thể.',
 'Nếu không đủ quan sát cùng thứ và Promo, quy tắc lùi về cùng thứ rồi đến độ trễ 14 ngày. Cờ hỗ trợ cho mô hình biết tình trạng mẫu lịch sử.'),
('Đánh đổi độ rộng và bao phủ','Trên 1.038 ngày mở của validation, split conformal đạt 93,55%, rộng 3.355. Khoảng bất đối xứng đạt 91,91%, rộng 3.320. Pinball loss bình quân hai biên lần lượt 104,47 và 106,58 so với 104,35 của cấu hình hiện tại.',
 'Chọn độ rộng và mức bao phủ đồng thời. Dữ liệu thời gian có phụ thuộc giữa các ngày. Các mức bao phủ thực nghiệm chưa bảo đảm độ bao phủ cho mọi cửa hàng và mọi thời điểm.'),
('Thiết kế so sánh','Cửa sổ kiểm tra hồi cứu kết thúc trước ngày 09/05. Mỗi kiến trúc có ngân sách huấn luyện hữu hạn. Khác biệt về thông tin lịch và cấu hình làm giới hạn kết luận về ưu thế của từng họ mô hình.',
 'Muốn chuyển sang mạng lớn, cần cùng đầu vào lịch, nhiều mốc kiểm tra độc lập và đo chi phí suy luận. Chưa có căn cứ tăng tài nguyên GPU cho demo 30 cửa hàng.'),
('Tính ổn định khi mở rộng','Ở 181 cửa hàng từng thiếu bản ghi, WAPE trên tập chọn mô hình là 10,17% với trung vị theo thứ và khuyến mãi, so với 10,39% của LightGBM. Trong kỳ hồi cứu, LightGBM lại tốt hơn. Chỉ dựa vào lịch sử thiếu bản ghi để chọn mô hình sẽ bỏ qua sự thay đổi giữa các kỳ.',
 'Giữ LightGBM là mốc cho thử nghiệm toàn mạng. Demo sử dụng một mô hình CatBoost khác trên 30 cửa hàng. Chưa có kết quả kiểm định cuối của CatBoost cho 1.115 cửa hàng.'),
('Từ phân nhóm đến hành động','Hệ số biến thiên bằng độ lệch chuẩn mẫu chia trung bình của 52 tổng doanh số 7 ngày. X kết thúc tại 0,15 và Y kết thúc tại 0,25. Mốc ABC áp dụng sau khi sắp xếp doanh thu giảm dần.',
 'Cửa hàng 69 thuộc AY với tỷ trọng 4,03% và hệ số biến thiên 16,30%. Xem đồng thời nhóm doanh số và lượng dự kiến thiếu trước khi nhận. Không dùng nhãn phân nhóm để tự động tăng đệm.'),
('Đối soát cửa hàng 69','Fresh có doanh thu 32.436,71 và 1.281,05 đơn vị trong 14 ngày. Shelf có doanh thu 75.608,78 và 4.472,56 đơn vị. Hệ số giá lần lượt 1,30 và 0,85. Hạn dùng từ lúc nhận là 8 và 45 ngày.',
 'Đơn shelf bằng 2.189,12 + 226,41 − 710,11 = 1.705,42 đơn vị. Hai lịch sử kho riêng có thể cho tổng lượng khác kịch bản toàn cửa hàng. Chỉ đối soát tổng doanh thu với dự báo gốc.'),
('Dẫn xuất ngưỡng','Chi phí mỗi ngày bằng 0,02 × tồn cuối + 1 × hàng hủy + hệ số phạt × lượng thiếu. Q95 tăng 2.205,32 điểm chi phí lưu và hủy, đồng thời giảm 705,71 đơn vị thiếu trên validation. Chia hai phần chênh lệch cho nhau được ngưỡng hòa vốn.',
 'ROI = (chi phí mốc − chi phí phương án − kinh phí) / kinh phí. Kinh phí tối đa để hòa vốn với Q90 là 16.655 điểm. Không ngoại suy thành tiền thật hoặc lợi ích hằng năm.'),
('Trình tự sổ kho','Nhận lô về, loại lô hết hạn, kiểm tra vị thế kho và đặt hàng theo lịch. Xuất hàng có hạn gần nhất trước, ghi thiếu là doanh số mất. Kiểm tra tồn đầu + nhận − hủy − bán = tồn cuối. Đơn phát sinh hôm nay được ghi vào hàng đang về.',
 'Với L từ 2 đến 7 ngày, thời gian bảo vệ L + 7 không vượt quá 14 ngày. Đệm Q90 dùng phân vị sai số tương đối của tổng nhu cầu thời gian bảo vệ, khác với khoảng dự báo doanh số từng ngày.'),
('So sánh có kiểm soát','Phí đặt tăng theo số đơn thực sự phát sinh. Xét nhiều chu kỳ, mức đệm và phân vị dự trữ. Dùng các đường giao trễ ghép cặp để giảm nhiễu khi so sánh. Kỳ chọn và kỳ kiểm tra chính sách tách nhau.',
 'Mỗi lần mô phỏng giữ nguyên đường nhu cầu lịch sử. Kết quả phản ánh độ bất định của giao hàng trong các giả định đã chọn. Cần mở rộng thêm mùa vụ và kịch bản nhu cầu tăng đột biến.'),
('Kiểm soát rủi ro đuôi','Phân vị 5% đo mức phục vụ ở phía bất lợi của các lần mô phỏng. Mức trung bình cao vẫn có thể che khuất thời điểm gián đoạn. Nếu P05 thấp hơn mục tiêu, nêu rõ vi phạm và chuyển người phụ trách xem xét.',
 'Đề xuất thí điểm điều chuyển cho fresh, ghi số lượng hủy, phần thiếu được khôi phục và chi phí vận chuyển. Dùng dữ liệu này để so sánh với phương án tăng đệm.'),
('Gộp ngày thành sự kiện','So WAPE 14 ngày với 1,25 lần mức tham chiếu từng cửa hàng. Yêu cầu hai cửa sổ cách nhau 14 ngày đều vượt ngưỡng. Gộp các ngày kích hoạt liên tiếp. Cửa hàng 1088 được ghi nhận từ 22 đến 26/07, đỉnh 16,30%.',
 'Cửa hàng 83 có đỉnh 19,14% ngày 31/07 và 869 đạt 11,34% ngày 17/07. Notebook 08 còn thử lỗi tổng hợp tại cửa hàng 69 và xác nhận bộ giám sát kích hoạt đúng ngày thứ 28.'),
('Cách giám sát thay đổi','PSI = tổng (p − q) × ln(p/q) trên các nhóm. Dùng 84 ngày đến 08/05 làm tham chiếu, cộng 0,5 vào mỗi ô tần số. Biến nhị phân có hai nhóm. Sales dùng các phân vị của giai đoạn tham chiếu và chỉ có sau khi nhận nhãn.',
 'Thử hai ngày khóa dữ liệu 02/01 và 27/03/2015, chấm trên 28/03–08/05. Chưa tự động thay mô hình. Cần xác minh tỷ lệ đáp ứng và chi phí trên kỳ mới trước khi phát hành.'),
('Phát hành và khôi phục','Gói triển khai chỉ chứa mô hình, dữ liệu đầu vào chọn lọc và bảng hiển thị. Hai dịch vụ đọc độc lập cùng phiên bản. Kiểm tra dự báo, tổng SHAP, phân bổ nhóm và các trang giao diện sau khi cập nhật.',
 'Nếu kiểm tra lỗi, xác định phiên bản cuối đã qua kiểm thử và khôi phục hai dịch vụ về cùng phiên bản. Dừng sử dụng đề nghị đặt hàng tới khi hoàn tất đối soát. Hệ thống chỉ phát lại dữ liệu lịch sử.')]

repo='https://github.com/minhE10/rossmann-demand-planning/tree/submission'
def report(destination=None, members=(), group='', assignments=None, code_review=''):
    pdf=canvas.Canvas(str(destination or OUT/'Rossmann_V4.pdf'),pagesize=(595,842))
    pdf.setTitle('Rossmann | Dự báo doanh số và bổ sung hàng')
    pdf.setAuthor(', '.join(name for name,_ in members) or 'Rossmann')
    pdf.setCreator('Rossmann • ReportLab')
    pdf.setSubject('Dự báo doanh số và mô phỏng bổ sung hàng tại 30 cửa hàng')
    def box(x,y,w,h,c):
        pdf.setFillColor(HexColor('#'+c))
        pdf.rect(x,842-y-h,w,h,fill=1,stroke=0)
    def text(txt,x,y,w,size,col=ink,font='A'):
        pdf.setFillColor(HexColor('#'+col))
        pdf.setFont(font,size)
        for line in wrap(txt,font,size,w):
            pdf.drawString(x,842-y-size,line)
            y+=size*1.34
        return y
    def head(tag,title):
        pdf.bookmarkPage(tag)
        pdf.addOutlineEntry(title,tag)
        box(0,0,595,6,teal)
        text('ROSSMANN     /     BUSINESS ANALYTICS',36,23,300,9,teal,'B')
        text(tag,357,23,204,9,muted,'B')
        return text(title,36,52,523,21,navy,'B')
    def foot(n):
        box(36,788,523,1,'DAE7E9')
        text('V4    /    Doanh số lịch sử, tồn kho mô phỏng',36,802,254,9,muted)
        for i,(caption,url) in enumerate(LIVE+[('GitHub',repo)]):
            x=292+i*76
            text(caption,x,802,73,9,teal,'B')
            pdf.linkURL(url,(x,26,x+68,44))
        text(f'{n:02d} / 22',519,802,52,9,navy,'B')
        pdf.showPage()
    box(0,0,595,336,navy)
    text('INTRODUCTION TO BUSINESS ANALYTICS    /    29.12.2026',40,38,525,11,'8DE2D0','B')
    text('Rossmann',40,96,520,50,white,'B')
    text('Dự báo doanh số và quyết định bổ sung hàng',40,175,505,27,white,'B')
    text('30 cửa hàng     /     14 ngày dự báo     /     2 nhóm hàng giả lập',40,290,511,12,'8DE2D0','B')
    text('Khi nào cửa hàng cần tăng dự trữ?',40,364,510,18,teal,'B')
    assert text('Khi giao đúng hạn, CatBoost và mức dự trữ Q90 giảm 23,53% chi phí mô phỏng trong 35 ngày so với cách đặt theo lượng bán bình quân 28 ngày cộng 20% dự trữ. Nếu mọi đơn trễ hai ngày, Q90 đáp ứng 90,11% nhu cầu. Dự trữ thêm hai ngày nâng tỷ lệ này lên 97,98%.',40,404,505,13)<510
    if members:
        box(36,516,523,36,navy)
        text('THÀNH VIÊN'+('    /    NHÓM '+group if group else ''),48,527,170,10,white,'B')
        text('MSSV',222,527,96,10,white,'B')
        if assignments:
            text('PHÂN CÔNG',328,527,217,10,white,'B')
        for i,(name,student) in enumerate(members):
            y=552+i*37
            if i%2==0:
                box(36,y,523,37,pale)
            assert text(name,48,y+10,170,11.5,navy,'B')<y+35
            text(student,222,y+10,97,11,ink)
            if assignments:
                assert text(assignments[student]['role'],328,y+10,220,10.5,ink)<y+35
        text('Nguồn dữ liệu    /    Rossmann Store Sales, Kaggle',36,757,520,10,muted)
    else:
        for i,(n,t) in enumerate([('02–06','Quyết định, dữ liệu, mùa vụ và thiết kế kiểm định'),('07–11','Kết quả, độ bất định, mô hình thay thế và quy mô'),('12–17','Ưu tiên cửa hàng, đặt hàng, chi phí và rủi ro'),('18–22','Giám sát, triển khai, bằng chứng và phạm vi áp dụng')]):
            text(n,40,530+34*i,68,11,teal,'B')
            text(t,112,530+34*i,437,11,ink)
    foot(1)
    for n,((tag,title,desc,rows,unit,num,key,body,source),(subtitle,para,extra)) in enumerate(zip(b.pages,detail),2):
        y=head(tag,title)
        y=text(desc,36,y+10,523,11,muted)+18
        for j,(name,v) in enumerate(rows):
            if unit=='flow':
                text(str(j+1).zfill(2),37,y,28,11,teal,'B')
                text(name,73,y,139,11,navy,'B')
                text(v,220,y,338,10.5)
            else:
                text(name,36,y,165,10,ink,'B')
                box(207,y+2,268,10,'E5EFF3')
                if v:
                    box(207,y+2,268*v/max(k[1] for k in rows),10,teal if j%2==0 else '5086A1')
                text(fmt(v,unit),485,y-1,80,11,navy,'B')
            y+=min(34,150/len(rows))
        y=max(288,y+8)
        box(36,y,523,83,pale)
        text(num,48,y+22,145,18,teal,'B')
        assert text(key,196,y+12,348,11,navy,'B')<y+82,tag
        y=text(body,36,y+102,523,12)+20
        y=text(subtitle,36,y,523,14,teal,'B')+11
        y=text(para,36,y,523,11.5)+11
        y=text(extra,36,y,523,11.5)
        assert y<742,(n,y)
        text('Nguồn    /    '+source,36,753,523,9,muted)
        foot(n)
    head('PHỤ LỤC A','Chu kỳ tuần tại cửa hàng 856')
    text('Dữ liệu huấn luyện đến ngày 08/05/2015. Các đồ thị dùng chung chuỗi doanh số ngày.',36,99,524,11,muted)
    for y,h,name in [(145,318,'01_stl'),(501,178,'01_acf')]:
        im=ImageReader(str(OUT/'figures'/(name+'.png')))
        pdf.drawImage(im,36,842-y-h,width=523,height=h,preserveAspectRatio=True,anchor='c')
    text('Hình A1    /    Phân rã STL bền vững, chu kỳ 7 ngày.',36,466,522,10,teal,'B')
    text('Hình A2    /    Tự tương quan trong 42 độ trễ đầu.',36,690,522,10,teal,'B')
    text('Đỉnh lặp lại theo tuần cho thấy giá trị của biến cùng thứ. Cần đọc cùng lịch đóng cửa vì chuỗi thô bao gồm các ngày doanh số bằng 0.',36,719,520,11)
    foot(21)
    y=head('PHỤ LỤC B','Nguồn, khả năng tái lập và giới hạn')+30
    for title,body in [
        ('01   Dữ liệu gốc','Kaggle, Rossmann Store Sales. Xem train.csv, store.csv, test.csv và sample_submission.csv trong kho dữ liệu được cấp quyền. Hash từng tệp nằm trong reports/tables/raw_manifest.json.'),
        ('02   Phạm vi bài toán','Đối chiếu Retail FMCG Demand Forecasting Project Announcement, trang 1–4. Sales là doanh số quan sát tại cửa hàng. Dự báo lượng nhóm hàng dựa trên phân bổ mô phỏng. Thiếu nhãn tồn và lượng bán thực để kiểm chứng ở cấp SKU.'),
        ('03   Tái lập','Trong thư mục Source, chạy python rerun.py để kiểm định hoặc python rerun.py --refit để huấn luyện lại CatBoost trên 30 cửa hàng. Dữ liệu đã xử lý và tham số hiệu chỉnh có sẵn trong gói nộp. Tái tạo khâu làm sạch và thí nghiệm 1.115 cửa hàng cần dữ liệu Kaggle gốc.' if members else 'Xem README và từ điển DATA_DICTIONARY_V4.md. Các notebook 05–08 dùng mô hình và bảng đã đóng gói.'),
        ('04   Kiểm tra trước khi dùng','Đối soát doanh thu hai nhóm, quy tắc không đặt số âm, ngày dự báo và ngưỡng cảnh báo. Thử thay đổi chi phí thiếu và phí đặt hàng. Cần thu thập đơn hàng, lịch nhận, hạn lô và giá vốn thực để đánh giá khả năng triển khai.'),
        ('05   Rà soát mã',code_review or 'Người đọc có thể dùng mã và bảng kết quả đính kèm để kiểm tra độc lập.')]:
        y=text(title,36,y,523,13,teal,'B')+8
        y=text(body,36,y,523,11.5)+24
    assert y<750,y
    text('Mở trang dữ liệu Rossmann Store Sales trên Kaggle',36,751,523,10,teal,'B')
    pdf.linkURL('https://www.kaggle.com/competitions/rossmann-store-sales/data',(36,75,388,96))
    foot(22)
    pdf.save()

if __name__=='__main__':
    assert len(b.pages)==len(detail)==19
    table=lambda name: pd.read_csv(OUT/'tables'/(name+'.csv'))
    assert round(table('holdout_metrics').iloc[0].WAPE_pct,2)==7.83
    assert round(table('v4_costs').iloc[0].switch,3)==3.125
    assert len(table('v4_cards'))==300
    assert json.loads((OUT/'tables/round2_selection.json').read_text())['model']=='CatBoost'
    report()
    b.ppt('Rossmann_V4.pptx',['\n\n'.join(row) for row in detail])
    from pypdf import PdfReader
    pdf=PdfReader(OUT/'Rossmann_V4.pdf')
    deck=b.Presentation(OUT/'Rossmann_V4.pptx')
    assert len(pdf.pages)==22 and len(deck.slides)==19
    for page in pdf.pages:
        assert len(page['/Annots'])>=3 and len(page.extract_text())>150
    for i,s in enumerate(deck.slides):
        assert sum(bool(o.click_action.hyperlink.address) for o in s.shapes)==2
        assert s.notes_slide.notes_text_frame.text
        for o in s.shapes:
            assert o.left+o.width<=deck.slide_width and o.top+o.height<=deck.slide_height,(i,o.name)
    print('Verified 22 pages and 19 slides with links and notes.')

