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


def get_collection(persist_dir=None):
    """ChromaDB with its built-in ONNX MiniLM-L6-v2 embeddings (no torch needed)."""
    import chromadb
    from chromadb.utils import embedding_functions
    client = chromadb.PersistentClient(path=persist_dir or CHROMA_DIR)
    ef = embedding_functions.DefaultEmbeddingFunction()
    return client.get_or_create_collection(
        COLLECTION_NAME, embedding_function=ef,
        metadata={'hnsw:space': 'cosine'})


def index_hotels(docs, collection=None, batch=100):
    """Embed + upsert all hotel documents. Idempotent (upsert)."""
    col = collection or get_collection()
    for i in range(0, len(docs), batch):
        chunk = docs[i:i + batch]
        try:
            col.upsert(ids=[d['id'] for d in chunk],
                       documents=[d['text'] for d in chunk],
                       metadatas=[d['metadata'] for d in chunk])
        except Exception as e:
            raise RetrievalUnavailable(f'{_EMBED_HELP} ({e})') from e
        print(f'  indexed {min(i + batch, len(docs))}/{len(docs)}')
    return col


def retrieve(query, k=10, collection=None):
    """Semantic retrieval: returns [{hotel_id, text, distance, metadata}]."""
    col = collection or get_collection()
    n = col.count()
    if n == 0 or not (query or '').strip():
        return []
    try:
        res = col.query(query_texts=[query], n_results=max(1, min(int(k), n)))
    except Exception as e:
        raise RetrievalUnavailable(f'{_EMBED_HELP} ({e})') from e
    out = []
    for i in range(len(res['ids'][0])):
        out.append({'hotel_id': res['ids'][0][i],
                    'text': res['documents'][0][i],
                    'distance': float(res['distances'][0][i]),
                    'metadata': res['metadatas'][0][i]})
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
    sem = retrieve(query, k=k_retrieve, collection=collection)
    sem_score = {r['hotel_id']: 1.0 / (1.0 + r['distance']) for r in sem}
    rec_df = rec_df.copy()
    rec_df['semantic_score'] = rec_df['hotel_id'].map(sem_score).fillna(0.0)
    rec_df['hybrid_score'] = ((1 - w_semantic) * rec_df['score']
                              + w_semantic * rec_df['semantic_score'])
    rec_df['why'] = (rec_df['why'] + ' | semantic '
                     + rec_df['semantic_score'].map(lambda s: f'{s:.2f}'))
    return (rec_df.sort_values('hybrid_score', ascending=False)
                  .head(top_n).reset_index(drop=True))
