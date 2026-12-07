# Recommender Evaluation — Results (run 2026-11-08)

Formal evaluation of the Intelligent Hotel Assistant recommender, executed
exactly as designed in `evaluation/RECOMMENDER_EVAL_PLAN.md` (prepared
2026-10-20). Reproduce with: `python evaluation/run_evaluation.py`
(raw outputs in `evaluation/results/`).

## Method — proxy relevance (disclosed)

There is no click/conversion data, so relevance labels are derived from the
dataset itself — standard practice for an FYP, stated openly in the report:

1. **Must-match:** correct city; if the query states a budget, the hotel must
   have a known PKR price snapshot within it. A hotel with **no price data
   cannot confirm a budget and is labelled not relevant** for budget queries
   (conservative; 15 of 110 blend top-10 slots were excluded for this reason
   alone — see sensitivity note).
2. **Then relevant if:** normalized `overall_rating >= 0.70` of its scale,
   **or** the queried aspect's blended ABSA score `>= 60`.
   *Correction to the plan, verified against the data:* the plan's ">= 7"
   assumed a 10-point scale; `hotels_processed.csv` actually stores
   Google-style ratings **out of 5** (min 3.48, max 5.0, `rating_scale`
   column), so the equivalent threshold 0.70 of scale (= 3.5/5) is used.
3. **Graded relevance for NDCG:** grade 2 if rating >= 0.85 of scale or the
   queried aspect >= 75; grade 1 if relevant; else 0. NDCG@10 is normalized
   against the ideal ranking of the **whole candidate pool** for the query
   (every hotel in the city graded by the same rule), not just the returned
   list — the stricter, non-inflated form.
4. Labels use the **blend** aspect profiles as one fixed yardstick for all
   three variants, so no variant grades its own homework.

**Variants** (the API's `aspect_source`): V1 `blend` (the FYP recommender),
V2 `transformer` (DeBERTa-v3 only), V3 `baseline` (lexicon only).
Queries are parsed by the project's own `query_parser` and ranked by the
project's own `recommender.recommend`, exactly as the live API calls them.

## Headline results — Pakistani recommender (12 queries)

| Variant | P@5 | P@10 | NDCG@10 | MRR |
|---|---|---|---|---|
| **V1 blend (FYP default)** | **0.617** | **0.425** | **0.758** | 0.778 |
| V2 transformer only | 0.617 | 0.425 | 0.740 | 0.792 |
| V3 lexicon baseline | 0.600 | 0.417 | 0.749 | 0.792 |

Per-query (V1 blend):

| # | Query | Results | P@5 | P@10 | NDCG@10 | MRR |
|---|---|---|---|---|---|---|
| 1 | hotels in Lahore under 30000 | 10 | 1.000 | 1.000 | 0.818 | 1.000 |
| 2 | 5 star hotel in Karachi | **0** | 0.000 | 0.000 | 0.000 | 0.000 |
| 3 | budget hotel in Bahawalpur | 10 | 1.000 | 0.900 | 0.877 | 1.000 |
| 4 | hotel with good food in Lahore | 10 | 1.000 | 1.000 | 0.954 | 1.000 |
| 5 | clean hotel in Islamabad | 10 | 1.000 | 0.500 | 1.000 | 1.000 |
| 6 | hotel in Murree | 10 | 0.600 | 0.300 | 1.000 | 1.000 |
| 7 | luxury hotel in Islamabad under 60000 | 10 | 0.600 | 0.300 | 0.951 | 1.000 |
| 8 | hotel in Peshawar | 10 | 0.000 | 0.000 | 0.000 | 0.000 |
| 9 | family hotel in Multan | 10 | 0.800 | 0.400 | 1.000 | 1.000 |
| 10 | hotel with good staff in Karachi | 10 | 0.200 | 0.100 | 0.500 | 0.333 |
| 11 | cheap hotel in Faisalabad | 10 | 0.800 | 0.400 | 1.000 | 1.000 |
| 12 | hotel in Rawalpindi under 20000 | 10 | 0.400 | 0.200 | 1.000 | 1.000 |

Sensitivity (disclosed, not the headline): excluding Query 2 — which returns
zero results, see Finding 3 — the blend means rise to P@5 0.673, P@10 0.464,
NDCG@10 0.827, MRR 0.848.

## Why P@10 is low — it is a data-coverage result, not (mainly) a ranking result

A hotel can only be labelled relevant if it carries a rating or an aspect
profile. Coverage of the 1,483-hotel catalogue is thin and uneven:

| City | Hotels | Rated | Rated ≥ 0.70 | Priced | Aspect-profiled |
|---|---|---|---|---|---|
| Lahore | 232 | 39 | 39 | 38 | 3 |
| Bahawalpur | 31 | 15 | 15 | 10 | 8 |
| Islamabad | 293 | 5 | 5 | 3 | 3 |
| Rawalpindi | 140 | 5 | 4 | 3 | 3 |
| Murree | 31 | 4 | 3 | 2 | 3 |
| Multan | 45 | 4 | 4 | 2 | 2 |
| Faisalabad | 80 | 4 | 4 | 2 | 2 |
| **Karachi** | **555** | **0** | **0** | 3 | 3 |
| **Peshawar** | **76** | **0** | **0** | 1 | 2 |

**Karachi (555 hotels) and Peshawar (76) have zero rated hotels**, so no
result there can ever earn a rating-based label; Karachi's staff query (Q10)
found exactly one profiled hotel with staff ≥ 60 in its top-10. Meanwhile
**NDCG@10 = 1.000 on five queries** (5, 6, 9, 11, 12): wherever labelable
hotels exist in a city, the recommender already ranks them in ideal order.
The ranking is right; the catalogue's quality signals are what is missing.

## Findings

1. **Against the SDD targets:** NDCG@10 **0.758 ≥ 0.65 target — met.**
   Precision@10 **0.425 < 0.70 target — not met** under this conservative
   proxy rule, for the coverage reasons above. Both numbers, and this
   explanation, belong in the thesis as-is.
2. **The three aspect variants are indistinguishable** (P@10 0.417–0.425).
   With aspect profiles for only 29 hotels, the variant choice rarely
   changes a top-10. The blend stays the default because its aspect
   estimates average two independent sources (the most robust estimate),
   not because it won this test. Honest null result.
3. **Real defect found — Query 2 returns nothing.** "5 star hotel in
   Karachi" parses to a rating ≥ 4.5 filter; Karachi has no rated hotels at
   all, so the API returns an empty list instead of relaxing the filter.
   Recommended fix (future work): when a star/rating filter empties the
   pool, fall back to the unfiltered ranking with a notice — the same
   pattern the global path already uses for unknown places.
4. **Query 8 (Peshawar) is a structural zero** — 0 rated hotels in the city.
   No ranking change can fix it; only data enrichment can.
5. **Budget honesty cost:** 15 of 110 blend top-10 slots (13.6%) were
   labelled not-relevant solely because the hotel has no recorded price.
   This is the disclosed price of the project's no-fabrication rule.

## Global recommender — BERT ablation (Blend A on vs off)

`recommend_global` top-10 per country, with and without
`hotel_bert_sentiment.csv` (the trained BERT's per-hotel sentiment):

| Country | Top-10 overlap | P@10 (BERT on) | P@10 (BERT off) |
|---|---|---|---|
| United Kingdom | 10/10 | 1.000 | 1.000 |
| France | 9/10 | 1.000 | 1.000 |
| Spain | 10/10 | 1.000 | 1.000 |
| Italy | 10/10 | 1.000 | 1.000 |
| Austria | 10/10 | 1.000 | 1.000 |
| Netherlands | 10/10 | 1.000 | 1.000 |

(Global proxy relevance: `avg_reviewer_score >= 7.5`.) The trained BERT
feature is a **small, safe refinement** — it changes at most one top-10 slot
in one country and never degrades the proxy precision — consistent with the
merge-day verification (mean |Δscore| 0.012). Its value is that a model the
author trained himself (87.37% test accuracy) genuinely participates in the
ranking, not that it overturns it. The global proxy threshold saturates
(top hotels are nearly all ≥ 7.5), so P@10 cannot separate the two settings;
the overlap and score deltas are the informative numbers here.

## Human spot-check — status

`evaluation/SPOT_CHECK.md` is prepared (Queries 1, 4, 10 × top-5, blend).
The owner's 15 hand labels (~10 minutes) are **still to be filled in**;
the proxy-vs-human agreement percentage will be appended here when they are.
Until then, all numbers above are proxy-labelled only and are reported as such.

## LLM (Ollama) backend — live verification (2026-11-08)

The `OllamaBackend` was exercised end-to-end with a real local LLM
(Ollama 0.40.15 + Qwen2.5-1.5B-Instruct GGUF, imported locally because
registry.ollama.ai was unreachable from the test machine; the project's
default model remains llama3.1, pulled normally on the owner's PC).

Test prompt: "clean hotels in Lahore under 50000 rupees". The model called
`recommend_hotels` with the correct arguments `{city: Lahore,
max_price: 50000}` and composed its answer **only** from the tool output:
all 5 hotel names, prices, ratings and scores match the recommender's own
output exactly (0.807 / 0.785 / 0.728 / 0.720 / 0.718) — no fabricated
hotels, prices or scores. One defect found and fixed in this test: the
backend label was hardcoded to "ollama/llama3.1" regardless of the model
in use; it now reports the actual model. Not exercised in this run: the
`search_hotels` (ChromaDB) tool, because chromadb is not installed in the
test machine's Python — RAG retrieval itself was verified in earlier
sessions, and the owner's PC environment installs the backend
requirements (including chromadb).

## Bottom line for the thesis

The recommender ranks the hotels it has quality signals for in essentially
ideal order (NDCG@10 0.758, target met; five queries at a perfect 1.000),
and its headline precision is bounded by catalogue coverage — 76 of 1,483
hotels rated, 29 aspect-profiled, Karachi and Peshawar unrated — not by
ranking errors. The evaluation also surfaced one genuine product defect
(the unrelaxed 5-star filter, Finding 3) and confirms the trained-BERT
feature as a small, non-degrading refinement (ablation above).
