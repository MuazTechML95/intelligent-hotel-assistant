"""Natural-language query parser (improved).

Extracts: city, max_price (PKR), min_rating, price_tier preference,
amenities, aspect_focus from a user query.

Fixes vs the old prototype:
  - understands PKR amounts ("8000", "20k", "50 thousand", "1.5 lakh",
    "under 15000")
  - understands "between X and Y" (also with k / thousand)
  - min_stars/min_rating now actually flows into the recommender
"""
import re

CITIES = ['lahore', 'karachi', 'islamabad', 'rawalpindi', 'peshawar',
          'faisalabad', 'multan', 'bahawalpur', 'murree']

AMENITY_MAP = {
    'wifi': 'wifi_available', 'wi-fi': 'wifi_available',
    'internet': 'wifi_available',
    'pool': 'swimming_pool', 'swimming': 'swimming_pool',
    'parking': 'parking_available',
    'restaurant': 'restaurant', 'dining': 'restaurant',
    'gym': 'gym_available', 'fitness': 'gym_available',
    'ac': 'air_conditioning', 'air condition': 'air_conditioning',
    'breakfast': 'breakfast_available',
    'room service': 'room_service', 'laundry': 'laundry_service',
}

ASPECT_WORDS = {
    'food': ['food', 'meal', 'breakfast', 'taste', 'dining', 'menu'],
    'cleanliness': ['clean', 'hygiene', 'neat', 'dirty', 'spotless'],
    'staff': ['staff', 'service', 'helpful', 'polite', 'receptionist'],
    'location': ['location', 'area', 'central', 'nearby', 'close'],
    'room': ['room', 'bed', 'comfortable', 'spacious'],
    'value': ['cheap', 'budget', 'expensive', 'value for money', 'sasta'],
}


_UNIT_MULT = {'k': 1000, 'thousand': 1000, 'hazar': 1000, 'hazaar': 1000,
              'lakh': 100000, 'lac': 100000}
_NUM = r'(\d[\d,]*(?:\.\d+)?)'
_UNIT = r'(k|thousand|hazaar|hazar|lakhs?|lacs?)?'


def _amount(num, unit):
    """'50' + 'thousand' -> 50000 ; '20' + 'k' -> 20000 ; '8000' -> 8000."""
    n = float(num.replace(',', ''))
    mult = _UNIT_MULT.get((unit or '').lower().rstrip('s'), 1)
    return int(round(n * mult))


def _parse_money(q):
    """Return (max_price, min_price) in PKR or (None, None).

    Understands: "between 20k and 50k", "under 15000", "below 50 thousand",
    "30000 se kam", "50000 tak", "rs 20000", "20000 pkr", "20k", "1.5 lakh"
    and (as a last resort) a bare number >= 1000 such as "Lahore 8000".
    """
    # "between 20000 and 50000" / "between 20k and 50k" / "from 20k to 50k"
    m = re.search(r'(?:between|from)\s+' + _NUM + r'\s*' + _UNIT +
                  r'\s+(?:and|to)\s+' + _NUM + r'\s*' + _UNIT + r'\b', q)
    if m:
        u1 = m.group(2) or m.group(4)  # "20 and 50k" -> both in thousands
        a, b = _amount(m.group(1), u1), _amount(m.group(3), m.group(4))
        return max(a, b), min(a, b)
    # "under 15000" / "below 50 thousand" / "up to 30k" / "within 20000"
    m = re.search(r'(?:under|below|less than|max|maximum|upto|up to|within|'
                  r'budget(?: of| is)?)\s*(?:rs\.?|pkr)?\s*' + _NUM +
                  r'\s*' + _UNIT + r'\b', q)
    if m:
        amount = _amount(m.group(1), m.group(2))
        # "below 3 rating" / "rating under 3" / "under 3 stars" is a
        # rating, not PKR 3 (a real budget is never <= 5 rupees).
        if amount <= 5 and re.search(r'\b(?:star|rating)\b', q):
            pass
        else:
            return amount, None
    # Roman Urdu: "30000 se kam", "50000 tak", "50 hazar tak"
    m = re.search(_NUM + r'\s*' + _UNIT + r'\s*(?:se kam|tak)\b', q)
    if m:
        return _amount(m.group(1), m.group(2)), None
    # currency hint before or after: "rs 20000", "pkr 20k", "20000 rupees"
    m = (re.search(r'(?:rs\.?|pkr|rupees?)\s*' + _NUM + r'\s*' + _UNIT +
                   r'\b', q) or
         re.search(_NUM + r'\s*' + _UNIT + r'\s*(?:rs\b|pkr\b|rupees?\b)',
                   q))
    if m:
        return _amount(m.group(1), m.group(2)), None
    # "20k", "50 thousand", "1.5 lakh"
    m = re.search(_NUM + r'\s*(k|thousand|hazaar|hazar|lakhs?|lacs?)\b', q)
    if m:
        return _amount(m.group(1), m.group(2)), None
    # bare number such as "Lahore 8000" (ignore "4 star", "rating 4.5")
    for m in re.finditer(r'(?<![\d.,])(\d{1,3}(?:,\d{3})+|\d{4,})(?![\d,.])'
                         r'(?!\s*(?:star|stars|rating))', q):
        v = int(m.group(1).replace(',', ''))
        if v >= 1000:
            return v, None
    return None, None


def parse(query):
    q = (query or '').lower().strip()
    q = re.sub(r'(\d)\s*-\s*stars?\b', r'\1 star', q)  # "5-star" -> "5 star"
    out = {'city': None, 'max_price': None, 'min_price': None,
           'min_rating': None, 'max_rating': None, 'prefer_tier': None,
           'amenities': [], 'aspect_focus': None}

    for city in CITIES:
        if city in q:
            out['city'] = city.capitalize()
            break

    out['max_price'], out['min_price'] = _parse_money(q)

    m = re.search(r'(\d(?:\.\d+)?)\s*star', q)
    if m:
        out['min_rating'] = float(m.group(1)) - 0.5  # 4-star ~= 3.5+ rating
    m = re.search(r'rating\s*(?:above|over|>=?)\s*(\d(?:\.\d+)?)', q)
    if m:
        out['min_rating'] = float(m.group(1))
    m = re.search(r'(?:more than|above|over|at least)\s*(\d(?:\.\d+)?)'
                  r'\s*(?:star|rating)\b', q)
    if m and out['min_rating'] is None:
        out['min_rating'] = float(m.group(1))

    # Max rating: "less then 3 rating", "below 3 stars", "rating under 3",
    # "3 sa kam wali rating", "rating 3 se kam". Live bug 2026-12-23:
    # "weak hotel less then 3 rating" had no max-rating parse at all, so
    # it fell through to semantic search and returned 3.9-5.0 hotels.
    _LESS = r'(?:less\s+th[ae]n|below|under|lower\s+th[ae]n|<=?)'
    m = (re.search(_LESS + r'\s*(\d(?:\.\d+)?)\s*(?:star|rating)\b', q)
         or re.search(r'rating\s*(?:' + _LESS + r')\s*(\d(?:\.\d+)?)', q)
         or re.search(r'(\d(?:\.\d+)?)\s*(?:se|sa)\s*kam\b[^.]*\brating\b',
                      q)
         or re.search(r'\brating\b[^.]*?(\d(?:\.\d+)?)\s*(?:se|sa)\s*kam\b',
                      q))
    if m:
        out['max_rating'] = float(m.group(1))
        # "below 3 star" is not a 3-star minimum either: drop the
        # star-derived min (max-0.5) and any min that contradicts max.
        if out['min_rating'] is not None and (
                out['min_rating'] >= out['max_rating']
                or out['min_rating'] == out['max_rating'] - 0.5):
            out['min_rating'] = None
    elif re.search(r'\b(?:weak|low[-\s]rated|low\s+rating|poor\s+rating|'
                   r'bad\s+rating|kam\s+rating)\b', q):
        # "weak hotel" / "kam rating wala hotel" with no number given:
        # low-rated means under 3 on the 0-5 scale.
        out['max_rating'] = 3.0

    if any(w in q for w in ['cheap', 'sasta', 'budget', 'economical']):
        out['prefer_tier'] = 2
    elif any(w in q for w in ['luxury', '5 star', 'five star', 'premium']):
        out['prefer_tier'] = 4

    for key, col in AMENITY_MAP.items():
        # whole words only: bare 'ac' used to match inside "Karachi",
        # "place", "spacious" ... and add a bogus air-conditioning filter
        if re.search(r'\b' + re.escape(key) + r'\b', q) \
                and col not in out['amenities']:
            out['amenities'].append(col)

    for asp, words in ASPECT_WORDS.items():
        if any(w in q for w in words):
            out['aspect_focus'] = asp
            break
    return out
