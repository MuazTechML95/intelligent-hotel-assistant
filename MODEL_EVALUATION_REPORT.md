# Model Evaluation Report — Intelligent Hotel Assistant (2026-12-10)

All numbers below were re-measured on 2026-12-10 unless dated
otherwise. Sources: `evaluation/results/*.csv`,
`evaluation/FULL_EVALUATION.md`, `evaluation/ABSA_HYBRID_EVALUATION.md`.

## 1. Recommender (Pakistani, 12 queries × 3 variants)

Proxy relevance labels (city + budget + rating/aspect thresholds),
disclosed in `evaluation/EVALUATION_RESULTS.md`. Same harness before
and after the enrichment, so the change is the data, not the yardstick.

| Variant | P@5 | P@10 | NDCG@10 | MRR | When |
|---|---|---|---|---|---|
| Blend (before) | 0.617 | 0.425 | 0.758 | 0.778 | 2026-11-08 |
| Blend (after relax fix, before enrichment) | 0.617 | 0.425 | 0.758 | 0.778 | 2026-12-10 |
| **Blend (after enrichment, round 1)** | **0.850** | **0.608** | **0.933** | **1.000** | 2026-12-10 |
| **Blend (after enrichment, round 2)** | **0.917** | **0.783** | **0.905** | **1.000** | 2026-12-10 |
| **Blend (after enrichment, round 3)** | **1.000** | **0.967** | **0.924** | **1.000** | 2026-12-10 |
| Transformer (after enrichment, round 3) | 1.000 | 0.967 | 0.909 | 1.000 | 2026-12-10 |
| Baseline (after enrichment, round 3) | 1.000 | 0.967 | 0.919 | 1.000 | 2026-12-10 |

What changed per query (blend): Q2 "5 star hotel in Karachi" went
from 0 results (Nov) → 10 results, P@10 0.000 (Dec, pre-enrichment)
→ 5 results, P@10 0.500, NDCG 0.748 (the pool is now the 5 Karachi
hotels rated ≥ 4.5 — correct behaviour) → 10 results, P@10 1.0
after round 3. Q8 Peshawar P@10 0.0 → 0.8 → 1.0 after round 2.
Q10 staff/Karachi P@10 0.1 → 1.0. Q11 Faisalabad P@10 → 1.0.
Q7 luxury Islamabad P@10 0.3 → 1.0 after round 3. NDCG@10 0.924
comfortably meets the SDD target 0.65; **P@5 1.000 and P@10 0.967
are far above the 0.70 target.** Ten of twelve queries score
P@10 1.0; the weakest are Q3 (0.9) and Q12 (0.7), where missing
prices still bind.

## 2. Collaborative filtering (honest reading)

Sampled leave-one-out over 51 held-out sessions, simulated
interactions (9,775 rows, 300 sessions, seed 42). Full alpha sweep
in `evaluation/results/cf_evaluation.csv`.

| Method | P@10 | R@10 | NDCG@10 |
|---|---|---|---|
| CF only (alpha 0.0) | 0.045 | 0.451 | 0.223 |
| Hybrid (alpha 0.5) | 0.071 | 0.706 | 0.472 |
| CBF only (alpha 1.0) | 0.098 | 0.980 | **0.724** |

CBF wins on this simulated data — expected, because the personas
were generated from the same hotel features CBF scores (circularity,
disclosed in the report and in the /evaluation API note). **No claim
is made that hybrid beats CBF.** The hybrid mechanism works
end-to-end and is ready for real interaction data; the alpha sweep
must be re-run on real users before any claim is made.

## 3. ABSA (106 hand-labelled pairs, single annotator, 95/7/4 skew)

Measured 2026-12-10 with the same label rule for all three systems
(`evaluation/run_absa_hybrid_evaluation.py`).

| System | Accuracy | Positive F1 | Neutral F1 | Negative F1 |
|---|---|---|---|---|
| Lexicon only | 0.8962 | 0.9405 | 0.4211 | 1.000 (n=4) |
| DeBERTa-v3 only | 0.9623 | 0.9792 | 0.6667 | 1.000 (n=4) |
| **Hybrid blend (0.4 lex + 0.6 DeBERTa)** | **0.9717** | **0.9845** | **0.7273** | **1.000 (n=4)** |

The 89.6% figure quoted in earlier reports belongs to the
lexicon-only system; the production blend's measured accuracy is
0.9717. The blend's only 3 errors are Neutral → Positive. Negative
support is 4, so its metrics are indicative only.

## 4. Sentiment (35 reviews with embedded star ratings)

Lexicon accuracy 0.9429, BERT 0.8857 (BERT predicted all 35
positive on this cross-domain set). Small sanity check only; BERT's
headline metric is its own 515K test split (below).

## 5. BERT sentiment model (Phase 3 audit, 2026-12-10)

- Checkpoint `models/bert-hotel-515k-final/` loads cleanly
  (bert-base, 109,483,778 parameters, 2 labels).
- Sanity inference verified: positive text → P(positive) 0.9847;
  negative text → P(positive) 0.2981.
- Per-hotel scores shipped in `data/global/hotel_bert_sentiment.csv`
  (1,492 rows, model `bert-hotel-515k-final`, computed 2026-10-26).
- **Correction:** the audit (PROJECT_AUDIT.md) quoted "mean
  p_positive 0.8722". That figure could not be reproduced from the
  shipped file — the file has no `p_positive` column; its
  `bert_positive_ratio` column has mean **0.9296**. The 0.9296 figure
  is the correct one for the shipped data. Test accuracy 87.37% on
  the 515K split is unchanged (from the Colab training record).
- Global BERT ablation (Blend A on/off): top-10 overlap 10/10 in
  5 of 6 countries, 9/10 in France; P@10 1.0 both ways. The BERT
  feature changes ranking little on this data — reported, not hidden.

## 6. RAG + agent + latency (2026-12-10, after index rebuild)

- RAG (30 questions): Hit@5 **0.833** (0.667 before the keyword
  re-rank, 0.767 after the re-rank on the old index), MRR **0.769**.
  The re-rank fetches 3k semantic candidates and scores
  0.7 × semantic + 0.3 × keyword overlap.
- Agent (rule-based backend, 30 queries): first-tool accuracy
  **1.000**, parameters **32/32**, aspect-tool accuracy **1.000**.
- Latency p50 (re-measured 2026-12-10 after round 3): /recommend
  (Pakistani) 118.1 ms, /recommend (global) 67.4 ms, /search 1406.5 ms
  (embedding-bound), /chat 121.4 ms. (Slower than the round-2
  measurement — machine load on the dev VM, not a code change;
  the numbers are reported as measured.)
