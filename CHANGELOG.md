# Changelog — Intelligent Hotel Assistant

## 2026-12-10 — Batch-3 data enrichment, four big cities

### Data
- 1,158 unrated hotels researched (Karachi 542, Islamabad 288,
  Lahore 193, Rawalpindi 135) by four city coordinators (17 chunk
  researchers), every value with a source URL; a 13-hotel retry
  round added 2 more ratings. Rated hotels 199 → **510**
  (503 active), priced 112 → **213** (210 active). Research files:
  `data/enrichment_research_2026-12-10_BATCH3_*.csv` (combined in
  `..._BATCH3_combined.csv`).
- Catalogue fixes (`scripts/fix_catalogue_issues_2026-12-10_BATCH3.py`):
  6 new duplicate pairs flagged (KHI-435 → KHI-433, KHI-124 →
  KHI-123, ISB-015 → ISB-017, ISB-128 → ISB-109, ISB-135 → ISB-134,
  ISB-183 → ISB-182); 11 hotels flagged permanently closed;
  KHI-433 upgraded to the stronger source — 3.9/5 (49 reviews,
  Trip.com) → 4.5/5 (22,709 reviews, Google) + PKR 32,351.
- Merge bug found and fixed: a pandas round-trip wrote counts and
  prices as floats ("134.0"), which the merge script's integer
  check rejected (first dry run: only 4 rows). Rebuilt the
  combined file with the csv module; rolled back a premature
  4-row apply from the script's backup; correct apply merged
  318 rows.
- Excluded honestly: 840 hotels with no rating and no price found;
  2 ratings dropped (RWP-071, GRW-012 — Staezy unverified, no
  review count); 3 prices dropped (no source URL recorded).
- Tests updated: dataset-stats counts (rated 503, priced 210,
  active 1,461, closed 14, duplicates 8) and the rating-relax
  test (Karachi + 4.99 no longer triggers it — KHI-465 Sea Shell
  Inn is rated 5.0 — so the test now uses Multan + 5.0).

### Models & evaluation
- Recommender re-evaluated: blend P@5 0.917 → **1.000**, P@10 0.783
  → **0.967**, NDCG@10 0.905 → **0.924**, MRR 1.000. Ten of twelve
  queries now score P@10 1.0 (weakest Q3 0.9, Q12 0.7). RAG
  unchanged (Hit@5 0.833, MRR 0.771); agent 1.000. ChromaDB index
  rebuilt (1,483 docs).
- Tests still **92 passed**.

## 2026-12-10 — Batch-2 data enrichment, five smaller cities

### Data
- 228 unrated hotels researched (Bahawalpur 16, Murree 27, Multan
  41, Faisalabad 76, Peshawar 68) by five research agents, every
  value with a source URL; a 10-hotel retry round added 2 more
  ratings. Rated hotels 95 → **199** (198 active), priced 73 →
  **112** (111 active). Research files:
  `data/enrichment_research_2026-12-10_BATCH2_*.csv` (combined in
  `..._BATCH2_combined.csv`).
- Catalogue fixes (`scripts/fix_catalogue_issues_2026-12-10.py`):
  KHI-293 "Marriot Hotel" → duplicate of KHI-294; FSD-012 →
  duplicate of FSD-011; KHI-433 "Ramada" is **not** a duplicate of
  KHI-432 — KHI-432 is Ramada by Wyndham Karachi Creek, KHI-433 is
  Ramada Plaza by Wyndham Karachi Airport (both renamed, KHI-433
  rated 3.9/5 Trip.com); BWP-003 identified as Qatar Hotel
  Bahawalpur (4.0, PKR 4,950) — no hotel is unnamed anymore;
  MUR-008 Lady Roberts Mess and PEW-073 Khalil Comrade Hostel
  flagged permanently closed.
- Excluded honestly: 12 rows dropped on quality grounds (6
  Faisalabad CAUTION rows, 2 low-confidence maps.me ratings,
  3 Peshawar banquet halls, 1 closed hostel); MUX-029's price
  dropped (expired 30 Nov 2026); price ranges merged at their lower
  bound with the full range in the notes.
- `duplicate_of` filter added in `backend/main.py`,
  `src/hotel_assistant/agent.py`, `src/hotel_assistant/recommender.py`
  and `evaluation/run_full_evaluation.py`; `GET /dataset-stats` now
  reports `duplicate_hotels` (2) and `permanently_closed` (3);
  active hotels 1,478 of 1,483.

### Models & evaluation
- Recommender re-evaluated: blend P@5 0.850 → **0.917**, P@10 0.608
  → **0.783 (SDD 0.70 target met for the first time)**, NDCG@10
  0.933 → **0.905**, MRR 1.000. RAG unchanged (Hit@5 0.833,
  MRR 0.769); agent 1.000. ChromaDB index rebuilt (1,483 docs).
- Tests still **92 passed** (count assertions updated to the new
  coverage: rated 198, priced 111, active 1,478; duplicate
  exclusion tested).

## 2026-12-10 — Master audit improvements (commit 8868d57)

### Data
- Karachi + Peshawar enrichment: 19 new Google ratings, 9 new PKR
  prices (3 prices updated by newer observations), all with source
  URLs and dates. Rated hotels 76 → **95**, priced 64 → **73**.
  Pipeline: `scripts/enrich_pakistani_hotels.py` (validates, backs
  up, merges with provenance). Research:
  `data/enrichment_research_2026-12-10.csv`.
- ChromaDB index rebuilt from the enriched data (1,483 documents).

### Models & evaluation
- Recommender re-evaluated: blend P@5 0.617 → **0.850**, P@10 0.425
  → **0.608**, NDCG@10 0.758 → **0.933**, MRR 0.778 → **1.000**.
- RAG keyword re-rank (0.7 semantic + 0.3 keyword overlap): Hit@5
  0.667 → **0.833**, MRR 0.584 → **0.769**.
- ABSA hybrid accuracy measured for the first time on the 106-pair
  gold set: lexicon 0.8962, DeBERTa-v3 0.9623, **blend 0.9717**
  (Neutral F1 0.4211 → 0.7273).
- BERT checkpoint verified (loads, 109.5M params, sane inference).
  Correction: shipped CSV mean `bert_positive_ratio` is 0.9296, not
  the 0.8722 quoted in the audit.
- `fillna('')` Pandas warnings fixed (4 sites in `backend/main.py`
  + 1 in `agent.py`); pytest now 90 passed, 0 warnings.

### Backend
- New `GET /evaluation`: verified headline metrics read live from
  `evaluation/results/*.csv`, each with its evaluation date; missing
  file → "not available", never fake numbers.
- New `GET /dataset-stats`: live coverage computed from the loaded
  data (totals, per-city, rated/priced/aspect/amenity counts,
  global counts).
- `evaluation/results/*.csv` are now tracked in git so the live
  Model Lab has data (`.gitignore` exception).
- Agent now loads its system prompt from `prompts/ollama_system.md`
  at import, with an inline fallback.

### Frontend
- Model Lab restored as a visible dashboard tab (Search | Model Lab
  | Dataset | Chat) — no 3-dot menu.
- New Dataset Dashboard tab (live coverage, city bars, real vs
  simulated).
- New Chat tab (answer + evidence hotels + expandable tool trace +
  backend label + response time + suggested questions).
- Hotel cards gain an expandable "Why this hotel?" per-factor
  breakdown (weights shown; missing factors say "not recorded").
- `prompts/` added: versioned system prompt + 9 templates with a
  Nine Elements mapping.

### Tests & docs
- Tests 90 → **92** (2 new endpoint tests); Playwright e2e passes.
- New docs: `PROJECT_AUDIT.md`, `REQUIREMENTS_TRACEABILITY.md`,
  `IMPROVEMENT_PLAN.md`, `DATASET_QUALITY_REPORT.md`,
  `MODEL_EVALUATION_REPORT.md`, `FRONTEND_AUDIT.md`,
  `TEST_REPORT.md`, `DEPLOYMENT_GUIDE.md`,
  `FINAL_COMPLETION_REPORT.md`; `FINAL_REPORT.md` updated.
- Live deployment of this commit: Vercel deploy
  dpl_EajMxKtLvhyxTLRp334rrm2YbvCQ (READY, verified live — see
  FINAL_COMPLETION_REPORT.md §6).

## 2026-12-10 — Evaluation dates fix (commit 59d6d01)

- Live /evaluation showed 2018-10-20 for every section (Vercel's
  packaged files carry a fixed mtime). Fixed by stamping a `date`
  column into each results CSV at run time (all six evaluation
  scripts updated) and reading it in `_eval_csv` (mtime only as
  fallback). Live re-check on deploy dpl_5tHK23oY1i1K5b4sA59CRRzMhBLX:
  all nine dates correct. Test added asserting the stamped dates.

## 2026-12-08 — Model Lab removed (commit 8ad45f4)

- 3-dot menu + Model Lab fully removed from the frontend at the
  user's order (menu click broken on live). Site became Hotel Search
  only; evaluation scores lived only in FINAL_REPORT.md / thesis.
- Reversed 2026-12-10 by the user's "Model Lab wapas lao" decision:
  restored as a dashboard tab, not the broken menu.

## 2026-12-07 — Live on Vercel

- Repo created (private), first live deployment verified (homepage
  200, /api/health 200, POST /api/recommend Lahore ≤ 50000 → Royal
  Swiss PKR 23,999 first). Portfolio "Live Demo" link added.
