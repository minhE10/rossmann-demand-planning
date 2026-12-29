"""Local API for the historical demonstration."""
from fastapi import FastAPI, HTTPException, Query
from .service import get_service, POLICIES

app = FastAPI(title='Rossmann | Forecast replay', version='1.0')


@app.get('/options')
def options():
    cfg = get_service().config
    return dict(stores=cfg['stores'], origins=cfg['origins'], policies=POLICIES,
                model=cfg['model'], default_policy=cfg['policy'])


@app.get('/forecast')
def forecast(store: int, origin: str, days: int = Query(14, ge=1, le=14),
             policy: str | None = None, stock: float | None = Query(None, ge=0, le=1e9),
             pending: float | None = Query(None, ge=0, le=1e9),
             lead: int | None = Query(None, ge=2, le=7),
             demand_factor: float = Query(1., ge=0, le=3)):
    """Replay at close of origin. Order uses lead+7 days even with shorter output."""
    try:
        return get_service().run(store, origin, days, policy, stock, pending, lead, demand_factor)
    except ValueError as e:
        raise HTTPException(422, str(e)) from e
