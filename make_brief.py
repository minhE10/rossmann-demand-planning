"""Generate an editable Vietnamese briefing and report for the 28 Dec experiment."""
from pathlib import Path
from datetime import datetime, timezone
import os
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
from reportlab.lib.colors import HexColor
from pptx import Presentation
from pptx.util import Pt
from pptx.enum.shapes import MSO_SHAPE
from pptx.dml.color import RGBColor

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'reports'
LIVE=[('Dashboard','https://rossmann-supply-dashboard.onrender.com'),
      ('API Docs','https://rossmann-supply-api.onrender.com/docs')]
fonts=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'
if (fonts/'arial.ttf').exists():
    paths=[fonts/'arial.ttf',fonts/'arialbd.ttf']
else:
    from matplotlib.font_manager import findfont, FontProperties
    paths=[findfont(FontProperties(family='DejaVu Sans',weight=w)) for w in ['normal','bold']]
for n,f in zip(('A','B'),paths):
    fm.registerFont(TTFont(n,str(f)))

navy,teal,amber,ink,muted,pale,white='102D42','007969','B75223','143449','466078','E8F3F1','FFFFFF'
# Each page has a chart with comparable units and separate presenter notes.
pages=[
('01   QUYẾT ĐỊNH', 'Khi nào cần đặt hàng sớm hơn?', 'Chi phí mô phỏng trên 30 cửa hàng, giao đúng lịch',
 [('Trung bình 28 ngày',54285),('CatBoost và Q90',41513),('CatBoost và Q95',42385)],'điểm',
 '23,53%', 'Mức giảm chi phí của Q90 so với quy tắc trung bình 28 ngày khi giao đúng lịch.',
 'Q90 giữ tỷ lệ đáp ứng 99,77% nhưng lượng thiếu tăng từ 1.004 lên 1.067 đơn vị. Nếu ưu tiên dịch vụ, Q95 giảm khoảng 507 đơn vị thiếu so với Q90 với chi phí tăng 872 điểm.',
 'holdout_inventory.csv • 20/06–24/07/2015'),
('02   DỮ LIỆU', 'Từ doanh số cửa hàng đến lượng đặt', 'Độ phủ lịch sử theo cửa hàng',
 [('Toàn hệ thống',1115),('Đủ lịch',934),('Từng thiếu ngày',181),('Mẫu thử nghiệm',30)],'cửa hàng',
 '33.121', 'Cặp cửa hàng và ngày không được ghi nhận. Chỉ dùng cửa sổ đủ lịch khi huấn luyện.',
 'Rossmann có 1.017.209 quan sát. Giữ nguyên doanh số, kể cả 54 ngày mở cửa có doanh số bằng 0. Quy đổi doanh thu từng ngày theo giá giả lập. Dữ liệu không có lượng bán thật theo SKU để xác nhận mô phỏng.',
 '02_DATA_QUALITY.md • DATA_DICTIONARY.md'),
('03   DỰ BÁO', 'CatBoost giảm sai số trên mẫu kiểm định', 'WAPE trên 1.260 ngày-cửa hàng, càng thấp càng tốt',
 [('Lặp tuần gần nhất',21.76),('Trung vị theo Promo',10.15),('GB_match',8.30),('CatBoost',7.83)],'%',
 '5,77%', 'MAE giảm từ 555,80 xuống 523,74 so với mô hình vòng đầu.',
 'Huấn luyện đến 08/05/2015. Chọn theo MAE trên validation 09/05–19/06. Giữ nguyên trọng số, cập nhật lịch sử tại ba mốc 19/06, 03/07 và 17/07. RMSE 761,62. MAPE 8,46% sau khi loại 156 điểm có mẫu số bằng 0.',
 'holdout_metrics.csv • 20/06–31/07/2015'),
('04   GIẢI THÍCH', 'Doanh số cùng thứ và khuyến mãi nổi bật', 'Độ lớn trung bình của đóng góp SHAP trên ngày mở cửa',
 [('Cùng thứ và Promo',1648),('Trung bình 28 ngày',329),('Khuyến mãi',294),('Ngày trong tháng',263)],'đơn vị tiền',
 '12 tuần', 'Khoảng lịch sử để tìm những ngày mở cửa cùng thứ và cùng trạng thái khuyến mãi.',
 'SHAP phân rã từng dự báo so với mức nền. Không suy diễn quan hệ nhân quả từ đóng góp này. Lịch mở và khuyến mãi được giả định đã biết. Số khách cùng ngày không được dùng làm đầu vào.',
 'round2_shap.csv • 1.038 điểm validation có mở cửa'),
('05   KIẾN TRÚC', 'Các mạng gọn chưa vượt được CatBoost', 'WAPE hồi cứu trên 30 cửa hàng, ba cửa sổ 14 ngày',
 [('CatBoost',8.99),('Trung vị',12.02),('TFT gọn',13.81),('PatchTST gọn',15.26),('NHITS gọn',16.84)],'%',
 '84 ngày', 'Độ dài chuỗi đầu vào của ba mạng PyTorch, mỗi mạng huấn luyện 12 epoch.',
 'CatBoost và TFT dùng thông tin lịch. Hai mạng còn lại dùng doanh số lịch sử. Mọi mô hình đặt dự báo bằng 0 vào ngày đóng cửa. Đây là kiểm tra hồi cứu trước validation, không dùng để thay kết quả holdout.',
 'r3_neural.csv • 28/03–08/05/2015'),
('06   QUY MÔ', 'Chưa nên tự động đổi mô hình theo cửa hàng', 'WAPE trên 46.830 điểm của 1.115 cửa hàng',
 [('LightGBM',10.68),('Trung bình hai cách',11.10),('Đổi theo ngày thiếu',10.94),('Đổi theo MAE cũ',10.96),('Trung vị',12.59)],'%',
 '181', 'Cửa hàng từng thiếu ngày. Ở nhóm này LightGBM đạt 10,09%, trung vị đạt 11,79%.',
 'Cách chọn theo MAE bắt đầu với LightGBM, rồi dùng các kỳ đã có nhãn của từng cửa hàng. Lợi thế của trung vị trên nhóm thiếu ngày ở vòng trước không lặp lại trong đợt này.',
 'r3_routing.csv • 28/03–08/05/2015'),
('07   GIAO TRỄ', 'Giao muộn làm thay đổi phương án đặt hàng', 'Tỷ lệ đáp ứng khi mọi đơn mới đều giao trễ hai ngày',
 [('Trung bình 28 ngày',96.27),('CatBoost và Q90',90.11),('CatBoost và Q95',91.49),('Q90 thêm 2 ngày',97.98)],'%',
 '97,98%', 'Tỷ lệ đáp ứng khi dự trữ thêm hai ngày trong kịch bản trễ liên tục.',
 'Đặt mỗi tuần. Cộng dự báo trong thời gian giao và 7 ngày kế tiếp, thêm dự trữ từ phân vị sai số tích lũy, trừ tồn có thể bán và hàng đang về. Chi phí của phương án thêm dự trữ tăng lên 55.363 điểm khi giao đúng lịch.',
 'holdout_inventory.csv • 35 ngày mô phỏng'),
('08   MONTE CARLO', 'Thử chu kỳ bốn ngày khi 15% đơn giao trễ', 'Chi phí 28 ngày khi phí cố định là 25 điểm mỗi đơn',
 [('Hạn 8 ngày · mốc',28438),('Hạn 8 ngày · chọn',19180),('Hạn 45 ngày · mốc',72357),('Hạn 45 ngày · chọn',37610)],'điểm',
 '4 ngày', 'Cả hai nhóm chọn Q90 và thêm hai ngày dự trữ. Mốc so sánh đặt mỗi tuần với Q90.',
 '200 lượt mô phỏng trễ giao hàng trên cùng chuỗi nhu cầu. Tỷ lệ đáp ứng trung bình đạt 97,72% và 98,73%. Riêng hàng hạn ngắn, lượng hủy tăng từ 1.782 lên 2.377 đơn vị. Cần cân nhắc chi phí hủy trước khi áp dụng.',
 'r3_supply.csv • kiểm tra 28/03–24/04/2015'),
('09   NGƯỠNG DỊCH VỤ', 'Hàng hạn ngắn dễ thiếu khi giao kém ổn định', 'Phân vị 5% tỷ lệ đáp ứng, phí 25 điểm mỗi đơn',
 [('Hạn 8 ngày · trễ 15%',96.35),('Hạn 8 ngày · trễ 35%',94.37),('Hạn 45 ngày · trễ 15%',98.02),('Hạn 45 ngày · trễ 35%',96.64)],'%',
 '94,37%', 'Hàng hạn 8 ngày xuống dưới mục tiêu 95% dù đã chuyển sang rà soát hằng ngày.',
 'Cần thử cam kết giao hàng, nhà cung cấp dự phòng hoặc điều chuyển hàng trước khi tăng tồn thêm. Các tỷ lệ trễ là giả định. Phân vị 5% phản ánh kịch bản giao hàng bất lợi trong mô phỏng.',
 'r3_selected.csv • 24 phương án mỗi kịch bản'),
('10   GIÁM SÁT', 'Theo dõi sai số và chất lượng phục vụ riêng', 'WAPE trượt 14 ngày của mạng 30 cửa hàng',
 [('Kỳ cuối',7.86),('Ngưỡng cảnh báo',11.46)],'%',
 '3 cửa hàng', 'Cửa hàng 83, 869 và 1088 có hai cửa sổ riêng vượt ngưỡng. Cần kiểm tra dữ liệu và lịch.',
 'Kiểm tra lịch khuyến mãi, đóng cửa và dữ liệu mới trước khi huấn luyện lại. Chỉ thay mô hình sau backtest và kiểm tra mức phục vụ. Demo cho phép thay đổi đơn đặt, đọc SHAP và đối chiếu các kịch bản giao trễ.',
 'holdout_monitoring.csv • 31/07/2015')]
def fmt(v,unit):
    return (f'{v:.2f}'.replace('.',',')+'%') if unit=='%' else f'{v:,.0f}'.replace(',','.')


def wrap(txt,font,size,width):
    return simpleSplit(txt,font,size,width)


def set_deck_metadata(prs, title, author):
    props=prs.core_properties
    props.title=title
    props.author=author
    props.last_modified_by=author
    props.comments=''
    props.created=props.modified=datetime.now(timezone.utc).replace(tzinfo=None)


def ppt(filename='Rossmann_V3.pptx',notes=None):
    prs=Presentation()
    set_deck_metadata(prs, 'Rossmann | Dự báo doanh số và bổ sung hàng', 'Rossmann')
    prs.slide_width=Pt(960)
    prs.slide_height=Pt(540)
    for ix,(tag,title,desc,items,unit,big,key,body,source) in enumerate(pages):
        slide=prs.slides.add_slide(prs.slide_layouts[6])
        def box(x,y,w,h,color):
            s=slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,Pt(x),Pt(y),Pt(w),Pt(h))
            s.fill.solid()
            s.fill.fore_color.rgb=RGBColor.from_string(color)
            s.line.fill.background()
        def label(txt,x,y,w,size,color=ink,bold=False):
            lines=wrap(txt,'B' if bold else 'A',size,w-5)
            for k,line in enumerate(lines):
                shape=slide.shapes.add_textbox(Pt(x),Pt(y+k*size*1.32),Pt(w),Pt(size*1.36))
                tf=shape.text_frame
                tf.margin_left=tf.margin_top=tf.margin_right=tf.margin_bottom=0
                tf.word_wrap=False
                p=tf.paragraphs[0]
                p.text=line
                p.font.name='Arial'
                p.font.size=Pt(size)
                p.font.bold=bold
                p.font.color.rgb=RGBColor.from_string(color)
            return y+len(lines)*size*1.32
        box(0,0,960,540,'F8FBFC')
        box(0,0,960,8,teal)
        label('ROSSMANN     /     BUSINESS ANALYTICS                                      '+tag,42,28,860,13,teal,True)
        for i,(caption,url) in enumerate(LIVE):
            label(caption,714+114*i,27,107,14,teal,True)
            slide.shapes[-1].click_action.hyperlink.address=url
        size=min(29,875*29/fm.stringWidth(title,'B',29))
        assert label(title,42,63,890,size,navy,True)<118,title
        label(desc,42,123,850,17,muted)
        box(624,171,294,207,navy)
        label(big,645,192,263,33,'83E0CB',True)
        assert label(key,645,255,253,15,white)<375,tag
        if unit=='flow':
            for j,(name,v) in enumerate(items):
                y=174+49*j
                box(42,y,34,33,teal)
                label(str(j+1),53,y+6,24,15,white,True)
                label(name,90,y+5,180,14,navy,True)
                label(v,260,y+5,355,14,muted)
        for j,(name,v) in enumerate([] if unit=='flow' else items):
            y=177+j*196/len(items)
            label(name,42,y,198,14,ink,True)
            box(237,y+1,266,15,'E0EBEF')
            box(237,y+1,266*v/max(k[1] for k in items),15,teal if j%2==0 else '5283A0')
            label(fmt(v,unit),514,y-1,103,15,navy,True)
        assert label(body,42,398,870,15,ink)<497,tag
        box(42,498,876,1,'D5E1E6')
        label(source,42,510,800,11,muted)
        label(f'{ix+1:02d} / {len(pages)}',853,509,80,11,teal,True)
        slide.notes_slide.notes_text_frame.text=notes[ix] if notes else key+' '+body
    prs.save(OUT/filename)


def report():
    pdf=canvas.Canvas(str(OUT/'Rossmann_V3.pdf'),pagesize=(595,842))
    pdf.setTitle('Rossmann | Dự báo doanh số và chính sách bổ sung hàng')
    def box(x,y,w,h,c):
        pdf.setFillColor(HexColor('#'+c));pdf.rect(x,842-y-h,w,h,fill=1,stroke=0)
    def text(txt,x,y,w,size,col=ink,font='A'):
        pdf.setFillColor(HexColor('#'+col));pdf.setFont(font,size)
        for line in wrap(txt,font,size,w):
            pdf.drawString(x,842-y-size,line);y+=size*1.33
        return y
    for pg,title in enumerate(['Dự báo và bổ sung hàng','Hiệu quả dự báo và các biến chính','Kiểm tra mô hình trên lịch sử cũ','Tần suất đặt và rủi ro giao trễ','Giới hạn dịch vụ và giám sát']):
        box(0,0,595,91,navy)
        text('ROSSMANN   /   BUSINESS ANALYTICS                                     28.12.2026',36,17,524,10,'93E1D2','B')
        text(title,36,40,528,22,white,'B')
        for slot,(tag,heading,desc,items,unit,big,key,body,src) in enumerate(pages[2*pg:2*pg+2]):
            top=109+slot*347
            text(tag,36,top,520,9,teal,'B')
            y=text(heading,36,top+17,523,15,navy,'B')
            y=text(desc,36,y+4,523,10,muted)+10
            maxv=max(v for _,v in items)
            for i,(name,v) in enumerate(items):
                text(name,36,y,155,10,ink)
                box(201,y+2,286,8,'E6EFF3')
                box(201,y+2,286*v/maxv,8,teal if i%2==0 else '5283A0')
                text(fmt(v,unit),497,y,67,10,ink,'B')
                y+=18
            box(36,y+4,522,37,pale)
            assert text(big+'   /   '+key,45,y+8,503,10,teal,'B')<=y+40
            y=text(body,36,y+50,522,10.5)
            assert y<top+310,(tag,y-top)
            text('Nguồn   /   '+src,36,top+312,523,9,muted)
            box(36,top+333,523,1,'D8E5E8')
        text('Báo cáo thử nghiệm   •   Dữ liệu tồn kho và chi phí được mô phỏng',36,806,470,9,muted)
        for i,(caption,url) in enumerate(LIVE):
            x=370+i*78
            text(caption,x,806,72,9,teal,'B')
            pdf.linkURL(url,(x,822-806,x+68,844-806),relative=0)
        text(f'{pg+1} / 5',530,806,45,9,teal,'B')
        pdf.showPage()
    pdf.save()


if __name__=='__main__':
    report()
    ppt()
