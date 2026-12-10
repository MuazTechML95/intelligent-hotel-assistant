import pandas as pd
import pytest
from hotel_assistant import data_loader, recommender


@pytest.fixture(scope='module')
def data():
    return data_loader.load_hotels(), data_loader.load_aspect_blend()


def test_normal_query_returns_scored_rows(data):
    h, a = data
    out = recommender.recommend(h, a, city='Lahore', max_price=30000, top_n=5)
    assert 0 < len(out) <= 5
    assert list(out.columns) == recommender.OUTPUT_COLUMNS
    assert out['score'].is_monotonic_decreasing
    assert (out['city'] == 'Lahore').all()


def test_no_match_returns_empty_frame_with_columns(data):
    h, a = data
    out = recommender.recommend(h, a, city='Atlantis')
    assert out.empty
    assert list(out.columns) == recommender.OUTPUT_COLUMNS  # no KeyError for callers


def test_rating_filter_relaxes_instead_of_empty(data):
    # Gap 5: no Multan hotel is rated 5.0, so a 5.0 rating filter used
    # to return a silent empty list. Now it must relax and say so.
    # (Was Karachi + 4.99 until batch 3 rated KHI-465 Sea Shell Inn
    # 5.0, so Karachi no longer triggers the relax path.)
    h, a = data
    out = recommender.recommend(h, a, city='Multan', min_rating=5.0)
    assert not out.empty
    assert 'rating filter' in (out.attrs.get('notice') or '')


def test_amenity_filter_keeps_only_verified(data):
    # Gap 2(d): only hotels with the amenity verified 'True' survive when
    # at least one such hotel exists in the pool.
    h, a = data
    out = recommender.recommend(h, a, city='Bahawalpur',
                                amenities=['swimming_pool'], top_n=50)
    assert not out.empty
    ids = set(out['hotel_id'])
    assert ids == set(h[(h['city'] == 'Bahawalpur')
                        & (h['swimming_pool'] == 'True')]['hotel_id'])
    assert 'amenities: pool' in out.iloc[0]['why']


def test_min_price_is_applied(data):
    h, a = data
    out = recommender.recommend(h, a, max_price=50000, min_price=20000,
                                strict_price=True, top_n=50)
    assert len(out) > 0
    assert out['price_pkr'].between(20000, 50000).all()


def test_top_n_respected_and_closed_hotels_excluded(data):
    h, a = data
    out = recommender.recommend(h, a, top_n=3)
    assert len(out) == 3
    closed = h[h['verification_status'].fillna('').str.contains(
        'permanently_closed')]['hotel_id']
    full = recommender.recommend(h, a, top_n=5000)
    assert not set(closed) & set(full['hotel_id'])
    dups = h[h['verification_status'].fillna('').str.contains(
        'duplicate_of')]['hotel_id']
    assert len(dups) == 8  # batch 2: KHI-293 + FSD-012; batch 3: 6 more
    assert not set(dups) & set(full['hotel_id'])


def test_unnamed_hotel_gets_label_not_nan(data):
    h, _ = data
    assert h['hotel_name'].notna().all()
    # was 1 (BWP-003) until the Dec 2026 batch-2 enrichment identified
    # it as Qatar Hotel Bahawalpur; no hotel is unnamed anymore
    assert (h['hotel_name'] == data_loader.UNNAMED).sum() == 0


def _synthetic_pair():
    """Two identical hotels; A is strong on cleanliness, B on food."""
    hotels = pd.DataFrame([
        {'hotel_id': 'A', 'hotel_name': 'Hotel A', 'city': 'Lahore',
         'hotel_type': 'hotel', 'price_pkr_snapshot': None,
         'price_tier': None, 'overall_rating': 4.0},
        {'hotel_id': 'B', 'hotel_name': 'Hotel B', 'city': 'Lahore',
         'hotel_type': 'hotel', 'price_pkr_snapshot': None,
         'price_tier': None, 'overall_rating': 4.0},
    ])
    aspects = pd.DataFrame([
        {'hotel_id': 'A', 'aspect': 'cleanliness', 'sentiment_score': 100.0},
        {'hotel_id': 'A', 'aspect': 'food', 'sentiment_score': 20.0},
        {'hotel_id': 'B', 'aspect': 'cleanliness', 'sentiment_score': 20.0},
        {'hotel_id': 'B', 'aspect': 'food', 'sentiment_score': 100.0},
    ])
    return hotels, aspects


def test_cosine_match_applied_with_aspect_focus():
    h, a = _synthetic_pair()
    out = recommender.recommend(h, a, aspect_focus='cleanliness', top_n=2)
    assert out.iloc[0]['hotel_id'] == 'A'  # focus-matching hotel wins
    assert 'cosine' in out.iloc[0]['why']  # component is in the explanation


def test_cosine_weight_zero_is_pure_weighted_score():
    h, a = _synthetic_pair()
    out = recommender.recommend(h, a, aspect_focus='cleanliness', top_n=2,
                                cosine_weight=0)
    assert 'cosine' not in out.iloc[0]['why']
    # pure formula for A: 0.35*0.8 + 0.30*1.0 + 0.20*0.5 + 0.15*0.5 = 0.755
    assert out.iloc[0]['hotel_id'] == 'A'
    assert out.iloc[0]['score'] == 0.755
