"""Shared dashboard/API read model for the precomputed simulations."""
from functools import lru_cache
import pandas as pd
from .common import TABLES


@lru_cache(maxsize=1)
def results():
    return pd.read_csv(TABLES/'r3_supply.csv')


def scenario(category, probability, fee):
    df = results()
    selected = df[(df.category==category)&(df.delay_probability==probability)&
                  (df.order_fee==fee)&df.stage.eq('check')].copy()
    if selected.empty:
        raise ValueError('Choose fresh/shelf, delay probability 0/0.15/0.35, fee 0/25/100.')
    selected['label'] = selected.apply(lambda row:f"{row.review}d · Q{row.q} +{row.extra}d", axis=1)
    selected['baseline'] = selected.review.eq(7)&selected.q.eq(90)&selected.extra.eq(0)
    return selected.sort_values('cost')


def display():
    import streamlit as st
    import altair as alt
    st.caption('THỬ NGHIỆM LỊCH SỬ   /   30 CỬA HÀNG   /   28.03 – 24.04.2015')
    st.title('Nên đặt hàng bao lâu một lần?')
    st.write('So sánh 24 cách đặt hàng khi nhà cung cấp có thể giao muộn hai ngày.')
    a,b,c = st.columns(3)
    category = a.selectbox('Nhóm hàng giả lập',['fresh','shelf'],format_func=lambda v:
                           'Hạn 8 ngày' if v=='fresh' else 'Hạn 45 ngày')
    probability = b.selectbox('Xác suất giao trễ',[0.,.15,.35], index=1,format_func=lambda v:f'{v:.0%}')
    fee = c.selectbox('Chi phí cố định mỗi đơn',[0,25,100],index=1)
    g = scenario(category,probability,fee)
    row = g[g.selected].iloc[0]
    ref = g[g.baseline].iloc[0]
    st.subheader(f"Rà soát mỗi {row.review} ngày · Q{row.q} · thêm {row.extra} ngày dự trữ")
    st.caption('Phương án được chọn từ 28 ngày trước. Mốc so sánh là rà soát 7 ngày, Q90, không thêm dự trữ.')
    a,b,c,d = st.columns(4)
    a.metric('Chi phí bình quân',f'{row.cost:,.0f}',f'{row.cost/ref.cost-1:+.1%}',delta_color='inverse')
    b.metric('Đáp ứng bình quân',f'{row.fill:.2%}',f'{(row.fill-ref.fill)*100:+.2f} điểm %')
    c.metric('Phân vị 5% đáp ứng',f'{row.p05_fill:.2%}')
    d.metric('Lượng hàng hủy',f'{row.waste:,.0f}',f'{row.waste-ref.waste:+,.0f}',delta_color='inverse')
    if row.p05_fill<.95:
        st.warning('Phương án đã chọn không giữ được ngưỡng 95% ở phân vị 5% trong kỳ kiểm tra.')
    else:
        st.success('Phương án đã chọn đạt ngưỡng 95% ở phân vị 5% trong kỳ kiểm tra.')
    g['role'] = 'Khác'
    g.loc[g.baseline,'role']='Mốc 7 ngày'
    g.loc[g.selected,'role']='Đã chọn'
    base = alt.Chart(g).mark_circle(opacity=.9).encode(
        x=alt.X('cost:Q',title='Chi phí bình quân trong 28 ngày',scale=alt.Scale(zero=False)),
        y=alt.Y('p05_fill:Q',title='Phân vị 5% của tỷ lệ đáp ứng',axis=alt.Axis(format='.0%'),
                scale=alt.Scale(domain=[min(.94,g.p05_fill.min()-.01),1])),
        color=alt.Color('role:N',scale=alt.Scale(domain=['Đã chọn','Mốc 7 ngày','Khác'],
              range=['#007c69','#c15317','#91a6bf']),legend=alt.Legend(title=None,orient='top')),
        size=alt.condition("datum.role === 'Khác'",alt.value(85),alt.value(250)),
        tooltip=['label:N',alt.Tooltip('cost:Q',format=',.0f'),alt.Tooltip('p05_fill:Q',format='.2%'),
                 alt.Tooltip('waste:Q',format=',.1f')])
    rule = alt.Chart(pd.DataFrame({'threshold':[.95]})).mark_rule(color='#344e64',strokeDash=[6,4]).encode(y='threshold:Q')
    st.altair_chart((rule+base).properties(height=310),width='stretch')
    st.caption('Mỗi điểm là một chính sách. Đường đứt là ngưỡng 95%. Chỉ thời gian giao thay đổi giữa 200 lượt mô phỏng. Phí và nhu cầu quy đổi đều theo giả định.')
    st.dataframe(g[['label','role','cost','p95_cost','fill','p05_fill','lost','waste','orders']].style.format(
        {'fill':'{:.2%}','p05_fill':'{:.2%}',**{k:'{:,.1f}' for k in ['cost','p95_cost','lost','waste','orders']}}),hide_index=True)
    st.download_button('Tải 24 phương án',g.to_csv(index=False).encode('utf-8-sig'),'scenarios.csv','text/csv')


def comparison():
    import streamlit as st
    st.caption('THỬ NGHIỆM LỊCH SỬ   /   28.03 – 08.05.2015')
    st.title('Chọn mô hình dự báo')
    st.write('Ba cửa sổ 14 ngày. Đây là kiểm tra hồi cứu trong tập train cũ. Điểm holdout được báo cáo riêng ở trang dự báo.')
    st.subheader('30 cửa hàng · So sánh kiến trúc')
    neural = pd.read_csv(TABLES/'r3_neural.csv').sort_values('WAPE_pct')
    st.bar_chart(neural.set_index('model').WAPE_pct, color='#007c69',horizontal=True)
    st.dataframe(neural.round(2),hide_index=True)
    st.caption('Các mạng là phiên bản PyTorch gọn. CatBoost và TFT sử dụng lịch, NHITS và PatchTST chỉ dùng chuỗi doanh số cùng quy tắc đóng cửa.')
    st.subheader('1.115 cửa hàng · Có nên đổi mô hình theo lịch sử?')
    routing = pd.read_csv(TABLES/'r3_routing.csv')
    group = st.radio('Dữ liệu',['all','full','gap'],format_func={'all':'Tất cả','full':'Đủ lịch','gap':'Từng thiếu ngày'}.get,horizontal=True)
    st.dataframe(routing[routing.group.eq(group)].sort_values('MAE').drop(columns='group').round(2),hide_index=True)
    st.caption('Tree là LightGBM. Router dùng trung vị cho cửa hàng từng thiếu ngày. Adaptive chọn theo MAE tích lũy từng cửa hàng ở những kỳ đã có nhãn. HalfBlend lấy trung bình hai dự báo.')
