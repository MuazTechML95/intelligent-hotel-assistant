"""Intelligent Hotel Assistant — FastAPI backend (modular).

Data source is chosen with the DATA_SOURCE env var (see .env.example):
  DATA_SOURCE=csv  -> load from data/*.csv (default, no setup needed)
  DATA_SOURCE=db   -> load from PostgreSQL (falls back to CSV if DB is down)
"""
import sys, os
import datetime
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               '..', 'src'))

from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Literal, Optional

from hotel_assistant import (data_loader, recommender, query_parser, absa,
                             global_data, db as _db)

# Load backend/.env BEFORE any os.getenv() below (it used to be loaded too
# late, and from the wrong folder, so DATA_SOURCE/DB_* in .env were ignored).
_db.load_env()

app = FastAPI(title='Intelligent Hotel Assistant', version='0.2.1')
# CORS_ORIGINS="http://127.0.0.1:5173,http://localhost:5173" restricts it;
# the default '*' keeps the local dev setup working out of the box.
_origins = [o.strip() for o in os.getenv('CORS_ORIGINS', '*').split(',')
            if o.strip()] or ['*']
app.add_middleware(CORSMiddleware, allow_origins=_origins,
                   allow_methods=['*'], allow_headers=['*'])

DATA_SOURCE = os.getenv('DATA_SOURCE', 'csv').strip().lower()
USE_DB = DATA_SOURCE == 'db' and data_loader.db_available()
print(f'Data source: {"PostgreSQL" if USE_DB else "CSV files"}')


def _load(label, csv_fn, db_fn):
    if USE_DB:
        try:
            df = db_fn()
            print(f'{label}: {len(df)} rows from PostgreSQL')
            return df
        except Exception as e:
            print(f'{label}: DB failed ({e}) -> falling back to CSV')
    return csv_fn()


print('Loading dataset...')
HOTELS = _load('hotels', data_loader.load_hotels, data_loader.load_hotels_db)
ASPECT_BASE = _load('aspect_baseline', data_loader.load_aspect_sentiment,
                   data_loader.load_aspect_sentiment_db)
ASPECT_TRANS = _load('aspect_transformer', data_loader.load_aspect_transformer,
                    data_loader.load_aspect_transformer_db)
ASPECT_BLEND = data_loader.load_aspect_blend(
    w_transformer=0.6, df_base=ASPECT_BASE, df_trans=ASPECT_TRANS)
print(f'{len(HOTELS)} hotels, {len(ASPECT_BASE)} baseline + '
      f'{len(ASPECT_TRANS)} transformer aspect rows loaded.')


def pick_aspect(source):
    return {'transformer': ASPECT_TRANS,
            'baseline': ASPECT_BASE}.get(source, ASPECT_BLEND)


# ---- Collaborative Filtering (Gap 1; simulated interactions) ----
CF_MODEL = None
try:
    from hotel_assistant import collaborative
    _idf = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..',
                        'data', 'interactions_simulated.csv')
    if os.path.exists(_idf):
        CF_MODEL = collaborative.build_model(
            collaborative.load_interactions(_idf))
        print(f'CF model: {CF_MODEL.n_sessions} sessions x '
              f'{CF_MODEL.n_hotels} hotels (SIMULATED interactions)')
except Exception as e:  # CF is optional; CBF must keep working without it
    print(f'CF model unavailable ({e}); content-based only')
HYBRID_ALPHA = float(os.getenv('HYBRID_ALPHA', '0.7'))


# ---- RAG (lazy: indexed on first /search call) ----
_RAG_COLLECTION = None
import threading as _threading
_RAG_LOCK = _threading.Lock()


def get_rag_collection():
    # Locked: concurrent first requests on a cold serverless instance
    # raced ChromaDB init and intermittently 500'd normal chat queries
    # (live 2026-12-23). Failures surface as RetrievalUnavailable so
    # callers use the keyword fallback, never a raw 500.
    global _RAG_COLLECTION
    from hotel_assistant import rag
    with _RAG_LOCK:
        try:
            if _RAG_COLLECTION is None:
                _RAG_COLLECTION = rag.get_collection()
            if _RAG_COLLECTION.count() == 0:
                print('Indexing hotels into ChromaDB (first run only)...')
                docs = rag.build_documents(
                    HOTELS, ASPECT_BLEND,
                    data_loader.load_reviews()
                    if not USE_DB else data_loader.load_reviews_db())
                rag.index_hotels(docs, collection=_RAG_COLLECTION)
        except rag.RetrievalUnavailable:
            _RAG_COLLECTION = None
            raise
        except Exception as e:
            _RAG_COLLECTION = None
            raise rag.RetrievalUnavailable(
                f'semantic index unavailable ({e})') from e
        return _RAG_COLLECTION


class RecommendRequest(BaseModel):
    query: Optional[str] = Field(None, max_length=500)
    city: Optional[str] = None  # a country when dataset='global'
    max_price: Optional[float] = Field(None, ge=0)
    min_price: Optional[float] = Field(None, ge=0)
    # 0-5 star scale (for dataset='global' it is converted to the 0-10
    # reviewer-score scale internally)
    min_rating: Optional[float] = Field(None, ge=0, le=10)
    top_n: int = Field(5, ge=1, le=50)
    aspect_source: Literal['blend', 'baseline', 'transformer'] = 'blend'
    dataset: Literal['pakistani', 'global'] = 'pakistani'
    # Gap 1: when a session_id with enough simulated interactions is given,
    # the hybrid CBF+CF blend is applied (cold start -> CBF only)
    session_id: Optional[str] = None


class AbsaRequest(BaseModel):
    review_text: str = Field(..., max_length=10000)


@app.get('/health')
def health():
    return {'status': 'ok', 'hotels': len(HOTELS),
            'data_source': 'postgresql' if USE_DB else 'csv',
            'cf_sessions': CF_MODEL.n_sessions if CF_MODEL else 0,
            'datasets': {'pakistani': len(HOTELS),
                         'global': (len(global_data.load_global())
                                    if global_data.available() else 0)}}


# ---- Phase 9: live evaluation + dataset stats (Model Lab / dashboard) ----
_EVAL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..',
                         'evaluation', 'results')


def _eval_csv(name):
    """Read one evaluation results CSV at request time.

    Returns (DataFrame, evaluated_date) or (None, None) when the file
    is missing or unreadable. A missing file is reported as
    "not available" — numbers are never invented.

    The evaluation date comes from the CSV's own `date` column when
    present (stamped by the evaluation scripts at run time). File
    modification time is only a fallback: on Vercel the packaged
    files carry a fixed 2018-10-20 mtime, which is wrong.
    """
    import pandas as pd
    path = os.path.join(_EVAL_DIR, name)
    try:
        df = pd.read_csv(path)
        if 'date' in df.columns and len(df):
            evaluated = str(df['date'].iloc[0])
            df = df.drop(columns=['date'])
        else:
            evaluated = datetime.datetime.fromtimestamp(
                os.path.getmtime(path)).strftime('%Y-%m-%d')
        return df, evaluated
    except Exception:
        return None, None


def _mean_metrics(df, cols):
    return {c: round(float(df[c].mean()), 4) for c in cols if c in df.columns}


@app.get('/evaluation')
def evaluation():
    """Verified evaluation numbers, read from evaluation/results/*.csv
    at request time. Each section carries its own evaluation date
    (stamped in the CSV at run time)."""
    out = {}
    df, when = _eval_csv('pakistani_eval_summary.csv')
    if df is not None:
        by_variant = {}
        for v, g in df.groupby('variant'):
            by_variant[v] = _mean_metrics(
                g, ['P@5', 'P@10', 'NDCG@10', 'MRR'])
        out['recommender_pakistani'] = {
            'evaluated': when, 'n_queries': int(df['query_no'].nunique()),
            'mean_metrics_by_variant': by_variant,
            'note': ('Proxy relevance labels (city + budget + rating/aspect '
                     'thresholds), not human judgements. See '
                     'evaluation/EVALUATION_RESULTS.md.')}
    else:
        out['recommender_pakistani'] = {'evaluated': None,
                                        'status': 'not available'}
    df, when = _eval_csv('global_ablation_summary.csv')
    if df is not None:
        out['recommender_global_bert_ablation'] = {
            'evaluated': when,
            'per_country': df.to_dict('records'),
            'note': 'BERT sentiment as a 5th ranking feature (Blend A).'}
    else:
        out['recommender_global_bert_ablation'] = {
            'evaluated': None, 'status': 'not available'}
    df, when = _eval_csv('rag_evaluation.csv')
    if df is not None:
        out['rag'] = {'evaluated': when,
                      'n_questions': int(len(df)),
                      'hit_at_5': round(float(df['hit@5'].mean()), 4),
                      'mrr': round(float(df['mrr'].mean()), 4)}
    else:
        out['rag'] = {'evaluated': None, 'status': 'not available'}
    df, when = _eval_csv('agent_evaluation.csv')
    if df is not None:
        need_aspect = df[df['needs_aspect_tool'] == True] \
            if 'needs_aspect_tool' in df.columns else df.iloc[0:0]
        out['agent'] = {
            'evaluated': when, 'n_queries': int(len(df)),
            'first_tool_accuracy': round(float(df['tool_ok'].mean()), 4),
            'params_correct': f"{int(df['params_correct'].sum())}/"
                              f"{int(df['params_checked'].sum())}",
            'aspect_tool_accuracy': (
                round(float(need_aspect['aspect_tool_called'].mean()), 4)
                if len(need_aspect) else None),
            'note': 'Rule-based backend (deterministic), not an LLM.'}
    else:
        out['agent'] = {'evaluated': None, 'status': 'not available'}
    df, when = _eval_csv('latency_evaluation.csv')
    if df is not None:
        out['latency'] = {'evaluated': when,
                          'endpoints': df.to_dict('records')}
    else:
        out['latency'] = {'evaluated': None, 'status': 'not available'}
    df, when = _eval_csv('cf_evaluation.csv')
    if df is not None:
        out['collaborative_filtering'] = {
            'evaluated': when,
            'by_alpha': df.to_dict('records'),
            'note': ('SIMULATED interactions (9,775 rows, 300 sessions, '
                     'seed 42). Content-based alone scores highest on this '
                     'simulated data; the hybrid does not beat it. No claim '
                     'is made that hybrid beats CBF on real users.')}
    else:
        out['collaborative_filtering'] = {'evaluated': None,
                                          'status': 'not available'}
    df, when = _eval_csv('absa_evaluation.csv')
    if df is not None:
        out['absa_lexicon'] = {
            'evaluated': when,
            'per_class': df.to_dict('records'),
            'note': ('Lexicon-only accuracy on the 106-pair hand-labelled '
                     'gold set (95 Positive / 7 Neutral / 4 Negative, '
                     'single annotator). This number belongs to the '
                     'lexicon system only.')}
    else:
        out['absa_lexicon'] = {'evaluated': None, 'status': 'not available'}
    df, when = _eval_csv('absa_hybrid_evaluation.csv')
    if df is not None:
        out['absa_hybrid'] = {
            'evaluated': when,
            'systems': df.to_dict('records'),
            'note': ('Independent accuracy for the hybrid blend '
                     '(0.4 lexicon + 0.6 DeBERTa-v3) on the same 106-pair '
                     'gold set.')}
    else:
        out['absa_hybrid'] = {'evaluated': None,
                              'status': 'not available — hybrid blend '
                                        'accuracy not yet measured'}
    df, when = _eval_csv('sentiment_evaluation.csv')
    if df is not None:
        out['sentiment'] = {'evaluated': when,
                            'per_system_class': df.to_dict('records'),
                            'note': '35 reviews with embedded star ratings.'}
    else:
        out['sentiment'] = {'evaluated': None, 'status': 'not available'}
    return out


@app.get('/dataset-stats')
def dataset_stats():
    """Live dataset coverage, computed from the loaded data — nothing
    hardcoded. Counts exclude permanently-closed and duplicate hotels."""
    closed = _closed_ids()
    duplicates = _duplicate_ids()
    excluded = closed | duplicates
    active = (HOTELS[~HOTELS['hotel_id'].isin(excluded)]
              if excluded else HOTELS)
    aspect_ids = set()
    if 'hotel_id' in ASPECT_BLEND.columns:
        aspect_ids = set(ASPECT_BLEND['hotel_id'])
    reviews = data_loader.load_reviews()
    amenity_hotels = None
    amenity_values = None
    _amen_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              '..', 'data', 'hotel_amenities.csv')
    if os.path.exists(_amen_path):
        import pandas as pd
        _am = pd.read_csv(_amen_path, dtype=str)
        _true = _am[_am['value'].str.strip().str.lower() == 'true']
        _known = _am[_am['value'].str.strip().str.lower().isin(
            ['true', 'false'])]
        amenity_hotels = int(_true['hotel_id'].nunique())
        amenity_values = int(len(_known))
    stats = {
        'pakistani': {
            'total_hotels': int(len(HOTELS)),
            'active_hotels': int(len(active)),
            'permanently_closed': int(len(closed)),
            'duplicate_hotels': int(len(duplicates)),
            'per_city': {k: int(v) for k, v in
                         active['city'].value_counts().items()},
            'rated_hotels': int(active['overall_rating'].notna().sum()),
            'priced_hotels': int(
                active['price_pkr_snapshot'].notna().sum()),
            'aspect_profiled_hotels': int(
                len(aspect_ids & set(active['hotel_id']))),
            'amenity_known_hotels': amenity_hotels,
            'amenity_known_values': amenity_values,
            'review_hotels': int(reviews['hotel_id'].nunique())
                               if 'hotel_id' in reviews.columns else 0,
            'review_count': int(len(reviews)),
        },
        'global': {'total_hotels': 0, 'per_country': {}},
        'simulated_interactions': {
            'sessions': CF_MODEL.n_sessions if CF_MODEL else 0,
            'hotels': CF_MODEL.n_hotels if CF_MODEL else 0},
    }
    if global_data.available():
        try:
            g = global_data.load_global()
            stats['global'] = {
                'total_hotels': int(len(g)),
                'per_country': {k: int(v) for k, v in
                                g['country'].value_counts().items()}
                               if 'country' in g.columns else {},
            }
        except Exception:
            pass
    return stats


@app.get('/hotels')
def list_hotels(city: Optional[str] = None,
                hotel_type: Optional[str] = None,
                limit: int = Query(20, ge=1, le=100)):
    df = HOTELS
    if 'verification_status' in df.columns:
        df = df[~df['verification_status'].fillna('').str.contains(
            'permanently_closed|duplicate_of', case=False, na=False)]
    if city:
        df = df[df['city'].str.lower() == city.lower()]
    if hotel_type:
        df = df[df['hotel_type'] == hotel_type]
    cols = ['hotel_id', 'hotel_name', 'city', 'hotel_type', 'full_address',
            'latitude', 'longitude', 'overall_rating', 'price_pkr_snapshot',
            'price_tier']
    return df[cols].head(limit).astype(object).fillna('').to_dict('records')


@app.get('/hotels/{hotel_id}')
def hotel_detail(hotel_id: str):
    # global dataset ids are prefixed G-
    if hotel_id.startswith('G-'):
        if not global_data.available():
            raise HTTPException(status_code=503,
                                detail='global dataset not installed')
        h = global_data.hotel_detail_global(hotel_id)
        if not h:
            raise HTTPException(status_code=404, detail='hotel not found')
        return h
    row = HOTELS[HOTELS['hotel_id'] == hotel_id]
    if row.empty:
        raise HTTPException(status_code=404, detail='hotel not found')
    hotel = row.iloc[0].fillna('').to_dict()
    hotel['aspects'] = data_loader.hotel_aspect_profile(hotel_id, ASPECT_BLEND)
    return hotel


@app.post('/recommend')
def recommend(req: RecommendRequest):
    # ---- global dataset path ----
    if req.dataset == 'global':
        if not global_data.available():
            raise HTTPException(status_code=503,
                                detail='global dataset not installed')
        # Place resolution (fix 2026-10-26): query text wins; the dropdown
        # is the fallback (same precedence rule as the Pakistani path).
        # A place that cannot be resolved to a dataset country NO LONGER
        # silently falls back to the global top — it returns empty
        # results with a clear notice instead.
        country = global_data.match_country(req.query or '')
        if not country and req.city in global_data.countries(200):
            country = req.city
        notice = None
        if not country:
            place = global_data.extract_place(req.query or '')
            if place:
                notice = (f"'{place.title()}' was not found in this dataset. "
                          'This dataset covers only 6 European countries: '
                          'France, United Kingdom, Spain, Italy, Austria, '
                          'Netherlands. Type a full country name or pick '
                          'one from the Country dropdown.')
                return {'parsed': {'dataset': 'global', 'country': None},
                        'aspect_source': req.aspect_source,
                        'dataset': 'global', 'notice': notice, 'results': []}
        out = global_data.recommend_global(
            country=country, min_rating=req.min_rating, top_n=req.top_n)
        return {'parsed': {'dataset': 'global', 'country': country},
                'aspect_source': req.aspect_source, 'dataset': 'global',
                'notice': notice,
                'results': out.astype(object).fillna('').to_dict('records')}
    # ---- pakistani dataset path (default) ----
    p = query_parser.parse(req.query or '')
    # Precedence rule: what the user typed in the query wins; the filter
    # controls only apply when the query does not mention that constraint.
    city = p['city'] or req.city
    max_price = p['max_price'] if p['max_price'] is not None else req.max_price
    min_price = p['min_price'] if p['min_price'] is not None else req.min_price
    min_rating = p['min_rating'] if p['min_rating'] is not None else req.min_rating
    cf_scores = {}
    if req.session_id and CF_MODEL is not None:
        cf_scores = CF_MODEL.cf_scores(req.session_id)
    out = recommender.recommend(
        HOTELS, pick_aspect(req.aspect_source), city=city, max_price=max_price,
        min_price=min_price, min_rating=min_rating,
        prefer_tier=p['prefer_tier'], aspect_focus=p['aspect_focus'],
        top_n=req.top_n, amenities=p['amenities'],
        cf_scores=cf_scores or None, alpha=HYBRID_ALPHA)
    return {'parsed': p, 'aspect_source': req.aspect_source,
            'dataset': 'pakistani', 'notice': out.attrs.get('notice'),
            'cf_applied': bool(cf_scores),
            'hybrid_alpha': HYBRID_ALPHA if cf_scores else None,
            'results': out.astype(object).fillna('').to_dict('records')}


@app.get('/countries')
def list_countries():
    """Top countries in the global dataset (for the dataset toggle UI)."""
    if not global_data.available():
        raise HTTPException(status_code=503,
                            detail='global dataset not installed')
    return {'countries': global_data.countries()}


@app.post('/absa')
def analyze(req: AbsaRequest):
    return absa.analyze_review(req.review_text)


@app.get('/aspects/{hotel_id}')
def aspects(hotel_id: str, source: str = 'blend'):
    return data_loader.hotel_aspect_profile(hotel_id, pick_aspect(source))


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)
    k: int = Field(10, ge=1, le=100)
    mode: Literal['semantic', 'hybrid'] = 'semantic'
    city: Optional[str] = None
    max_price: Optional[float] = Field(None, ge=0)
    top_n: int = Field(5, ge=1, le=50)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    backend: Literal['rule', 'ollama'] = 'rule'
    ollama_model: str = 'llama3.1'


def _closed_ids():
    """hotel_ids flagged permanently closed (never shown in search/chat)."""
    if 'verification_status' not in HOTELS.columns:
        return set()
    m = HOTELS['verification_status'].fillna('').str.contains(
        'permanently_closed', case=False, na=False)
    return set(HOTELS.loc[m, 'hotel_id'])


def _duplicate_ids():
    """hotel_ids flagged as duplicates of another row (never shown)."""
    if 'verification_status' not in HOTELS.columns:
        return set()
    m = HOTELS['verification_status'].fillna('').str.contains(
        'duplicate_of', case=False, na=False)
    return set(HOTELS.loc[m, 'hotel_id'])


def _excluded_ids():
    """Closed or duplicate hotel_ids — never shown in search/chat."""
    return _closed_ids() | _duplicate_ids()


_AGENT_CTX = None


def get_agent_ctx():
    global _AGENT_CTX
    if _AGENT_CTX is None:
        from hotel_assistant import agent
        try:
            collection = get_rag_collection()
        except Exception as e:
            # Semantic index unavailable on this host (any cause, not
            # just RetrievalUnavailable): chat still works via the
            # agent's keyword-search fallback (never a 503/500).
            print(f'agent ctx: semantic unavailable, keyword '
                  f'fallback ({e})')
            collection = None
        _AGENT_CTX = agent.AgentContext(
            HOTELS, ASPECT_BLEND,
            chroma_collection=collection)
    return _AGENT_CTX


def _chat_keyword_fallback(message):
    """Answer from keyword search when the agent/semantic path fails.
    Normal queries must still get a real answer, never a raw 500."""
    from hotel_assistant import agent, rag
    res = rag.keyword_retrieve(message, HOTELS, k=5)
    info = HOTELS.set_index('hotel_id')
    lines, evidence = [], []
    for r in res:
        hid = r['hotel_id']
        if hid in info.index and hid not in _excluded_ids():
            row = info.loc[hid]
            lines.append(f"- {row['hotel_name']} ({row['city']})")
            evidence.append({'hotel_id': hid,
                             'hotel_name': row['hotel_name'],
                             'city': row['city']})
    return {'answer': ('Found %d hotels:\n' % len(lines)
                       + '\n'.join(lines)) if lines else
            'No hotel found — try relaxing the filters.',
            'trace': [{'tool': 'search_hotels',
                       'args': {'query': message},
                       'result_count': len(lines)}],
            'backend': 'keyword fallback (semantic search '
                       'unavailable)',
            'evidence': evidence,
            'tools_available': list(agent.TOOLS)}


@app.post('/chat')
def chat(req: ChatRequest):
    """Tool-calling agent: multi-step tool use over our own data."""
    from hotel_assistant import agent, rag
    try:
        ctx = get_agent_ctx()
        be = req.backend
        if req.backend == 'ollama':
            be = agent.OllamaBackend(model=req.ollama_model)
        return agent.chat(req.message, ctx, backend=be)
    except agent.BackendUnavailable as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        # RetrievalUnavailable and any unexpected agent/index error
        # (e.g. ChromaDB tenant failure on a cold serverless instance,
        # live 2026-12-23): answer from keyword search instead of
        # returning a raw 500 for a normal query.
        print(f'/chat: agent failed, keyword fallback '
              f'({type(e).__name__}: {e})')
        return _chat_keyword_fallback(req.message)


@app.post('/search')
def search(req: SearchRequest):
    """RAG retrieval: semantic search, or hybrid (semantic + recommender)."""
    from hotel_assistant import rag
    mode = 'semantic'
    try:
        col = get_rag_collection()
        if req.mode == 'hybrid':
            p = query_parser.parse(req.query)
            out = rag.hybrid_search(
                req.query, HOTELS, ASPECT_BLEND, k_retrieve=max(req.k, 30),
                top_n=req.top_n, collection=col, city=p['city'] or req.city,
                max_price=(p['max_price'] if p['max_price'] is not None
                           else req.max_price),
                min_rating=p['min_rating'], prefer_tier=p['prefer_tier'],
                aspect_focus=p['aspect_focus'])
            return {'mode': 'hybrid', 'parsed': p,
                    'results': out.astype(object).fillna('').to_dict('records')}
        res = rag.retrieve(req.query, k=req.k, collection=col)
    except Exception as e:
        # Semantic search unavailable (any cause): keyword fallback,
        # never a raw 500/503 for search.
        print(f'/search: semantic unavailable, keyword fallback '
              f'({type(e).__name__}: {e})')
        res = rag.keyword_retrieve(req.query, HOTELS, k=req.k)
        mode = 'keyword-fallback'
    info = HOTELS.set_index('hotel_id')
    excluded = _excluded_ids()
    out = []
    for r in res:
        hid = r['hotel_id']
        if hid in info.index and hid not in excluded:
            row = info.loc[hid]
            out.append({'hotel_id': hid,
                        'hotel_name': row['hotel_name'],
                        'city': row['city'],
                        'distance': round(r['distance'], 4),
                        'snippet': r['text'][:220]})
    return {'mode': mode, 'results': out}
