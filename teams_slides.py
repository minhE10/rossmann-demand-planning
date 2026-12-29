"""Generate the short, editable presentation for the course submission."""
from pptx import Presentation
from pptx.util import Pt
from pptx.enum.shapes import MSO_SHAPE
from pptx.dml.color import RGBColor
from make_brief import fm, wrap, navy, teal, amber, ink, muted, pale, white, LIVE, set_deck_metadata

def short_deck(path,members,group,assignments=None,code_review=''):
    deck=Presentation()
    deck.slide_width=Pt(960)
    deck.slide_height=Pt(540)
    set_deck_metadata(deck, 'Rossmann | Dự báo doanh số và bổ sung hàng',
                      ', '.join(x for x,_ in members))
    mint='8DE2D0'
    light='F5F9FA'
    def box(x,y,w,h,c):
        shape=s.shapes.add_shape(MSO_SHAPE.RECTANGLE,Pt(x),Pt(y),Pt(w),Pt(h))
        shape.fill.solid()
        shape.fill.fore_color.rgb=RGBColor.from_string(c)
        shape.line.fill.background()
    def label(t,x,y,w,size,color=ink,bold=False,lines=1,url=None):
        actual=wrap(t,'B' if bold else 'A',size,w-6)
        assert len(actual)<=lines,(t,actual)
        for i,line in enumerate(actual):
            shape=s.shapes.add_textbox(Pt(x),Pt(y+i*size*1.35),Pt(w),Pt(size*1.35))
            tf=shape.text_frame
            tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0
            tf.word_wrap=False
            p=tf.paragraphs[0]
            p.text=line
            p.font.name='Arial'
            p.font.size=Pt(size)
            p.font.bold=bold
            p.font.color.rgb=RGBColor.from_string(color)
            if url:
                shape.click_action.hyperlink.address=url
    def start(section,title,sub,source,notes):
        nonlocal s
        s=deck.slides.add_slide(deck.slide_layouts[6])
        box(0,0,960,540,white)
        box(0,0,960,6,teal)
        label('ROSSMANN     /     '+section,40,24,665,12,teal,True)
        for i,(name,url) in enumerate(LIVE):
            label(name,720+i*110,23,106,13,teal,True,url=url)
        label(title,40,59,886,min(30,864/fm.stringWidth(title,'B',1)),navy,True)
        label(sub,41,110,881,16,muted,lines=2)
        box(40,493,880,1,'DAE6E8')
        label(source,40,505,760,11,muted)
        label(f'{len(deck.slides):02d} / 09',854,504,79,12,teal,True)
        s.notes_slide.notes_text_frame.text=notes
    def takeaway(t):
        box(40,409,880,64,pale)
        label(t,56,419,850,16,teal,True,2)
    def bars(rows,big,caption):
        for i,(name,value,formatted) in enumerate(rows):
            y=174+int(i*211/len(rows))
            label(name,40,y,185,15,ink,True)
            box(228,y+3,243,14,'E2EBEF')
            box(228,y+3,243*value/max(v for _,v,_ in rows),14,teal if i==len(rows)-1 else '6994AB')
            label(formatted,484,y-1,118,16,navy,True)
        box(612,155,308,231,navy)
        label(big,633,182,277,35,mint,True)
        label(caption,633,251,264,17,white,False,5)
    def rows(data):
        for i,(a,b,c) in enumerate(data):
            y=156+76*i
            box(40,y,879,68,light if i%2==0 else pale)
            label(a,58,y+18,181,21,teal,True)
            label(b,248,y+20,213,17,navy,True)
            label(c,465,y+10,434,16,ink,False,2)
    s=deck.slides.add_slide(deck.slide_layouts[6])
    box(0,0,960,540,navy)
    box(0,0,960,7,teal)
    label('INTRODUCTION TO BUSINESS ANALYTICS',43,40,520,14,mint,True)
    label('Rossmann',40,114,484,58,white,True)
    label('Dự báo doanh số và quyết định bổ sung hàng',43,207,442,30,white,True,3)
    label('30 cửa hàng   /   14 ngày dự báo',44,354,453,18,mint,True)
    label('Dữ liệu lịch sử năm 2015',44,395,455,16,white)
    box(535,77,380,360,white)
    label(('NHÓM '+group+'   /   ' if group else '')+('PHÂN CÔNG' if assignments else 'THÀNH VIÊN'),557,101,230,12,teal,True)
    label('MSSV',794,101,110,13,teal,True)
    for i,(name,student) in enumerate(members):
        y=143+i*55
        box(555,y-4,339,1,'D9E6E7')
        label(name,557,y,232,16,navy,True)
        label(student,794,y,113,16,ink)
        if assignments:
            label(assignments[student]['role'],557,y+23,338,13,muted)
    label('BÁO CÁO TÓM TẮT     /     2026',44,487,455,12,mint,True)
    for i,(name,url) in enumerate(LIVE):
        label(name,560+i*185,484,167,15,mint,True,url=url)
    s.notes_slide.notes_text_frame.text='Nếu một chuyến hàng thường đến sau hai ngày, hôm nay cửa hàng nên đặt bao nhiêu? Với Rossmann, ta biết doanh số trong quá khứ, còn lượng bán theo nhóm và thời gian giao phải mô phỏng.'
    start('BÀI TOÁN','Từ doanh số đến một đơn hàng','Cửa hàng cần đủ hàng đến lần nhận tiếp theo, đồng thời hạn chế chi phí tồn và hủy.',
          'Rossmann Store Sales   /   Kaggle     •     02_DATA_QUALITY.md     •     DATA_DICTIONARY_V4.md',
          'Chọn mẫu phân tầng theo loại cửa hàng và danh mục, với lịch huấn luyện đầy đủ. Giá, lượng bán và tồn kho theo nhóm là các giả định.')
    rows([('1.017.209','Quan sát gốc','Kiểm tra 1.115 cửa hàng. Phân biệt ngày thiếu bản ghi với doanh số bằng 0.'),
          ('30 cửa hàng','Mẫu kiểm định','Dùng lịch mở cửa và khuyến mãi để dự báo doanh số từng ngày.'),
          ('2 nhóm hàng','Quy đổi mô phỏng','Phân bổ doanh thu cho hàng hạn 8 và 45 ngày. Quy đổi theo giá của từng nhóm.')])
    takeaway('Dữ liệu Rossmann thiếu số lượng bán theo sản phẩm. Để tính đơn, mô phỏng dùng giá và tỷ trọng doanh thu riêng cho từng nhóm.')
    start('THIẾT KẾ','Doanh số thay đổi theo thứ và lịch khuyến mãi','Trong những ngày mở cửa, doanh số trung bình của ngày có khuyến mãi cao hơn 38,90% so với ngày thường.',
          'eda_promotion.csv   /   eda_summary.json   /   round2_selection.json',
          'Chênh lệch giữa các ngày mang tính mô tả. Không dùng lượng khách cùng ngày. Các biến lịch sử chỉ sử dụng thông tin đã có tại ngày chốt.')
    bars([('Thứ Hai thường',6205,'6.205'),('Thứ Hai có Promo',9744,'9.744'),('Thứ Sáu thường',6320,'6.320'),('Thứ Sáu có Promo',7723,'7.723')],'19 biến','CatBoost dùng lịch, doanh số gần đây và trung vị cùng thứ, cùng trạng thái Promo trong 12 tuần.')
    takeaway('Dữ liệu đến 08/05/2015 dùng để huấn luyện. Giai đoạn 09/05–19/06 dùng để chọn mô hình. Kỳ kiểm định cuối kéo dài từ 20/06 đến 31/07.')
    start('DỰ BÁO','CatBoost đạt WAPE 7,83% trên kỳ kiểm định cuối','So sánh WAPE trên cùng 1.260 dự báo, gồm ba cửa sổ 14 ngày không chồng lấn. Càng thấp càng tốt.',
          'holdout_metrics.csv   /   forecast_metrics.csv   /   round2_metrics.csv',
          'Trên validation, Holt–Winters tuần đạt WAPE 18,00% và CatBoost đạt 7,84%. Đồ thị này chỉ dùng dữ liệu holdout. MAE giảm 5,77% so với GB_match.')
    bars([('Lặp tuần gần nhất',21.76,'21,76%'),('Cùng thứ và Promo',10.15,'10,15%'),('GB_match',8.30,'8,30%'),('CatBoost',7.83,'7,83%')],'523,74','Sai số tuyệt đối trung bình theo đơn vị doanh số. RMSE đạt 761,62. MAPE đạt 8,46% trên 1.104 mẫu dương.')
    takeaway('Khoảng dự báo 90% bao phủ 94,47% các ngày mở cửa. Riêng ngày thứ 13 chỉ đạt 77,78%, cần theo dõi thêm.')
    start('MINH HỌA','Cửa hàng 69 cần đặt 526,34 đơn vị hàng tươi','Ngày chốt 19/06/2015   •   Giao sau 2 ngày   •   Rà soát đơn hàng mỗi 7 ngày',
          'v4_cards.csv   /   v4_lines.csv     •     Nhóm fresh, tỷ trọng 25% hoặc 35% khi có Promo',
          'Tổng nhu cầu trong chín ngày cộng đệm Q90 rồi trừ tồn và hàng đang về. Xem /planning để đối chiếu. Số lượng được quy đổi theo giá giả lập.')
    for i,(n,cap,op) in enumerate([('477,12','Cần cho 9 ngày','+'),('49,22','Đệm Q90','−'),('0,00','Tồn và đang về','='),('526,34','Đơn đề nghị','')]):
        x=40+i*229
        box(x,179,190,145,navy if i==3 else pale)
        label(n,x+15,202,175,31,mint if i==3 else teal,True)
        label(cap,x+15,268,174,15,white if i==3 else ink,True)
        if op: label(op,x+198,224,33,24,muted,True)
    label('Nếu tồn kho và hàng đang về đã đủ cho 9 ngày cùng phần dự trữ, cửa hàng không cần đặt thêm.',41,351,878,16,ink)
    takeaway('Trước khi đơn về, cửa hàng có nguy cơ thiếu 66,05 đơn vị. Cần cân nhắc điều chuyển sớm từ cửa hàng lân cận.')
    start('CHI PHÍ','Q90 giảm 23,53% chi phí khi giao đúng lịch','Điểm chi phí mô phỏng trên 30 cửa hàng trong 35 ngày, từ 20/06 đến 24/07/2015.',
          'holdout_inventory.csv     •     Hệ số phạt thiếu 3 điểm, lưu kho 0,02 điểm mỗi ngày, hủy 1 điểm',
          'Mốc so sánh lấy bình quân 28 ngày cộng đệm 20%. Đánh đổi của Q90 là giảm chi phí lưu kho nhưng tăng lượng thiếu. Các số tiền là điểm mô phỏng.')
    bars([('Trung bình 28 ngày',54285,'54.285'),('CatBoost + Q95',42385,'42.385'),('CatBoost + Q90',41513,'41.513')],'99,77%','Tỷ lệ đáp ứng của Q90. Lượng thiếu tăng từ 1.004 lên 1.067 đơn vị so với mốc trung bình 28 ngày.')
    takeaway('Nếu ưu tiên hạn chế thiếu hàng, Q95 giảm thêm khoảng 507 đơn vị thiếu so với Q90, với chi phí tăng 872 điểm.')
    start('GIAO TRỄ','Trễ hai ngày làm thay đổi lựa chọn dự trữ','Tỷ lệ đáp ứng khi mọi đơn mới về muộn hai ngày. Mục tiêu phục vụ trong mô phỏng là 95%.',
          'holdout_inventory.csv   /   r3_selected.csv     •     Hai thí nghiệm có kỳ đánh giá riêng',
          'Tách kịch bản trễ cố định khỏi Monte Carlo. Với 15% đơn trễ và phí 25 điểm, thử chu kỳ 4 ngày với Q90 thêm hai ngày đệm. Khi tỷ lệ trễ 35%, P05 nhóm fresh chỉ còn 94,37%.')
    bars([('Q90',90.11,'90,11%'),('Q95',91.49,'91,49%'),('Mốc 28 ngày',96.27,'96,27%'),('Q90 thêm 2 ngày',97.98,'97,98%')],'97,98%','Đệm thêm hai ngày giúp duy trì dịch vụ khi liên tục giao trễ. Nếu giao đúng lịch, chi phí tăng lên 55.363 điểm.')
    takeaway('Chỉ tăng đệm khi có tín hiệu giao trễ. Với hàng hạn ngắn, cần theo dõi cả lượng hủy và khả năng điều chuyển.')
    start('GIÁM SÁT','Ba cửa hàng cần điều tra sai số','Theo dõi WAPE trong 14 ngày. Hai cửa sổ cách nhau 14 ngày cùng vượt ngưỡng mới kích hoạt điều tra.',
          'holdout_monitoring.csv   /   v4_incidents.csv   /   v4_challenge.csv',
          'Ngưỡng bằng 1,25 lần WAPE tham chiếu của từng cửa hàng. Kiểm tra lịch, nhãn và Promo trước khi thay mô hình. PSI tăng ở SchoolHoliday có thể do kỳ nghỉ.')
    rows([('83','WAPE 19,14%','Ngày 31/07. Kiểm tra dự báo trong ngày khuyến mãi.'),
          ('869','WAPE 11,34%','Ngày 17/07. Đối chiếu sai lệch lớn nhất tại ngày 07/07.'),
          ('1088','WAPE 16,30%','Đỉnh trong sự kiện từ 22 đến 26/07. Gộp năm ngày cảnh báo liên tiếp.')])
    takeaway('Mô hình huấn luyện lại chỉ dự báo tốt hơn ở 1 trong 3 kỳ. Trước khi thay mô hình, cần kiểm tra lịch khuyến mãi và dữ liệu bán hàng của từng cửa hàng.')
    start('KHUYẾN NGHỊ','Thử nghiệm Q90 tại các cửa hàng giao ổn định','Lộ trình kiểm chứng quyết định trước khi áp dụng thực tế.',
          'Source/rerun.py   /   Source/notebooks/08_monitoring.ipynb     •     Dữ liệu lịch sử, chi phí mô phỏng',
          'Demo trực tiếp cửa hàng 69, chuyển sang nhóm fresh và xem cảnh báo tại cửa hàng 1088. '
          +code_review)
    rows([('01','Thí điểm','Đo chi phí, tỷ lệ đáp ứng, lượng thiếu và hủy trên cùng kỳ với quy tắc hiện tại.'),
          ('02','Điều chỉnh','Theo dõi độ trễ để quyết định tăng dự trữ. Kiểm tra riêng các lô sắp hết hạn.'),
          ('03','Xác minh','Thu thập lượng bán theo SKU, giá vốn, tồn theo lô và ngày giao thực tế.')])
    box(40,410,880,63,navy)
    label('Mở bản trình diễn',58,429,188,16,white,True)
    for i,(title,url) in enumerate([*LIVE,('Đơn cửa hàng 69',LIVE[1][1].replace('/docs','/planning?origin=2015-06-19&store=69&category=fresh'))]):
        label(title,292+i*190,429,190,16,mint,True,url=url)
    assert len(deck.slides)==9
    if assignments:
        for name,student in members:
            for number in assignments[student]['slides']:
                notes=deck.slides[number-1].notes_slide.notes_text_frame
                notes.text=f'Người trình bày dự kiến · {name}\n\n'+notes.text
    deck.save(path)
