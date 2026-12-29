"""Transparent scenario context and causal inventory replay, not Rossmann ground truth."""
from datetime import date
import numpy as np
import pandas as pd
from .common import SEED, REPORTS, md_table


def promo2_active(frame):
    starts = []
    for row in frame.itertuples():
        if row.Promo2 == 1 and pd.notna(row.Promo2SinceYear) and pd.notna(row.Promo2SinceWeek):
            starts.append(pd.Timestamp(date.fromisocalendar(int(row.Promo2SinceYear), int(row.Promo2SinceWeek), 1)))
        else:
            starts.append(pd.NaT)
    start = pd.Series(starts, index=frame.index, dtype='datetime64[ns]')
    month = frame.Date.dt.strftime('%b').replace({'Sep': 'Sept'})
    valid_month = pd.Series([pd.notna(interval) and token in str(interval).split(',')
                             for interval, token in zip(frame.PromoInterval, month)], index=frame.index)
    return (frame.Promo2.eq(1) & frame.Date.ge(start) & valid_month).astype('int8')


def generate(panel):
    result = []
    for store, source in panel.groupby('Store', sort=True):
        g = source.sort_values('Date').copy().reset_index(drop=True)
        rng = np.random.default_rng(np.random.SeedSequence([SEED, int(store)]))
        base_price = float(rng.uniform(10, 25))
        lead_time = int(rng.integers(2, 8))
        perishable = int(rng.random() < .35)
        shelf_life = int(rng.integers(14, 31)) if perishable else None
        sensitivity = float(rng.uniform(0, .3))
        initial = float(rng.integers(1500, 2501))
        day = g.Date.dt.dayofyear.to_numpy()
        noise = rng.normal(0, 2, len(g))
        g['base_unit_price_sim'] = base_price
        g['Promo2Active'] = promo2_active(g)
        promotion = g.Promo.eq(1) | g.Promo2Active.eq(1)
        # Fixed advertised price scenarios, known through the assumed promotion calendar.
        g['discount_depth_sim'] = np.where(promotion, .10 + .02 * (int(store) % 6), 0.0)
        g['avg_unit_price_sim'] = base_price * (1 + .02 * np.sin(2 * np.pi * day / 365.25)) * (1 - g.discount_depth_sim)
        g['lead_time_days_sim'] = lead_time
        g['initial_stock_units_sim'] = initial
        g['perishable_flag_sim'] = perishable
        g['shelf_life_days_sim'] = float(shelf_life) if shelf_life else np.nan
        g['weather_sensitivity_sim'] = sensitivity
        g['temperature_sim'] = 10 + 10 * np.cos(2 * np.pi * (day - 200) / 365.25) + noise
        g['demand_units_proxy'] = g.Sales / g.avg_unit_price_sim
        # Inventory: initial stock is an explicit independent assumption, not future demand.
        first = g.Date.iloc[0]
        lots = [{'qty': initial, 'expires': first + pd.Timedelta(days=shelf_life) if shelf_life else None}]
        pending = []
        known_demand = []
        previous_end = initial
        states = []
        for step, row in enumerate(g.itertuples()):
            today = row.Date
            received = sum(p['qty'] for p in pending if p['arrival'] == today)
            for shipment in pending:
                if shipment['arrival'] == today:
                    lots.append({'qty': shipment['qty'],
                                 'expires': today + pd.Timedelta(days=shelf_life) if shelf_life else None})
            pending = [p for p in pending if p['arrival'] > today]
            waste = sum(lot['qty'] for lot in lots if lot['expires'] is not None and lot['expires'] <= today)
            lots = [lot for lot in lots if lot['expires'] is None or lot['expires'] > today]
            begin = sum(lot['qty'] for lot in lots)
            expected = float(np.mean(known_demand[-28:])) if known_demand else 100.0
            on_order_before = sum(p['qty'] for p in pending)
            review = step % 7 == 0
            target = expected * (lead_time + 7) * 1.2
            order = max(0.0, target - begin - on_order_before) if review else 0.0
            if order > 0:
                pending.append({'arrival': today + pd.Timedelta(days=lead_time), 'qty': order})
            demand = row.demand_units_proxy
            if pd.notna(demand):
                served = min(float(demand), begin)
                lost = max(float(demand) - begin, 0.0)
                remaining = served
                # FEFO: lots are received chronologically with fixed shelf life per store.
                for lot in lots:
                    used = min(lot['qty'], remaining)
                    lot['qty'] -= used
                    remaining -= used
                    if remaining <= 1e-10:
                        break
                lots = [lot for lot in lots if lot['qty'] > 1e-10]
                known_demand.append(float(demand))
                end = sum(lot['qty'] for lot in lots)
            else:
                served, lost, end = np.nan, np.nan, begin
            states.append({'stock_carry_units_sim': previous_end,
                           'received_units_sim': received, 'expired_units_sim': waste,
                           'stock_on_hand_units_sim': begin, 'stock_end_units_sim': end,
                           'on_order_units_sim': sum(p['qty'] for p in pending),
                           'order_qty_units_sim': order, 'served_units_sim': served,
                           'lost_sales_units_sim': lost,
                           'stockout_flag_sim': int(lost > 1e-8) if pd.notna(lost) else np.nan,
                           'review_day_sim': int(review),
                           'expected_daily_units_sim': expected})
            previous_end = end
        g = pd.concat([g, pd.DataFrame(states)], axis=1)
        result.append(g)
    return pd.concat(result, ignore_index=True)


SYNTHETIC_DICTIONARY = [
    ('base_unit_price_sim', 'float64', 'tiền/đơn vị tương đương', '[10,25]', 'Uniform(10,25) cấp Store; seed theo Store; không dùng Sales', 'Scenario constant; known'),
    ('discount_depth_sim', 'float64', 'tỷ lệ', '{0,0.10,0.12,...,0.20}', 'Nếu Promo hoặc Promo2Active: 0.10+0.02*(Store mod 6); ngoài ra 0', 'Known only if future promotion calendar is known'),
    ('avg_unit_price_sim', 'float64', 'tiền/đơn vị tương đương', '>0; khoảng [7.84,25.5]', 'base_price*(1+0.02*sin(2*pi*day_of_year/365.25))*(1-discount)', 'Advertised price scenario; known'),
    ('lead_time_days_sim', 'int64', 'ngày lịch', '{2,...,7}', 'Uniform integer theo Store, cố định cho scenario; không giả vờ là lead time thực', 'Scenario known at order'),
    ('initial_stock_units_sim', 'float64', 'đơn vị tương đương', '[1500,2500]', 'Uniform integer theo Store, độc lập Sales; bắt đầu ngày đầu panel', 'Scenario initialization'),
    ('perishable_flag_sim', 'int64', 'boolean', '{0,1}', 'Bernoulli(0.35) cấp Store/pool hàng tương đương', 'Scenario constant'),
    ('shelf_life_days_sim', 'float64', 'ngày', '{14,...,30} hoặc NaN', 'Uniform integer nếu perishable=1; NaN nghĩa không áp dụng nếu =0', 'Scenario constant; not product-specific real shelf life'),
    ('weather_sensitivity_sim', 'float64', 'hệ số', '[0,0.3]', 'Uniform(0,0.3) cấp Store, không ước lượng từ thời tiết thực', 'Scenario only; excluded from predictors'),
    ('temperature_sim', 'float64', '°C', 'Real; noise không chặn', '10+10*cos(2*pi*(day_of_year-200)/365.25)+Normal(0,2)', 'Not known future weather; excluded from predictors'),
    ('demand_units_proxy', 'float64', 'đơn vị tương đương', '>=0 hoặc NaN', 'Sales/avg_unit_price_sim; không làm tròn để tránh sai lệch quy đổi', 'Observed after day; excluded from predictors'),
    ('stock_carry_units_sim', 'float64', 'đơn vị tương đương', '>=0', 'Tồn cuối ngày trước; ngày đầu dùng initial stock', 'Inventory state'),
    ('received_units_sim', 'float64', 'đơn vị tương đương', '>=0', 'Đơn đã đặt đến hạn nhận, lead time tính theo ngày lịch', 'Inventory arrival'),
    ('expired_units_sim', 'float64', 'đơn vị tương đương', '>=0', 'Hủy lô có expiry <= ngày hiện tại trước phục vụ; theo dõi FEFO', 'Simulated spoilage'),
    ('stock_on_hand_units_sim', 'float64', 'đơn vị tương đương', '>=0', 'Carry+received-expired; tồn đầu ngày sau cập nhật hàng về/hủy', 'Inventory state; excluded from Sales predictors'),
    ('stock_end_units_sim', 'float64', 'đơn vị tương đương', '>=0', 'Stock on hand-served; cân bằng tồn kho từng ngày', 'End of day; excluded from predictors'),
    ('on_order_units_sim', 'float64', 'đơn vị tương đương', '>=0', 'Tổng đơn chưa nhận, có gồm đơn đặt đầu ngày hiện tại', 'Inventory position'),
    ('order_qty_units_sim', 'float64', 'đơn vị tương đương', '>=0', 'Review mỗi 7 ngày: max(0,1.2*trailing_mean*(lead+7)-stock-on_order_before)', 'Uses only prior observed demand; not optimized model recommendation'),
    ('served_units_sim', 'float64', 'đơn vị tương đương', '>=0 hoặc NaN', 'min(demand proxy, stock on hand); FEFO', 'Simulated outcome; excluded from predictors'),
    ('lost_sales_units_sim', 'float64', 'đơn vị tương đương', '>=0 hoặc NaN', 'max(demand proxy-stock on hand,0); proxy treated as scenario demand', 'Simulated outcome; not real Rossmann lost demand'),
    ('stockout_flag_sim', 'float64', 'boolean', '{0,1} hoặc NaN', '1 nếu lost_sales_units_sim > 1e-8', 'Simulated label; excluded from predictors'),
    ('review_day_sim', 'int64', 'boolean', '{0,1}', 'Số ngày từ đầu panel mod 7 = 0', 'Scenario calendar'),
    ('expected_daily_units_sim', 'float64', 'đơn vị tương đương/ngày', '>=0', 'Mean tối đa 28 demand proxy đã quan sát trước ngày hiện tại; fallback 100', 'Prior history only'),
]


def write_dictionary(feature_names):
    raw = [
        ('Store', 'integer', 'ID', 'Khóa cửa hàng; không mang ý nghĩa thứ tự'),
        ('Date', 'datetime', 'ngày', 'Ngày quan sát; khóa ghép Store-Date'),
        ('Sales', 'numeric', 'đơn vị tiền tệ dataset', 'Doanh số thực; target chính; không phải units'),
        ('Customers', 'integer', 'người/ngày', 'Khách thực; cùng ngày không có sẵn lúc dự báo'),
        ('Open', '0/1', 'boolean', 'Đóng/mở cửa; test có imputation indicator'),
        ('Promo', '0/1', 'boolean', 'Khuyến mãi gốc, không thay bằng synthetic'),
        ('StateHoliday', 'string', 'category', '0=none, a=public, b=Easter, c=Christmas'),
        ('SchoolHoliday', '0/1', 'boolean', 'Ngày nghỉ trường học'),
        ('StoreType', 'string', 'category', 'Loại cửa hàng a/b/c/d'),
        ('Assortment', 'string', 'category', 'Mức đa dạng a/b/c, không phải category sản phẩm'),
        ('CompetitionDistance', 'numeric', 'mét', 'Khoảng cách đối thủ, impute cùng indicator'),
        ('CompetitionOpenSinceMonth/Year', 'numeric nullable', 'tháng/năm', 'Ngày mở đối thủ chưa biết thì giữ null'),
        ('Promo2', '0/1', 'boolean', 'Có tham gia chương trình khuyến mãi dài hạn'),
        ('Promo2SinceWeek/Year', 'numeric nullable', 'tuần ISO/năm', 'Mốc bắt đầu; không áp dụng khi Promo2=0'),
        ('PromoInterval', 'string nullable', 'danh sách tháng', 'Lịch recurring Promo2'),
    ]
    cleaning = [
        ('IsObserved/TargetAvailable', 'boolean', '0/1', 'Dòng được quan sát/có nhãn; ngày calendar thêm không có nhãn'),
        ('DayOfWeekOriginal/DayOfWeek', 'integer', '1–7', 'Giữ weekday gốc và weekday tính lại từ Date'),
        ('CompetitionDistanceMissing/CompetitionOpeningUnknown', 'boolean', '0/1', 'Unknown flags; missing date không đồng nghĩa không có đối thủ'),
        ('Promo2NotApplicable/Promo2ScheduleUnknown', 'boolean', '0/1', 'Phân biệt không áp dụng với chưa biết'),
        ('OpenZeroSalesWarning/ClosedPositiveSalesWarning', 'boolean', '0/1', 'Cờ dựa trên Sales hiện tại; cấm predictor'),
        ('OpenImputed/OpenImputationSource/OpenImputationConfidence', 'boolean/string/float', '0/1, text, [0.5,1]', 'Audit impute test Open; confidence là tỷ lệ mode lịch sử'),
    ]
    engineered = [
        ('Promo2Active', 'int8', '0/1', 'Promo2=1, Date>=start ISO week và tháng thuộc PromoInterval'),
        ('CompetitionOpenMonths', 'float', 'tháng', 'max(0, chênh lệch tháng giữa TargetDate và ngày mở); unknown=NaN'),
        ('CompetitionIsOpen', 'int', '0/1', 'Đối thủ đã mở tại ngày target; unknown có indicator riêng'),
        ('Promo2ElapsedWeeks', 'float', 'tuần', 'max(0, (TargetDate-start)/7); không tham gia=0, unknown=NaN'),
        ('OriginDate/TargetDate/Horizon', 'datetime/datetime/int', 'ngày/ngày/1–14', 'Origin là cuối ngày đã biết Sales; target luôn sau origin'),
        ('history_last/history_lag_7/history_lag_14/history_lag_28', 'float', 'doanh số', 'Sales tại origin, origin-7/-14/-28; không lấy Sales target làm feature'),
        ('history_mean_7/history_mean_28/history_std_28', 'float', 'doanh số', 'Rolling lịch sử đến hết origin, gồm origin; cần đủ 7/28 ngày'),
        ('Month/DayOfMonth/WeekOfYear/Year/IsWeekend', 'integer', 'calendar', 'Calendar tại TargetDate'),
        ('WeekdaySin/WeekdayCos/MonthSin/MonthCos', 'float', '[-1,1]', 'Cyclic encoding weekday/month của TargetDate'),
        ('SalesLog1p', 'float', 'log(1+Sales)', 'Target thay thế; không phải predictor; đảo bằng expm1'),
        ('Encoded features', 'float32', 'scaled/one-hot', 'Numeric: median train + standard scaling; category: one-hot train, unknown ignored'),
    ]
    syn = pd.DataFrame(SYNTHETIC_DICTIONARY, columns=['column', 'dtype', 'unit', 'valid_range', 'generation_logic', 'availability'])
    content = '''# Data dictionary và giả định mô phỏng

Tất cả trường `_sim` là synthetic có seed **20261008** và RNG riêng theo Store. Chúng không phải dữ liệu chuỗi cung ứng thực của Rossmann. Giá dùng đơn vị tiền tệ nguyên gốc chưa xác nhận; không tự gán EUR/VND. Đơn vị tương đương là proxy cho một pool hàng giả định, không phải sản phẩm/SKU thực.

## Dữ liệu Rossmann gốc

''' + md_table(pd.DataFrame(raw, columns=['column', 'dtype', 'unit', 'meaning'])) + '''

Nguồn định nghĩa: [Kaggle Rossmann](https://www.kaggle.com/c/rossmann-store-sales/data).

## Cờ làm sạch

''' + md_table(pd.DataFrame(cleaning, columns=['column', 'dtype', 'unit/range', 'logic'])) + '''

## Các trường synthetic — đầy đủ

''' + md_table(syn, limit=100) + '''

Mùa vụ giá là giả định có thể biết trước; temperature_sim có noise không được coi là dự báo thời tiết. Hệ số weather_sensitivity_sim chỉ là context kịch bản và chưa dùng để sửa Sales thật. Không đánh giá mối liên hệ synthetic-weather với Sales như hiệu ứng thời tiết thực.

Inventory dùng review 7 ngày, lead time cố định 2–7 ngày, buffer 20% minh họa. Đây là quy tắc baseline để sinh trạng thái, chưa phải safety stock từ prediction intervals hay tối ưu service level. Khởi tạo stock độc lập Sales tương lai; expected demand dùng tối đa 28 ngày quá khứ. Missing demand giữ outcome null và không đưa vào trung bình. Expiry tính theo ngày lịch và FEFO theo lô. Historical Rossmann Sales không bị giảm khi scenario stockout.

## Trường biến đổi và model input

''' + md_table(pd.DataFrame(engineered, columns=['column', 'dtype', 'unit/range', 'logic'])) + '''

Schema từng cột đầu ra và lineage: `reports/tables/transformation_schema.csv`. Predictor allowlist và encoded names: `reports/tables/feature_manifest.json`. One-hot encoded Store/StoreType/Assortment/StateHoliday không có ý nghĩa ordinal. Không encode Customers hay stockout/outcome cùng ngày.

## Giới hạn và kiểm tra

- Chưa biết nhu cầu bị mất của Rossmann; Sales/price chỉ là lượng bán tương đương, được dùng làm demand giả định trong scenario.
- Không dùng KPI tồn kho giả lập làm bằng chứng hiệu quả thực tế tại Rossmann.
- Mọi mức giá, discount, lead time, initial stock, perishability và buffer phải được nhóm giải thích, hiệu chỉnh và kiểm tra sensitivity khi phát triển phần inventory.
'''
    (REPORTS / 'DATA_DICTIONARY.md').write_text(content, encoding='utf-8')
    syn.to_csv(REPORTS / 'tables' / 'synthetic_data_dictionary.csv', index=False, encoding='utf-8-sig')
