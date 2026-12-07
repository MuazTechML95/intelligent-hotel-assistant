"""PostgreSQL connection helper for the Intelligent Hotel Assistant.

Connection settings come from environment variables — see
backend/.env.example. Copy it to backend/.env and fill in your values:

    DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD

If the database is unreachable the backend falls back to the CSV files
in data/ automatically.
"""
import os

_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')


def load_env():
    """Load settings from backend/.env (or a .env in the project root).

    The path is explicit on purpose: python-dotenv's default search starts
    next to THIS file (src/hotel_assistant/) and never reaches backend/, so
    the documented backend/.env was silently ignored. Variables that are
    already set in the real environment are never overwritten.
    """
    try:
        from dotenv import load_dotenv
    except ImportError:
        return False
    loaded = False
    for path in (os.path.join(_ROOT, 'backend', '.env'),
                 os.path.join(_ROOT, '.env')):
        if os.path.isfile(path):
            loaded = load_dotenv(path, override=False) or loaded
    return loaded


load_env()


def db_config():
    return {
        'host': os.getenv('DB_HOST', 'localhost'),
        'port': int(os.getenv('DB_PORT', '5432')),
        'dbname': os.getenv('DB_NAME', 'hotel_assistant'),
        'user': os.getenv('DB_USER', 'postgres'),
        'password': os.getenv('DB_PASSWORD', ''),
    }


def get_connection():
    import psycopg2
    return psycopg2.connect(**db_config())


_TABLES = {'hotels', 'hotel_reviews', 'hotel_aspect_sentiment',
           'hotel_aspect_transformer'}


def read_table(table):
    """Read a whole table into a pandas DataFrame.

    Uses a plain cursor: pandas.read_sql() with a raw psycopg2 connection
    emits a "only supports SQLAlchemy" warning and is officially untested.
    """
    import pandas as pd
    from psycopg2 import sql
    if table not in _TABLES:  # table names are interpolated -> whitelist
        raise ValueError(f'unknown table: {table!r}')
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql.SQL('SELECT * FROM {}').format(
                sql.Identifier(table)))
            cols = [d[0] for d in cur.description]
            return pd.DataFrame(cur.fetchall(), columns=cols)
    finally:
        conn.close()


def test_connection():
    """True if PostgreSQL is reachable with current settings."""
    conn = get_connection()
    conn.close()
    return True
