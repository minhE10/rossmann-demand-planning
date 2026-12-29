"""Read-only category decisions, operating summary and diagnostics for the V4 replay."""
from functools import lru_cache
import pandas as pd
from .common import TABLES


@lru_cache(maxsize=9)
def read(name):
    return pd.read_csv(TABLES/f'v4_{name}.csv')


def cards(origin,category):
    df=read('cards')
    g=df[df.OriginDate.eq(origin)&df.category.eq(category)].copy()
    if len(g)!=30:
        raise ValueError('Use /options for valid dates and fresh or shelf for category.')
    return g


def category_plan(origin,category,store,stock=None,pending=None):
    g=cards(origin,category)
    if store not in g.Store.values:
        raise ValueError('Unknown store')
    state=g[g.Store.eq(store)].iloc[0].to_dict()
    for k,v in [('stock',stock),('pending',pending)]:
        if v is not None:
            if not 0<=v<=1e9:
                raise ValueError('Invalid inventory')
            state[k]=v
    pos=state['stock']+state['pending']
    gap=state['expected']+state['buffer']-pos
    state.update(order=max(0.,gap),surplus=max(0.,-gap),
                 short_by_receipt=max(0.,state['before_receipt']-pos),policy='q90',
                 simulated=True,review_days=7)
    d=read('lines')
    state['daily']=d[d.Store.eq(store)&d.category.eq(category)&d.OriginDate.eq(origin)][
        ['TargetDate','share_sim','avg_unit_price_sim','forecast','units']].to_dict('records')
    return state


def overview(origin,category):
    g=cards(origin,category)
    return dict(origin=origin,category=category,simulated=True,stores=len(g),revenue=g.revenue.sum(),
                order=g.order.sum(),needs_order=int(g.order.gt(0).sum()),
                at_risk=int(g.short_by_receipt.gt(0).sum()),above_target=int(g.surplus.gt(0).sum()),
                priority=g.nlargest(5,'short_by_receipt')[['Store','segment','short_by_receipt','order']]
                    .query('short_by_receipt>0').to_dict('records'))


def sensitivity(penalty,investment):
    if not (0<=penalty<=100 and 0<investment<=1e9):
        raise ValueError('Provide a positive investment and a penalty between 0 and 100.')
    g=read('costs').query("phase=='validation' and penalty==0").copy()
    g['penalty']=penalty
    g['cost']=g.fixed+penalty*g.lost
    g['saving']=g.loc[g.policy.eq('trailing20'),'cost'].iloc[0]-g.cost
    g['net']=g.saving-investment
    g['roi']=g.net/investment
    return g.sort_values('cost')


def network_ui():
    import streamlit as st
    import altair as alt
    st.caption('ĐIỀU HÀNH   /   30 CỬA HÀNG   /   MÔ PHỎNG Q90')
    st.title('Kế hoạch bổ sung hàng')
    st.write('Xem cửa hàng nào có thể thiếu hàng trước chuyến giao tiếp theo và kiểm tra lượng đặt theo từng nhóm.')
    a,b,c=st.columns([1,1,1])
    origin=a.selectbox('Ngày lập dự báo',sorted(read('cards').OriginDate.unique()))
    category=b.selectbox('Nhóm hàng',['fresh','shelf'],format_func=lambda k:
                         'Hạn 8 ngày' if k=='fresh' else 'Hạn 45 ngày')
    g=cards(origin,category)
    seg=c.selectbox('Phân khúc cửa hàng',['Tất cả']+sorted(g.segment.unique()))
    if seg!='Tất cả':
        g=g[g.segment.eq(seg)]
    st.caption(f'{len(g)} cửa hàng · Doanh thu và lượng dự báo là phân bổ giả lập từ CatBoost. Số lượng hai nhóm có đơn giá khác nhau.')
    a,b,c,d=st.columns(4)
    a.metric('Doanh thu 14 ngày',f'{g.revenue.sum():,.0f}')
    b.metric('Đặt mới · đơn vị',f'{g.order.sum():,.0f}')
    c.metric('Cần đặt hàng',f'{g.order.gt(0).sum()} / {len(g)}')
    d.metric('Có nguy cơ thiếu',int(g.short_by_receipt.gt(0).sum()))
    left,right=st.columns([1.2,1])
    with left:
        st.subheader('Ưu tiên xử lý')
        top=g.nlargest(8,'short_by_receipt').query('short_by_receipt > 0')
        if top.empty:
            st.info('Không phát hiện thiếu hụt theo dự báo trước ngày nhận hàng.')
        else:
            chart=alt.Chart(top).mark_bar(color='#bd552a').encode(
                y=alt.Y('Store:N',title='Cửa hàng',sort='-x'),
                x=alt.X('short_by_receipt:Q',title='Thiếu dự kiến trước khi nhận hàng'),
                tooltip=['Store:N','segment:N',alt.Tooltip('short_by_receipt:Q',format=',.1f')])
            st.altair_chart(chart.properties(height=220),width='stretch')
        st.caption('Ước tính theo tổng nhu cầu trước ngày nhận, chưa trừ lô có thể hết hạn. Đơn hôm nay không bù được thiếu hụt xảy ra trước lúc giao.')
    with right:
        st.subheader('Cơ cấu ABC–XYZ')
        st.dataframe(pd.crosstab(g.ABC,g.XYZ).reindex(index=list('ABC'),columns=list('XYZ'),fill_value=0))
        st.caption('ABC phân nhóm theo doanh thu tích lũy 70% và 90%. XYZ dùng độ biến động doanh thu tuần ở ngưỡng 15% và 25%. Phân khúc dựa trên train.')
    st.subheader('Danh sách đơn và tồn vượt mục tiêu')
    view=g[['Store','segment','stock','pending','expected','buffer','order','short_by_receipt','surplus']].sort_values(
        ['short_by_receipt','order'],ascending=False)
    st.dataframe(view.round(1),hide_index=True,width='stretch')
    st.download_button('Tải kế hoạch CSV',g.to_csv(index=False).encode('utf-8-sig'),f'{category}-{origin}.csv','text/csv')
    st.divider()
    store=st.selectbox('Xem một cửa hàng',view.Store.tolist())
    key=f'cat-{origin}-{category}-{store}'
    plan=category_plan(origin,category,store)
    a,b=st.columns(2)
    stock=a.number_input('Tồn có thể bán',0.,1e9,float(plan['stock']),key=key+'a')
    pending=b.number_input('Đang về trước chuyến mới',0.,1e9,float(plan['pending']),key=key+'b')
    plan=category_plan(origin,category,store,stock,pending)
    st.info(f"Đặt {plan['order']:,.1f} đơn vị. Nhu cầu {int(plan['lead'])+7} ngày là {plan['expected']:,.1f}, cộng dự trữ {plan['buffer']:,.1f}, trừ {stock+pending:,.1f} tồn và hàng về. Thay đổi chỉ áp dụng cho đơn này.")
    if plan['short_by_receipt']>0:
        st.warning(f"Kiểm tra điều chuyển hoặc giao sớm cho {plan['short_by_receipt']:,.1f} đơn vị có nguy cơ thiếu.")
    elif plan['surplus']>0:
        st.warning('Tồn vượt mục tiêu. Hoãn đơn mới và kiểm tra hạn dùng.')
    st.dataframe(pd.DataFrame(plan['daily']).round(2).rename(columns={'TargetDate':'Ngày','share_sim':'Tỷ trọng',
                 'avg_unit_price_sim':'Giá giả lập','forecast':'Doanh thu','units':'Lượng dự báo'}),hide_index=True)
    st.caption('Mặc định nhóm ngắn hạn chiếm 25% doanh thu, tăng lên 35% vào ngày Promo. Chi phí và lượng hàng là mô phỏng.')


def economics_ui():
    import streamlit as st
    st.caption('HIỆU QUẢ KINH TẾ   /   VALIDATION   /   35 NGÀY')
    st.title('Chi phí thiếu hàng và điểm hòa vốn')
    st.write('Thử thay đổi mức phạt thiếu hàng và ngân sách để xem phương án nào có chi phí thấp hơn trong 35 ngày.')
    a,b=st.columns(2)
    price=a.slider('Phạt mỗi đơn vị thiếu',0.,12.,3.,.125)
    spend=b.number_input('Chi phí triển khai quy cho 35 ngày',1.,1e9,5000.)
    df=sensitivity(price,spend)
    q=df[df.policy.isin(['q90','q95'])].iloc[0]
    a,b,c,d=st.columns(4)
    a.metric('Hòa vốn Q90 / Q95',f'{q.switch:.3f}')
    b.metric('Tiết kiệm gộp',f'{q.saving:,.0f}')
    c.metric('Lợi ích ròng',f'{q.net:,.0f}')
    d.metric('ROI giả định',f'{q.roi:.1%}')
    st.info(f"Trong cặp Q90 và Q95, {q.policy.upper()} rẻ hơn ở mức phạt đang chọn. Lợi ích so với trailing20 được tính theo phương án này." if abs(price-q.switch)>.0001 else 'Hai phương án Q90 và Q95 gần như hòa vốn.')
    curves=read('costs').query("phase=='validation'").pivot(index='penalty',columns='policy',values='cost')
    st.line_chart(curves,x_label='Chi phí mỗi đơn vị thiếu',y_label='Tổng chi phí mô phỏng')
    st.dataframe(df[['policy','lost','cost','saving','net','roi']].round(3),hide_index=True)
    st.caption('Giữ nguyên đơn, phí lưu và hủy. ROI = (tiết kiệm so với trailing20 − chi phí triển khai) / chi phí triển khai. Ngân sách mặc định chỉ để minh họa. Không phải lợi nhuận thực của Rossmann.')


def monitoring_ui():
    import streamlit as st
    st.caption('KIỂM SOÁT CHẤT LƯỢNG   /   PHÁT LẠI 42 NGÀY HOLDOUT')
    st.title('Từ cảnh báo đến điều tra')
    log=pd.read_csv(TABLES/'holdout_monitoring.csv',dtype={'Store':str})
    day=st.select_slider('Dữ liệu đã nhận đến ngày',options=sorted(log.TargetDate.unique()),value=log.TargetDate.max())
    hist=log[log.TargetDate<=day]
    flags=read('incidents')
    past=hist[hist.investigate]
    choices=['all']+sorted(set(hist.Store)-{'all'},key=int)
    store=st.selectbox('Theo dõi theo cửa hàng',choices,format_func=lambda k:'Toàn mạng' if k=='all' else k)
    g=hist[hist.Store.eq(store)].set_index('TargetDate')
    a,b,c,d=st.columns(4)
    a.metric('MAE 14 ngày',f'{g.MAE.iloc[-1]:,.1f}')
    b.metric('MAPE 14 ngày',f'{g.MAPE_pct.iloc[-1]:.2f}%')
    c.metric('WAPE 14 ngày',f'{g.WAPE_pct.iloc[-1]:.2f}%')
    d.metric('Cửa hàng cần điều tra',past[past.Store.ne('all')].Store.nunique())
    a,b=st.columns(2)
    a.line_chart(g[['WAPE_pct','MAPE_pct','threshold_pct']],height=225)
    b.line_chart(g[['MAE','bias']],height=225)
    st.caption('Cảnh báo khi WAPE vượt 125% tham chiếu. Hai cửa sổ cách nhau 14 ngày cùng vượt ngưỡng kích hoạt điều tra.')
    st.subheader('Thay đổi phân phối dữ liệu toàn mạng')
    drift=read('drift')
    pivot=drift[drift.date<=day].pivot(index='date',columns='feature',values='psi')
    st.line_chart(pivot.assign(threshold=.2),height=210)
    st.caption('PSI so 14 ngày gần nhất với 84 ngày cuối train. Ngưỡng 0,2 chỉ gợi ý kiểm tra lịch, đặc biệt là nghỉ học. Sales là nhãn quan sát sau ngày bán.')
    st.subheader('Sự kiện đã phát hiện')
    seen=flags[flags.start<=day][['Store','start','threshold','bias','worst_day','worst_error','promo','promo_abs_share']]
    if len(seen):
        st.dataframe(seen.round(2),hide_index=True)
        st.caption('Mỗi dòng dùng 14 ngày tới lần kích hoạt đầu của sự kiện. Kiểm tra nhãn, lịch và Promo trước khi cân nhắc huấn luyện lại.')
    else:
        st.info('Chưa có đủ hai cửa sổ cùng vượt ngưỡng.')
    with st.expander('Thử huấn luyện lại trên giai đoạn trước validation'):
        st.dataframe(read('challenge').round(3),hide_index=True)
        st.write('Bản huấn luyện lại chỉ thắng 1/3 kỳ. Chưa thay mô hình và chưa tự động huấn luyện trên cloud.')
    if day==log.TargetDate.max():
        st.subheader('Sai số từng cửa hàng sau 42 ngày')
        st.dataframe(read('store').sort_values('WAPE_pct',ascending=False).round(3),hide_index=True)
