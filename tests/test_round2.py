import numpy as np
import pandas as pd
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest
from src.common import TABLES, TRAIN_END
from src.forecast import DAY, MATCH, panel, build_rows
from src.final_api import app, service


def test_gap_filter():
    frame = panel()
    frame = frame[frame.Store==69].copy()
    gap = TRAIN_END-84*DAY
    frame.loc[frame.Date==gap,['Sales','StateHoliday']] = np.nan
    g = build_rows(frame)
    assert not ((g.OriginDate-83*DAY<=gap)&(g.OriginDate+14*DAY>=gap)).any()
    assert g.OriginDate.eq(TRAIN_END).sum()==14


def test_scale_and_holdout():
    stores = pd.read_csv(TABLES/'round2_store_errors.csv')
    assert stores.Store.nunique()==1115 and stores.n.eq(42).all() and stores.gap.sum()==181
    preds = pd.read_csv(TABLES/'holdout_predictions.csv')
    assert preds.TargetDate.min()=='2015-06-20' and preds.TargetDate.max()=='2015-07-31'
    assert len(preds)==1260 and not preds.duplicated(['Store','TargetDate']).any()
    assert preds[preds.Open==0].upper.eq(0).all()
    assert np.isclose((preds.forecast-preds.Sales).abs().mean(),
                      pd.read_csv(TABLES/'holdout_metrics.csv').iloc[0].MAE)


def test_categories():
    cats = pd.read_csv(TABLES/'round2_categories.csv')
    weekly = pd.read_csv(TABLES/'round2_weekly.csv')
    keys = ['Store','OriginDate','TargetDate']
    totals = cats.groupby(keys)[['Sales','forecast']].sum()
    np.testing.assert_allclose(totals,weekly.set_index(keys).loc[totals.index,['Sales','forecast']])
    np.testing.assert_allclose(cats.units_sim*cats.avg_unit_price_sim,cats.forecast)
    assert cats.groupby(keys).category.nunique().eq(2).all()


def test_native_shap():
    local = pd.read_csv(TABLES/'round2_shap_local.csv')
    preds = pd.read_csv(TABLES/'round2_predictions.csv')
    keys=['Store','OriginDate','TargetDate']
    for model,g in local.groupby('model'):
        joined=g.merge(preds[keys+[model]],on=keys,validate='one_to_one')
        assert len(joined)==1038
        np.testing.assert_allclose(joined[['shap_'+c for c in MATCH]+['base_value']].sum(axis=1),
                                   joined[model],atol=.1)


def test_final_api():
    client=TestClient(app)
    assert 'Sales' not in service().inputs
    reviews=pd.read_csv(TABLES/'holdout_reviews.csv')
    for row in reviews[reviews.Store==69].itertuples():
        params=dict(store=row.Store, origin=str((pd.Timestamp(row.Date)-DAY).date()),policy=row.policy)
        out=client.get('/forecast',params=params).json()
        assert np.isclose(out['order'],row.order)
    assert client.get('/forecast',params=dict(params,days=0)).status_code==422
    assert client.get('/forecast',params=dict(params,origin='2015-05-08')).status_code==422
    exp=client.get('/explain',params=params).json()
    y={d['date']:d['sales'] for d in out['daily']}
    assert len(exp)>0
    for row in exp:
        date=row.pop('date')
        assert np.isclose(sum(row.values()),y[date])


def test_final_dashboard(monkeypatch):
    monkeypatch.setenv('ROSSMANN_FINAL','1')
    page=AppTest.from_file(str(TABLES.parents[1]/'dashboard.py'),default_timeout=90).run()
    assert not page.exception and len(page.tabs)==5
    page.select_slider[0].set_value(35).run()
    assert not page.exception
