"""Run all four tasks, build executed notebooks and export printable HTML documents.

Usage: python run_assignment.py
       python run_assignment.py --code-only
       python run_assignment.py --export-only
"""
from pathlib import Path
import argparse
import base64
import hashlib
import importlib.metadata
import json
import os
import re
import sys

import nbformat
from nbclient import NotebookClient
import mistune

from src.common import ROOT, REPORTS, TABLES, setup, save_json

TASKS = [
    {'slug': '01_eda', 'module': 'eda', 'title': 'Exploratory Data Analysis',
     'report': '01_EDA.md',
     'intro': 'Explore trends, weekly seasonality, promotions, and store differences using data through 8 May 2015. Sales measures turnover.',
     'tables': ['eda_descriptive_statistics.csv', 'eda_weekday.csv', 'eda_promotion.csv',
                'eda_store_types.csv', 'eda_holidays.csv', 'eda_anomaly_candidates.csv'],
     'figures': ['01_trend.png', '01_distribution.png', '01_weekday_promo.png',
                 '01_stores_months.png', '01_stl.png', '01_acf.png'],
     'notes': 'Promotion differences are associations. Flag outliers for review; interpret weekly STL and raw ACF alongside closures and trends.'},
    {'slug': '02_data_quality', 'module': 'data_quality', 'title': 'Data Quality Assessment',
     'report': '02_DATA_QUALITY.md',
     'intro': 'Check missing values, duplicates, schema validity, joins, and date coverage across train, store, and test files.',
     'tables': ['quality_file_profiles.csv', 'quality_column_profiles.csv', 'quality_checks.csv',
                'quality_missing_date_intervals.csv', 'quality_promo2_missing_context.csv'],
     'figures': ['02_date_coverage.png'],
     'notes': 'Separate missing dates, unknown values, and non-applicable fields. Open-day zeros do not confirm stockouts. Kaggle test has no Sales labels.'},
    {'slug': '03_data_cleaning', 'module': 'data_cleaning', 'title': 'Data Cleaning',
     'report': '03_DATA_CLEANING.md',
     'intro': 'Standardize fields, impute with audit flags, and preserve observed Sales. Build a daily panel for 30 stores.',
     'tables': ['cleaning_before_after.csv', 'cleaning_open_imputation.csv', 'selected_stores.csv'],
     'figures': [],
     'notes': 'Retain closed days and outliers. Keep unknown event dates null. Fit imputation rules on training data.'},
    {'slug': '04_data_transformation', 'module': 'data_transformation', 'title': 'Data Transformation',
     'report': '04_DATA_TRANSFORMATION.md',
     'intro': 'Generate seeded supply-chain context and features for 14-day forecasts. History ends at OriginDate; preprocessing fits training data only.',
     'tables': ['transformation_splits.csv', 'validation_checks.csv', 'synthetic_data_dictionary.csv',
                'transformation_schema.csv', 'synthetic_descriptive_statistics.csv',
                'synthetic_lead_time_distribution.csv'],
     'figures': ['04_synthetic_context.png', '04_inventory_scenario.png'],
     'notes': 'Use the feature-manifest allowlist and exclude same-day outcomes. Inventory is simulated; future opening, promotion, and price schedules are assumed known.'},
]


def notebook(task):
    nb = nbformat.v4.new_notebook()
    nb.metadata = {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'},
                   'language_info': {'name': 'python'}}
    cells = [nbformat.v4.new_markdown_cell(f"# {task['title']}\n\n{task['intro']}\n\nSource: `src/{task['module']}.py` · Report: `reports/{task['report']}`"),
             nbformat.v4.new_code_cell('''from pathlib import Path
import sys
import json
import pandas as pd
from IPython.display import display, Image, Markdown

ROOT = next((p for p in [Path.cwd(), *Path.cwd().parents] if (p / "src" / "common.py").is_file()), None)
if ROOT is None:
    raise RuntimeError("Open this notebook inside the project directory")
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
print("Project:", "Rossmann")
'''),
             nbformat.v4.new_markdown_cell('## Run\n\nRun the task and save tables, figures, and reports.'),
             nbformat.v4.new_code_cell(f"from src.{task['module']} import run\nsummary = run()\ndisplay(pd.Series(summary, name='Result'))")]
    cells.append(nbformat.v4.new_markdown_cell('## Results\n\nPreview saved outputs; CSV files contain full tables.'))
    for name in task['tables']:
        cells.append(nbformat.v4.new_code_cell(f"display(Markdown('**{name}**'))\nresult = pd.read_csv(ROOT / 'reports' / 'tables' / '{name}')\nprint('Rows:', len(result))\ndisplay(result.head(15))"))
    if task['slug'] == '03_data_cleaning':
        cells.append(nbformat.v4.new_code_cell("clean = pd.read_parquet(ROOT / 'data' / 'processed' / 'prototype_clean.parquet')\nprint('Prototype shape:', clean.shape)\ndisplay(clean[['Store','Date','Sales','Open','Promo','CompetitionDistance','CompetitionDistanceMissing']].head(10))"))
    if task['slug'] == '04_data_transformation':
        cells.append(nbformat.v4.new_code_cell("direct = pd.read_parquet(ROOT / 'data' / 'processed' / 'direct_features.parquet')\ndisplay(direct[['Store','OriginDate','TargetDate','Horizon','history_last','history_lag_7','Sales','Split']].head(15))\nmanifest = json.loads((ROOT / 'reports' / 'tables' / 'feature_manifest.json').read_text(encoding='utf-8'))\nprint('Encoded predictors:', len(manifest['encoded_feature_names']))\nprint('Predictor allowlist:', manifest['numeric'] + manifest['categorical'])"))
    for figure in task['figures']:
        cells.append(nbformat.v4.new_code_cell(f"display(Image(filename=str(ROOT / 'reports' / 'figures' / '{figure}')))"))
    cells.extend([nbformat.v4.new_markdown_cell('## Notes\n\n' + task['notes']),
                  nbformat.v4.new_code_cell(f"print('Full document:', 'reports/{task['report']}')\nprint((ROOT / 'reports' / '{task['report']}').read_text(encoding='utf-8'))")])
    nb.cells = cells
    return nb


def export_documents():
    parser = mistune.create_markdown(plugins=['table'])
    documents = [task['report'] for task in TASKS] + ['DATA_DICTIONARY.md', 'ASSIGNMENT_SUMMARY.md']
    css = '''body{font-family:Segoe UI,Arial,sans-serif;max-width:1100px;margin:35px auto;padding:0 24px;line-height:1.6;color:#15293b}h1,h2{color:#184f70}table{border-collapse:collapse;width:100%;font-size:13px}th,td{border:1px solid #cbd5e1;padding:7px;text-align:left}th{background:#edf4f8}img{max-width:100%}pre{background:#f1f5f9;padding:12px;overflow:auto}code{font-family:Consolas,monospace;font-size:.9em}@media print{body{max-width:none;margin:0}h2{break-after:avoid}img,tr{break-inside:avoid}}'''
    for name in documents:
        path = REPORTS / name
        if not path.exists():
            continue
        body = parser(path.read_text(encoding='utf-8'))
        def embed(match):
            source = match.group(1)
            local = (REPORTS / source).resolve()
            if local.is_file() and local.suffix == '.png' and local.is_relative_to(REPORTS):
                return 'src="data:image/png;base64,' + base64.b64encode(local.read_bytes()).decode() + '"'
            return match.group(0)
        body = re.sub(r'src="([^"]+)"', embed, body)
        language = 'en' if name in [task['report'] for task in TASKS] else 'vi'
        html = f'<!doctype html><html lang="{language}"><head><meta charset="utf-8"><title>{path.stem}</title><style>{css}</style></head><body>{body}</body></html>'
        path.with_suffix('.html').write_text(html, encoding='utf-8')


def summary_document():
    versions = {name: importlib.metadata.version(name) for name in
                ['pandas', 'numpy', 'matplotlib', 'statsmodels', 'scikit-learn',
                 'pyarrow', 'nbformat', 'nbclient', 'ipykernel', 'joblib', 'mistune']}
    save_json({'python': sys.version, 'library_versions': versions,
               'seed': 20261008, 'client_date': '2026-10-08',
               'source_sha256': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                                 for p in sorted((ROOT / 'src').glob('*.py'))}},
              TABLES / 'environment.json')
    summaries = {name: json.loads((TABLES / f'{name}_summary.json').read_text(encoding='utf-8'))
                 for name in ['eda', 'quality', 'cleaning', 'transformation']}
    q, c, t = summaries['quality'], summaries['cleaning'], summaries['transformation']
    text = f'''# Bài tập Capstone — EDA, Data Quality, Cleaning và Transformation

Ngày: 08/10/2026. Nguồn yêu cầu: ảnh bài tập và PDF Retail Demand Forecasting for Inventory Optimization.

## Phạm vi đã thực hiện

Đã thực hiện đủ 4 task, có code, notebook được chạy và tài liệu cho từng task. Dữ liệu raw Rossmann được giữ nguyên; full train/test được kiểm tra và làm sạch; prototype 30 cửa hàng dùng cho synthetic và feature engineering. Forecast horizon 14 ngày, target Sales cấp store–day. Chưa huấn luyện forecasting model, deployment hay monitoring vì chưa thuộc bài tập hiện tại.

| Task | Notebook | Code | Tài liệu |
|---|---|---|---|
| EDA | `notebooks/01_eda.ipynb` | `src/eda.py` | [01_EDA.md](01_EDA.md) / HTML |
| Quality | `notebooks/02_data_quality.ipynb` | `src/data_quality.py` | [02_DATA_QUALITY.md](02_DATA_QUALITY.md) / HTML |
| Cleaning | `notebooks/03_data_cleaning.ipynb` | `src/data_cleaning.py` | [03_DATA_CLEANING.md](03_DATA_CLEANING.md) / HTML |
| Transformation | `notebooks/04_data_transformation.ipynb` | `src/data_transformation.py` + `src/synthetic.py` | [04_DATA_TRANSFORMATION.md](04_DATA_TRANSFORMATION.md) / HTML |

## Kết quả quan trọng

- Raw train: {q['train_rows']:,} dòng, {q['stores']} cửa hàng; duplicate khóa: {q['train_duplicate_keys']}.
- Có {q['missing_store_date_pairs']:,} ngày–cửa hàng chưa quan sát ở {q['stores_with_missing_dates']} cửa hàng; không gán nhãn zero cho ngày thiếu.
- Giữ {q['zero_sales_closed']:,} ngày đóng cửa có Sales=0; gắn warning cho {q['zero_sales_open']} ngày mở cửa nhưng Sales=0.
- Impute {c['distance_imputed_stores']} khoảng cách đối thủ và {c['test_open_imputed']} Open test bằng reference train, kèm indicator/audit.
- Giữ nguyên toàn bộ Sales thực. Prototype {c['prototype_rows']:,} dòng; không có ngày thiếu trong mẫu đã chọn.
- Sinh 21 cột synthetic `_sim` cùng demand proxy có dictionary đầy đủ; price, discount, lead time, stock, shelf life và weather đều gắn nhãn giả lập.
- Tạo {t['direct_supervised_rows']:,} dòng supervision trực tiếp 14 ngày và {t['encoded_features']} predictor encoded; preprocessing chỉ fit train.
- {t['checks_passed']}/{t['checks_total']} audit checks đạt, gồm bảo toàn nhãn, cân bằng tồn kho, chronological splits, ngày nguồn của lag, future perturbation, prefix invariance và reproducibility.

## Cách xem và tái chạy

Mở 4 notebook để xem code và output. Mở 4 HTML tài liệu trong trình duyệt để đọc/in; biểu đồ được nhúng vào HTML nên không cần đường dẫn ảnh riêng. Markdown là bản dễ sửa. Data dictionary nằm ở [DATA_DICTIONARY.md](DATA_DICTIONARY.md). README ở project root mô tả các lệnh chạy và cấu trúc output.

Chạy `python run_assignment.py` từ project root để tái tạo toàn bộ output và notebook đã thực thi; `--code-only` để chạy các task không khởi tạo kernel. Mỗi notebook có thể chạy lại task tương ứng; Tasks 3–4 cần dữ liệu của bước trước.

## Giới hạn cần trình bày khi nộp

Sales là doanh số, không phải units thực. Inventory/reorder là scenario trên lượng hàng tương đương, chưa chứng minh tối ưu tồn kho tại Rossmann. Không có SKU/category/region thực. Open/Promo/price tương lai được giả định biết lịch. Thời tiết synthetic không được đưa vào model như tín hiệu đo lường thực. Buffer tồn kho 20% chỉ là baseline, chưa dùng forecast uncertainty. Các bước model/backtesting thực tế, deployment và monitoring vẫn còn trong capstone đầy đủ.

Đề yêu cầu code do thành viên nhóm viết. Nhóm cần nắm rõ logic xử lý và các giả định để giải thích khi trình bày.
'''
    (REPORTS / 'ASSIGNMENT_SUMMARY.md').write_text(text, encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument('--code-only', action='store_true')
    options.add_argument('--export-only', action='store_true')
    args = parser.parse_args()
    setup()
    runtime = ROOT / '.runtime'
    for folder in ['ipython', 'jupyter']:
        (runtime / folder).mkdir(parents=True, exist_ok=True)
    os.environ.setdefault('IPYTHONDIR', str(runtime / 'ipython'))
    os.environ.setdefault('JUPYTER_RUNTIME_DIR', str(runtime / 'jupyter'))
    if args.export_only:
        summary_document()
        export_documents()
        return
    statuses = []
    for task in TASKS:
        print(f"Starting {task['slug']}", flush=True)
        nb = notebook(task)
        path = ROOT / 'notebooks' / (task['slug'] + '.ipynb')
        nbformat.write(nb, path)
        if args.code_only:
            from importlib import import_module
            import_module('src.' + task['module']).run()
            statuses.append({'notebook': path.name, 'executed': False, 'code_task_completed': True})
        else:
            try:
                NotebookClient(nb, timeout=600, kernel_name='python3',
                               resources={'metadata': {'path': str(ROOT)}}).execute()
            finally:
                nbformat.write(nb, path)
            errors = sum(o.output_type == 'error' for cell in nb.cells if cell.cell_type == 'code' for o in cell.outputs)
            statuses.append({'notebook': path.name, 'executed': True, 'error_outputs': errors,
                             'executed_code_cells': sum(cell.cell_type == 'code' and cell.execution_count is not None for cell in nb.cells)})
        print(f"Completed {task['slug']}", flush=True)
    save_json({'notebooks': statuses, 'python': sys.version}, TABLES / 'notebook_execution.json')
    summary_document()
    export_documents()
    print('All tasks and documents completed.', flush=True)


if __name__ == '__main__':
    main()
