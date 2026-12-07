# BERT 515K Inference + Recommender Integration Plan (APPROVED by owner 2026-10-25 — Blend A)

## Status update (2026-10-25, owner-approved)
- Blend chosen: **A — BERT as a 5th feature at weight 0.10**, other four renormalized x0.9.
- Verified live global weights in `src/hotel_assistant/global_data.py`: rating 0.4 / sentiment 0.3 / volume 0.2 / hotel_avg 0.1 → after Blend A: 0.36 / 0.27 / 0.18 / 0.09 + bert 0.10. (The weight question in the original plan concerned the Pakistani recommender, not the global path used here.)
- Backend merge code is implemented in `global_data.py` (`_load_bert` + Blend A block): it activates only when `data/global/hotel_bert_sentiment.csv` exists; without that file the ranking is unchanged.
- Inference notebook ready: `colab/11_bert_inference_515k.ipynb` (owner runs on Colab T4, ~15 min) → `review_bert_scores.csv` → `scripts/aggregate_bert_sentiment.py` → `data/global/hotel_bert_sentiment.csv`.
- UI change shipped alongside: top 3 results carry a "⭐ Recommended for you" badge; generic recommendation wording is gone from the search UI.

## Completion (2026-10-26, verified)
- Inference run by owner on Colab T4: 491,150 reviews scored, 1,492 hotels covered, mean p_positive 0.8722.
- Aggregated: `data/global/hotel_bert_sentiment.csv` (1,492 hotels, n sum 491,150; join vs `hotel515k_aggregated.csv`: 0 missing, 0 extra).
- Blend A live: BERT ON vs OFF — mean |score delta| 0.012, max 0.024; top-5 identical (global/Austria/UK); top-10 differs only by a 9th/10th swap; full-ranking mean |move| 13.3 places (dense ranking, expected).
- Austria baseline OFF reproduced exactly (Stefanie 0.9408, Kaiserhof 0.9306, Capricorno 0.9271) → ON: 0.9443 / 0.9355 / 0.9321.
- Drive COMPLETE zip refreshed with notebook 11 + `hotel_bert_sentiment.csv` (same file id).
- Note: live uvicorn /health + /recommend battery could not run in this environment (uvicorn/fastapi not installed); ranking verified at module level — re-run the app on the owner's PC as usual.

## What this stage is

Run the trained `bert-hotel-515k-final` model over all 491,150 cleaned global
reviews, aggregate per-hotel sentiment, and blend it into the global
recommender as a live feature. This is the "BERT ko app me live jorna" item
from the remaining-work list — the single biggest undeployed piece of the FYP.

## Verified starting facts (do not re-derive)

- Model: `bert-hotel-515k-final`, BertForSequenceClassification
  (bert-base-uncased), 439 MB, 5 files. Binary sentiment, label rule
  Reviewer_Score >= 7 → positive. Test accuracy **87.37%** (49,115 test
  reviews). Trained 2026-10-20 on Colab T4, ~2h55m. Location: local
  `models/bert-hotel-515k-final/`, Drive MyDrive root, and inside the
  COMPLETE zip. (Source: REPORT_NUMBERS.md §2)
- Global data: 515,738 raw → **491,150 cleaned** → **1,492 hotels**
  (`data/global/hotel515k_aggregated.csv`). The current `positive_ratio`
  column is **score-derived** (fraction of reviews with score >= 7) — model
  inference has NOT been run. (Verified 2026-10-20 against the CSV.)
- The cleaned 491K review texts are NOT in this workspace (only the
  per-hotel aggregates). Notebook 10 loads + cleans from HuggingFace inline.
- Current global ranking uses weighted scoring over aspect/overall/rating/
  volume signals (documented config: aspect 0.5, overall 0.2, rating 0.2,
  volume 0.1 — REPORT_NUMBERS.md §3). NOTE: the local
  `src/hotel_assistant/recommender.py` shows a different default scheme
  (rating 0.35/aspects 0.30/value 0.20/tier 0.15) — verify which config the
  live backend actually loads before blending.

## Recommended route: inference in the user's Colab, merge here

Running 491K BERT inferences on this CPU-only workspace would take ~4+ hours
and is not viable. The user's Colab (T4) already has the data-loading and
cleaning code from notebook 10 — inference there is ~5–15 minutes batched.

### Step 1 — Inference (owner, Colab, ~15–20 min)
Reopen the notebook-10 environment, load `bert-hotel-515k-final` from Drive,
add one inference cell:
- batch 64–128, max_length 256, fp16
- for each of the 491,150 cleaned reviews: `p_positive` (softmax probability)
- save `review_bert_scores.csv`: `review_hash, hotel_name, p_positive`
  (hash, not raw text, keeps the file small)
- upload the CSV to the Drive `hotel_assistant_data` folder and tell Muse

### Step 2 — Per-hotel aggregation (Muse, minutes)
From `review_bert_scores.csv` build `data/global/hotel_bert_sentiment.csv`:
`hotel_name, bert_positive_ratio, bert_mean_conf, n_reviews_scored,
model_version=bert-hotel-515k-final, date_computed`
- `bert_positive_ratio` = fraction of reviews with p_positive >= 0.5
- `bert_mean_conf` = mean p_positive (a 0–1 sentiment strength)
- never overwrite the score-derived columns — keep both for the comparison

### Step 3 — Blend into the recommender (Muse, ~20 min + tests)
- `data_loader`: load `hotel_bert_sentiment.csv`, join on hotel_name
- `recommender`: new feature `bert_sentiment` (= bert_positive_ratio)
- Blend options (owner picks one):
  - **A (recommended): add as 5th feature, weight 0.10**, renormalize the
    other four ×0.9. Rankings stay stable; the trained model is live and
    demonstrable; report gets an honest ablation table (with vs without).
  - **B: replace the `overall` component** with bert sentiment (keeps 4
    features). Cleaner story: "overall sentiment now comes from our own
    trained model."
- Default OFF behind a flag until the owner approves the blend (same pattern
  as the earlier DeBERTa rollout: API keeps working, switch is explicit).
- Smoke tests: same queries under old/new weights, record top-5 diffs;
  verify /health, /recommend on both datasets, rebuild + re-verify zip.

## Honest framing (for the decision and the report)

- **Main payoff is the end-to-end story, not ranking magic.** The model was
  trained to predict score>=7, so `bert_positive_ratio` will correlate
  strongly with the existing `avg_reviewer_score` feature. Expect small
  ranking changes — and say so. The viva win is: "we trained our own model
  on 491K reviews and deployed it in the recommender," plus a genuinely
  interesting report artifact: per-hotel **model-vs-score disagreement**
  (hotels where the text sentiment diverges from the numeric scores).
- **Report wording stays:** "BERT sentiment classifier trained on 491,150
  hotel reviews (87.37% test accuracy), deployed for per-review scoring" —
  never "BERT ABSA".
- No new data collection, no API spend, no account needed. The only cost is
  ~20 minutes of the owner's Colab time.

## Go / no-go is the owner's call

Reply "go bert integration" (plus blend option A or B) and the merge starts.
Reply "skip" and this file stays as the documented plan; the report keeps the
current honest line that integration is a listed future step.
