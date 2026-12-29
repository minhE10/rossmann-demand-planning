"""Portable V4 release checks. No raw Kaggle files are required."""
from pathlib import Path
import numpy as np
import pandas as pd
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest
from src.final_api import app
from src.planning import read, sensitivity, overview

def test_category_plans():
    client=TestClient(app)
    params={'origin':'2015-06-19','store':69}
    y=client.get('/forecast',params=params).json()
    pairs=[client.get('/planning',params=dict(params,category=cat)).json() for cat in ['fresh','shelf']]
    for i,row in enumerate(y['daily']):
        assert np.isclose(sum(k['daily'][i]['forecast'] for k in pairs),row['sales'])
    for p in pairs:
        assert np.isclose(p['order'],max(0,p['expected']+p['buffer']-p['stock']-p['pending']))
    assert client.get('/planning',params=dict(params,category='fresh',stock=1e6)).json()['order']==0
    assert client.get('/planning',params=dict(params,category='x')).status_code==422
    assert client.get('/planning?origin=2015-06-19&category=shelf').json()['stores']==30
    assert client.get('/planning?origin=2015-06-19&category=shelf&stock=0').status_code==422

def test_accounting():
    d=read('lines')
    g=read('cards')
    assert len(g)==300 and len(d)==4200
    assert g.groupby('Store').segment.nunique().eq(1).all()
    assert np.allclose(d.groupby(['OriginDate','Store','TargetDate']).share_sim.sum(),1)
    assert np.allclose(d.forecast,d.units*d.avg_unit_price_sim)
    assert np.allclose(g.order,(g.expected+g.buffer-g.stock-g.pending).clip(lower=0))
    for (origin,cat),b in g.groupby(['OriginDate','category']):
        assert np.isclose(b.order.sum(),overview(origin,cat)['order'])
    assert (g.groupby('Store').share.first().sum()-1)**2<1e-12

def test_switch():
    a=sensitivity(3,5000).set_index('policy')
    switch=a.switch.iloc[0]
    equal=sensitivity(switch,5000).set_index('policy')
    assert np.isclose(equal.cost.q90,equal.cost.q95) and a.cost.q90 < a.cost.q95
    b=sensitivity(5,5000).set_index('policy')
    assert b.cost.q90>b.cost.q95
    assert np.isclose(a.roi.q90,(a.cost.trailing20-a.cost.q90-5000)/5000)

def test_investigation():
    assert set(read('incidents').Store)=={83,869,1088}
    assert read('drift').groupby('feature').size().eq(29).all()
    assert read('intervals').coverage.between(0,1).all()
    assert read('challenge').query("origin=='all'").n.eq(1260).all()

def test_new_pages(monkeypatch):
    monkeypatch.setenv('ROSSMANN_FINAL','1')
    script = Path(__file__).resolve().parents[1] / 'dashboard.py'
    page=AppTest.from_file(str(script),default_timeout=90).run()
    for view in ['Điều hành và nhóm hàng','Hòa vốn và ROI','Giám sát và cảnh báo']:
        page.sidebar.radio[0].set_value(view).run()
        assert not page.exception and len(page.metric)>=4
    page.select_slider[0].set_value('2015-07-03').run()
    assert not page.exception and page.metric[3].value=='0'
