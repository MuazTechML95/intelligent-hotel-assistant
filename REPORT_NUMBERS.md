# FYP Report — Verified Numbers Sheet (2026-10-20; final update 2026-11-02)

One page of numbers you can quote in the report and viva without fear.
Every figure below was re-verified against the actual workspace files on
2026-10-20. If a number is not on this page, do not invent it — check the
source file listed.

## 1. Datasets

**Pakistani dataset (primary)** — `data/hotels_processed.csv`
- **1,483 hotels**, 9 cities (verified row count 2026-10-20)
  - Karachi 555 · Islamabad 293 · Lahore 232 · Rawalpindi 140 ·
    Faisalabad 80 · Peshawar 76 · Multan 45 · Bahawalpur 31 · Murree 31
- Prices: **64 hotels** with exact PKR price snapshots
  (`price_pkr_snapshot`, with `price_snapshot_date` + `price_source`);
  55 added 2026-10-20 for Lahore/Bahawalpur from Google Hotels + published web rates
  (see ENRICHMENT_LOG.md); **34 hotels** with `price_tier` fallback;
  **76 hotels** with an overall rating
- Source: built from scratch via OpenStreetMap/Overpass (Batch 1:
  130 hotels Lahore + Bahawalpur), never fabricated
- 1 hotel excluded everywhere: Grand Regency (BWP-004),
  `verification_status = permanently_closed`

**Global dataset (supporting)** — `data/global/hotel515k_aggregated.csv`
- Source: https://huggingface.co/datasets/Dricz/515k-Hotel-Reviews-In-Europe
- **515,738 reviews** → **491,150** after cleaning (empty/short removed)
  → aggregated to **1,492 named hotels** (verified row count 2026-10-20)
- 6 European countries: UK, France, Spain, Italy, Austria, Netherlands
- Source data has **no real prices** (no public review dataset carries
  prices). A **simulated price layer** was added 2026-10-20 at the owner's
  direction: `price_amount` + `currency` per hotel, every row labelled
  `price_source = synthetic_demo` — never present these as real rates

## 2. BERT training (the headline result)

From `TRAINING_RESULTS.md` — user ran in Colab, T4 GPU, 2026-10-20.

- **Trained on the FULL cleaned set: 491,150 reviews**
  (442,035 train / 49,115 test, 90/10 split, seed 42)
  - NOT the 50K sample, NOT the 100K sample — quote 491,150.
- Model: `bert-base-uncased`, sequence classification, 2 labels
- Label rule: Reviewer_Score ≥ 7 → positive (1), else negative (0)
- 3 epochs, batch 16/32, fp16, max_length 256 — ~2h 55m (82,884 steps)
- **Final test accuracy: 87.37%** (eval loss 0.299)
- Per-epoch: ep1 82.94% → ep2 82.94% → ep3 **87.37%**
- Saved as `bert-hotel-515k-final` (439 MB), bundled in the Drive COMPLETE zip
- Mid-run fix worth mentioning in methodology: new `transformers`
  versions renamed the Trainer argument `tokenizer` → `processing_class`

## 3. ABSA (aspect sentiment)

- DeBERTa-v3 pre-trained ABSA (`yangheng/deberta-v3-base-absa-v1.1`),
  plain inference — no fine-tuning (framing: domain transfer vs lexicon baseline)
- Comparison the user ran (`data/absa_comparison.csv`, 197 rows):
  **65.5% agreement; 68 disagreements**, mostly baseline-Positive →
  BERT-Neutral at 0.9+ confidence (lexicon over-triggers on positive words)
- `data/hotel_aspect_transformer.csv`: **71 hotel-aspect pairs, 29 hotels**,
  scores 0–100
- Recommender weights (CORRECTED 2026-10-20 to match the code; the earlier
  line "aspect 0.5 + overall 0.2 + rating 0.2 + volume 0.1" matched no code):
  - Pakistani dataset (`recommender.py`): rating **0.35** + aspects **0.30** +
    value **0.20** + price-tier match **0.15**
  - Cosine preference match (`recommender.py`, final pass 2026-11-02): when
    the user states an aspect focus, the hotel's aspect-sentiment profile is
    matched against the user's preference vector (focus aspect = 1.0, other
    aspects = 0.25) by cosine similarity and blended at **0.10**:
    final = 0.90 × weighted score + 0.10 × cosine. Cosine is used for
    preference *direction* only — it does not replace the weighted quality
    score, because cosine is scale-invariant (a mediocre hotel pointing the
    same way as the preference vector would otherwise beat a better hotel).
    The RAG layer also uses cosine similarity (ChromaDB cosine space).
  - Aspect score blend (`main.py` / `data_loader.py`): DeBERTa-v3 **0.6** +
    lexicon baseline **0.4**
  - Global dataset (`global_data.py`): reviewer score **0.4** + positive-review
    ratio **0.3** + review volume **0.2** + hotel score **0.1**
    (Bayesian-smoothed, k=20). With the BERT sentiment file present
    (Blend A, integrated 2026-10-26) the four weights are scaled ×0.9
    (0.36 / 0.27 / 0.18 / 0.09) and the BERT positive ratio adds **0.10**.

## 4. System verification

- Backend/frontend/RAG/ABSA: **19/19 PASS** (2026-10-19)
- Frontend bug-fix round (stars() crash, modal 404, house icon, dataset
  search): **14/14 PASS** (2026-10-20), details in `FRONTEND_FIXES.md`
- Line-by-line code + security audit: clean, no XSS/SQLi/secrets (2026-10-19)
- Independent audit + fix round (2026-10-20), see `AUDIT_REPORT.md`:
  **68 backend pytest checks pass, 1 skipped** (needs embedding-model
  download) and **5 frontend tests pass**; PostgreSQL import + DB mode verified
  against a real PostgreSQL server.
- Final pass (2026-11-02): cosine preference match added to the Pakistani
  recommender (see §3) with 2 new unit tests. **25 automated checks re-run
  and passing** (7 recommender + 18 query-parser), executed directly in the
  verification environment, where pytest is not installed; the API / agent /
  database test files were covered by the 2026-10-20 audit round and their
  code is unchanged since. Cosine sanity check on the 29 aspect-profiled
  hotels: focus-aspect means in the top 10 stayed the same or improved
  slightly (staff 90.9 → 93.7, cleanliness 93.8 → 94.2) with mean ratings
  essentially unchanged — a sanity check only, **not** an accuracy claim
  (no ground truth exists for preference ranking).

## 5. What NOT to claim (honesty guardrails)

- The trained BERT is a **binary sentiment classifier** (positive/negative),
  **NOT aspect-level ABSA**. The 111-aspect signals come from the
  pre-trained Booking.com ABSA model. Report wording: "BERT sentiment
  classifier trained on 491,150 hotel reviews."
- Pakistani prices are **dated snapshots** (64 hotels), not live rates — the other 1,419 hotels show "Price unknown".
- Global prices are **simulated** (`price_source=synthetic_demo` on all 1,492 hotels), added 2026-10-20 at the owner's explicit direction — never present them as real rates.
- Integration of the trained BERT into the live recommender **is done**
  (2026-10-26): notebook 11 ran inference over all 491,150 reviews and the
  results were aggregated to `data/global/hotel_bert_sentiment.csv`
  (1,492 hotels, mean p_positive 0.8722) and blended as Blend A (see §3).
  The ranking impact was verified small (mean |Δscore| 0.012, top-5
  unchanged) — quote it as a refinement, not a transformation.

## 6. Report material already on disk

- `TRAINING_RESULTS.md` — full training record
- `DATASET_COMPARISON.md` — both datasets' problems + fixes (methodology chapter)
- `FRONTEND_FIXES.md` — bug-fix round (implementation/testing chapter)
- 14 verified IEEE references delivered 2026-10-18 (ask Muse for the file)
- `evaluation/EVALUATION_RESULTS.md` — formal recommender evaluation
  (2026-11-08): blend P@5 0.617 / P@10 0.425 / NDCG@10 0.758 / MRR 0.778
  (proxy labels, disclosed; NDCG meets the SDD 0.65 target, P@10 does not
  meet 0.70 — coverage-bound, see the file for the per-city evidence)

## 8. Gap-closing update (2026-11-17) — all numbers measured that day

- **Amenities (Gap 2):** all 31 Bahawalpur hotels researched from web
  sources; 20 hotels had a verifiable source -> 92 amenity values merged
  with provenance (amenities_source_url / date_checked=2026-11-17 /
  verification_status). Bahawalpur known counts (of 31): pool 14,
  restaurant 18, breakfast 15, wifi 16, parking 17, gym 12. Top-20 rated
  Lahore hotels also filled (110 values). Total known amenity values in
  the dataset: **218** (was 23). 11 Bahawalpur hotels honestly remain
  Unknown (no reliable online source exists for them).
- **Amenity filter (Gap 2d):** query amenities are hard filters over
  verified 'True' values; a filter that would empty the pool relaxes with
  a user-visible notice. Headline check: "Bahawalpur hotels under 10000
  with pool and restaurant" returns exactly Niagara Falls (GPB-004,
  PKR 7,500, pool+restaurant verified).
- **Rating relax (Gap 5):** "5 star hotel in Karachi" no longer returns
  an empty list; it returns ranked results + the notice "No hotels
  matched the rating filter, so it was relaxed...".
- **CF / Hybrid (Gap 1):** interactions_simulated.csv = 9,775 simulated
  interactions, 300 sessions, 12 personas, 1,209 hotels covered.
  Sampled leave-one-out evaluation (51 test sessions): CBF-only
  NDCG@10 **0.7239**, CF-only **0.2231**, Hybrid best **0.4719**
  (alpha 0.5/0.9). On this simulated data CBF wins — the personas were
  generated from the same features CBF uses (circularity, stated in
  evaluation/CF_EVALUATION.md). No claim that Hybrid beats CBF.
- **ABSA evaluation (Gap 4):** 106 hand-labelled (clause, aspect) pairs
  from the real reviews (95 Positive / 7 Neutral / 4 Negative): lexicon
  ABSA accuracy **0.8962**; Positive F1 0.9405; Negative F1 1.0000
  (support 4 — indicative only); Neutral F1 0.4211.
- **Sentiment evaluation (Gap 8a):** 35 real reviews with embedded
  reviewer ratings (31 pos / 4 neg): lexicon accuracy **0.9429**,
  BERT accuracy **0.8857** (BERT predicted all 35 positive on this
  cross-domain set; its headline remains 87.37% on its own 515K test
  split). Confusion matrices in evaluation/SENTIMENT_EVALUATION.md.
  Also fixed: models/bert-hotel-515k-final/tokenizer.json contained a
  foreign "retrieved_at" metadata line that made the tokenizer unloadable
  with current `tokenizers`; the line was removed (vocab unchanged).
- **RAG / Agent / Latency (Gap 8):** RAG Hit@5 **0.6667**, MRR **0.5842**
  (30 questions, programmatic relevance). Agent (rule-based, 30 queries):
  tool-selection accuracy **1.0000**, parameter accuracy **32/32**.
  Latency (TestClient, warm): /recommend p50 31.6 ms, /chat p50 42.3 ms,
  /search p50 568.6 ms.
- **Tests:** full suite **90 passed, 0 failed** (was 71) — includes CF,
  failure/edge, API end-to-end and a Playwright browser end-to-end test.
- **Schema:** database/schema.sql now has **6 tables** (added
  interactions + hotel_amenities) + hotels gained the 3 amenity
  provenance columns.
