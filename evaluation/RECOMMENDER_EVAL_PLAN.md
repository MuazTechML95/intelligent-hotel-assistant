# Recommender Evaluation Plan (PREPARED 2026-10-20 — design only, no runs yet)

## Why this exists

The final FYP report needs an evaluation chapter with real metrics
(precision@k and friends). The recommender currently has none — this plan
makes the experiment concrete and runnable in one sitting. No new data
collection, no new tools: everything runs against the existing API.

## Method (honest proxy evaluation)

There is no click/conversion data, so relevance is judged from the dataset
itself — standard practice for an FYP, and the report must say so:
"relevance labels are proxy labels derived from the dataset; we spot-checked
them manually (see § Human spot-check)."

**Relevance rule** for a (query, hotel) pair:
1. MUST match: correct city/country; if the query states a budget, the
   hotel's price (snapshot or tier) must be within it. Failing this =
   not relevant, no matter the score.
2. THEN relevant if any of: `overall_rating >= 7` (Pakistani) /
   `avg_reviewer_score >= 7.5` (global) / the queried aspect's score >= 60.

**Metrics:** Precision@5 and Precision@10 per query, averaged per variant.
Optional: mean reciprocal rank of the first relevant hit.

**Variants** (all already live via the API `aspect_source` parameter):
- V1 hybrid default (`blend`) — the actual FYP recommender
- V2 DeBERTa-v3 only (`transformer`)
- V3 lexicon baseline (`baseline`)

## 12 test queries (grounded in the real data)

City counts: Karachi 555 · Islamabad 293 · Lahore 232 · Rawalpindi 140 ·
Faisalabad 80 · Peshawar 76 · Multan 45 · Bahawalpur 31 · Murree 31.
64 hotels carry exact PKR snapshots; the parser understands "under 30000".

| # | Query | Tests |
|---|-------|-------|
| 1 | hotels in Lahore under 30000 | budget filter, best-priced city (38 priced) |
| 2 | 5 star hotel in Karachi | tier filter, largest city |
| 3 | budget hotel in Bahawalpur | small city, priced coverage exists (10) |
| 4 | hotel with good food in Lahore | aspect: food |
| 5 | clean hotel in Islamabad | aspect: cleanliness |
| 6 | hotel in Murree | small-city recall (31) |
| 7 | luxury hotel in Islamabad under 60000 | high-budget band |
| 8 | hotel in Peshawar | mid-size city (76) |
| 9 | family hotel in Multan | intent wording, small city (45) |
| 10 | hotel with good staff in Karachi | aspect: staff |
| 11 | cheap hotel in Faisalabad | cheapest city (~6.9k avg) |
| 12 | hotel in Rawalpindi under 20000 | budget + mid city (140) |

Run each query against V1/V2/V3, take top-10, label with the relevance rule,
compute P@5/P@10. ~1 hour of focused work, most of it labeling.

## Human spot-check (makes it viva-proof)

Owner hand-labels 3 queries × top-5 (15 judgments, ~10 min) as
relevant/not-relevant. Report the agreement between proxy labels and human
labels. One honest sentence in the report beats a page of undefended numbers.

## Deliverable

`EVAL_RESULTS.md`: one table (12 queries × 3 variants × P@5/P@10), the mean
per variant, the spot-check agreement, and two lines of interpretation.
That table IS the evaluation chapter's core figure.

## After BERT integration (if the owner says go)

Re-run V1 with the bert feature on/off = V1a/V1b ablation. The delta is the
honest answer to "did your trained model help the rankings?" — small or
zero is a fine, publishable result next to the 87.37% training accuracy.
