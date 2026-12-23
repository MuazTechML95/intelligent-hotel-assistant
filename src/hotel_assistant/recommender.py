"""Hybrid hotel recommender (fixed + improved).

Fixes vs the old prototype:
  1. Scale mismatch fixed — user prefs and hotel features are normalized
     with ONE consistent scheme (no more MinMaxScaler vs /200 clash).
  2. Price logic fixed — inside the budget, LOWER prices score higher
     (value for money). The old code ranked pricier hotels higher.
  3. min_stars is now an actual filter (it was parsed but ignored).
  4. New real signals used: price_pkr_snapshot, price_tier,
     overall_rating, and ABSA aspect scores.

Scoring (all components 0..1, explainable):
  final = 0.35*rating + 0.30*aspects + 0.20*value + 0.15*tier_match
Hotels without a price are NOT punished when the user gives no budget;
with a budget they pass through unless strict=True.

Cosine preference match (added in the final pass): when the user states an
aspect focus (e.g. "clean hotels"), the hotel's aspect-sentiment profile is
compared with the user's preference vector (focus aspect = 1.0, other
aspects = 0.25) by cosine similarity, and the result is blended in at
weight 0.10:  final = 0.90 * weighted_score + 0.10 * cosine_match.
Cosine is used ONLY for this preference matching, where direction (which
aspects a hotel is strong in) is what matters. It does not replace the
weighted quality score: cosine is scale-invariant, so a mediocre hotel
whose profile merely points the same way as the preference vector would
otherwise outrank a much better hotel. (Cosine similarity is also what the
RAG layer uses — ChromaDB is configured with cosine space in rag.py.)
"""
import os

import numpy as np
import pandas as pd

DEFAULT_WEIGHTS = {'rating': 0.35, 'aspects': 0.30, 'value': 0.20, 'tier': 0.15}

OUTPUT_COLUMNS = ['hotel_id', 'hotel_name', 'city', 'hotel_type', 'price_pkr',
                  'price_tier', 'overall_rating', 'score', 'why',
                  # per-factor breakdown (Phase 8 explainability): the
                  # 0..1 component scores behind `score`. cosine/cf are
                  # None when that component did not apply to the row.
                  'score_rating', 'score_aspects', 'score_value',
                  'score_tier', 'score_cosine', 'score_cf']


def _rating_score(row):
    r = row.get('overall_rating')
    if pd.isna(r):
        return 0.5  # neutral when unknown — not punished, not rewarded
    return float(np.clip(r / 5.0, 0, 1))


def _aspect_score(row, aspect_profile):
    if not aspect_profile:
        return 0.5
    vals = [v for v in aspect_profile.values()
            if v is not None and not pd.isna(v)]
    if not vals:
        return 0.5
    return float(np.clip(sum(vals) / len(vals) / 100.0, 0, 1))


def _value_score(row, max_price):
    """Cheaper-inside-budget => higher score. Unknown price => neutral."""
    p = row.get('price_pkr_snapshot')
    if pd.isna(p):
        return 0.5
    p = float(p)
    if max_price and p > max_price:
        return 0.0
    if max_price:
        # linear: price 0 -> 1.0, price == max_price -> 0.3
        return float(np.clip(1.0 - 0.7 * (p / max_price), 0, 1))
    # no budget given: mild preference for cheaper (log scale)
    return float(np.clip(1.0 - np.log10(p + 1) / 6.0, 0, 1))


def _tier_score(row, prefer_tier=None):
    t = row.get('price_tier')
    if pd.isna(t):
        return 0.5
    t = float(t)
    if prefer_tier:
        return float(np.clip(1.0 - abs(t - prefer_tier) / 3.0, 0, 1))
    return 0.5


def _cosine_similarity(a, b):
    """Cosine similarity of two equal-length vectors; 0.0 if either is
    all zeros (no direction to compare)."""
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    if na == 0 or nb == 0:
        return 0.0
    return float(np.clip(np.dot(a, b) / (na * nb), 0, 1))


def _preference_cosine(profile, aspect_focus, canonical_aspects):
    """Cosine match between a hotel's aspect profile and the user's
    preference vector. The preference vector weights the focus aspect
    1.0 and every other aspect 0.25. Only aspects the hotel actually
    has a score for are compared. Returns None when there is nothing
    to compare (no profile, or the focus aspect is unknown)."""
    if not profile or aspect_focus not in canonical_aspects:
        return None
    dims = [a for a in canonical_aspects if a in profile]
    if not dims:
        return None
    hotel_vec = [float(profile[a]) / 100.0 for a in dims]
    user_vec = [1.0 if a == aspect_focus else 0.25 for a in dims]
    return _cosine_similarity(hotel_vec, user_vec)


def _empty_result():
    """Empty frame WITH the output columns, so callers that select
    columns (agent tools, API) never hit a KeyError on 'no match'."""
    return pd.DataFrame(columns=OUTPUT_COLUMNS)


def recommend(df_hotels, df_aspect, city=None, max_price=None,
              min_rating=None, max_rating=None, prefer_tier=None,
              aspect_focus=None,
              top_n=5, strict_price=False, weights=None, min_price=None,
              cosine_weight=0.10, amenities=None, cf_scores=None,
              alpha=None):
    """Return top_n hotels as a DataFrame with score + explanation.

    cosine_weight: blend weight for the cosine preference match, applied
    only when aspect_focus is given and the hotel has an aspect profile.
    Pass 0 to get the pure weighted score.

    cf_scores (Gap 1 hybrid): optional {hotel_id: CF score 0..1} from
    hotel_assistant.collaborative. When a hotel has a CF score, the final
    score becomes alpha * CBF + (1 - alpha) * CF. alpha defaults to the
    HYBRID_ALPHA env var (0.7) and is never hard-coded at call sites.
    Hotels without a CF score keep their pure CBF score (cold start)."""
    w = weights or DEFAULT_WEIGHTS
    pool = df_hotels.copy()

    # never recommend permanently closed or duplicate hotels
    if 'verification_status' in pool.columns:
        pool = pool[~pool['verification_status'].fillna('').str.contains(
            'permanently_closed|duplicate_of', case=False, na=False)]

    notices = []
    if city:
        pool = pool[pool['city'].str.lower() == city.lower()]
    if min_rating:
        rated = pool[pool['overall_rating'].fillna(0) >= min_rating]
        if not rated.empty:
            pool = rated
        elif not pool.empty:
            # Gap 5 fix: a rating/star filter must not silently return
            # nothing (e.g. "5 star hotel in Karachi" - Karachi has no
            # rated hotels at all). Relax it and say so in the notice.
            notices.append(
                'No hotels matched the rating filter, so it was relaxed; '
                'showing the best matches without a rating filter.')
    if max_rating is not None:
        # Strict, never relaxed and never padded: "less than 3 rating"
        # must return only hotels verifiably rated below 3 (unknown
        # rating cannot be verified, so it is excluded). Live bug
        # 2026-12-23 returned 3.9-5.0 hotels for this query.
        pool = pool[pool['overall_rating'].notna()
                    & (pool['overall_rating'] < max_rating)]
    price = pool['price_pkr_snapshot']
    has_price = price.notna()
    if max_price:
        if strict_price:
            pool = pool[has_price & (price <= max_price)]
        else:
            pool = pool[~has_price | (price <= max_price)]
    if min_price:  # e.g. "between 20k and 50k" -> lower bound
        price = pool['price_pkr_snapshot']
        has_price = price.notna()
        if strict_price:
            pool = pool[has_price & (price >= min_price)]
        else:
            pool = pool[~has_price | (price >= min_price)]

    # Gap 2(d): amenity hard filters. A requested amenity keeps only hotels
    # where it is verified 'True'. If that would empty the pool, the filter
    # is relaxed instead and a notice is added (never a silent empty list).
    amenity_labels = {'swimming_pool': 'pool', 'restaurant': 'restaurant',
                      'breakfast_available': 'breakfast',
                      'wifi_available': 'wifi',
                      'parking_available': 'parking',
                      'gym_available': 'gym',
                      'air_conditioning': 'air conditioning',
                      'room_service': 'room service',
                      'laundry_service': 'laundry'}
    matched_amenities = []
    for col in (amenities or []):
        if col not in pool.columns:
            continue
        have = pool[pool[col].fillna('').astype(str).str.strip() == 'True']
        label = amenity_labels.get(col, col)
        if not have.empty:
            pool = have
            matched_amenities.append(label)
        elif not pool.empty:
            notices.append(
                f'No hotel with a verified {label} matched, so the '
                f'{label} filter was relaxed.')

    if pool.empty:
        res = _empty_result()
        if notices:
            res.attrs['notice'] = ' '.join(notices)
        return res

    # aspect profiles per hotel (one groupby instead of one scan per hotel)
    grouped = df_aspect.groupby(['hotel_id', 'aspect'])['sentiment_score'] \
        .mean()
    profiles = {hid: {} for hid in pool['hotel_id'].unique()}
    for (hid, aspect), score in grouped.items():
        if hid in profiles:
            profiles[hid][aspect] = score
    canonical_aspects = (sorted(df_aspect['aspect'].unique())
                         if df_aspect is not None and not df_aspect.empty
                         and 'aspect' in df_aspect.columns else [])

    rows = []
    for _, row in pool.iterrows():
        s_r = _rating_score(row)
        s_a = _aspect_score(row, profiles[row['hotel_id']])
        s_v = _value_score(row, max_price)
        s_t = _tier_score(row, prefer_tier)
        if aspect_focus and aspect_focus in profiles[row['hotel_id']]:
            s_a = float(np.clip(
                profiles[row['hotel_id']][aspect_focus] / 100.0, 0, 1))
        final = (w['rating'] * s_r + w['aspects'] * s_a
                 + w['value'] * s_v + w['tier'] * s_t)
        why = (f"rating {s_r:.2f} | aspects {s_a:.2f} | "
               f"value {s_v:.2f} | tier {s_t:.2f}")
        if matched_amenities:
            why += ' | amenities: ' + ', '.join(matched_amenities)
        s_c = None
        if aspect_focus and cosine_weight:
            s_c = _preference_cosine(profiles[row['hotel_id']],
                                     aspect_focus, canonical_aspects)
            if s_c is not None:
                final = (1 - cosine_weight) * final + cosine_weight * s_c
                why += f" | cosine {s_c:.2f}"
        s_cf = None
        if cf_scores and row['hotel_id'] in cf_scores:
            a = (alpha if alpha is not None
                 else float(os.getenv('HYBRID_ALPHA', '0.7')))
            s_cf = float(cf_scores[row['hotel_id']])
            final = a * final + (1 - a) * s_cf
            why += f" | cf {s_cf:.2f} (hybrid alpha={a})"
        rows.append({
            'hotel_id': row['hotel_id'], 'hotel_name': row['hotel_name'],
            'city': row['city'], 'hotel_type': row['hotel_type'],
            'price_pkr': row.get('price_pkr_snapshot'),
            'price_tier': row.get('price_tier'),
            'overall_rating': row.get('overall_rating'),
            'score': round(final, 3),
            'why': why,
            'score_rating': round(s_r, 3), 'score_aspects': round(s_a, 3),
            'score_value': round(s_v, 3), 'score_tier': round(s_t, 3),
            'score_cosine': (round(s_c, 3) if s_c is not None else None),
            'score_cf': (round(s_cf, 3) if s_cf is not None else None),
        })

    out = pd.DataFrame(rows).sort_values('score', ascending=False)
    result = out.head(top_n).reset_index(drop=True)
    if notices:
        result.attrs['notice'] = ' '.join(notices)
    return result
