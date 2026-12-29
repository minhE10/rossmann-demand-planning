"""Prepare a single local course archive. Does not publish or submit any data."""
from pathlib import Path
import argparse
import json
import re
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED
from shutil import copyfile
import pandas as pd
from pypdf import PdfReader
from pptx import Presentation
from make_final import report, LIVE
from teams_slides import short_deck
from src.forecast import SCHEDULE

ROOT = Path(__file__).resolve().parent
OUT = ROOT/'Teams'
INFO = json.loads((ROOT/'teams_roster.json').read_text(encoding='utf8'))
members=INFO['members']
assignments=INFO['assignments']
review=INFO['review']

def work_plan(group):
    """Local coordination sheet. Keep review checkboxes outside the hand-in."""
    lines=[f'# Rossmann · Phân công nhóm {group}', '', review['vi'], '',
           'Mỗi người phụ trách khoảng 20% khối lượng dự kiến, gồm một phần chuyên môn, một lượt kiểm tra chéo và hai phút trình bày.', '',
           'Các số trang và slide dưới đây áp dụng cho Detailed_Report.pdf và Presentation.pptx trong gói nộp. Mã notebook tương ứng với tên tệp trong Source/notebooks.', '']
    for index,(name,student) in enumerate(members):
        a=assignments[student]
        slides=a['slides']
        span=str(slides[0]) if len(slides)==1 else f'{slides[0]}–{slides[-1]}'
        peer=members[index-1][0]
        lines.extend([f'## {name} · {student}', '',
                      f"**{a['role']}** · Notebook {a['notebooks']} · Trang {a['pages']} · Slide {span} · Phút {index*2}–{index*2+2}",'',
                      'Mã phụ trách gồm '+', '.join(f'`{path}`' for path in a['files'])+'.', '',
                      f"- [ ] {a['task']}", f"- [ ] Chuẩn bị minh chứng. {a['output']}",
                      f"- [ ] Kiểm tra chéo phần của {peer}. {a['check']}",''])
    lines.extend(['## Ghi nhận đóng góp thực tế','',
                  'Mỗi thành viên ghi phần mình trực tiếp thực hiện, đường dẫn đến mã hoặc kết quả và nhận xét của người kiểm tra. Khi thay đổi phân công, cập nhật cả bảng và phần thuyết trình.', '',
                  '| Thành viên | Việc đã làm | Tệp hoặc commit | Người rà soát dự kiến | Kết quả rà soát |',
                  '|---|---|---|---|---|'])
    for i,(name,_) in enumerate(members):
        lines.append(f'| {name} | | | {members[(i+1)%len(members)][0]} | |')
    lines.append('')
    return '\n'.join(lines)

def team_record(group):
    lines=[f'# Rossmann · Nhóm {group}', '', review['vi'], '',
           'Bảng ghi phạm vi từng thành viên phụ trách. Mỗi phần có một người kiểm tra chéo.', '',
           '| Thành viên | MSSV | Phạm vi phụ trách | Mã liên quan | Kiểm tra chéo |',
           '|---|---|---|---|---|']
    for i,(name,student) in enumerate(members):
        item=assignments[student]
        files=', '.join(f'[`{path}`]({path})' for path in item['files'])
        peer=members[(i+1)%len(members)][0]
        lines.append(f'| {name} | {student} | {item["role"]} | {files} | {peer} |')
    return '\n'.join(lines)+'\n'

def overview(group):
    title = 'Rossmann  /  Introduction to Business Analytics'
    if group:
        title += '  /  Group '+group
    return title+'\n\n'+'\n'.join(f'{name:<26} {student}' for name,student in members)+f"""

1. Presentation.pptx           9 slides with speaker notes
2. Detailed_Report.pdf         22 pages, with team roles on the cover
3. Source/                     Python code, processed pilot data and 8 notebooks
4. Source/reports/             Supporting tables, figures and data dictionary
5. Source/TEAM.md              Code review and division of work

Reproduce the main results after extracting the entire ZIP.
Open a terminal in the extracted folder. Use Python 3.12 in a clean environment.

    cd Source
    python -m pip install -r requirements-replay.txt
    python rerun.py --refit

The command trains CatBoost from the included 30-store panel, rebuilds forecasts
and inventory scenarios, and checks results against the archived evidence.
Use python rerun.py to skip training and load the bundled model instead.
No Kaggle sign-in, GPU, GitHub access or running web service is needed for these
two commands after dependency installation. See Source/README.md for details.

Expected holdout results
    MAE 523.74     RMSE 761.62     MAPE 8.46%     WAPE 7.83%
    Simulated cost reduction for on-time delivery, Q90 vs trailing20     23.53%

Dashboard   {LIVE[0][1]}
API         {LIVE[1][1]}
Repository  https://github.com/minhE10/rossmann-demand-planning/tree/submission
The repository is private. The attached source runs independently.

The public demo replays 2015 sales. Category splits, inventory and costs are
simulated.

{review['en']}
"""

guide="""# Rossmann demand forecasting and replenishment

## Reproduce the pilot

Extract the whole archive. Run the following commands from this Source folder using Python 3.12 or a compatible environment. Use the same Python interpreter for installation and execution.

```
python -m pip install -r requirements-replay.txt
python rerun.py --refit
python rerun.py
```

The first run fits CatBoost with 38,812 open-day examples ending on 8 May 2015. It uses the selected 19 predictors, fixed seed and configuration from the development experiment. The second loads the frozen model. Both build features from the compact processed 30-store panel, score the same three non-overlapping 14-day windows, rebuild 14-day rolling alerts and simulate 35 days of replenishment. The alert baseline, uncertainty radii and safety ratios use the archived pre-holdout calibration. These commands do not select hyperparameters or modify the original model.

Results are written to results/refit and results/replay. Each directory contains predictions.csv, metrics.csv, inventory.csv and monitoring.csv. A successful run ends with PASS after comparing all 1,260 predictions, 899 monitoring rows and eight inventory scenarios to the expected values. Numerical differences beyond tolerance raise an exception. The printed error metrics are based on observed store-level sales. Equivalent units, category shares and cost points are scenario assumptions.

## Inspect or run the demo

Open the [data dictionary](reports/DATA_DICTIONARY_V4.md) or [monitoring notebook](notebooks/08_monitoring.ipynb). All eight notebooks include outputs. The original forecast predictions, holdout inventory and alert logs are in reports/tables. For the optional local dashboard and API use two terminals. Install the demo requirements first.

```powershell
python -m pip install -r requirements-demo.txt pytest httpx
python -m pytest -q tests/test_round4.py
$env:ROSSMANN_FINAL='1'
python -m streamlit run dashboard.py --server.port=8502
```

On macOS or Linux replace the PowerShell environment line with `export ROSSMANN_FINAL=1`. In the second terminal run `python -m uvicorn src.final_api:app --port 8001`. Visit [Streamlit](http://localhost:8502) and [Swagger](http://localhost:8001/docs). The two processes use the same model files. No credentials are needed.

To regenerate the four evaluation notebooks from the supplied outputs use the following commands after installing the demo dependencies.

```
python -m pip install nbformat nbclient ipykernel
python make_round4_notebooks.py
```

## Rebuild the complete research pipeline from raw input

This is optional for the two pilot runs. Make a separate working copy because the research pipeline writes new models and tables. Download [Rossmann Store Sales](https://www.kaggle.com/competitions/rossmann-store-sales/data) with authorized access and place rossmann-store-sales.zip in this folder. The ZIP must contain train.csv, store.csv, test.csv and sample_submission.csv at the top level. Compare the original checksums with [raw_manifest.json](reports/tables/raw_manifest.json). The full competition archive is excluded from this hand-in.

```
python -m pip install -r requirements-round4.txt
python run_assignment.py
python -m src.validation
python -m src.round2
python -m src.scale
python -m src.categories
python -m src.holdout
python -m src.r3_routing
python -m src.r3_neural
python -m src.r3_supply
python -m src.round4
python make_round4_notebooks.py
python -m pytest -q tests
```

Notebook generation runs code and replaces notebook outputs. The full test suite depends on the intermediate artifacts produced above. The 1,115-store benchmark and initial data preparation require the original data. The smaller pilot uses a subset of columns from prototype_transformed.parquet plus the calibration data. Comparisons against alternative models, Monte Carlo and store routing are supporting experiments. They are separate from the 30-store holdout.

## Evidence and scope

- [01–04](notebooks/) cover exploratory analysis, quality checks, cleaning and transformation.
- [05](notebooks/05_model_development.ipynb) and [06](notebooks/06_model_evaluation.ipynb) check inference and metrics.
- [07](notebooks/07_inventory.ipynb) and [08](notebooks/08_monitoring.ipynb) cover replenishment, costs, alerts and a shadow refit.
- The live services replay historical data. See [team roles and code review](TEAM.md).
"""

def package(group):
    assert len(members)==5 and len({x[1] for x in members})==5
    assert set(assignments)=={student for _,student in members}
    assert [i for _,student in members for i in assignments[student]['slides']]==list(range(1,10))
    if group and not re.fullmatch('[0-9]{1,4}',group):
        raise ValueError('Use the group number as digits, including any leading zero.')
    OUT.mkdir(exist_ok=True)
    (ROOT/'.runtime').mkdir(exist_ok=True)
    filename=(group if group else 'PENDING_GROUP_NUMBER')+'.zip'
    with TemporaryDirectory(dir=ROOT/'.runtime') as work:
        folder=Path(work)
        pdf=folder/'Detailed_Report.pdf'
        slides=folder/'Presentation.pptx'
        report(pdf,members,group,assignments,review['vi'])
        short_deck(slides,members,group,assignments,review['vi'])
        (folder/'START_HERE.txt').write_text(overview(group),encoding='utf8')
        src=folder/'Source'
        for pattern in ('src/*.py','tests/*.py','notebooks/*.ipynb','requirements*.txt',
                        'dashboard.py','check_deployment.py','check_dashboard.py','Dockerfile','.dockerignore',
                        'render.yaml','run_assignment.py','make_round4_notebooks.py','rerun.py',
                        'data/processed/catboost.cbm','data/processed/holdout_inputs.parquet',
                        'data/processed/round2_calibration.parquet','reports/tables/*.csv',
                        'reports/tables/*.json','reports/figures/*.png','reports/DATA_DICTIONARY_V4.md',
                        'reports/0[1-5]_*.md'):
            paths=list(ROOT.glob(pattern))
            if not paths:
                raise FileNotFoundError(pattern)
            for source in paths:
                destination=src/source.relative_to(ROOT)
                destination.parent.mkdir(exist_ok=True,parents=True)
                copyfile(source,destination)
        pilot=Path('data/processed/prototype_transformed.parquet')
        frame=pd.read_parquet(ROOT/pilot,columns=['Store','Date','Sales','initial_stock_units_sim']+SCHEDULE)
        assert len(frame)==28260 and frame.Store.nunique()==30
        frame.to_parquet(src/pilot,index=False)
        (src/'README.md').write_text(guide,encoding='utf8')
        (src/'TEAM.md').write_text(team_record(group),encoding='utf8')
        for file,old,new in (
            ('04_DATA_TRANSFORMATION.md','[DATA_DICTIONARY.md](DATA_DICTIONARY.md)',
             '[DATA_DICTIONARY_V4.md](DATA_DICTIONARY_V4.md)'),
            ('05_VALIDATION.md','[Method, assumptions and instructions](../CAPSTONE.md). Holdout remains reserved.',
             'This initial validation preceded the final holdout. See the [reproduction guide](../README.md) and [final scores](tables/holdout_metrics.csv).')):
            doc=src/'reports'/file
            doc.write_text(doc.read_text(encoding='utf8').replace(old,new),encoding='utf8')
        report_pdf=PdfReader(pdf)
        deck=Presentation(slides)
        assert len(report_pdf.pages)==22 and len(deck.slides)==9
        front=' '.join(shape.text for shape in deck.slides[0].shapes if shape.has_text_frame)
        cover=report_pdf.pages[0].extract_text()
        for name,student in members:
            assert all(text in cover and text in front for text in (name,student,assignments[student]['role']))
            for number in assignments[student]['slides']:
                assert name in deck.slides[number-1].notes_slide.notes_text_frame.text
        if group:
            assert 'NHÓM '+group in cover and 'NHÓM '+group in front
        for slide in deck.slides:
            assert slide.notes_slide.notes_text_frame.text
            assert sum(bool(shape.click_action.hyperlink.address) for shape in slide.shapes)>=2
            for shape in slide.shapes:
                assert shape.left+shape.width<=deck.slide_width and shape.top+shape.height<=deck.slide_height
        files=[p for p in folder.rglob('*') if p.is_file()]
        assert sum(f.suffix=='.ipynb' for f in files)==8
        for f in files:
            assert f.suffix not in ('.zip','.joblib','.pyc','.env')
            if f.suffix=='.md':
                for link in re.findall(r'\]\(([^)#]+)',f.read_text(encoding='utf8')):
                    if not link.startswith(('https://','http://')):
                        assert (f.parent/link).exists(),(f,link)
            if f.suffix in ('.ipynb','.md','.py','.csv','.txt','.json'):
                assert not re.search(r'(?i)[a-z]:[\\/]+(?:Users|HUST)',f.read_text(encoding='utf8')),f
        with ZipFile(folder/filename,'w',ZIP_DEFLATED) as z:
            for f in sorted(files,key=lambda f:(len(f.relative_to(folder).parts),f.name)):
                z.write(f,f.relative_to(folder).as_posix())
        with ZipFile(folder/filename) as z:
            assert z.testzip() is None
            assert len(z.namelist()) == len(files)
        for file in (filename,'Detailed_Report.pdf','Presentation.pptx','START_HERE.txt'):
            copyfile(folder/file,OUT/file)
        (OUT/'PHAN_CONG.md').write_text(work_plan(group),encoding='utf8')
        print('Checked',len(files),'files,',len(members),'members, 9 slides and 22 pages.')
        print(OUT/filename,(OUT/filename).stat().st_size,'bytes')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--group',default=INFO['group'])
    package(parser.parse_args().group.strip())
