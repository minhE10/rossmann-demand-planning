"""Inference and local explanations on the frozen holdout calendar."""
from functools import lru_cache
import json
import numpy as np
import pandas as pd
from catboost import CatBoostRegressor, Pool
from fastapi import FastAPI, HTTPException, Query
from .common import PROCESSED, TABLES
from .service import Replay


class FinalReplay(Replay):
    def __init__(self):
        self.config = json.loads((TABLES/'round2_selection.json').read_text())
        self.model = CatBoostRegressor()
        self.model.load_model(str(PROCESSED/'catboost.cbm'))
        self.inputs = pd.read_parquet(PROCESSED/'holdout_inputs.parquet')
        self.ratios = {int(d):{int(q):v for q,v in row.items()} for d,row in self.config['ratios'].items()}
        state = pd.read_csv(TABLES/'holdout_reviews.csv', parse_dates=['Date'],
                            usecols=['Store','Date','policy','mean28_units','stock','pending'])
        self.states = state.set_index(['Store','Date','policy'])
        self.config.update(stores=sorted(self.inputs.Store.unique().tolist()),
                           origins=sorted(self.inputs.OriginDate.dt.strftime('%Y-%m-%d').unique().tolist()),
                           policies=state.policy.unique().tolist())

    def explain(self,store,origin):
        self.run(store,origin)
        g = self.inputs[(self.inputs.Store==store) & (self.inputs.OriginDate==pd.Timestamp(origin))]
        g = g[g.Open.eq(1)].sort_values('Horizon')
        if g.empty:
            return []
        features = self.config['features']
        values = self.model.get_feature_importance(Pool(g[features]), type='ShapValues', thread_count=2)
        assert np.allclose(values.sum(axis=1),self.model.predict(g[features]))
        out = pd.DataFrame(values,columns=features+['base_value'])
        out.insert(0,'date',g.TargetDate.dt.strftime('%Y-%m-%d').to_list())
        return out.to_dict('records')


@lru_cache(maxsize=1)
def service():
    return FinalReplay()


app = FastAPI(title='Rossmann • Forecast and supply simulation',version='4.0')


@app.get('/planning')
def planning(origin:str,category:str,store:int|None=None,stock:float|None=Query(None,ge=0,le=1e9),
             pending:float|None=Query(None,ge=0,le=1e9)):
    """Simulated fresh or shelf orders. Omit store for a 30-store snapshot."""
    from .planning import category_plan,overview
    try:
        if store is None:
            if stock is not None or pending is not None:
                raise ValueError('Inventory overrides require one store.')
            return overview(origin,category)
        return category_plan(origin,category,store,stock,pending)
    except ValueError as e:
        raise HTTPException(422,str(e)) from e


@app.get('/scenarios')
def scenarios(category: str='fresh', probability: float=.15, fee: int=25):
    """Simulated 28-day check results. Selection is frozen from the previous window."""
    from .scenarios import scenario
    try:
        return scenario(category,probability,fee).to_dict('records')
    except ValueError as e:
        raise HTTPException(422,str(e)) from e


@app.get('/options')
def options():
    return {k:service().config[k] for k in ('model','policy','stores','origins','policies')}


@app.get('/forecast')
def forecast(store:int,origin:str,days:int=Query(14,ge=1,le=14),policy:str|None=None,
             lead:int|None=Query(None,ge=2,le=7),stock:float|None=Query(None,ge=0,le=1e9),
             pending:float|None=Query(None,ge=0,le=1e9),demand_factor:float=Query(1.,ge=0,le=3)):
    """Sales bands and simulated order. The order always uses lead time plus 7 days."""
    try:
        return service().run(store,origin,days,policy,stock,pending,lead,demand_factor)
    except ValueError as e:
        raise HTTPException(422,str(e)) from e


@app.get('/explain')
def explain(store:int,origin:str):
    """Additive TreeSHAP contributions for open days only."""
    try:
        return service().explain(store,origin)
    except ValueError as e:
        raise HTTPException(422,str(e)) from e
