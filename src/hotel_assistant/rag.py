"""RAG module — real sentence-transformer embeddings + persistent ChromaDB.

Correct-way RAG (not TF-IDF):
  1. build_documents()  -> one honest text chunk per hotel, only from real data
  2. index_hotels()      -> embed with all-MiniLM-L6-v2, store in ChromaDB (persistent)
  3. retrieve()          -> semantic top-k for a query
  4. hybrid_search()     -> semantic retrieval + recommender re-rank (the "hybrid")
"""
import os
import re

import pandas as pd

MODEL_NAME = 'all-MiniLM-L6-v2'


class RetrievalUnavailable(RuntimeError):
    """Embedding model / vector index could not be used (e.g. the ONNX
    MiniLM model has not been downloaded yet and there is no internet)."""


_EMBED_HELP = (
    'Semantic search is unavailable: the embedding model could not be '
    'loaded. ChromaDB downloads the all-MiniLM-L6-v2 ONNX model (~80 MB) '
    'on first use, so the first run needs internet access.')
COLLECTION_NAME = 'hotels'
CHROMA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          '..', '..', 'data', 'chroma_db')

AMENITY_LABELS = {
    'swimming_pool': 'swimming pool', 'restaurant': 'restaurant',
    'breakfast_available': 'breakfast', 'wifi_available': 'wifi',
    'parking_available': 'parking', 'air_conditioning': 'air conditioning',
    'gym_available': 'gym', 'room_service': 'room service',
    'laundry_service': 'laundry', 'family_friendly': 'family friendly',
    'conference_facilities': 'conference facilities',
    'airport_shuttle': 'airport shuttle',
    'wheelchair_accessibility': 'wheelchair access',
    'pet_friendly': 'pet friendly',
}


def _clean_review(t):
    t = re.sub(r'\s*\[[^\]]*\]\s*$', '', str(t)).strip()
    return t[:400]


def build_documents(df_hotels, df_aspect=None, df_reviews=None):
    """Build one document per hotel. Unknowns are SKIPPED, never invented."""
    aspect_map = {}
    if df_aspect is not None:
        for hid, sub in df_aspect.groupby('hotel_id'):
            aspect_map[hid] = {r['aspect']: r['sentiment_score']
                               for _, r in sub.iterrows()}
    review_map = {}
    if df_reviews is not None:
        for hid, sub in df_reviews.groupby('hotel_id'):
            review_map[hid] = [_clean_review(t) for t in
                               sub['review_text'].tolist()[:3]]

    docs = []
    for _, row in df_hotels.iterrows():
        hid = row['hotel_id']
        parts = [f"{row['hotel_name']} is a "
                 f"{str(row.get('hotel_type', 'hotel')).replace('_', ' ')} "
                 f"in {row['city']}."]
        if pd.notna(row.get('full_address')) and str(row['full_address']).strip():
            parts.append(f"Address: {row['full_address']}.")
        if pd.notna(row.get('overall_rating')):
            parts.append(f"Rated {row['overall_rating']}/5.")
        price = row.get('price_pkr_snapshot')
        if pd.notna(price):
            try:
                parts.append(f"Price around Rs {int(float(price)):,} per night.")
            except (ValueError, TypeError):
                pass
        amens = [label for col, label in AMENITY_LABELS.items()
                 if str(row.get(col, '')).lower() == 'true']
        if amens:
            parts.append("Amenities: " + ", ".join(amens) + ".")
        asp = aspect_map.get(hid, {})
        if asp:
            s = ", ".join(f"{a} {v:.0f}/100"
                          for a, v in sorted(asp.items()))
            parts.append(f"Guest sentiment: {s}.")
        for rv in review_map.get(hid, []):
            if rv:
                parts.append(f'Guest review: "{rv}"')
        text = " ".join(parts)
        meta = {'hotel_id': str(hid), 'city': str(row.get('city', '')),
                'hotel_type': str(row.get('hotel_type', ''))}
        docs.append({'id': str(hid), 'text': text, 'metadata': meta})
    return docs


def _ensure_writable_home():
    """ChromaDB caches its ONNX embedding model under
    Path.home()/.cache/chroma/... (evaluated when chromadb is imported).
    On serverless hosts (Vercel) HOME is read-only, so point HOME at the
    temp dir first. Locally HOME is writable and nothing changes."""
    import tempfile
    home = os.path.expanduser('~')
    if not (os.path.isdir(home) and os.access(home, os.W_OK)):
        os.environ['HOME'] = tempfile.gettempdir()


# Quantized all-MiniLM-L6-v2 (23 MB) instead of ChromaDB's fp32 ONNX
# model (88 MB + 79 MB archive): on Vercel the fp32 download overflowed
# /tmp (live 2026-12-23, Errno 28) after the read-only HOME failure
# (Errno 30). Quantized embeddings match fp32 at cosine 0.994 and give
# the same top results against the existing index, so the bundled
# ChromaDB index stays valid. Embeddings are computed here and passed
# to ChromaDB explicitly; its default embedding function (and its big
# download) is never invoked.
_HF_BASE = ('https://huggingface.co/sentence-transformers/'
            'all-MiniLM-L6-v2/resolve/main/')
_QUANT_FILES = {'model_quint8_avx2.onnx': _HF_BASE + 'onnx/model_quint8_avx2.onnx',
                'vocab.txt': _HF_BASE + 'vocab.txt'}
_EMBEDDER = None


def _quantized_dir():
    return os.path.join(os.path.expanduser('~'), '.cache',
                        'hotel-assistant', 'minilm-quantized')


def _download(url, dest):
    import urllib.request
    tmp = dest + '.part'
    with urllib.request.urlopen(url, timeout=120) as resp, \
            open(tmp, 'wb') as fh:
        while True:
            chunk = resp.read(1024 * 256)
            if not chunk:
                break
            fh.write(chunk)
    os.replace(tmp, dest)


def _get_embedder():
    """Lazy (onnxruntime session, vocab) for quantized MiniLM.

    Tokenization is a small built-in BERT WordPiece implementation:
    the `tokenizers` library changed its API between versions
    (enable_truncation / encode_batch removed), which broke semantic
    search on Vercel while working locally. vocab.txt never changes.
    """
    global _EMBEDDER
    if _EMBEDDER is not None:
        return _EMBEDDER
    _ensure_writable_home()
    base = _quantized_dir()
    os.makedirs(base, exist_ok=True)
    for fname, url in _QUANT_FILES.items():
        dest = os.path.join(base, fname)
        if not os.path.exists(dest):
            _download(url, dest)
    import onnxruntime as ort
    with open(os.path.join(base, 'vocab.txt'), encoding='utf-8') as fh:
        vocab = {tok.strip(): i for i, tok in enumerate(fh)}
    sess = ort.InferenceSession(
        os.path.join(base, 'model_quint8_avx2.onnx'),
        providers=['CPUExecutionProvider'])
    _EMBEDDER = (sess, vocab)
    return _EMBEDDER


def _wordpiece_ids(text, vocab, max_len=256):
    """BERT uncased basic tokenization + WordPiece, [CLS]/[SEP] wrapped."""
    import unicodedata
    text = unicodedata.normalize('NFD', str(text).lower())
    text = ''.join(c for c in text
                   if unicodedata.category(c) != 'Mn')
    tokens = []
    for word in re.findall(r"[a-z0-9]+|[^\sa-z0-9]", text):
        if word in vocab:
            tokens.append(word)
            continue
        start, pieces, bad = 0, [], False
        while start < len(word):
            end = len(word)
            cur = None
            while start < end:
                sub = word[start:end]
                if start > 0:
                    sub = '##' + sub
                if sub in vocab:
                    cur = sub
                    break
                end -= 1
            if cur is None:
                bad = True
                break
            pieces.append(cur)
            start = end
        tokens.extend(['[UNK]'] if bad else pieces)
    ids = [vocab['[CLS]']] + [vocab[t] for t in tokens[:max_len - 2]] \
        + [vocab['[SEP]']]
    return ids


def embed_texts(texts):
    """Mean-pooled, L2-normalized MiniLM embeddings (list of lists)."""
    import numpy as np
    sess, vocab = _get_embedder()
    encs = [_wordpiece_ids(t, vocab) for t in texts]
    maxlen = max(1, max(len(e) for e in encs))
    ids = np.zeros((len(encs), maxlen), dtype=np.int64)
    mask = np.zeros_like(ids)
    types = np.zeros_like(ids)
    for i, e in enumerate(encs):
        ids[i, :len(e)] = e
        mask[i, :len(e)] = 1
    out = sess.run(None, {'input_ids': ids, 'attention_mask': mask,
                          'token_type_ids': types})[0]
    m = mask[..., None].astype(np.float32)
    emb = (out * m).sum(1) / np.maximum(m.sum(1), 1e-9)
    emb = emb / np.maximum(np.linalg.norm(emb, axis=1, keepdims=True),
                           1e-9)
    return emb.astype(np.float32).tolist()


_COLLECTION_LOCK = None


def _writable_chroma_dir():
    """Directory ChromaDB can actually open read-write.

    The bundled index lives in the repo (data/chroma_db). On Vercel
    that tree is read-only, and PersistentClient there fails
    intermittently with "Could not connect to tenant default_tenant"
    (masked by an AttributeError in ChromaDB's cleanup) — live
    2026-12-23 this turned normal /chat queries into HTTP 500s on
    some instances. Copy the small (~7 MB) bundled index to the temp
    dir once and open the copy; locally the repo dir is writable and
    is used as before."""
    if os.path.isdir(CHROMA_DIR) and os.access(CHROMA_DIR, os.W_OK):
        return CHROMA_DIR
    import shutil
    import tempfile
    dest = os.path.join(tempfile.gettempdir(),
                        'hotel-assistant-chroma_db')
    marker = os.path.join(dest, 'chroma.sqlite3')
    if not os.path.exists(marker):
        tmp = dest + '.tmp-%d' % os.getpid()
        shutil.rmtree(tmp, ignore_errors=True)
        if os.path.isdir(CHROMA_DIR):
            shutil.copytree(CHROMA_DIR, tmp)
        else:
            os.makedirs(tmp)
        try:
            os.replace(tmp, dest)
        except OSError:
            # Another instance/thread won the race; use theirs.
            shutil.rmtree(tmp, ignore_errors=True)
    return dest


def get_collection(persist_dir=None):
    """Persistent ChromaDB collection. No embedding function is attached:
    embeddings are computed by embed_texts() and passed explicitly, so
    ChromaDB never downloads its 88 MB fp32 model.

    Every failure is raised as RetrievalUnavailable so callers fall
    back to keyword search instead of returning HTTP 500."""
    global _COLLECTION_LOCK
    import threading
    if _COLLECTION_LOCK is None:
        _COLLECTION_LOCK = threading.Lock()
    with _COLLECTION_LOCK:
        _ensure_writable_home()
        try:
            import chromadb
            client = chromadb.PersistentClient(
                path=persist_dir or _writable_chroma_dir())
            try:
                return client.get_collection(COLLECTION_NAME)
            except Exception:
                return client.create_collection(
                    COLLECTION_NAME, metadata={'hnsw:space': 'cosine'})
        except RetrievalUnavailable:
            raise
        except Exception as e:
            raise RetrievalUnavailable(f'{_EMBED_HELP} ({e})') from e


def index_hotels(docs, collection=None, batch=100):
    """Embed + upsert all hotel documents. Idempotent (upsert)."""
    col = collection or get_collection()
    for i in range(0, len(docs), batch):
        chunk = docs[i:i + batch]
        try:
            col.upsert(ids=[d['id'] for d in chunk],
                       embeddings=embed_texts(
                           [d['text'] for d in chunk]),
                       documents=[d['text'] for d in chunk],
                       metadatas=[d['metadata'] for d in chunk])
        except Exception as e:
            raise RetrievalUnavailable(f'{_EMBED_HELP} ({e})') from e
        print(f'  indexed {min(i + batch, len(docs))}/{len(docs)}')
    return col


# Generic travel words carry no retrieval signal (they appear in almost
# every hotel document). Signal words — city names, amenity names
# (pool, wifi, gym, parking, restaurant, breakfast), aspect words
# (food, cleanliness, staff, location, room, value) and hotel-type words
# (guest, motel, hostel) — are deliberately NOT in this list.
_STOPWORDS = {
    'hotel', 'hotels', 'stay', 'stays', 'place', 'places', 'find',
    'best', 'good', 'nice', 'top', 'rated', 'with', 'near', 'from',
    'under', 'over', 'cheap', 'luxury', 'family', 'business',
    'romantic', 'peaceful', 'quiet', 'comfortable', 'cozy', 'weekend',
    'trip', 'wedding', 'honeymoon', 'mountains', 'northern', 'areas',
    'winter', 'view', 'explore', 'somewhere', 'want', 'need', 'show',
    'relax', 'please', 'give', 'list', 'some', 'any', 'the', 'and',
    'for', 'our', 'your', 'per', 'night', 'nights', 'room', 'rooms',
    'me', 'a', 'an', 'in', 'on', 'of', 'to', 'is', 'are', 'there',
    'here', 'looking', 'book', 'booking',
}


def _signal_tokens(text):
    """Lowercase word tokens of a query/document, minus generic words."""
    toks = set(re.findall(r'[a-z0-9]+', (text or '').lower()))
    return {t for t in toks if len(t) >= 3 and t not in _STOPWORDS}


def retrieve(query, k=10, collection=None):
    """Semantic retrieval + keyword-overlap re-rank.

    Fetches 3k semantic candidates, then re-sorts by
    combined = 0.7 * semantic_score + 0.3 * keyword_overlap, where
    semantic_score = 1 / (1 + cosine_distance) and keyword_overlap is
    the share of the query's signal words present in the document.
    This fixes amenity/city queries whose keywords the pure embedding
    ranked below the top-k (e.g. "hotel with gym in Lahore").
    Returns [{hotel_id, text, distance, metadata, keyword_overlap}].
    """
    try:
        col = collection or get_collection()
        n = col.count()
    except Exception as e:
        raise RetrievalUnavailable(f'{_EMBED_HELP} ({e})') from e
    if n == 0 or not (query or '').strip():
        return []
    fetch = max(1, min(int(k) * 3, n))
    try:
        res = col.query(query_embeddings=embed_texts([query]),
                        n_results=fetch)
    except Exception as e:
        raise RetrievalUnavailable(f'{_EMBED_HELP} ({e})') from e
    q_toks = _signal_tokens(query)
    out = []
    for i in range(len(res['ids'][0])):
        doc = res['documents'][0][i] or ''
        overlap = 0.0
        if q_toks:
            overlap = len(q_toks & _signal_tokens(doc)) / len(q_toks)
        sem = 1.0 / (1.0 + float(res['distances'][0][i]))
        out.append({'hotel_id': res['ids'][0][i],
                    'text': doc,
                    'distance': float(res['distances'][0][i]),
                    'metadata': res['metadatas'][0][i],
                    'keyword_overlap': round(overlap, 3),
                    '_combined': 0.7 * sem + 0.3 * overlap})
    out.sort(key=lambda r: r['_combined'], reverse=True)
    for r in out:
        del r['_combined']
    return out[:max(1, int(k))]


def keyword_retrieve(query, df_hotels, k=10):
    """Keyword fallback when semantic search cannot load (e.g. the ONNX
    embedding model cannot be downloaded/cached on the host).

    Scores hotels by signal-token overlap with name/city/type/address,
    tie-broken by rating. If nothing overlaps, returns the top-rated
    hotels so the user still gets a real answer instead of an error.
    Same result shape as retrieve(); distance is 1 - overlap.
    """
    if df_hotels is None or len(df_hotels) == 0:
        return []
    df = df_hotels
    if 'verification_status' in df.columns:
        df = df[~df['verification_status'].fillna('').str.contains(
            'permanently_closed|duplicate_of', case=False, na=False)]
    q_toks = _signal_tokens(query)
    scored = []
    for _, row in df.iterrows():
        text = ' '.join(str(row.get(c, '')) for c in
                        ('hotel_name', 'city', 'hotel_type',
                         'full_address'))
        overlap = (len(q_toks & _signal_tokens(text)) / len(q_toks)
                   if q_toks else 0.0)
        try:
            rating = float(row.get('overall_rating'))
        except (TypeError, ValueError):
            rating = 0.0
        if rating != rating:  # NaN
            rating = 0.0
        scored.append((overlap, rating, row, text))
    scored.sort(key=lambda t: (t[0], t[1]), reverse=True)
    out = []
    for overlap, _rating, row, text in scored[:max(1, int(k))]:
        out.append({'hotel_id': str(row['hotel_id']),
                    'text': text,
                    'distance': round(1.0 - overlap, 4),
                    'metadata': {'hotel_id': str(row['hotel_id']),
                                 'city': str(row.get('city', ''))},
                    'keyword_overlap': round(overlap, 3)})
    return out


def hybrid_search(query, df_hotels, df_aspect, k_retrieve=30, top_n=5,
                  w_semantic=0.4, collection=None, **rec_kwargs):
    """Hybrid: semantic candidates re-ranked with the recommender score.

    final = (1 - w_semantic) * recommender_score + w_semantic * semantic_score
    semantic_score = 1 / (1 + cosine_distance), in [0, 1].
    """
    from . import recommender
    rec_df = recommender.recommend(df_hotels, df_aspect, **rec_kwargs,
                                   top_n=len(df_hotels))
    if rec_df.empty:
        return rec_df
    try:
        sem = retrieve(query, k=k_retrieve, collection=collection)
    except RetrievalUnavailable:
        # Embedding model unavailable on this host: keyword fallback,
        # never surface a 503 for search.
        sem = keyword_retrieve(query, df_hotels, k=k_retrieve)
    sem_score = {r['hotel_id']: 1.0 / (1.0 + r['distance']) for r in sem}
    rec_df = rec_df.copy()
    rec_df['semantic_score'] = rec_df['hotel_id'].map(sem_score).fillna(0.0)
    rec_df['hybrid_score'] = ((1 - w_semantic) * rec_df['score']
                              + w_semantic * rec_df['semantic_score'])
    rec_df['why'] = (rec_df['why'] + ' | semantic '
                     + rec_df['semantic_score'].map(lambda s: f'{s:.2f}'))
    return (rec_df.sort_values('hybrid_score', ascending=False)
                  .head(top_n).reset_index(drop=True))
