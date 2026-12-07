"""Data loading for the Intelligent Hotel Assistant.

Loads the processed dataset (hotels, reviews, aspect sentiment) into
pandas DataFrames with correct dtypes. Unknowns stay as NaN / 'Unknown'.
"""
import os
import pandas as pd

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        '..', '..', 'data')


def _num(s):
    return pd.to_numeric(s, errors='coerce')


UNNAMED = 'Unnamed hotel'


def _label_unnamed(df):
    """A few OSM-sourced rows have no name. Keep the data honest (no invented
    name) but give them a neutral display label, so the UI does not show a
    blank title and the RAG text does not read "nan is a hotel in ..."."""
    if 'hotel_name' in df.columns:
        blank = df['hotel_name'].isna() | (
            df['hotel_name'].astype(str).str.strip() == '')
        df.loc[blank, 'hotel_name'] = UNNAMED
    return df


def load_hotels(path=None):
    df = pd.read_csv(path or os.path.join(DATA_DIR, 'hotels_processed.csv'))
    for c in ['latitude', 'longitude', 'overall_rating', 'data_completeness',
              'price_pkr_snapshot', 'price_tier', 'total_review_count']:
        if c in df.columns:
            df[c] = _num(df[c])
    return _label_unnamed(df)


def load_reviews(path=None):
    return pd.read_csv(path or os.path.join(DATA_DIR, 'hotel_reviews.csv'))


def load_aspect_sentiment(path=None):
    df = pd.read_csv(path or os.path.join(DATA_DIR, 'hotel_aspect_sentiment.csv'))
    df['sentiment_score'] = _num(df['sentiment_score'])
    return df


def hotel_aspect_profile(hotel_id, df_aspect):
    """Mean sentiment score per aspect for one hotel -> dict."""
    sub = df_aspect[df_aspect['hotel_id'] == hotel_id]
    if sub.empty:
        return {}
    return sub.groupby('aspect')['sentiment_score'].mean().to_dict()


def load_aspect_transformer(path=None):
    """DeBERTa-v3 aspect scores (from absa_comparison.csv)."""
    df = pd.read_csv(path or os.path.join(DATA_DIR, 'hotel_aspect_transformer.csv'))
    df['sentiment_score'] = _num(df['sentiment_score'])
    return df


# ---------------- PostgreSQL loaders ----------------
# Used when DATA_SOURCE=db (see backend/.env.example). They return the
# same shaped DataFrames as the CSV loaders above.

def db_available():
    """True if PostgreSQL is reachable. Prints the reason when it is not,
    so a wrong password / stopped server is not a silent CSV fallback."""
    try:
        from . import db as dbmod
        return dbmod.test_connection()
    except Exception as e:
        print(f'PostgreSQL not available: {type(e).__name__}: '
              f'{str(e).strip()[:300]}')
        return False


def _load_db(table, num_cols=()):
    from . import db as dbmod
    df = dbmod.read_table(table)
    for c in num_cols:
        if c in df.columns:
            df[c] = _num(df[c])
    return df


def load_hotels_db():
    return _label_unnamed(_load_db(
        'hotels', ['latitude', 'longitude', 'overall_rating',
                   'data_completeness', 'price_pkr_snapshot',
                   'price_tier', 'total_review_count']))


def load_reviews_db():
    return _load_db('hotel_reviews', ['review_score'])


def load_aspect_sentiment_db():
    return _load_db('hotel_aspect_sentiment',
                    ['sentiment_score', 'confidence', 'review_count'])


def load_aspect_transformer_db():
    return _load_db('hotel_aspect_transformer',
                    ['sentiment_score', 'mean_conf', 'n_reviews'])


def _lbl(s):
    return 'Positive' if s >= 60 else ('Neutral' if s >= 40 else 'Negative')


def load_aspect_blend(w_transformer=0.6, df_base=None, df_trans=None):
    """Hybrid: weighted blend of baseline + transformer aspect scores."""
    b = (df_base if df_base is not None else load_aspect_sentiment())
    t = (df_trans if df_trans is not None else load_aspect_transformer())
    b = b[['hotel_id', 'aspect', 'sentiment_score']].rename(
        columns={'sentiment_score': 's_base'})
    t = t[['hotel_id', 'aspect', 'sentiment_score']].rename(
        columns={'sentiment_score': 's_trans'})
    m = pd.merge(b, t, on=['hotel_id', 'aspect'], how='outer')
    wb = 1 - w_transformer
    if m.empty:
        return pd.DataFrame(columns=['hotel_id', 'aspect', 'sentiment_score',
                                     'sentiment_label', 'method'])

    def blend(r):
        bt, bb = r['s_trans'], r['s_base']
        if pd.notna(bt) and pd.notna(bb):
            return w_transformer * bt + wb * bb
        return bt if pd.notna(bt) else bb

    m['sentiment_score'] = m.apply(blend, axis=1).round(1)
    m['sentiment_label'] = m['sentiment_score'].apply(_lbl)
    m['method'] = 'blend'
    return m[['hotel_id', 'aspect', 'sentiment_score',
              'sentiment_label', 'method']]
