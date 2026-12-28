"""Paired weekly inventory replays in equivalent units, inclusive of warm-up."""
from collections import deque
import numpy as np
import pandas as pd

from .forecast import TRAIN_END, DAY

POLICIES = ['trailing20', 'forecast20', 'q80', 'q90', 'q95', 'q90_plus2']
SCENARIOS = {'normal': {}, 'late': {'delay': 2}, 'surge': {'surge': .2},
             'short_life': {'life_factor': .7}, 'lost_cost_x2': {'penalty': 6.},
             'combined': {'delay': 2, 'surge': .2, 'life_factor': .7, 'penalty': 6.}}
SERVICE = .95


def order_plan(policy, forecast_units, mean, lead, inventory, pending, ratios):
    days = lead+7
    if not 2 <= lead <= 7 or len(forecast_units) < days or policy not in POLICIES:
        raise ValueError('Invalid lead time, horizon or policy')
    expected = mean*days if policy == 'trailing20' else sum(forecast_units[:days])
    if policy.endswith('20'):
        buffer = expected*.2
    else:
        quantile = int(policy.split('_')[0][1:])
        buffer = max(1., expected)*ratios[days][quantile]
        if policy == 'q90_plus2':
            buffer += 2*mean
    return dict(expected=expected, buffer=buffer,
                order=max(0., expected+buffer-inventory-pending))


def replay(frame, predictions, ratios, policy, delay=0, surge=0., life_factor=1., penalty=3.,
           origin=TRAIN_END):
    """Receive, expire, review before sales, serve FEFO. Late delivery is unannounced."""
    records = []
    start = origin+DAY
    reviews = {k: (g.forecast/g.avg_unit_price_sim).to_numpy()
               for k, g in predictions.sort_values('Horizon').groupby(['Store', 'OriginDate'])}
    for store, g in frame.groupby('Store'):
        lead = int(g.lead_time_days_sim.iloc[0])
        life = g.shelf_life_days_sim.iloc[0]
        life = max(1, round(life*life_factor)) if pd.notna(life) else 100000
        units = (g.Sales/g.avg_unit_price_sim).to_numpy()
        first = g.Date.searchsorted(start)
        # Twelve full weeks with the reference policy, identical for every candidate.
        history = deque(units[first-112:first-84], maxlen=28)
        lots = deque([(-84+life, float(g.initial_stock_units_sim.iloc[0]))])
        shipments = {}
        for i in range(-84, 35):
            carry = sum(q for _, q in lots)
            received = shipments.pop(i, 0.)
            if received:
                lots.append((i+life, received))
            expired = 0.
            while lots and lots[0][0] <= i:
                expired += lots.popleft()[1]
            stock = sum(q for _, q in lots)
            pending = sum(shipments.values())
            date = start+i*DAY
            plan = dict(expected=0., buffer=0., order=0.)
            if i % 7 == 0:
                forecast = reviews[store, date-DAY] if i >= 0 else [0.]*14
                plan = order_plan(policy if i >= 0 else 'trailing20', forecast,
                                  sum(history)/28, lead, stock, pending, ratios)
                plan['mean28_units'] = sum(history)/28
                arrival = i+lead+(delay if i >= 0 else 0)
                shipments[arrival] = shipments.get(arrival, 0.) + plan['order']
            demand = units[first+i]
            if i >= 0 and g.Promo.iloc[first+i] == 1:
                demand *= 1+surge
            history.append(demand)
            lost = demand
            while lots and lost > 0:
                expiry, qty = lots.popleft()
                used = min(lost, qty)
                lost -= used
                if qty > used:
                    lots.appendleft((expiry, qty-used))
            end = sum(q for _, q in lots)
            assert abs(carry+received-expired-(demand-lost)-end) < 1e-6
            assert abs(pending+plan['order']-sum(shipments.values())) < 1e-6
            if i >= 0:
                records.append(dict(Store=store, Date=date, review=i%7 == 0,
                                    demand=demand, lost=lost, expired=expired, received=received,
                                    stock=stock, pending=pending, end=end, lead=lead,
                                    holding_cost=.02*end, lost_cost=penalty*lost,
                                    waste_cost=expired, **plan))
    result = pd.DataFrame(records)
    result['cost'] = result.holding_cost+result.lost_cost+result.waste_cost
    return result


def summarize(g):
    last = g.groupby('Store').tail(1)
    return dict(fill_rate=1-g.lost.sum()/g.demand.sum(),
                stockout_rate=(g.lost > 1e-8).sum()/(g.demand > 0).sum(),
                lost=g.lost.sum(), expired=g.expired.sum(), mean_stock=g.end.mean(),
                final_stock=last.end.sum(), final_pending=(last.pending+last.order).sum(),
                holding_cost=g.holding_cost.sum(), lost_cost=g.lost_cost.sum(),
                waste_cost=g.waste_cost.sum(), cost=g.cost.sum())


def compare(frame, forecasts, ratios):
    records, daily = [], []
    for scenario, kwargs in SCENARIOS.items():
        for policy in POLICIES:
            result = replay(frame, forecasts, ratios, policy, **kwargs)
            records.append(dict(scenario=scenario, policy=policy, **summarize(result)))
            if scenario == 'normal':
                daily.append(result.assign(policy=policy))
    scores = pd.DataFrame(records)
    normal = scores[scores.scenario.eq('normal')]
    eligible = normal[normal.fill_rate >= SERVICE]
    best = (eligible.sort_values('cost') if len(eligible) else
            normal.sort_values(['fill_rate', 'cost'], ascending=[False, True])).iloc[0].policy
    return scores, pd.concat(daily, ignore_index=True), best
