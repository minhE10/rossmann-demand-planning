"""On-demand inference from point-in-time features for five historical origins."""
from functools import lru_cache
import json

import joblib
import numpy as np
import pandas as pd

from .common import PROCESSED, TABLES
from .forecast import VARIANTS
from .inventory import order_plan, POLICIES


class Replay:
    def __init__(self):
        self.config = json.loads((TABLES/'validation_plan.json').read_text(encoding='utf-8'))
        self.model = joblib.load(PROCESSED/'validation_model.joblib')
        self.inputs = pd.read_parquet(PROCESSED/'replay_inputs.parquet')
        self.ratios = {int(d): {int(q): v for q, v in values.items()}
                       for d, values in self.config['safety_ratios'].items()}
        # Load only information available at review, before sales for that day.
        ledger = pd.read_csv(TABLES/'inventory_ledger.csv', parse_dates=['Date'],
                             usecols=['Date','Store','policy','review','stock','pending','mean28_units'])
        self.states = ledger[ledger.review].set_index(['Store','Date','policy'])

    def run(self, store, origin, days=14, policy=None, stock=None, pending=None,
            lead=None, demand_factor=1.):
        policy = policy or self.config['policy']
        if not 1 <= days <= 14 or policy not in self.config.get('policies', POLICIES):
            raise ValueError('Choose 1–14 days and a supported policy.')
        if store not in self.config['stores'] or origin not in self.config['origins']:
            raise ValueError('Unknown store or origin. See /options.')
        g = self.inputs[(self.inputs.Store == store) &
                        (self.inputs.OriginDate == pd.Timestamp(origin))].sort_values('Horizon')
        state = self.states.loc[(store, pd.Timestamp(origin)+pd.Timedelta(days=1), policy)]
        lead = int(g.lead_time_days_sim.iloc[0]) if lead is None else lead
        stock = float(state.stock) if stock is None else stock
        pending = float(state.pending) if pending is None else pending
        if not np.isfinite([stock, pending, demand_factor]).all() or min(stock, pending, demand_factor) < 0:
            raise ValueError('Expected finite non-negative inputs.')
        name = self.config['model']
        features = self.config.get('features', VARIANTS.get(name))
        if features:
            y = np.maximum(0., self.model.predict(g[features]))*g.Open.to_numpy()
        else:
            y = g[name].to_numpy()
        band = np.array([self.config['radius'][str(i)] for i in g.Horizon])*g.Open.to_numpy()
        units = demand_factor*y/g.avg_unit_price_sim.to_numpy()
        order = order_plan(policy, units, float(state.mean28_units), lead, stock, pending, self.ratios)
        daily = pd.DataFrame(dict(date=g.TargetDate.dt.strftime('%Y-%m-%d'), sales=y,
                                  lower=np.maximum(0., y-band), upper=y+band, scenario_units=units))
        return dict(store=store, origin=origin, model=name, policy=policy, replay=True,
                    lead=lead, protection_days=lead+7, stock=stock, pending=pending,
                    demand_factor=demand_factor, **order, daily=daily.head(days).to_dict('records'))


@lru_cache(maxsize=1)
def get_service():
    return Replay()
