"""Build a minimal offline demo archive from an explicit allowlist."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
ENTRIES = ['Dockerfile','.dockerignore','DEMO.md','requirements-demo.txt','dashboard.py','src/scenarios.py','render.yaml',
           'reports/tables/r3_supply.csv','reports/tables/r3_routing.csv','reports/tables/r3_neural.csv',
           'data/processed/catboost.cbm','data/processed/holdout_inputs.parquet']
ENTRIES += ['src/'+f+'.py' for f in ('__init__','common','forecast','inventory','service','final_api')]
ENTRIES += ['reports/tables/'+f for f in (
    'holdout_inventory.csv','holdout_metrics.csv','holdout_monitoring.csv','holdout_reviews.csv',
    'holdout_predictions.csv','round2_category_costs.csv','round2_selection.json','round2_scale.csv')]


ENTRIES += ['src/planning.py','tests/test_round4.py','check_dashboard.py','check_deployment.py','ci/verify.yml']+['reports/tables/v4_'+k+'.csv' for k in
    ('history','lines','cards','costs','incidents','store','drift','challenge','intervals')]


def main():
    out = ROOT/'ROSSMANN_DEMO_V4.zip'
    with ZipFile(out,'w',ZIP_DEFLATED) as archive:
        for path in ENTRIES:
            archive.write(ROOT/path,path)
    with ZipFile(out) as archive:
        assert archive.testzip() is None and archive.namelist()==ENTRIES
    print(out.name, len(ENTRIES), out.stat().st_size)


if __name__=='__main__':
    main()
