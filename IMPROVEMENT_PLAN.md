# Improvement Plan — Intelligent Hotel Assistant (2026-12-10)

The master audit (PROJECT_AUDIT.md, 2026-12-10) scored the project at
**~64%** and listed 24 findings (F1–F24). This plan prioritised them
by impact on the final grade and on what a viva examiner can check.
Status is as of 2026-12-10.

## Done in this round

| # | Improvement | Evidence |
|---|---|---|
| 1 | Karachi + Peshawar enrichment (19 ratings, 9 new prices, provenance per value) | `data/enrichment_research_2026-12-10.csv`, `scripts/enrich_pakistani_hotels.py`, rated 76 → 95, priced 64 → 73 |
| 2 | Recommender re-evaluated after enrichment + rating-relax fix | blend P@10 0.425 → **0.608**, NDCG@10 0.758 → **0.933**, MRR 0.778 → **1.000** |
| 3 | RAG keyword re-rank (0.7 semantic + 0.3 keyword overlap) | Hit@5 0.667 → **0.833**, MRR 0.584 → **0.769** |
| 4 | ABSA hybrid accuracy measured independently | lexicon 0.8962, DeBERTa 0.9623, **blend 0.9717** on the 106-pair gold set |
| 5 | BERT checkpoint verified (loads, 109.5M params, sane inference) | No retraining needed; one correction recorded (see MODEL_EVALUATION_REPORT.md) |
| 6 | Per-factor explainability in API + UI | `score_*` columns in recommender output; "Why this hotel?" breakdown in HotelCard |
| 7 | Model Lab restored as a visible dashboard tab (user's order) | `frontend/src/components/ModelLab.jsx`, live numbers from GET /evaluation |
| 8 | Dataset dashboard | `DatasetDashboard.jsx`, live numbers from GET /dataset-stats |
| 9 | Chat UI in the frontend | `ChatPanel.jsx`: answer + evidence hotels + expandable tool trace + backend label + response time |
| 10 | Version-controlled prompts | `prompts/` (system prompt + 9 templates, Nine Elements mapping) |
| 11 | Live evaluation + dataset-stats endpoints | `GET /evaluation`, `GET /dataset-stats` (read results CSVs at request time; missing file = "not available", never fake numbers) |
| 12 | Warnings fixed | `fillna('')` → `.astype(object).fillna('')`; pytest 90 passed, **0 warnings** |
| 13 | Tests extended | 90 → **92 tests** (2 new endpoint tests); e2e passes |
| 14 | Evaluation results now tracked in git | `.gitignore` un-ignores `evaluation/results/*.csv` so the live Model Lab has data |

## Deliberately NOT done (with reasons)

| Item | Reason |
|---|---|
| Enrichment targets 1,200 ratings / 1,000 prices / 1,000 profiles / 10,000 reviews | Not achievable without a paid API (Google Places needs billing) or months of manual work. The targeted batch (24 hotels) is what one research round can honestly deliver. Documented in DATASET_QUALITY_REPORT.md. |
| BERT retraining / fine-tuned ABSA | The model works (87.37% test accuracy, verified inference). Retraining would not fix the actual weaknesses (coverage, Neutral F1 — now fixed by the blend). |
| Docker run-verification | No Docker on the development VM. The user's PC is the verification path; passwords are placeholder `changeme` and must change before any real deployment. |
| Sign-in / user history | Out of scope by design (guest mode, decided 2026-11-01). Documented deviation in REQUIREMENTS_TRACEABILITY.md. |
| Human spot-check (10 labels left) | Needs the user's own judgements (`evaluation/SPOT_CHECK.md` is 5/15). Cannot be filled by Muse. |

## Still open (next, in order)

1. **Live verification of the 2026-12-10 deployment** (Vercel deploy
   dpl_EajMxKtLvhyxTLRp334rrm2YbvCQ was QUEUED at the time of writing):
   homepage, /api/health, /api/evaluation, /api/dataset-stats, Model Lab
   tab, live POST /recommend.
2. **Spot-check**: the user fills the remaining 10 labels in
   `evaluation/SPOT_CHECK.md` (Queries 4 + 10).
3. **Enrichment round 2** (same pipeline, same provenance rules):
   Islamabad/Rawalpindi/Faisalabad/Multan rated hotels are still thin
   (5/5/4/4). A second targeted batch is the cheapest P@10 gain left.
4. **Docker**: run `docker compose up` on the user's PC and record the
   result; change the `changeme` passwords first.
5. **Real-user CF**: once the site has real sessions, re-run the alpha
   sweep on real interactions; the simulated-data result (CBF best)
   must not be quoted as a user result.
6. **Thesis** from FINAL_REPORT.md, then viva practice, then
   submission (the next step after this programme).
