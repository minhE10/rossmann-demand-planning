"""Streamlit validation replay. Start with python -m streamlit run dashboard.py."""
import os
import altair as alt
import pandas as pd
import streamlit as st
from src.common import TABLES
from src.service import get_service, POLICIES

st.set_page_config(page_title='Rossmann · Kế hoạch hàng hóa', layout='wide')
final = os.getenv('ROSSMANN_FINAL') == '1'
if final:
    from src.final_api import service as get_final
    service = get_final()
else:
    service = get_service()
cfg = service.config
teal, navy, orange = '#00857a', '#34557c', '#d97027'
st.sidebar.title('Rossmann')
if final and (TABLES/'r3_supply.csv').exists():
    from src.scenarios import display, comparison
    from src.planning import network_ui, economics_ui, monitoring_ui, read
    pages={'Rủi ro giao hàng':display,'So sánh mô hình':comparison,'Điều hành và nhóm hàng':network_ui,
           'Hòa vốn và ROI':economics_ui,'Giám sát và cảnh báo':monitoring_ui}
    page = st.sidebar.radio('Phân tích', ['Đơn đặt theo cửa hàng',*pages])
    if page != 'Đơn đặt theo cửa hàng':
        pages[page]()
        st.stop()
st.sidebar.caption('DỰ BÁO VÀ BỔ SUNG HÀNG')
store = st.sidebar.selectbox('Cửa hàng', cfg['stores'])
origin = st.sidebar.selectbox('Ngày lập dự báo', cfg['origins'])
policies = cfg.get('policies',POLICIES)
policy = st.sidebar.selectbox('Chính sách đặt hàng', policies, index=policies.index(cfg['policy']))
defaults = service.run(store, origin, policy=policy)
st.sidebar.divider()
st.sidebar.subheader('Thử thay đổi đơn đặt')
key = f'{store}-{origin}-{policy}'
lead = st.sidebar.slider('Thời gian giao (ngày)', 2, 7, defaults['lead'], key=key+'L')
stock = st.sidebar.number_input('Tồn đầu ngày', min_value=0., value=defaults['stock'], key=key+'S')
pending = st.sidebar.number_input('Hàng đang về', min_value=0., value=defaults['pending'], key=key+'P')
change = st.sidebar.slider('Nhu cầu so với dự báo (%)', -50, 50, 0, 5, disabled=policy=='trailing20')
st.sidebar.caption('Tồn và hàng đang về mặc định theo từng chính sách. Thay đổi chỉ áp dụng cho lần đặt này.')
data = service.run(store, origin, policy=policy, lead=lead, stock=stock,
                   pending=pending, demand_factor=1 if policy=='trailing20' else 1+change/100)
st.caption('CATBOOST   /   HOLDOUT   /   30 CỬA HÀNG   /   THÁNG 6–7 NĂM 2015' if final
           else 'VALIDATION   /   30 CỬA HÀNG   /   THÁNG 5–6 NĂM 2015')
st.title(f'Kế hoạch hàng hóa · Cửa hàng {store}')
st.caption('Phát lại dữ liệu lịch sử. Doanh số theo đơn vị tiền của dữ liệu gốc. Lượng hàng và chi phí theo giả định mô phỏng.')
tabs = st.tabs(['Dự báo và đơn đặt', 'Chi phí và dịch vụ', 'Theo dõi mô hình'] +
               (['Giải thích dự báo','Nhóm hàng mô phỏng'] if final else []))
tab1, tab2, tab3 = tabs[:3]
with tab1:
    daily = pd.DataFrame(data['daily'])
    daily['date'] = pd.to_datetime(daily.date)
    a,b,c,d = st.columns(4)
    a.metric('Doanh số 14 ngày', f"{daily.sales.sum():,.0f}")
    b.metric(f"Nhu cầu {lead+7} ngày", f"{data['expected']:,.1f}")
    c.metric('Dự trữ', f"{data['buffer']:,.1f}")
    d.metric('Đề xuất đặt', f"{data['order']:,.1f}", f"{data['order']-defaults['order']:+,.1f} so với mặc định", delta_color='off')
    st.info(f"Đặt vào sáng {daily.date.min():%d/%m} cho chu kỳ rà soát 7 ngày và {lead} ngày giao hàng. "
            f"Trừ {stock:,.1f} đơn vị tồn và {pending:,.1f} đơn vị đang về. Đơn đặt tối thiểu bằng 0.")
    actual = pd.read_csv(TABLES/('holdout_predictions.csv' if final else 'validation_predictions.csv'), parse_dates=['TargetDate'])
    actual = actual[actual.Store.eq(store)][['TargetDate','Sales']].rename(columns={'TargetDate':'date'})
    daily = daily.merge(actual, on='date', validate='one_to_one')
    axis = alt.X('date:T', title=None, axis=alt.Axis(format='%d/%m'))
    plot=daily
    if final:
        history=read('history')
        history=history[(history.Store==store)&(history.Date<=origin)].tail(28).rename(columns={'Date':'date'})
        history['date']=pd.to_datetime(history.date)
        plot=pd.concat([history[['date','Sales']],daily],ignore_index=True)
    base = alt.Chart(plot).encode(x=axis)
    band = base.mark_area(color=teal, opacity=.13).encode(y=alt.Y('lower:Q', title='Doanh số'), y2='upper:Q')
    lines = base.transform_fold(['Sales','sales'],as_=['series','value']).transform_calculate(
        label="datum.series === 'Sales' ? 'Thực tế' : 'Dự báo'").mark_line(point=True).encode(
            y='value:Q', color=alt.Color('label:N', scale=alt.Scale(domain=['Dự báo','Thực tế'],
            range=[teal,navy]), legend=alt.Legend(title=None,orient='top')),
            tooltip=[alt.Tooltip('date:T', format='%d/%m'), 'label:N', alt.Tooltip('value:Q',format=',.0f')])
    st.altair_chart((band+lines).properties(height=310), width='stretch')
    st.caption('Vùng màu là khoảng dự báo mục tiêu 90%. Kịch bản nhu cầu chỉ thay đổi lượng hàng quy đổi. trailing20 dùng trung bình 28 ngày trước.')
    if final:
        st.caption('Đường thực tế gồm 28 ngày trước kỳ dự báo và 14 ngày đối chiếu. Mở “Điều hành và nhóm hàng” để xem đơn riêng cho từng hạn dùng.')
    with st.expander('Chi tiết từng ngày'):
        st.dataframe(daily.rename(columns={'Sales':'Thực tế','sales':'Dự báo','date':'Ngày',
                     'lower':'Cận dưới','upper':'Cận trên','scenario_units':'Lượng quy đổi'}), hide_index=True)
with tab2:
    st.subheader(f'So sánh {len(policies)} chính sách trên 30 cửa hàng')
    st.caption('35 ngày mô phỏng. Các bảng toàn mạng lưới giữ nguyên khi chỉnh đơn đặt của một cửa hàng.')
    if final:
        scenarios = pd.read_csv(TABLES/'holdout_inventory.csv').query("model == 'CatBoost'").copy()
        scenarios['scenario'] = scenarios.delay.map({0:'normal',2:'late'})
    else:
        scenarios = pd.read_csv(TABLES/'inventory_scenarios.csv')
    labels = dict(normal='Cơ sở', late='Giao trễ 2 ngày', surge='Nhu cầu ngày Promo tăng 20%',
                  short_life='Hạn dùng giảm 30%', lost_cost_x2='Chi phí thiếu hàng gấp đôi', combined='Kết hợp')
    scenario = st.selectbox('Kịch bản', scenarios.scenario.unique().tolist(), format_func=labels.get)
    sim = scenarios[scenarios.scenario.eq(scenario)].sort_values('cost')
    ok = sim[sim.fill_rate >= cfg.get('fill_target',.95)]
    if len(ok):
        st.success(f"Chi phí thấp nhất đạt mục tiêu 95% là {ok.iloc[0].policy} với tỷ lệ đáp ứng {ok.iloc[0].fill_rate:.2%}.")
    else:
        st.warning('Không chính sách nào đạt tỷ lệ đáp ứng 95%.')
    chart = alt.Chart(sim).transform_fold(['holding_cost','lost_cost','waste_cost']).mark_bar().encode(
        y=alt.Y('policy:N',title=None,sort='-x'),x=alt.X('value:Q',title='Chi phí mô phỏng'),
        color=alt.Color('key:N',title=None,scale=alt.Scale(range=[navy,orange,teal])),
        tooltip=['policy:N','key:N',alt.Tooltip('value:Q',format=',.0f')])
    st.altair_chart(chart.properties(height=245), width='stretch')
    st.dataframe(sim[['policy','fill_rate','stockout_rate','lost','expired','mean_stock','cost']].style.format(
        {'fill_rate':'{:.2%}','stockout_rate':'{:.2%}','lost':'{:,.1f}','expired':'{:,.1f}',
         'mean_stock':'{:,.1f}','cost':'{:,.0f}'}),hide_index=True)
    st.caption('q90 và q95 lấy phân vị sai số tích lũy. q90_plus2 cộng thêm hai ngày nhu cầu trung bình. trailing20 cộng 20% dự trữ.')
with tab3:
    st.subheader('Sai số 14 ngày gần nhất')
    log = pd.read_csv(TABLES/('holdout_monitoring.csv' if final else 'monitoring.csv'), dtype={'Store':str}, parse_dates=['TargetDate'])
    scope = st.radio('Phạm vi', ['all',str(store)], horizontal=True, format_func=lambda x: 'Toàn mạng lưới' if x=='all' else f'Cửa hàng {x}')
    view = log[log.Store.eq(scope)]
    a,b,c = st.columns(3)
    a.metric('WAPE gần nhất', f'{view.WAPE_pct.iloc[-1]:.2f}%')
    b.metric('Số ngày cảnh báo', int(view.warning.sum()))
    c.metric('Số ngày cần điều tra', int(view.investigate.sum()))
    st.line_chart(view.set_index('TargetDate')[['WAPE_pct','threshold_pct']], color=[teal,orange])
    st.caption('Cảnh báo khi WAPE vượt 125% mức tham chiếu. Hai cửa sổ cách nhau 14 ngày cùng vượt ngưỡng sẽ kích hoạt kiểm tra trước khi huấn luyện lại.')
    st.subheader('Đối chiếu mô hình trên 1.260 điểm')
    st.dataframe(pd.read_csv(TABLES/('holdout_metrics.csv' if final else 'forecast_metrics.csv')).round(3), hide_index=True)
    if final:
        st.subheader('Kiểm tra quy mô trên validation · LightGBM')
        scale = pd.read_csv(TABLES/'round2_scale.csv')
        st.dataframe(scale.query('size == 1115 and segment != "original30"')[
            ['segment','n_stores','model','MAE','WAPE_pct']].round(2),hide_index=True)
        st.caption('gaps gồm 181 cửa hàng từng thiếu ngày. complete gồm 934 cửa hàng đủ lịch.')
if final:
    with tabs[3]:
        st.subheader('Vì sao CatBoost đưa ra dự báo này?')
        explanations = pd.DataFrame(service.explain(store,origin))
        if not explanations.empty:
            date = st.selectbox('Ngày mở cửa', explanations.date)
            row = explanations.set_index('date').loc[date]
            values = row.drop('base_value')
            st.write(f"Mức nền {row.base_value:,.0f} cộng đóng góp {values.sum():+,.0f} cho dự báo {row.sum():,.0f}.")
            top = values.loc[values.abs().nlargest(8).index].rename('value').rename_axis('feature').reset_index()
            st.altair_chart(alt.Chart(top).mark_bar().encode(y=alt.Y('feature:N',sort=None,title=None),
                x=alt.X('value:Q',title='Đóng góp vào doanh số dự báo'),
                color=alt.condition('datum.value >= 0',alt.value(teal),alt.value(orange)),
                tooltip=['feature',alt.Tooltip('value:Q',format=',.1f')]),width='stretch')
            st.caption('8 đóng góp SHAP lớn nhất theo trị tuyệt đối. weekday_promo là trung vị doanh số cùng thứ và khuyến mãi trong 12 tuần gần nhất. Giá trị SHAP không đo tác động nhân quả.')
    with tabs[4]:
        st.subheader('Thử nghiệm riêng trên validation · 30 cửa hàng')
        st.caption('Tỷ trọng hàng ngắn hạn tăng 10 điểm phần trăm vào ngày Promo. Hạn dùng giả định 8 ngày và 45 ngày. Bảng này độc lập với đơn đặt holdout.')
        share = st.select_slider('Tỷ trọng cơ sở (%)',options=[15,25,35],value=25)
        costs = pd.read_csv(TABLES/'round2_category_costs.csv')
        for cat, label in [('fresh','Hạn ngắn'),('shelf','Hạn dài')]:
            st.markdown(f'**{label}**')
            subset = costs[(costs.category==cat) & (costs.base_share==share/100)].sort_values('cost')
            st.dataframe(subset[['policy','fill_rate','lost','expired','cost']].style.format(
                {'fill_rate':'{:.2%}','lost':'{:,.1f}','expired':'{:,.1f}','cost':'{:,.0f}'}),hide_index=True)
