"""Paired Monte Carlo on simulated delivery delays, dynamic ordering and per-lot expiry."""
import numpy as np
import pandas as pd
from catboost import CatBoostRegressor
from .common import TRAIN_END, SEED, table
from .forecast import DAY, MATCH, build_rows, panel
from .categories import allocate, CATEGORIES

START = TRAIN_END-98*DAY   # first warm-up review at close of this date
FIT = START-70*DAY
DAYS = 84
PATHS = 200
POLICIES = [(r,q,0) for r in [1,2,4,7] for q in [80,90,95,99]]
POLICIES += [(r,90,extra) for r in [1,2,4,7] for extra in (1,2)]
BASE = POLICIES.index((7,90,0))


def predictions():
    data = panel()
    data = data[data.Date<=TRAIN_END]
    rows = build_rows(data,weekday=None)
    fit = rows[(rows.OriginDate<=FIT-14*DAY)&rows.Open.eq(1)]
    assert fit.TargetDate.max() <= FIT
    model = CatBoostRegressor(iterations=300,depth=7,learning_rate=.07,random_seed=SEED,
                              thread_count=3,allow_writing_files=False,verbose=False)
    model.fit(fit[MATCH],fit.Sales)
    g = rows[(rows.OriginDate>=FIT)&(rows.OriginDate<START+DAYS*DAY)].copy()
    g['forecast'] = np.maximum(0.,model.predict(g[MATCH]))*g.Open
    return data,g.sort_values(['OriginDate','Store','Horizon'])


def prepare(raw, rows, category):
    g = allocate(rows,category)
    data = allocate(raw,category)
    stores = data.Store.nunique()
    lead = data.groupby('Store').lead_time_days_sim.first().to_numpy(dtype=int)
    cal = g[g.OriginDate<=START-14*DAY]
    assert cal.TargetDate.max()<=START
    future = g[g.OriginDate>=START]
    def totals(frame,col):
        return (frame[col]/frame.avg_unit_price_sim).to_numpy().reshape(-1,stores,14).cumsum(2)
    pred = totals(cal,'forecast')
    errors = (totals(cal,'Sales')-pred)/np.maximum(pred,1.)
    ahead = totals(future,'forecast')
    assert ahead.shape==(DAYS,stores,14)
    demand = (data.Sales/data.avg_unit_price_sim).to_numpy().reshape(stores,-1).T
    begin = int((START-data.Date.min()).days)+1
    means = np.stack([demand[i-28:i].mean(0) for i in range(begin,begin+DAYS)])
    targets = []
    for period,q,extra in POLICIES:
        ratio = np.maximum(0,np.quantile(errors,q/100,axis=(0,1),method='higher'))
        expected = ahead[:,np.arange(stores),lead+period-1]
        targets.append(expected+ratio[lead+period-1]*np.maximum(expected,1)+extra*means)
    return np.array(targets),lead,demand[begin:begin+DAYS],demand[begin-28:begin].mean(0)*9


def simulate(inputs, life, probability, uniforms):
    targets,lead,demand,initial = inputs
    paths,stores = uniforms.shape[1:]
    shape = (len(POLICIES),paths,stores)
    assert targets.shape==(len(POLICIES),DAYS,stores) and uniforms.shape[0]==DAYS
    # For fixed shelf life, expired inventory is all receipts old enough minus retired units.
    stock = np.broadcast_to(initial,shape).copy()
    pending = np.zeros(shape)
    retired = np.zeros(shape)
    arrivals = np.zeros((10,*shape))
    received = np.zeros((life,*shape))
    received[0] = stock
    received_total = stock.copy()
    period = np.array([r for r,_,_ in POLICIES])[:,None,None]
    results = []
    for day in range(DAYS):
        before = stock+pending
        incoming = arrivals[day%10].copy()
        arrivals[day%10].fill(0.)
        stock += incoming
        pending -= incoming
        received_total += incoming
        if day >= life:
            expired = np.maximum(0,received[day%life]-retired)
            stock -= expired
            retired += expired
        else:
            expired = np.zeros_like(stock)
        received[day%life] = received_total
        qty = np.where(day%period==0,np.maximum(0,targets[:,day,None,:]-stock-pending),0.)
        delay = 2*(uniforms[day]<probability)
        due = (day+lead+delay)%10
        # Each store/path has the same delivery date across candidates for an order placed today.
        for slot in np.unique(due):
            arrivals[slot] += qty*(due==slot)
        pending += qty
        served = np.minimum(demand[day],np.maximum(0,stock))
        stock -= served
        retired += served
        assert np.max(np.abs(before+qty-stock-pending-expired-served)) < 1e-6
        assert min(stock.min(),pending.min()) > -1e-6
        if day in (28,56):
            lost, waste, holding, orders = np.zeros((4,len(POLICIES),paths))
        if day>=28:
            lost += (demand[day]-served).sum(2)
            waste += expired.sum(2)
            holding += stock.sum(2)
            orders += (qty>1e-6).sum(2)
        if day in (55,83):
            assert np.allclose(pending,arrivals.sum(0),atol=1e-6)
            results.append(dict(lost=lost,waste=waste,holding=holding,orders=orders,
                                fill=1-lost/demand[day-27:day+1].sum(),
                                end=stock.sum(2),pending=pending.sum(2)))
    return results


def compare(stages,category,probability):
    rows=[]
    for fee in [0,25,100]:
        for stage,stats in zip(['selection','check'],stages):
            cost = .02*stats['holding']+3*stats['lost']+stats['waste']+fee*stats['orders']
            if stage=='selection':
                eligible = np.quantile(stats['fill'],.05,axis=1)>=.95
                best = int(np.argmin(np.where(eligible,cost.mean(1),np.inf))) if eligible.any() else None
            for i,(period,q,extra) in enumerate(POLICIES):
                diff = cost[BASE]-cost[i]
                rows.append(dict(category=category,delay_probability=probability,order_fee=fee,
                    stage=stage,review=period,q=q,extra=extra,selected=(i==best),paths=cost.shape[1],
                    cost=cost[i].mean(),p95_cost=np.quantile(cost[i],.95),
                    p05_fill=np.quantile(stats['fill'][i],.05),saving=diff.mean(),
                    win_share=(diff>1e-6).mean(),**{k:v[i].mean() for k,v in stats.items()}))
    return rows


def run():
    data,rows = predictions()
    u = np.random.default_rng(SEED).random((DAYS,PATHS,data.Store.nunique()))
    results=[]
    for category,(_,life) in CATEGORIES.items():
        inputs = prepare(data,rows,category)
        for p in [0.,.15,.35]:
            outcomes = simulate(inputs,life,p,u)
            results.extend(compare(outcomes,category,p))
            print(category,p,flush=True)
    all_runs = table(pd.DataFrame(results),'r3_supply.csv')
    table(all_runs[all_runs.selected & all_runs.stage.eq('check')],'r3_selected.csv')


if __name__=='__main__':
    run()
