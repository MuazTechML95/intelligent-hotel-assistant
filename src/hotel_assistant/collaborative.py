"""Collaborative Filtering (Gap 1) - item-item CF over user interactions.

The system has no real users yet, so the interaction data is SIMULATED
(scripts/generate_interactions.py, every row source='simulated'). The CF
component itself is standard and data-agnostic: if a real interactions table
is ever loaded, the same code applies unchanged.

Method:
  - Interactions are converted to implicit scores per (session, hotel):
    view=1, click=2, like=3, bookmark=4, dislike=-2, and an explicit
    'rating' interaction contributes its 1-5 rating value.
  - Item-item cosine similarity is computed over the session x hotel matrix.
  - A session's CF score for a candidate hotel is the similarity-weighted
    average of the session's positively-interacted hotels, normalized to
    [0, 1] across the candidate set.
  - Cold start: a session with fewer than MIN_POSITIVE positive interactions
    gets NO CF scores ({}), and the caller falls back to content-based only.
"""
import numpy as np
import pandas as pd

IMPLICIT_WEIGHTS = {"view": 1.0, "click": 2.0, "like": 3.0,
                    "bookmark": 4.0, "dislike": -2.0}
MIN_POSITIVE = 3


def load_interactions(path):
    """Load an interactions CSV with the schema of database/schema.sql."""
    return pd.read_csv(path)


def implicit_matrix(df):
    """Return (matrix, session_ids, hotel_ids): summed implicit scores."""
    d = df.copy()
    d["implicit"] = [
        float(r) if t == "rating" else IMPLICIT_WEIGHTS.get(t, 0.0)
        for t, r in zip(d["interaction_type"], d["rating"].fillna(0))
    ]
    mat = (d.groupby(["session_id", "hotel_id"])["implicit"].sum()
           .unstack(fill_value=0.0))
    return mat.to_numpy(dtype=float), list(mat.index), list(mat.columns)


class CFModel:
    def __init__(self, df):
        self.matrix, self.session_ids, self.hotel_ids = implicit_matrix(df)
        self.hotel_index = {h: i for i, h in enumerate(self.hotel_ids)}
        self.session_index = {s: i for i, s in enumerate(self.session_ids)}
        # item-item cosine similarity (columns = hotels)
        norms = np.linalg.norm(self.matrix, axis=0)
        norms[norms == 0] = 1.0
        unit = self.matrix / norms
        self.sim = unit.T @ unit
        np.fill_diagonal(self.sim, 0.0)
        self.n_sessions = len(self.session_ids)
        self.n_hotels = len(self.hotel_ids)

    def session_profile(self, session_id):
        """{hotel_id: implicit} for one session ({} if unknown)."""
        i = self.session_index.get(session_id)
        if i is None:
            return {}
        row = self.matrix[i]
        return {self.hotel_ids[j]: float(row[j])
                for j in np.nonzero(row)[0]}

    def cf_scores_for_profile(self, profile, candidates=None):
        """{hotel_id: score in [0,1]} from an explicit {hotel_id: implicit}
        profile. Used for live sessions and for evaluation sessions whose
        profile is known but which are not part of the trained matrix."""
        positive = {h: w for h, w in profile.items()
                    if w > 0 and h in self.hotel_index}
        if len(positive) < MIN_POSITIVE:
            return {}
        cand = [h for h in (candidates or self.hotel_ids)
                if h in self.hotel_index and h not in profile]
        if not cand:
            return {}
        h_idx = [self.hotel_index[h] for h in positive]
        w = np.array([positive[h] for h in positive], dtype=float)
        sims = self.sim[np.ix_([self.hotel_index[c] for c in cand], h_idx)]
        denom = np.abs(sims).sum(axis=1)
        denom[denom == 0] = 1.0
        scores = (sims @ w) / denom
        scores = np.clip(scores, 0.0, None)
        if scores.max() > 0:
            scores = scores / scores.max()
        return {c: float(s) for c, s in zip(cand, scores)}

    def cf_scores(self, session_id, candidates=None):
        """{hotel_id: score in [0,1]} for candidate hotels.

        Empty dict means cold start / unknown session -> caller must fall
        back to content-based ranking only."""
        return self.cf_scores_for_profile(
            self.session_profile(session_id), candidates)


def build_model(df):
    return CFModel(df)
