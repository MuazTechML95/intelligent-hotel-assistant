"""Intelligent Hotel Assistant — FastAPI backend (modular).

Data source is chosen with the DATA_SOURCE env var (see .env.example):
  DATA_SOURCE=csv  -> load from data/*.csv (default, no setup needed)
  DATA_SOURCE=db   -> load from PostgreSQL (falls back to CSV if DB is down)
"""
import sys, os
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


def get_rag_collection():
    global _RAG_COLLECTION
    from hotel_assistant import rag
    if _RAG_COLLECTION is None:
        _RAG_COLLECTION = rag.get_collection()
    if _RAG_COLLECTION.count() == 0:
        print('Indexing hotels into ChromaDB (first run only)...')
        docs = rag.build_documents(
            HOTELS, ASPECT_BLEND,
            data_loader.load_reviews()
            if not USE_DB else data_loader.load_reviews_db())
        rag.index_hotels(docs, collection=_RAG_COLLECTION)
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


@app.get('/hotels')
def list_hotels(city: Optional[str] = None,
                hotel_type: Optional[str] = None,
                limit: int = Query(20, ge=1, le=100)):
    df = HOTELS
    if 'verification_status' in df.columns:
        df = df[~df['verification_status'].fillna('').str.contains(
            'permanently_closed', case=False, na=False)]
    if city:
        df = df[df['city'].str.lower() == city.lower()]
    if hotel_type:
        df = df[df['hotel_type'] == hotel_type]
    cols = ['hotel_id', 'hotel_name', 'city', 'hotel_type', 'full_address',
            'latitude', 'longitude', 'overall_rating', 'price_pkr_snapshot',
            'price_tier']
    return df[cols].head(limit).fillna('').to_dict('records')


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
                'results': out.fillna('').to_dict('records')}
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
            'results': out.fillna('').to_dict('records')}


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


_AGENT_CTX = None


def get_agent_ctx():
    global _AGENT_CTX
    if _AGENT_CTX is None:
        from hotel_assistant import agent
        _AGENT_CTX = agent.AgentContext(
            HOTELS, ASPECT_BLEND,
            chroma_collection=get_rag_collection())
    return _AGENT_CTX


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
    except rag.RetrievalUnavailable as e:
        raise HTTPException(status_code=503, detail=str(e))


@app.post('/search')
def search(req: SearchRequest):
    """RAG retrieval: semantic search, or hybrid (semantic + recommender)."""
    from hotel_assistant import rag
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
                    'results': out.fillna('').to_dict('records')}
        res = rag.retrieve(req.query, k=req.k, collection=col)
    except rag.RetrievalUnavailable as e:
        raise HTTPException(status_code=503, detail=str(e))
    info = HOTELS.set_index('hotel_id')
    closed = _closed_ids()
    out = []
    for r in res:
        hid = r['hotel_id']
        if hid in info.index and hid not in closed:
            row = info.loc[hid]
            out.append({'hotel_id': hid,
                        'hotel_name': row['hotel_name'],
                        'city': row['city'],
                        'distance': round(r['distance'], 4),
                        'snippet': r['text'][:220]})
    return {'mode': 'semantic', 'results': out}
