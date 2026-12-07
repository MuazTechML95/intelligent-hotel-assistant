"""Gap 1 tests: item-item CF, cold start, and the hybrid blend."""
import pandas as pd
import pytest

from hotel_assistant import collaborative, recommender


def _inter(rows):
    return pd.DataFrame(rows, columns=["session_id", "hotel_id",
                                       "interaction_type", "rating"])


@pytest.fixture(scope="module")
def model():
    rows = [
        # S1 and S2 share taste (H1, H2, H3); S5 bridges H1/H2 -> H4
        ("S1", "H1", "like", None), ("S1", "H2", "like", None),
        ("S1", "H3", "bookmark", None),
        ("S2", "H1", "like", None), ("S2", "H2", "like", None),
        ("S2", "H3", "rating", 5.0),
        ("S5", "H1", "like", None), ("S5", "H2", "like", None),
        ("S5", "H4", "like", None),
        # S3 has a different taste cluster
        ("S3", "H5", "like", None), ("S3", "H6", "like", None),
        ("S3", "H7", "bookmark", None),
        # S4 is a cold session: a single weak interaction
        ("S4", "H1", "view", None),
    ]
    return collaborative.build_model(_inter(rows))


def test_cf_ranks_bridged_hotel_above_unrelated(model):
    scores = model.cf_scores("S1")
    assert scores, "warm session must get CF scores"
    assert "H1" not in scores  # never recommend what the session consumed
    assert scores["H4"] > 0
    assert scores["H4"] >= scores.get("H5", 0)


def test_cold_start_returns_no_cf_scores(model):
    assert model.cf_scores("S4") == {}       # too few positive interactions
    assert model.cf_scores("UNKNOWN") == {}  # unknown session


def test_implicit_weights():
    df = _inter([("S", "H1", "view", None), ("S", "H1", "click", None),
                 ("S", "H2", "rating", 4.0), ("S", "H3", "dislike", None)])
    mat, s_ids, h_ids = collaborative.implicit_matrix(df)
    prof = {h: float(mat[0, j]) for j, h in enumerate(h_ids)}
    assert prof["H1"] == 3.0   # view 1 + click 2
    assert prof["H2"] == 4.0   # explicit rating value
    assert prof["H3"] == -2.0  # dislike


def _tiny_hotels():
    return pd.DataFrame([
        {"hotel_id": "H1", "hotel_name": "Alpha", "city": "Lahore",
         "hotel_type": "hotel", "overall_rating": 4.0,
         "price_pkr_snapshot": 10000.0, "price_tier": 2.0},
        {"hotel_id": "H2", "hotel_name": "Beta", "city": "Lahore",
         "hotel_type": "hotel", "overall_rating": 4.0,
         "price_pkr_snapshot": 10000.0, "price_tier": 2.0},
    ])


def _empty_aspects():
    return pd.DataFrame(columns=["hotel_id", "aspect", "sentiment_score"])


def test_hybrid_blend_formula():
    h = _tiny_hotels()
    base = recommender.recommend(h, _empty_aspects(), city="Lahore",
                                 top_n=2).set_index("hotel_id")["score"]
    out = recommender.recommend(h, _empty_aspects(), city="Lahore",
                                top_n=2, cf_scores={"H1": 1.0, "H2": 0.0},
                                alpha=0.5).set_index("hotel_id")
    assert out.loc["H1", "score"] == pytest.approx(
        0.5 * base["H1"] + 0.5 * 1.0, abs=0.002)
    assert out.loc["H2", "score"] == pytest.approx(
        0.5 * base["H2"] + 0.5 * 0.0, abs=0.002)
    assert "cf 1.00" in out.loc["H1", "why"]


def test_no_cf_scores_means_pure_cbf():
    h = _tiny_hotels()
    a = recommender.recommend(h, _empty_aspects(), city="Lahore", top_n=2)
    b = recommender.recommend(h, _empty_aspects(), city="Lahore", top_n=2,
                              cf_scores=None)
    assert list(a["score"]) == list(b["score"])
