#!/usr/bin/env python3
"""
Gap 1 evaluation - CBF vs CF vs Hybrid on the SIMULATED interactions.

Protocol (sampled leave-one-out, seeded):
  - Sessions are split 80/20 (train/test) with a fixed seed.
  - Item-item CF similarity is trained on TRAIN sessions only.
  - For each test session with >= 4 positive hotels (implicit >= 3):
    hold out its strongest positive hotel; the rest is its profile.
    Candidates = held-out hotel + 49 random hotels from the session's
    cities (excluding profile hotels).
  - CBF scores come from the real recommender on the candidate subset;
    CF scores from the trained similarity; Hybrid blends min-max
    normalized scores with alpha in 0.0..1.0 (alpha=1 -> pure CBF,
    alpha=0 -> pure CF).
  - Metrics: Precision@10, Recall@10 (= Hit@10, one relevant item),
    NDCG@10, averaged over test sessions.

HONESTY NOTE: the interactions are SIMULATED from personas built on the
same hotel features the CBF uses, so results may be optimistic / circular.
They show the hybrid mechanism works; they are NOT evidence about real
users. See evaluation/CF_EVALUATION.md (generated) for the numbers.

Usage: python evaluation/run_cf_evaluation.py
"""
import pathlib
import random
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np
import pandas as pd

from hotel_assistant import collaborative, data_loader, recommender

SEED = 7
K = 10
NEGATIVES = 49


def metrics(ranked, relevant):
    hits = [i for i, h in enumerate(ranked[:K]) if h == relevant]
    if not hits:
        return 0.0, 0.0, 0.0
    rank = hits[0] + 1
    return 1.0 / K, 1.0, 1.0 / np.log2(rank + 1)


def minmax(scores, keys):
    vals = [scores.get(k, 0.0) for k in keys]
    lo, hi = min(vals), max(vals)
    span = (hi - lo) or 1.0
    return {k: (scores.get(k, 0.0) - lo) / span for k in keys}


def main():
    rng = random.Random(SEED)
    hotels = data_loader.load_hotels()
    aspects = data_loader.load_aspect_blend()
    inter = collaborative.load_interactions(
        ROOT / "data" / "interactions_simulated.csv")

    sessions = sorted(inter["session_id"].unique())
    rng.shuffle(sessions)
    cut = int(0.8 * len(sessions))
    train_ids, test_ids = set(sessions[:cut]), sessions[cut:]
    model = collaborative.build_model(inter[inter["session_id"].isin(train_ids)])
    hotel_city = dict(zip(hotels["hotel_id"], hotels["city"]))

    # implicit profile per test session
    mat, s_ids, h_ids = collaborative.implicit_matrix(
        inter[inter["session_id"].isin(test_ids)])
    profiles = {}
    for i, s in enumerate(s_ids):
        profiles[s] = {h_ids[j]: float(mat[i, j])
                       for j in np.nonzero(mat[i])[0]}

    alphas = [round(a / 10, 1) for a in range(11)]
    agg = {a: [] for a in alphas}
    used = 0
    for s in test_ids:
        prof = profiles.get(s, {})
        positives = {h: w for h, w in prof.items() if w >= 3}
        if len(positives) < 4:
            continue
        held = max(sorted(positives), key=lambda h: positives[h])
        if held not in model.hotel_index:
            continue
        profile = {h: w for h, w in prof.items() if h != held}
        cities = {hotel_city.get(h) for h in profile if hotel_city.get(h)}
        neg_pool = [h for h in hotels["hotel_id"]
                    if hotel_city.get(h) in cities
                    and h not in prof and h != held
                    and h in model.hotel_index]
        if len(neg_pool) < NEGATIVES:
            continue
        cand = [held] + rng.sample(neg_pool, NEGATIVES)
        cand_df = hotels[hotels["hotel_id"].isin(cand)]
        cbf_out = recommender.recommend(cand_df, aspects, top_n=len(cand))
        cbf = dict(zip(cbf_out["hotel_id"], cbf_out["score"]))
        cf = model.cf_scores_for_profile(profile, candidates=cand)
        cbf_n = minmax(cbf, cand)
        cf_n = minmax(cf, cand)
        for a in alphas:
            blended = {h: a * cbf_n[h] + (1 - a) * cf_n[h] for h in cand}
            ranked = sorted(cand, key=lambda h: blended[h], reverse=True)
            agg[a].append(metrics(ranked, held))
        used += 1

    rows = []
    for a in alphas:
        arr = np.array(agg[a]) if agg[a] else np.zeros((1, 3))
        rows.append({"alpha": a,
                     "method": ("CBF only" if a == 1.0 else
                                "CF only" if a == 0.0 else "Hybrid"),
                     "sessions": used,
                     "precision@10": round(float(arr[:, 0].mean()), 4),
                     "recall@10": round(float(arr[:, 1].mean()), 4),
                     "ndcg@10": round(float(arr[:, 2].mean()), 4)})
    out = pd.DataFrame(rows)
    out_path = ROOT / "evaluation" / "results" / "cf_evaluation.csv"
    out.to_csv(out_path, index=False)
    best = out.loc[out["ndcg@10"].idxmax()]
    cols = list(out.columns)
    table = ["| " + " | ".join(cols) + " |",
             "|" + "---|" * len(cols)]
    for _, r in out.iterrows():
        table.append("| " + " | ".join(str(r[c]) for c in cols) + " |")
    md = ["# CF / Hybrid Evaluation (Gap 1)", "",
          f"Test sessions evaluated: **{used}** (sampled leave-one-out, "
          f"seed {SEED}; {NEGATIVES} sampled negatives per session).", "",
          *table, "",
          f"Best NDCG@10: **{best['ndcg@10']}** at alpha={best['alpha']} "
          f"({best['method']}).", "",
          "**Honesty note:** interactions are SIMULATED (personas built on "
          "the same hotel features the CBF uses), so these numbers may be "
          "optimistic / circular. They demonstrate that the hybrid "
          "mechanism works end-to-end; they are not evidence about real "
          "users. No claim is made that Hybrid beats CBF unless the table "
          "above shows it.", ""]
    (ROOT / "evaluation" / "CF_EVALUATION.md").write_text("\n".join(md))
    print(out.to_string(index=False))
    print(f"\nSaved: {out_path} and evaluation/CF_EVALUATION.md "
          f"({used} test sessions)")


if __name__ == "__main__":
    main()
