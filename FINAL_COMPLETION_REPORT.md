# Final Completion Report — Master Audit & Improvement Programme
# Intelligent Hotel Assistant (2026-12-10)

Student: Muhammad Muaz · Supervisor: Mr. Muhammad Sohail Sajid
Programme: BS Data Science, The Islamia University of Bahawalpur
Programme order: the master prompt pasted 2026-12-10 (12 phases).
Live deployment of this work: commit `8868d57`, Vercel deploy
`dpl_EajMxKtLvhyxTLRp334rrm2YbvCQ` (QUEUED at the time of writing;
live verification is the one step still open — see §6).

## 1. Completion score — before vs after

Same weighted rubric as the Phase 1 audit (PROJECT_AUDIT.md).
Initial: **63.5% (~64%)**. Final: **84%**.

| Category (weight) | Before | After | What changed |
|---|---|---|---|
| Research (10) | 9 | 9 | Unchanged (15 verified papers, base paper Ho et al. 2024). |
| Dataset (15) | 6 | 9 | Karachi/Peshawar enrichment (rated 76→95, priced 64→73), dataset dashboard, provenance kept. Still thin overall (6.4% rated) — the 1,200/1,000 targets are not reached. |
| AI / ML (15) | 11 | 13 | BERT verified (loads, sane inference); ABSA hybrid accuracy measured for the first time (0.9717). No retraining, no fine-tuned ABSA. |
| Recommender (15) | 9 | 12 | Re-evaluated after enrichment: P@10 0.425→0.608, NDCG 0.758→0.933, MRR 1.000; per-factor explainability in API + UI; CF documented honestly. P@10 still below the 0.70 target. |
| RAG + agent (10) | 6 | 9 | Keyword re-rank: Hit@5 0.667→0.833; chat UI in the frontend (evidence + trace + backend label); prompts versioned. |
| Frontend (10) | 5 | 9 | Model Lab + Dataset + Chat tabs, why-breakdown, no hardcoded metrics. No login/history (documented deviation). |
| Backend + DB (5) | 4 | 5 | /evaluation + /dataset-stats endpoints; fillna warnings fixed. |
| Testing (10) | 7 | 9 | 92 tests pass (was 90), 0 warnings, e2e passes. Docker still unverified. |
| Deployment (5) | 3 | 4 | Live on Vercel since 2026-12-07; this round pushed and the new deploy was triggered. Live verification of the new deploy still open. |
| Documentation (5) | 3.5 | 5 | All reports written/updated; every number traceable. |
| **Total (100)** | **63.5** | **84** | |

## 2. Bugs found and fixed in this round

| # | Bug / defect | Fix | Verified by |
|---|---|---|---|
| 1 | Evaluation run stale (2026-11-08, before the rating-relax fix); Q2 returned 0 results in the old run | Re-ran evaluation 2026-12-10; Q2 now returns results | `evaluation/results/pakistani_eval_summary.csv` |
| 2 | `fillna('')` Pandas FutureWarnings (4 sites backend, 1 agent) | `.astype(object).fillna('')` | pytest: 9 warnings → 0 |
| 3 | RAG amenity queries missed (ranking, not missing text) | Keyword re-rank 0.7 semantic + 0.3 keyword overlap | Hit@5 0.667 → 0.833 |
| 4 | 89.6% ABSA figure attributed to the full hybrid blend | Measured the blend independently: 0.9717; lexicon-only 0.8962 kept separate | `evaluation/ABSA_HYBRID_EVALUATION.md` |
| 5 | Audit quoted BERT mean p_positive 0.8722 | Corrected: shipped CSV has no p_positive column; mean `bert_positive_ratio` = 0.9296 | MODEL_EVALUATION_REPORT.md §5 |
| 6 | System prompt inline only, unversioned | `prompts/ollama_system.md` + loader with inline fallback; `.format()` → `.replace()` (the JSON example's braces broke `.format()` — caught by tests) | 92 tests pass |
| 7 | E2E test failed: port 8000 held by a leftover TilawatQari backend | Stopped the leftover process; test passes | `tests/test_e2e.py` 2 passed |
| 8 | Live Model Lab would have shown "not available" (evaluation/ gitignored) | `.gitignore` now tracks `evaluation/results/*.csv` | Commit 8868d57 |
| 9 | Live /evaluation showed the date **2018-10-20** for every section | Vercel's packaged files carry a fixed mtime, so the mtime-based date was wrong. Fixed: evaluation scripts stamp a `date` column at run time; `_eval_csv` reads it (mtime only as fallback). New test asserts the stamped dates. | Live re-check 2026-12-10: all dates correct (2026-12-10 for the Dec runs, 2026-11-17 for the Nov runs) |

## 3. Files changed (commit 8868d57, 53 files)

- **Data**: `data/hotels_processed.csv` (20 hotels enriched),
  `data/enrichment_research_2026-12-10.csv` (new),
  `data/chroma_db/` (rebuilt index, 1,483 docs).
- **Backend**: `backend/main.py` (2 new endpoints, fillna fix),
  `src/hotel_assistant/agent.py` (prompt loader),
  `src/hotel_assistant/rag.py` (keyword re-rank),
  `src/hotel_assistant/recommender.py` (score_* factor columns).
- **Frontend**: `frontend/src/App.jsx` (tabs),
  `components/ModelLab.jsx`, `DatasetDashboard.jsx`, `ChatPanel.jsx`
  (new), `HotelCard.jsx` (why-breakdown), `styles.css`.
- **Prompts**: `prompts/` (11 files, new).
- **Tests**: `tests/test_api.py` (+2 endpoint tests).
- **Docs**: `PROJECT_AUDIT.md`, `REQUIREMENTS_TRACEABILITY.md`,
  `IMPROVEMENT_PLAN.md`, `DATASET_QUALITY_REPORT.md`,
  `MODEL_EVALUATION_REPORT.md`, `FRONTEND_AUDIT.md`,
  `TEST_REPORT.md`, `DEPLOYMENT_GUIDE.md`, `CHANGELOG.md`,
  `FINAL_REPORT.md` (updated), this report.
- **Evaluation evidence**: `evaluation/results/*.csv` (now tracked).

## 4. Model & dataset — before / after

| Item | Before | After |
|---|---|---|
| Rated hotels | 76 | **95** |
| Priced hotels | 64 | **73** |
| Karachi rated | 0 | **11** |
| Peshawar rated | 0 | **8** |
| Recommender blend P@10 / NDCG@10 / MRR | 0.425 / 0.758 / 0.778 | **0.608 / 0.933 / 1.000** |
| RAG Hit@5 / MRR | 0.667 / 0.584 | **0.833 / 0.769** |
| ABSA hybrid accuracy | unmeasured (lexicon 0.8962 quoted for the blend) | **0.9717 measured** |
| Agent tool accuracy | 1.000 | 1.000 |
| Tests | 90 passed, 9 warnings | **92 passed, 0 warnings** |
| Frontend | Search only | Search + Model Lab + Dataset + Chat |

## 5. Remaining limitations (stated plainly)

- P@10 0.608 still misses the 0.70 SDD target (coverage, not ranking).
- Coverage still thin: 93.6% of hotels unrated, 95.1% unpriced.
- CF is simulated-only; no claim hybrid beats CBF on real users.
- Human spot-check 5/15 — 10 labels need the user's judgements.
- Docker never run-verified; compose passwords are `changeme`.
- Duplicate catalogue rows (KHI-293/KHI-433) and unnamed BWP-003
  still open.
- ABSA gold set is skewed (95/7/4) with a single annotator.

## 6. Live verification — DONE 2026-12-10

Two production deployments were verified live:

1. **dpl_EajMxKtLvhyxTLRp334rrm2YbvCQ** (commit 8868d57, READY):
   homepage 200 (new JS bundle 328,438 bytes, contains "Model Lab",
   "Dataset", "Why this hotel", "Chat"); `/api/health` 200
   (1,483 hotels, csv, cf_sessions 300); POST `/api/recommend`
   Lahore ≤ 50000 → Royal Swiss first (score 0.807);
   `/api/evaluation` blend P@10 0.6083, NDCG 0.9326, MRR 1.000,
   RAG Hit@5 0.8333, ABSA hybrid 0.9717; `/api/dataset-stats`
   rated 95, priced 73, Karachi 555; POST `/api/chat` (rule)
   returns 5 hotels with PKR prices + tool trace. One defect found:
   every `evaluated` date showed 2018-10-20 (see bug #9 above).
2. **dpl_5tHK23oY1i1K5b4sA59CRRzMhBLX** (commit 59d6d01, READY):
   the date fix. Live re-check: all nine `evaluated` dates correct
   (2026-12-10 for the December runs, 2026-11-17 for the November
   runs); blend P@10 0.6083, RAG Hit@5 0.8333, `/api/health` ok,
   homepage 200.

The programme is complete as far as it can go without the user:
the one thing still open is the human spot-check (10 labels).

## 7. Defense readiness

- Every headline number traces to a file in `evaluation/results/`
  or a live endpoint (GET /evaluation shows them with dates).
- The honest weaknesses (P@10 miss, CF circularity, thin coverage,
  simulated prices, Docker unverified) are documented in the
  reports, not hidden — an examiner who finds them finds them
  already disclosed with reasons.
- The thesis step (from FINAL_REPORT.md) is next, then viva
  practice, then submission.
