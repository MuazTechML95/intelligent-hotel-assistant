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
Initial: **63.5% (~64%)**. After the master programme: **84%**.
After the 2026-12-10 batch-2 data round: **86%**. After the
batch-3 data round (this update): **88%**.

| Category (weight) | Before | After | After batch 2 | After batch 3 | What changed |
|---|---|---|---|---|---|
| Research (10) | 9 | 9 | 9 | 9 | Unchanged (15 verified papers, base paper Ho et al. 2024). |
| Dataset (15) | 6 | 9 | 10 | 11 | Round 3: 1,158 hotels researched in the 4 big cities (rated 199→510, priced 112→214), 6 duplicates flagged, 11 closed, KHI-433 upgraded to the stronger source. Still thin in the long tail (34.4% rated) — the 1,200/1,000 targets are not reached. |
| AI / ML (15) | 11 | 13 | 13 | 13 | BERT verified (loads, sane inference); ABSA hybrid accuracy measured for the first time (0.9717). No retraining, no fine-tuned ABSA. |
| Recommender (15) | 9 | 12 | 13 | 14 | Round 3 re-evaluation: P@5 1.000, P@10 0.783→0.967, NDCG 0.905→0.924, MRR 1.000; per-factor explainability in API + UI; CF documented honestly. |
| RAG + agent (10) | 6 | 9 | 9 | 9 | Keyword re-rank: Hit@5 0.667→0.833; chat UI in the frontend (evidence + trace + backend label); prompts versioned. |
| Frontend (10) | 5 | 9 | 9 | 9 | Model Lab + Dataset + Chat tabs, why-breakdown, no hardcoded metrics. No login/history (documented deviation). |
| Backend + DB (5) | 4 | 5 | 5 | 5 | /evaluation + /dataset-stats endpoints; fillna warnings fixed; duplicate filter added (closed + duplicate rows excluded everywhere). |
| Testing (10) | 7 | 9 | 9 | 9 | 92 tests pass (was 90), 0 warnings, e2e passes. Docker still unverified. |
| Deployment (5) | 3 | 4 | 4 | 4 | Live on Vercel since 2026-12-07; batch-3 deploy dpl_4ro2QuWzowzRsZzrLii2XTxyg8Vm (commit 897a546) READY and verified live. |
| Documentation (5) | 3.5 | 5 | 5 | 5 | All reports written/updated; every number traceable. |
| **Total (100)** | **63.5** | **84** | **86** | **88** | |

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
| 10 | Duplicate catalogue rows (KHI-293 "Marriot", FSD-012 Best Western) and unnamed BWP-003; KHI-433 "Ramada" wrongly suspected a duplicate | KHI-293 → `duplicate_of_KHI-294`, FSD-012 → `duplicate_of_FSD-011`; KHI-433 identified as Ramada Plaza Airport (not a duplicate of KHI-432 Ramada Creek — different properties ~12 km apart), both renamed; BWP-003 identified as Qatar Hotel Bahawalpur; `duplicate_of` filter added in backend/agent/recommender + `duplicate_hotels` in /dataset-stats; MUR-008 + PEW-073 flagged permanently closed | pytest 92 pass; /dataset-stats active 1,478, closed 3, duplicates 2 |
| 11 | Batch-3 combined CSV built with pandas wrote counts/prices as floats ("134.0"), so the merge script's integer check skipped all but 4 rows; a premature `--apply` merged those 4 | Rebuilt the combined file with the csv module (integers as "134"/"6500"); rolled the catalogue back from the script's own backup; correct `--apply` merged 318 rows | Dry run 318 to merge; rated 199 → 510, priced 112 → 214; pytest 92 pass |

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

| Item | Before | After round 1 | After round 2 | After round 3 |
|---|---|---|---|---|
| Rated hotels | 76 | **95** | **199 (198 active)** | **510 (503 active)** |
| Priced hotels | 64 | **73** | **112 (111 active)** | **214 (210 active)** |
| Karachi rated | 0 | **11** | **12** | **91 (89 active)** |
| Islamabad rated | 5 | 5 | 5 | **134 (130 active)** |
| Lahore rated | 39 | 39 | 39 | **110** |
| Rawalpindi rated | 5 | 5 | 5 | **37** |
| Peshawar rated | 0 | **8** | **33** | **33** |
| Faisalabad rated | 4 | 4 | **40** | **40 (39 active)** |
| Multan rated | 4 | 4 | **27** | **27** |
| Recommender blend P@5 / P@10 / NDCG@10 / MRR | 0.617 / 0.425 / 0.758 / 0.778 | 0.850 / 0.608 / 0.933 / 1.000 | 0.917 / 0.783 / 0.905 / 1.000 | **1.000 / 0.967 / 0.924 / 1.000** |
| RAG Hit@5 / MRR | 0.667 / 0.584 | **0.833 / 0.769** | 0.833 / 0.769 | 0.833 / 0.771 |
| ABSA hybrid accuracy | unmeasured (lexicon 0.8962 quoted for the blend) | **0.9717 measured** | 0.9717 | 0.9717 |
| Agent tool accuracy | 1.000 | 1.000 | 1.000 | 1.000 |
| Tests | 90 passed, 9 warnings | **92 passed, 0 warnings** | 92 passed, 0 warnings | 92 passed, 0 warnings |
| Frontend | Search only | Search + Model Lab + Dataset + Chat | Search + Model Lab + Dataset + Chat | Search + Model Lab + Dataset + Chat |

## 5. Remaining limitations (stated plainly)

- P@10 0.967 and P@5 1.000 far exceed the 0.70 SDD target; the
  weakest queries are Q3 (0.9) and Q12 (0.7), where missing prices
  still bind.
- Coverage still thin in the long tail: 65.6% of hotels unrated,
  85.6% unpriced. The remaining 973 unrated hotels are mostly
  small guest houses, student hostels and private residences with
  no public listing.
- CF is simulated-only; no claim hybrid beats CBF on real users.
- Human spot-check 5/15 — 10 labels need the user's judgements.
- Docker never run-verified; compose passwords are `changeme`.
- Possible duplicates still unconfirmed (BWP-012 = GPB-010?,
  BWP-002 = LaTaska?, PEW-010 = PEW-009?) — none flagged yet.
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
3. **dpl_8b7rrg5mvLfZpiUt5sjSZXHsA6Bi** (commit 289d3cc, READY):
   the batch-2 data round. Live re-check: homepage 200;
   `/api/health` 200 (1,483 hotels); `/api/dataset-stats` total
   1,483, active 1,478, closed 3, duplicates 2, rated 198, priced
   111, Karachi 554, Peshawar 75, Faisalabad 79; `/api/evaluation`
   blend P@5 0.9167, P@10 0.7833, NDCG 0.9049, MRR 1.000,
   evaluated 2026-12-10; POST `/api/recommend` Faisalabad returns
   no duplicate row (FSD-012 absent).
4. **dpl_4ro2QuWzowzRsZzrLii2XTxyg8Vm** (commit 897a546, READY):
   the batch-3 data round. Live re-check: homepage 200;
   `/api/health` 200 (1,483 hotels, csv); `/api/dataset-stats`
   total 1,483, active 1,461, closed 14, duplicates 8, rated 503,
   priced 210, Karachi active 549, Islamabad active 284;
   `/api/evaluation` blend P@5 1.000, P@10 0.9667, NDCG 0.9243,
   MRR 1.000, evaluated 2026-12-10; POST `/api/recommend`
   Karachi excludes duplicates KHI-435 and KHI-124; Islamabad
   excludes ISB-015, ISB-128, ISB-135, ISB-183. No 500 anywhere
   checked. Drive zip replaced under the same file ID (245 files,
   8,171,883 bytes, md5 85f406b770a753d90761f5519f61c08d).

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
