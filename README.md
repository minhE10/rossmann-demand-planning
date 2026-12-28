# Rossmann • Forecast and supply demo V3

[Deploy to Render](https://render.com/deploy?repo=https%3A%2F%2Fgithub.com%2FminhE10%2Frossmann-demand-planning) · [Render deployment guide for private repositories](https://render.com/docs/deploy-to-render)

Grant the Render GitHub App access to this private repository. Review the dashboard and API services in the blueprint before deployment. The deployment link opens the setup flow. It is not a running application.

The demo replays five historical Friday origins, 19 June through 17 July 2015, for the original 30 stores. It contains the trained CatBoost model, frozen features and evaluation outputs. Inventory and category numbers are simulated. Derived tables contain observed Sales. Use the contents of ROSSMANN_DEMO_V3.zip in the private deployment repository. This bundle excludes the source data archive, training environment and credentials.

The sidebar also includes a Monte Carlo explorer and a retrospective model comparison. The explorer uses a separate March–April 2015 experiment. The API exposes the same 24 policies at /scenarios?category=fresh&probability=0.15&fee=25. Choices are fresh or shelf, 0, 0.15 or 0.35 for probability, and 0, 25 or 100 points per order. Selection is based on the previous 28-day window. The API returns results for the following 28 days.

## Run locally

From the extracted directory install dependencies once with `python -m pip install -r requirements-demo.txt`. In the original development workspace the extra packages were installed under .runtime/boost. To use that installation set `$env:PYTHONPATH=(Resolve-Path .runtime/boost).Path` in each PowerShell terminal instead.

Start the dashboard in the first terminal.

```powershell
$env:ROSSMANN_FINAL='1'
python -m streamlit run dashboard.py --server.address=127.0.0.1 --server.port=8502 --server.headless=true --browser.gatherUsageStats=false
```

Start the API separately in the second terminal.

```powershell
python -m uvicorn src.final_api:app --host 127.0.0.1 --port 8001
```

Visit [dashboard](http://127.0.0.1:8502), [API docs](http://127.0.0.1:8001/docs), [example forecast](http://127.0.0.1:8001/forecast?store=69&origin=2015-06-19&days=14) and [daily SHAP explanations](http://127.0.0.1:8001/explain?store=69&origin=2015-06-19). Use /options for supported stores, dates and policies. The two processes independently load the same model. Stop each with Ctrl+C.

## Container option

Build from the extracted demo directory with `docker build -t rossmann-demo .`. Run two containers from the same image. The dashboard is the default service. Set SERVICE=api to run FastAPI. PORT defaults to 8080. Probe /_stcore/health for Streamlit and /options for the API.

```powershell
docker run --rm -p 127.0.0.1:8502:8080 rossmann-demo
docker run --rm -p 127.0.0.1:8001:8080 -e SERVICE=api rossmann-demo
```

The Render blueprint in render.yaml specifies two Docker web services on the free plan. Keep the repository private. The public web apps are read-only and serve historical data. They do not accept credentials, write orders, or update the model. Do not add secrets to this bundle. Deployment status is recorded in the parent project.
