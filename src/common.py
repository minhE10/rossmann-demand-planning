from pathlib import Path
import hashlib
import json
import zipfile

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data' / 'raw'
PROCESSED = ROOT / 'data' / 'processed'
REPORTS = ROOT / 'reports'
TABLES = REPORTS / 'tables'
FIGURES = REPORTS / 'figures'
SEED = 20261008
TRAIN_END = pd.Timestamp('2015-05-08')
VAL_END = pd.Timestamp('2015-06-19')
HORIZON = 14
N_STORES = 30
DATE_LABEL = '08/10/2026'


def setup():
    for path in (RAW, PROCESSED, REPORTS, TABLES, FIGURES, ROOT / 'notebooks'):
        path.mkdir(parents=True, exist_ok=True)


def extract_raw():
    """Extract an explicit allowlist; never trust arbitrary ZIP paths."""
    setup()
    archive = ROOT / 'rossmann-store-sales.zip'
    expected = ['train.csv', 'store.csv', 'test.csv', 'sample_submission.csv']
    with zipfile.ZipFile(archive) as z:
        for name in expected:
            payload = z.read(name)
            destination = RAW / name
            if not destination.exists() or destination.read_bytes() != payload:
                destination.write_bytes(payload)
    save_json({'archive_sha256': hashlib.sha256(archive.read_bytes()).hexdigest(),
               'files': {name: hashlib.sha256((RAW / name).read_bytes()).hexdigest()
                         for name in expected}}, TABLES / 'raw_manifest.json')


def read_raw():
    extract_raw()
    daily = {'StateHoliday': 'string'}
    train = pd.read_csv(RAW / 'train.csv', dtype=daily, parse_dates=['Date'])
    test = pd.read_csv(RAW / 'test.csv', dtype=daily, parse_dates=['Date'])
    stores = pd.read_csv(RAW / 'store.csv', dtype={'StoreType': 'string',
                                                'Assortment': 'string',
                                                'PromoInterval': 'string'})
    return train, stores, test


def save_json(obj, path):
    Path(path).write_text(json.dumps(obj, indent=2, ensure_ascii=False,
                                    default=lambda x: x.item() if isinstance(x, np.generic) else str(x)),
                          encoding='utf-8')


def table(frame, name):
    frame.to_csv(TABLES / name, index=False, encoding='utf-8-sig')
    return frame


def md_table(frame, limit=20):
    f = frame.head(limit).copy()
    def format_value(value):
        if pd.isna(value):
            return '—'
        if isinstance(value, (float, np.floating)):
            return f'{value:,.3f}'
        return str(value).replace('|', '/')
    columns = [str(c) for c in f.columns]
    rows = ['| ' + ' | '.join(columns) + ' |',
            '| ' + ' | '.join(['---'] * len(columns)) + ' |']
    rows.extend('| ' + ' | '.join(format_value(v) for v in row) + ' |'
                for row in f.itertuples(index=False, name=None))
    return '\n'.join(rows)


def save_figure(name):
    plt.tight_layout()
    plt.savefig(FIGURES / name, dpi=160, bbox_inches='tight')
    plt.close()


def select_stores(train, stores):
    """Train-only coverage, proportional strata allocation with >=1 per stratum."""
    history = train.loc[train.Date <= TRAIN_END]
    expected_days = (TRAIN_END - history.Date.min()).days + 1
    counts = history.groupby('Store').Date.nunique()
    eligible = counts.index[counts == expected_days]
    pool = stores.loc[stores.Store.isin(eligible)].copy()
    groups = list(pool.groupby(['StoreType', 'Assortment'], sort=True))
    if len(pool) < N_STORES or len(groups) > N_STORES:
        raise ValueError('Insufficient eligible stores for configured stratified sample')
    sizes = np.array([len(g) for _, g in groups])
    allocation = np.ones(len(groups), dtype=int)
    ideal = sizes / sizes.sum() * N_STORES
    while allocation.sum() < N_STORES:
        score = ideal - allocation
        score[allocation >= sizes] = -np.inf
        allocation[np.argmax(score)] += 1
    rng = np.random.default_rng(SEED)
    selected = []
    for (key, group), count in zip(groups, allocation):
        ids = np.sort(group.Store.to_numpy())
        for store in rng.choice(ids, size=int(count), replace=False):
            selected.append({'Store': int(store), 'StoreType': str(key[0]),
                             'Assortment': str(key[1]), 'selection_seed': SEED,
                             'train_days': expected_days})
    return pd.DataFrame(selected).sort_values('Store').reset_index(drop=True)


def schema_checks(train, stores, test):
    checks = []
    def add(name, count, note):
        checks.append({'check': name, 'violations': int(count), 'interpretation': note})
    for label, frame in [('train', train), ('test', test)]:
        add(label + '_duplicate_key', frame.duplicated(['Store', 'Date']).sum(),
            'Store-Date must be unique; conflicting labels require investigation')
        add(label + '_unknown_store', (~frame.Store.isin(stores.Store)).sum(), 'Foreign key must match store.csv')
        add(label + '_invalid_date', frame.Date.isna().sum(), 'Dates must be parseable')
        add(label + '_weekday_mismatch', (frame.DayOfWeek != frame.Date.dt.dayofweek + 1).sum(), 'Monday=1')
        for col in ['Open', 'Promo', 'SchoolHoliday']:
            add(label + '_' + col + '_invalid', (~frame[col].dropna().isin([0, 1])).sum(),
                'Only 0/1 allowed; missing values reported separately')
        add(label + '_StateHoliday_invalid', (~frame.StateHoliday.isin(['0', 'a', 'b', 'c'])).sum(),
            '0/holiday a,b,c')
    add('store_duplicate_key', stores.duplicated('Store').sum(), 'Store must be unique')
    add('negative_sales', (train.Sales < 0).sum(), 'Invalid for the current forecasting task')
    add('negative_customers', (train.Customers < 0).sum(), 'Invalid negative count')
    add('closed_positive_sales', ((train.Open == 0) & (train.Sales > 0)).sum(), 'Inconsistency requiring investigation')
    add('open_zero_sales', ((train.Open == 1) & (train.Sales == 0)).sum(),
        'Warning, not a confirmed stockout; do not automatically delete')
    add('negative_competition_distance', (stores.CompetitionDistance < 0).sum(), 'Invalid negative distance')
    add('store_type_invalid', (~stores.StoreType.isin(['a', 'b', 'c', 'd'])).sum(), 'a/b/c/d')
    add('assortment_invalid', (~stores.Assortment.isin(['a', 'b', 'c'])).sum(), 'a/b/c')
    add('promo2_invalid', (~stores.Promo2.isin([0, 1])).sum(), '0/1')
    return pd.DataFrame(checks)
