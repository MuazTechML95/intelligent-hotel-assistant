#!/usr/bin/env python3
"""
Gap 1 - Simulated interaction data for the Collaborative Filtering component.

WHY SIMULATED: the system has no real users yet, so no real interaction data
exists. This script creates a reproducible (fixed seed), clearly labelled
SIMULATED dataset: a set of traveller personas, each generating sessions that
interact with hotels matching their preferences. Every row is marked
source='simulated'. CF results computed on this data are indicative only and
may be optimistic / circular - they are NOT evidence about real users.

Personas prefer hotels by: city, price tier, overall rating, aspect sentiment
(from the blended ABSA profiles), and amenities. Exploration picks and noise
hotels (often disliked) keep the data from being perfectly clean.

Output: data/interactions_simulated.csv with the interactions-table columns:
interaction_id, session_id, hotel_id, interaction_type, rating, timestamp,
source. Importable into PostgreSQL via database/schema.sql.

Usage: python scripts/generate_interactions.py [--sessions-per-persona 25]
"""
import argparse
import csv
import pathlib
import random
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

SEED = 42

PERSONAS = [
    # name, tier_pref (None=any), aspect_focus, amenity_wants, rating_weight
    ("budget_traveller", 1, None, [], 0.4),
    ("value_hunter", 2, "value", [], 0.6),
    ("food_lover", None, "food", ["restaurant"], 0.5),
    ("cleanliness_focused", None, "cleanliness", [], 0.7),
    ("luxury_seeker", 4, "room", ["swimming_pool", "gym_available"], 0.9),
    ("family_trip", 2, "location", ["swimming_pool", "restaurant"], 0.6),
    ("business_traveller", 3, "location", ["wifi_available"], 0.7),
    ("backpacker", 1, None, ["wifi_available"], 0.3),
    ("comfort_seeker", 3, "room", ["breakfast_available"], 0.8),
    ("staff_matters", None, "staff", [], 0.6),
    ("pool_lover", None, None, ["swimming_pool"], 0.5),
    ("city_explorer", None, "location", [], 0.5),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sessions-per-persona", type=int, default=25)
    ap.add_argument("--out", default=str(ROOT / "data"
                                         / "interactions_simulated.csv"))
    args = ap.parse_args()

    import pandas as pd
    from hotel_assistant import data_loader

    rng = random.Random(SEED)
    hotels = data_loader.load_hotels()
    aspects = data_loader.load_aspect_blend()
    profiles = {}
    if aspects is not None and not aspects.empty:
        for (hid, asp), s in aspects.groupby(
                ["hotel_id", "aspect"])["sentiment_score"].mean().items():
            profiles.setdefault(hid, {})[asp] = float(s)

    hotels = hotels[~hotels["verification_status"].fillna("").str.contains(
        "permanently_closed", case=False, na=False)]
    cities = sorted(hotels["city"].dropna().unique())
    city_weights = {c: len(hotels[hotels["city"] == c]) for c in cities}
    all_records = hotels.to_dict("records")

    def raw_match(hotel, persona):
        _, tier_pref, focus, wants, r_w = persona
        rating = hotel.get("overall_rating")
        s = 0.35 * r_w * ((rating / 5.0) if pd.notna(rating) else 0.3)
        tier = hotel.get("price_tier")
        if tier_pref is not None and pd.notna(tier):
            s += 0.25 * (1.0 - abs(float(tier) - tier_pref) / 3.0)
        prof = profiles.get(hotel["hotel_id"], {})
        if focus and focus in prof:
            s += 0.25 * (prof[focus] / 100.0)
        for w_ in wants:
            if str(hotel.get(w_, "")).strip() == "True":
                s += 0.075
        return s

    rows = []
    n = 0
    base_ts = 1757000000  # ~2025-09; spread over ~75 days below

    def add(session_id, hotel_id, itype, ts, rating=""):
        nonlocal n
        n += 1
        rows.append({
            "interaction_id": f"INT-{n:06d}",
            "session_id": session_id,
            "hotel_id": hotel_id,
            "interaction_type": itype,
            "rating": rating,
            "timestamp": pd.to_datetime(ts, unit="s").strftime(
                "%Y-%m-%d %H:%M:%S"),
            "source": "simulated",
        })

    for p_idx, persona in enumerate(PERSONAS):
        for s_idx in range(args.sessions_per_persona):
            session_id = f"SIM-P{p_idx + 1:02d}-S{s_idx + 1:03d}"
            home_cities = rng.choices(
                cities, weights=[city_weights[c] for c in cities],
                k=rng.choice([1, 1, 2]))
            pool = [h for h in all_records if h["city"] in home_cities]
            scored = sorted(
                ((raw_match(h, persona) + rng.uniform(0, 0.08), h)
                 for h in pool),
                key=lambda t: t[0], reverse=True)
            if not scored:
                continue
            lo, hi = scored[-1][0], scored[0][0]
            span = (hi - lo) or 1.0

            def sat(score):
                return (score - lo) / span

            # picks: strong matches + a few exploration picks from mid ranks
            picks = scored[:25]
            if len(scored) > 30:
                picks += rng.sample(scored[25:80], k=min(5, len(scored) - 25))
            rng.shuffle(picks)
            picks = picks[:rng.randint(8, 14)]
            # ~10% noise: random hotels the persona did not look for
            if rng.random() < 0.5:
                for h in rng.sample(all_records, k=rng.randint(1, 2)):
                    picks.append((raw_match(h, persona), h))

            for score, hotel in picks:
                st = sat(score)
                ts = base_ts + rng.randint(0, 75 * 24 * 3600)
                hid = hotel["hotel_id"]
                add(session_id, hid, "view", ts)
                if rng.random() < 0.8:
                    add(session_id, hid, "click", ts)
                if rng.random() < 0.15 + 0.6 * st:
                    add(session_id, hid, "like", ts)
                if rng.random() < 0.35 * st:
                    add(session_id, hid, "bookmark", ts)
                if st > 0.35 and rng.random() < 0.5:
                    val = round(1 + 4 * st + rng.uniform(-0.6, 0.6))
                    add(session_id, hid, "rating", ts,
                        rating=str(min(5, max(1, val))))
                if st < 0.35 and rng.random() < 0.4 * (1 - st):
                    add(session_id, hid, "dislike", ts)

    rng.shuffle(rows)
    for i, r in enumerate(rows, start=1):
        r["interaction_id"] = f"INT-{i:06d}"
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    sessions = len({r["session_id"] for r in rows})
    print(f"{args.out}: {len(rows)} interactions, {sessions} sessions, "
          f"{len(PERSONAS)} personas, seed={SEED}, source='simulated'")


if __name__ == "__main__":
    main()
