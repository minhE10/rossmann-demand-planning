"""Run after python -m src.validation."""
import numpy as np
import pandas as pd
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

from src.api import app
from src.common import TABLES, TRAIN_END, VAL_END
from src.forecast import panel, build_rows, MATCH, VARIANTS
from src.inventory import POLICIES
from src.validation import monitor
from src.service import get_service


def test_future_sales_do_not_change_features():
    frame = panel()
    assert frame.Date.max() == VAL_END
    frame = frame[frame.Store.eq(frame.Store.min())].copy()
    a = build_rows(frame)
    frame.loc[frame.Date > TRAIN_END, 'Sales'] += 999999
    b = build_rows(frame)
    cols = VARIANTS['GB_price']
    pd.testing.assert_frame_equal(a.loc[a.OriginDate <= TRAIN_END, cols],
                                  b.loc[b.OriginDate <= TRAIN_END, cols])
    origin = a[a.OriginDate.eq(TRAIN_END)]
    assert len(origin) == 14 and 'Sales' not in MATCH
    hist = frame[frame.Date <= TRAIN_END]
    for row in origin.itertuples():
        mask = (hist.Open == 1) & (hist.DayOfWeek == row.DayOfWeek) & (hist.Promo == row.Promo)
        expected = hist[mask & (hist.Date > TRAIN_END-pd.Timedelta(days=84))].Sales
        assert len(expected) == row.support
        if len(expected):
            assert expected.median() == row.weekday_promo


def test_evaluation():
    d = pd.read_csv(TABLES/'validation_predictions.csv')
    assert len(d) == 1260 and not d.duplicated(['Store','TargetDate']).any()
    assert (d.lower <= d.forecast).all() and (d.forecast <= d.upper).all()
    assert d[d.Open.eq(0)].upper.eq(0).all()
    metrics = pd.read_csv(TABLES/'forecast_metrics.csv')
    assert len(metrics) == 8
    assert np.isclose(metrics.MAE.min(), (d.forecast-d.Sales).abs().mean())
    assert (metrics.excluded_MAPE == d.Sales.eq(0).sum()).all()


def test_replay_orders_and_mass_balance():
    service = get_service()
    ledger = pd.read_csv(TABLES/'inventory_ledger.csv', parse_dates=['Date'])
    assert len(ledger) == 30*35*len(POLICIES)
    assert np.allclose(ledger.stock-ledger.demand+ledger.lost, ledger.end)
    assert (ledger[['end','lost','expired','order']] >= 0).all().all()
    assert (ledger[~ledger.review].order == 0).all()
    assert 'Sales' not in service.inputs
    for r in ledger[ledger.review & ledger.Store.eq(69)].itertuples():
        result = service.run(r.Store, str((r.Date-pd.Timedelta(days=1)).date()), policy=r.policy)
        assert np.isclose(r.order, result['order'])
    scenarios = pd.read_csv(TABLES/'inventory_scenarios.csv')
    assert len(scenarios) == 36 and scenarios.fill_rate.between(0,1).all()
    assert np.allclose(scenarios.cost, scenarios.holding_cost+scenarios.lost_cost+scenarios.waste_cost)


def test_api():
    client = TestClient(app)
    assert len(client.get('/options').json()['stores']) == 30
    params = dict(store=69, origin='2015-05-08')
    base = client.get('/forecast', params=params).json()
    short = client.get('/forecast', params=dict(params,days=3)).json()
    assert len(base['daily']) == 14 and short['daily'] == base['daily'][:3]
    assert short['order'] == base['order']
    assert client.get('/forecast', params=dict(params,stock=1e7)).json()['order'] == 0
    for key, value in [('origin','2015-06-19'), ('store',-1), ('lead',8), ('days',15),
                       ('policy','unknown'), ('pending',-1)]:
        assert client.get('/forecast', params={**params, key:value}).status_code == 422


def test_drift_injection():
    rows = pd.DataFrame(dict(Store=1, TargetDate=pd.date_range('2015-05-09', periods=42),
                             Sales=100., forecast=[100.]*14 + [50.]*28))
    out = monitor(rows, {'all':10., '1':10.})
    network = out[out.Store.eq('all')]
    assert not network.warning.iloc[0] and not network.investigate.iloc[:14].any()
    assert network.investigate.iloc[-1]


def test_dashboard():
    page = AppTest.from_file(str(TABLES.parents[1]/'dashboard.py'),default_timeout=60).run()
    assert not page.exception
    before = page.metric[3].value
    page.slider[1].set_value(20).run()
    assert not page.exception and page.metric[3].value != before
