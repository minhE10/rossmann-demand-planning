import numpy as np
import pandas as pd
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest
from src.common import TABLES
from src.r3_routing import adaptive
from src.r3_supply import simulate, POLICIES, DAYS, BASE
from src.final_api import app


def test_adaptive_uses_completed_periods():
    g=pd.DataFrame(dict(Store=[1,1,1,2,2,2],OriginDate=[1,2,3]*2,Tree=10.,Median=25.,Sales=[25.,10.,0.,10.,10.,25.]))
    assert adaptive(g).tolist()==[10,25,10,10,10,10]
    g.loc[g.OriginDate==3,'Sales']=1e9
    assert adaptive(g).tolist()==[10,25,10,10,10,10]


def test_expiry_and_delivery():
    # A weekly order of seven units expires after two days. No sales means all lots expire.
    target=np.full((len(POLICIES),DAYS,1),7.)
    args=(target,np.array([2]),np.zeros((DAYS,1)),np.array([0.]))
    args[2][:]=.01
    result=simulate(args,2,0.,np.ones((DAYS,2,1)))[1]
    np.testing.assert_allclose(result['waste'][BASE],4*(7-.02))
    np.testing.assert_allclose(result['lost'][BASE],4*.05)
    np.testing.assert_allclose(result['orders'][BASE],4.)
    assert result['fill'][BASE,0]==result['fill'][BASE,1]


def test_policy_freeze():
    data=pd.read_csv(TABLES/'r3_supply.csv')
    assert len(data)==864 and data.fill.between(0,1).all()
    for _,g in data.groupby(['category','delay_probability','order_fee']):
        sel=g[g.stage.eq('selection')]
        eligible=sel[sel.p05_fill>=.95]
        assert np.isclose(eligible.cost.min(),sel[sel.selected].cost.item())
        assert len(g[g.selected])==2
        assert len(g[g.selected][['review','q','extra']].drop_duplicates())==1


def test_round3_api():
    client=TestClient(app)
    rows=client.get('/scenarios').json()
    assert len(rows)==24 and sum(r['selected'] for r in rows)==1
    assert client.get('/scenarios?probability=1.1').status_code==422
    assert client.get('/scenarios?category=invalid').status_code==422


def test_round3_ui(monkeypatch):
    monkeypatch.setenv('ROSSMANN_FINAL','1')
    page=AppTest.from_file(str(TABLES.parents[1]/'dashboard.py'),default_timeout=90).run()
    page.sidebar.radio[0].set_value('Rủi ro giao hàng').run()
    assert not page.exception and len(page.metric)==4
    page.selectbox[1].set_value(.35).run()
    assert not page.exception and len(page.warning)>0
    page.sidebar.radio[0].set_value('So sánh mô hình').run()
    assert not page.exception and len(page.dataframe)==2
