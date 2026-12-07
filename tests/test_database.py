"""Static checks that database/schema.sql matches the CSVs it must import,
plus .env loading. (The live-PostgreSQL import was verified separately.)"""
import pathlib
import re

import pandas as pd
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
FILES = {'hotels': 'hotels_processed.csv', 'hotel_reviews': 'hotel_reviews.csv',
         'hotel_aspect_sentiment': 'hotel_aspect_sentiment.csv',
         'hotel_aspect_transformer': 'hotel_aspect_transformer.csv'}


def _schema():
    sql = (ROOT / 'database' / 'schema.sql').read_text()
    out = {}
    for m in re.finditer(r'CREATE TABLE IF NOT EXISTS (\w+) \((.*?)\n\);', sql, re.S):
        cols = []
        for line in m.group(2).split('\n'):
            line = line.strip().rstrip(',')
            if not line or line.startswith(('--', 'PRIMARY')):
                continue
            parts = line.split()
            cols.append((parts[0], parts[1].upper(), 'NOT NULL' in line.upper()))
        out[m.group(1)] = cols
    return out


@pytest.mark.parametrize('table', list(FILES))
def test_columns_match_csv_header_order(table):
    # \copy table FROM csv has no column list -> order must be identical
    header = list(pd.read_csv(ROOT / 'data' / FILES[table], nrows=0).columns)
    assert [c[0] for c in _schema()[table]] == header


@pytest.mark.parametrize('table', list(FILES))
def test_csv_values_fit_column_types_and_not_null(table):
    df = pd.read_csv(ROOT / 'data' / FILES[table], dtype=str,
                     keep_default_na=False)
    for col, typ, not_null in _schema()[table]:
        vals = df[col].str.strip()
        if not_null:
            assert (vals != '').all(), f'{table}.{col} NOT NULL but CSV has blanks'
        nz = vals[vals != '']
        if typ == 'INTEGER':
            assert nz.str.fullmatch(r'-?\d+').all(), f'{table}.{col} not integer'
        if typ.startswith('DOUBLE'):
            pd.to_numeric(nz)  # raises if any non-numeric


def test_env_file_in_backend_folder_is_loaded(tmp_path, monkeypatch):
    from hotel_assistant import db
    (tmp_path / 'backend').mkdir()
    (tmp_path / 'backend' / '.env').write_text('DB_NAME=from_env_file\n')
    monkeypatch.setattr(db, '_ROOT', str(tmp_path))
    monkeypatch.delenv('DB_NAME', raising=False)
    assert db.load_env() is True
    assert db.db_config()['dbname'] == 'from_env_file'


def test_real_environment_beats_env_file(tmp_path, monkeypatch):
    from hotel_assistant import db
    (tmp_path / 'backend').mkdir()
    (tmp_path / 'backend' / '.env').write_text('DB_NAME=from_file\n')
    monkeypatch.setattr(db, '_ROOT', str(tmp_path))
    monkeypatch.setenv('DB_NAME', 'from_real_env')
    db.load_env()
    assert db.db_config()['dbname'] == 'from_real_env'


def test_read_table_rejects_unknown_table():
    from hotel_assistant import db
    with pytest.raises(ValueError):
        db.read_table('hotels; DROP TABLE hotels')


def test_unreachable_database_reports_false_and_prints_reason(monkeypatch, capsys):
    """DATA_SOURCE=db with a dead server must fall back to CSV, not crash."""
    from hotel_assistant import data_loader
    monkeypatch.setenv('DB_HOST', '127.0.0.1')
    monkeypatch.setenv('DB_PORT', '1')          # nothing listens here
    assert data_loader.db_available() is False
    assert 'PostgreSQL not available' in capsys.readouterr().out
