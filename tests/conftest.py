import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'backend'))
# Tests always run on the bundled CSVs (a developer's .env may say DATA_SOURCE=db).
os.environ['DATA_SOURCE'] = 'csv'
