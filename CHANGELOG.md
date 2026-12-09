# Changelog — Intelligent Hotel Assistant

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
