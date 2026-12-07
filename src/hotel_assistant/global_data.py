"""Global dataset adapter — 515K Booking.com hotel reviews (Europe).

Source: https://huggingface.co/datasets/Dricz/515k-Hotel-Reviews-In-Europe
  515,738 reviews, 1,492 hotels with REAL names, scores, addresses, lat/lng.
  This ONE dataset supports the full pipeline: BERT training (reviews) ->
  aggregation -> recommendation.

  Honest data notes:
  - The source dataset has NO real prices (no public review dataset has
    prices). Per the project owner's instruction, a SIMULATED price layer
    was added for demonstration: price_amount + currency per hotel,
    price_source='synthetic_demo' in the CSV. These are NOT real rates
    and must be described as simulated wherever reported.
  - Country derived from hotel address.
"""
import os
import re

import numpy as np
import pandas as pd

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        '..', '..', 'data')

_hotels = None
_bert = None
_bert_tried = False


def _load_bert():
    """Per-hotel BERT sentiment from bert-hotel-515k-final inference.

    Returns DataFrame[['Hotel_Name', 'bert_positive_ratio']] or None when
    data/global/hotel_bert_sentiment.csv is absent (the pre-integration
    state) or malformed. Absent file -> ranking is exactly the current one.
    """
    global _bert, _bert_tried
    if _bert_tried:
        return _bert
    _bert_tried = True
    p = _p('hotel_bert_sentiment.csv')
    if not p:
        return None
    try:
        b = pd.read_csv(p)
        if ('Hotel_Name' not in b.columns
                or 'bert_positive_ratio' not in b.columns):
            print('[global] hotel_bert_sentiment.csv missing required '
                  'columns; BERT blend off.')
            return None
        _bert = b[['Hotel_Name', 'bert_positive_ratio']].copy()
        _bert = _bert.drop_duplicates('Hotel_Name')
        _bert['bert_positive_ratio'] = _bert['bert_positive_ratio'].clip(0, 1)
        print(f'[global] BERT sentiment loaded for {len(_bert):,} hotels.')
    except Exception as e:
        print(f'[global] could not load hotel_bert_sentiment.csv ({e}); '
              'BERT blend off.')
        return None
    return _bert

# weights: rating 0.4 / sentiment 0.3 / volume 0.2 / hotel_avg 0.1
W = {'rating': 0.4, 'sentiment': 0.3, 'volume': 0.2, 'hotel_avg': 0.1}
SMOOTH_K = 20          # Bayesian smoothing strength
MIN_REVIEWS = 20
GLOBAL_SCORE = 8.0     # global mean reviewer score (smoothing target)
GLOBAL_SENT = 0.85     # global mean positive ratio (smoothing target)


# ---- Global search: place resolution (fix 2026-10-26) ----
# Dataset scope is ONLY 6 European countries. Before this fix, a query
# mentioning anything else (e.g. 'UK', 'London', 'Australia') matched no
# country and silently fell back to the unfiltered global top 9. Now:
# aliases + cities resolve to a real country, and an unresolvable place
# returns a clear notice instead of wrong results.
COUNTRY_ALIASES = {
    'uk': 'United Kingdom',
    'england': 'United Kingdom',
    'great britain': 'United Kingdom',
    'britain': 'United Kingdom',
    'scotland': 'United Kingdom',
    'wales': 'United Kingdom',
    'northern ireland': 'United Kingdom',
    'holland': 'Netherlands',
    'the netherlands': 'Netherlands',
}
# Well-known cities per country. 'nice' is deliberately NOT here: it is
# also an adjective ('nice hotel'), and the dataset holds no Nice hotels
# anyway (verified: 0 France addresses/names contain 'Nice'), so a Nice
# query correctly ends in the notice instead of a wrong filter.
CITY_TO_COUNTRY = {
    'london': 'United Kingdom', 'manchester': 'United Kingdom',
    'edinburgh': 'United Kingdom', 'glasgow': 'United Kingdom',
    'liverpool': 'United Kingdom', 'birmingham': 'United Kingdom',
    'oxford': 'United Kingdom', 'cambridge': 'United Kingdom',
    'bath': 'United Kingdom', 'york': 'United Kingdom',
    'bristol': 'United Kingdom', 'brighton': 'United Kingdom',
    'leeds': 'United Kingdom', 'sheffield': 'United Kingdom',
    'newcastle': 'United Kingdom', 'cardiff': 'United Kingdom',
    'belfast': 'United Kingdom',
    'paris': 'France', 'lyon': 'France',
    'marseille': 'France', 'bordeaux': 'France', 'lille': 'France',
    'nantes': 'France', 'toulouse': 'France', 'cannes': 'France',
    'strasbourg': 'France',
    'rome': 'Italy', 'milan': 'Italy', 'venice': 'Italy',
    'florence': 'Italy', 'naples': 'Italy', 'turin': 'Italy',
    'bologna': 'Italy', 'genoa': 'Italy', 'verona': 'Italy',
    'madrid': 'Spain', 'barcelona': 'Spain', 'valencia': 'Spain',
    'seville': 'Spain', 'granada': 'Spain', 'bilbao': 'Spain',
    'malaga': 'Spain', 'alicante': 'Spain', 'cordoba': 'Spain',
    'vienna': 'Austria', 'salzburg': 'Austria', 'innsbruck': 'Austria',
    'graz': 'Austria', 'linz': 'Austria',
    'amsterdam': 'Netherlands', 'rotterdam': 'Netherlands',
    'the hague': 'Netherlands', 'utrecht': 'Netherlands',
    'eindhoven': 'Netherlands', 'groningen': 'Netherlands',
    'maastricht': 'Netherlands', 'haarlem': 'Netherlands',
}
# Words that carry no place meaning; ignored when extracting a place.
GENERIC_WORDS = {
    'best', 'hotel', 'hotels', 'top', 'cheap', 'luxury', 'find', 'show',
    'me', 'in', 'for', 'under', 'below', 'with', 'and', 'the', 'a', 'an',
    'near', 'good', 'great', 'family', 'room', 'rooms', 'stay', 'visit',
    'from', 'to', 'of', 'on', 'at', 'any', 'all',
}
# Region words that mean "the whole dataset", not one country.
REGION_WORDS = {'europe', 'european', 'eu', 'world', 'worldwide', 'anywhere'}
# Well-known places OUTSIDE the dataset, used ONLY for a bare query with
# no 'in ...' phrase (e.g. 'australia'). Anything else falls back to the
# generic global top instead of a false notice — so 'nice hotel' (the
# adjective) never triggers a notice, while 'australia' still does.
KNOWN_OUTSIDE = {
    'australia', 'germany', 'usa', 'america', 'canada', 'japan', 'china',
    'india', 'pakistan', 'turkey', 'greece', 'portugal', 'switzerland',
    'belgium', 'norway', 'sweden', 'denmark', 'finland', 'ireland',
    'russia', 'thailand', 'malaysia', 'singapore', 'egypt', 'morocco',
    'brazil', 'mexico', 'argentina', 'chile', 'sydney', 'melbourne',
    'toronto', 'tokyo', 'delhi', 'mumbai', 'berlin', 'munich', 'zurich',
    'geneva', 'athens', 'lisbon', 'porto', 'oslo', 'stockholm',
    'copenhagen', 'dublin', 'reykjavik', 'helsinki', 'warsaw', 'prague',
    'budapest', 'istanbul', 'cairo', 'bangkok', 'beijing', 'shanghai',
    'seoul', 'jakarta', 'manila', 'auckland', 'perth', 'brisbane',
    'vancouver', 'montreal', 'chicago', 'boston', 'miami', 'dallas',
    'houston', 'atlanta', 'denver', 'phoenix', 'philadelphia', 'detroit',
    'seattle', 'portland', 'austin', 'nashville', 'orlando',
    'new york', 'los angeles', 'new zealand', 'south africa',
    'united states', 'las vegas', 'san francisco', 'hong kong',
}
_address_token_map_cache = None


def _words(text):
    return re.findall(r'[a-z]+', (text or '').lower())


def _address_token_map():
    """token -> set of countries whose hotel addresses contain it (len>=4).
    Built once from the aggregated table; a token counts only if all its
    hotels sit in a single country, so generic words never resolve."""
    global _address_token_map_cache
    if _address_token_map_cache is None:
        m = {}
        df = load_global()
        for addr, c in zip(df['address'].fillna(''), df['country']):
            for w in set(_words(addr)):
                if len(w) >= 4:
                    m.setdefault(w, set()).add(c)
        _address_token_map_cache = m
    return _address_token_map_cache


def _contains(words, phrase):
    """True if phrase words appear consecutively in words. Word-based
    matching (not substring) so punctuation and hyphens cannot break it:
    'UK?', 'UK!' and 'hotels-in-nice' all behave like 'UK' / 'nice'."""
    n = len(phrase)
    return any(words[i:i + n] == phrase
               for i in range(len(words) - n + 1))


def match_country(query):
    """Resolve a query to a dataset country, or None.
    Order: full country name -> alias -> known city -> address token
    unique to one country (only when the query says 'in ...')."""
    if not query:
        return None
    words = _words(query)
    for cname in countries(200):
        if _contains(words, _words(cname)):
            return cname
    for alias, cname in COUNTRY_ALIASES.items():
        if _contains(words, _words(alias)):
            return cname
    # 'new york' must not resolve via 'york' (York is in the UK).
    blocked = {'york'} if _contains(words, ['new', 'york']) else set()
    for city, cname in CITY_TO_COUNTRY.items():
        if city in blocked:
            continue
        if _contains(words, _words(city)):
            return cname
    if 'in' in words:
        tokmap = _address_token_map()
        for w in words:
            if w in GENERIC_WORDS or w in blocked:
                continue
            cs = tokmap.get(w)
            if cs and len(cs) == 1:
                return next(iter(cs))
    return None


def extract_place(query):
    """The place a query asks about, or None for a generic query.
    Takes the words after 'in' up to the first generic word; otherwise
    the query minus generic words. Region words return None (global)."""
    if not query:
        return None
    words = _words(query)
    if 'in' in words:
        idx = words.index('in')
        following = []
        for w in words[idx + 1:idx + 4]:
            if w in GENERIC_WORDS:
                break
            following.append(w)
        if following:
            place = ' '.join(following)
            return None if place in REGION_WORDS else place
        return None
    rest = [w for w in words if w not in GENERIC_WORDS]
    if not rest:
        return None
    joined = ' '.join(rest[:2])
    if joined in KNOWN_OUTSIDE:
        return joined
    if rest[0] in KNOWN_OUTSIDE:
        return rest[0]
    return None


def _p(name):
    for cand in (os.path.join(DATA_DIR, name),
                 os.path.join(DATA_DIR, 'global', name)):
        if os.path.exists(cand):
            return cand
    return None


def load_global():
    """Load (once) and cache the aggregated 515K hotel table."""
    global _hotels
    if _hotels is None:
        p = _p('hotel515k_aggregated.csv')
        if not p:
            raise FileNotFoundError(
                'hotel515k_aggregated.csv not found in data/ — '
                'global dataset unavailable')
        _hotels = pd.read_csv(p)
        print(f'[global] {len(_hotels):,} hotels loaded (515K reviews).')
    return _hotels


def available():
    return _p('hotel515k_aggregated.csv') is not None


def _smoothed(s, n, glob, k):
    return (s * n + glob * k) / (n + k)


def recommend_global(country=None, min_rating=None, top_n=10,
                     min_reviews=None):
    """Rank hotels. Returns DataFrame matching the Pakistani output shape:
    hotel_id, hotel_name, city, hotel_type, overall_rating, price_pkr,
    score, why."""
    df = load_global().copy()
    MIN_R = min_reviews or MIN_REVIEWS
    if country:
        df = df[df['country'].str.lower() == country.lower()]
    if min_rating:
        # Reviewer scores are 0-10 but the UI/API filter is in stars (0-5),
        # exactly like the star display in the frontend. Comparing "4" to a
        # 0-10 score (min 5.1) excluded nothing. Values > 5 are taken as
        # already being on the 0-10 scale.
        min_score = min_rating * 2 if min_rating <= 5 else min_rating
        df = df[df['avg_reviewer_score'].fillna(0) >= min_score]
    df = df[df['review_count'] >= MIN_R].copy()
    if df.empty:
        return df

    n = df['review_count']
    df['s_rating'] = _smoothed(df['avg_reviewer_score'] / 10.0, n,
                               GLOBAL_SCORE / 10.0, SMOOTH_K)
    df['s_sent'] = _smoothed(df['positive_ratio'].clip(0, 1), n,
                             GLOBAL_SENT, SMOOTH_K)
    df['s_vol'] = np.log1p(n) / np.log1p(n.max())
    df['s_hotel'] = _smoothed(df['avg_hotel_score'] / 10.0, n,
                              GLOBAL_SCORE / 10.0, SMOOTH_K)
    df['score'] = (W['rating'] * df['s_rating']
                   + W['sentiment'] * df['s_sent']
                   + W['volume'] * df['s_vol']
                   + W['hotel_avg'] * df['s_hotel'])

    # BERT blend (Blend A, owner-approved 2026-10-25): the trained
    # bert-hotel-515k-final model becomes a 5th feature at weight 0.10;
    # the other four are renormalized x0.9 (0.36/0.27/0.18/0.09 + 0.10).
    # No scores file yet -> ranking is exactly the current one.
    bert = _load_bert()
    if bert is not None:
        df = df.merge(bert, on='Hotel_Name', how='left')
        df['bert_positive_ratio'] = df['bert_positive_ratio'].fillna(
            df['positive_ratio'])
        nn = df['review_count']
        df['s_bert'] = _smoothed(df['bert_positive_ratio'].clip(0, 1), nn,
                                 GLOBAL_SENT, SMOOTH_K)
        df['score'] = 0.9 * df['score'] + 0.10 * df['s_bert']

    out = df.sort_values('score', ascending=False).head(top_n).copy()
    out['hotel_id'] = 'G-' + out.index.astype(str)
    out['hotel_name'] = out['Hotel_Name']
    out['city'] = out['country']
    out['hotel_type'] = 'hotel'
    out['overall_rating'] = out['avg_reviewer_score'].round(1)
    out['price_pkr'] = None  # prices are in local currency, see price_amount
    out['price_amount'] = out['price_amount'].astype(int)
    out['currency'] = out['currency']
    out['price_source'] = out['price_source']
    out['why'] = (out['review_count'].astype(int).astype(str)
                  + ' reviews · ' + (out['positive_ratio'] * 100).round(0)
                  .astype(int).astype(str) + '% positive')
    return out[['hotel_id', 'hotel_name', 'city', 'hotel_type',
                'overall_rating', 'price_pkr', 'price_amount', 'currency',
                'price_source', 'score', 'why']]


def hotel_detail_global(hotel_id):
    """Full detail for a G-<idx> hotel (for the modal)."""
    df = load_global()
    try:
        idx = int(hotel_id[2:])
    except (ValueError, IndexError):
        return None
    if idx not in df.index:
        return None
    r = df.loc[idx]
    return {
        'hotel_id': hotel_id,
        'hotel_name': r['Hotel_Name'],
        'city': r['country'],
        'hotel_type': 'hotel',
        'overall_rating': round(float(r['avg_reviewer_score']), 1),
        'price_pkr': None,
        'price_amount': int(r['price_amount']),
        'currency': r['currency'],
        'price_source': r['price_source'],
        'review_count': int(r['review_count']),
        'address': r['address'],
        'latitude': float(r['lat']),
        'longitude': float(r['lng']),
        'sample_reviews': r['sample_reviews'],
        'aspects': {
            'positive reviews': round(float(r['positive_ratio']) * 100, 1),
            'review score': round(float(r['avg_reviewer_score']) * 10, 1),
        },
        'dataset': 'global',
    }


def countries(limit=30):
    """Top countries for the frontend dropdown."""
    df = load_global()
    return df['country'].value_counts().head(limit).index.tolist()
