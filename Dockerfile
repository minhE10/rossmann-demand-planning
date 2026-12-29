FROM python:3.12-slim
WORKDIR /app
ENV ROSSMANN_FINAL=1 OMP_NUM_THREADS=2 PYTHONUNBUFFERED=1 HOME=/tmp
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY requirements-demo.txt .
RUN python -m pip install --no-cache-dir -r requirements-demo.txt
COPY dashboard.py .
COPY reports/tables/v4_*.csv ./reports/tables/
COPY reports/tables/r3_supply.csv reports/tables/r3_routing.csv reports/tables/r3_neural.csv ./reports/tables/
COPY src/*.py ./src/
COPY data/processed/catboost.cbm data/processed/holdout_inputs.parquet ./data/processed/
COPY reports/tables/holdout_*.csv reports/tables/round2_selection.json reports/tables/round2_category_costs.csv reports/tables/round2_scale.csv ./reports/tables/
USER 10001
EXPOSE 8080
CMD ["sh","-c","if [ \"$SERVICE\" = api ]; then exec python -m uvicorn src.final_api:app --host 0.0.0.0 --port ${PORT:-8080}; else exec python -m streamlit run dashboard.py --server.address=0.0.0.0 --server.port=${PORT:-8080} --server.headless=true --browser.gatherUsageStats=false; fi"]
