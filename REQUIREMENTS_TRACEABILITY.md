# REQUIREMENTS TRACEABILITY MATRIX — Intelligent Hotel Assistant (FYP)

**Date:** 2026-12-10 (Phase 1 audit)
**Sources:** `FINAL_REPORT.md` objectives, SDD targets quoted in the report (P@10 ≥ 0.70, NDCG@10 ≥ 0.65), and the master prompt's phase requirements.
**Note:** no SRS/SDD document exists in the repository (audit finding F1). Requirements below are traced from the final report and the evaluation artifacts. Status values: ✅ Complete · 🟡 Partial · 🔴 Missing / Not met · ⛔ Removed by owner order · 📝 Documented deviation.

| ID | Requirement | Source | Implementation location | Verification evidence | Status | Remaining work |
|---|---|---|---|---|---|---|
| R1 | Pakistani hotel catalogue: 1,483 hotels, 9 cities, with provenance | FINAL_REPORT §3 | `data/hotels_processed.csv` | Row count + city counts re-verified 2026-12-10 | ✅ Complete | None |
| R2 | Rating coverage for ranking | FINAL_REPORT §3, §6 | `data/hotels_processed.csv` (`overall_rating`) | 76/1,483 (5.1%) non-null; Karachi + Peshawar = 0 | 🟡 Partial | Targeted enrichment (Phase 2); Karachi/Peshawar first |
| R3 | Verified PKR prices | FINAL_REPORT §3 | `data/hotels_processed.csv` (`price_pkr_snapshot`) | 64/1,483 (4.3%) non-null, dated snapshots | 🟡 Partial | Targeted enrichment (Phase 2); snapshots are dated, not live |
| R4 | Real review text + ABSA profiles | FINAL_REPORT §3 | `data/hotel_reviews.csv`, `data/hotel_aspect_sentiment.csv`, `data/hotel_aspect_transformer.csv` | 82 reviews / 29 hotels; 88 baseline + 71 transformer aspect rows | 🟡 Partial | More real reviews with provenance (Phase 2) |
| R5 | Verified amenities with provenance | FINAL_REPORT §3; REPORT_NUMBERS §8 | `data/hotel_amenities.csv` (8,898 rows), amenity columns + provenance columns | 218 known values; 11 Bahawalpur hotels honestly Unknown | 🟡 Partial | More amenity research rounds (Phase 2) |
| R6 | BERT sentiment classifier trained on full 491K reviews, test acc 87.37% | FINAL_REPORT §4; TRAINING_RESULTS.md | `models/bert-hotel-515k-final/` (checkpoint on disk); `data/global/hotel_bert_sentiment.csv` (1,492 hotels) | Checkpoint present (438 MB); Blend A merged 2026-10-26 | ✅ Complete | None (no retraining justified) |
| R7 | DeBERTa-v3 ABSA blended 0.4 lexicon + 0.6 transformer | FINAL_REPORT §4 | `src/hotel_assistant/absa.py`, `data_loader.py` (`load_aspect_blend`, w_transformer=0.6) | Blend weights match code; DeBERTa is pre-trained, applied not fine-tuned | ✅ Complete | None (fine-tune not justified on 106-pair gold set) |
| R8 | ABSA evaluated with aspect-wise P/R/F1 | FINAL_REPORT §5.3 | `evaluation/ABSA_EVALUATION.md`, `evaluation/results/absa_evaluation.csv` | Lexicon acc 0.8962; Neutral F1 0.4211; gold set skewed 95/7/4, single annotator | 🟡 Partial | Independent accuracy for the full hybrid blend; larger, balanced gold set (Phase 4) |
| R9 | Content-based recommender (weighted ranking) | FINAL_REPORT §4 | `src/hotel_assistant/recommender.py` | Weights in code: rating 0.35 / aspects 0.30 / value 0.20 / tier 0.15 | ✅ Complete | None |
| R10 | Collaborative filtering + hybrid blend | FINAL_REPORT §4 | `src/hotel_assistant/collaborative.py`, `backend/main.py` (`HYBRID_ALPHA`, default 0.7) | `evaluation/CF_EVALUATION.md`: mechanism works; CBF-only NDCG 0.7239 > hybrid 0.4719 on simulated data | 🟡 Partial | Honest framing kept; re-run alpha sweep on real interaction data when it exists (Phase 5) |
| R11 | Cosine preference matching | FINAL_REPORT §4 | `src/hotel_assistant/recommender.py` (final = 0.90×weighted + 0.10×cosine when aspect focus given) | Code + REPORT_NUMBERS §3; sanity check on 29 profiled hotels | ✅ Complete | None |
| R12 | RAG retrieval (ChromaDB + MiniLM) | FINAL_REPORT §4 | `src/hotel_assistant/rag.py`, `data/chroma_db/` (4.8 MB index) | `evaluation/results/rag_evaluation.csv`: Hit@5 0.667, MRR 0.584 (30 questions) | 🟡 Partial | Reranker / hybrid keyword+vector evaluation (Phase 6); Hit@5 target 0.85 is aspirational |
| R13 | Tool-calling agent (4 tools) | FINAL_REPORT §4 | `src/hotel_assistant/agent.py` (468 lines); `POST /chat` | `evaluation/results/agent_evaluation.csv`: tool acc 1.000, params 32/32; Ollama verified on owner PC | ✅ Complete | Versioned prompt templates (Phase 7) |
| R14 | Chatbot UI in the frontend | Master prompt §8.4 | — (no chat component in `frontend/src/`) | `grep chat frontend/src` = 0 matches; `/chat` is API-only | 🔴 Missing | Build explainable RAG chat UI (Phase 8) |
| R15 | Model Lab (evaluation dashboard) | Master prompt §8.2; FINAL_REPORT §4 | Removed 2026-12-08 (commit `8ad45f4`) | 0 mentions in code (verified in audit) | ⛔ Removed by owner order | Restore ONLY on explicit owner decision |
| R16 | Dataset quality dashboard | Master prompt §8.3 | — (no dashboard page) | Results header hardcodes dataset sizes as JSX strings | 🔴 Missing | Build dashboard computing stats from API/dataset (Phase 8) |
| R17 | Explainable recommendations ("Why this hotel?") | FINAL_REPORT §1, §4; master prompt §8.1 | `frontend/src/components/HotelCard.jsx` (score badge + bar + `why` text); backend `why` string in `/recommend` results | `why` string exists; no per-factor breakdown, no hotel comparison | 🟡 Partial | Expandable factor breakdown + comparison (Phase 8) |
| R18 | Login / sign-up / user history | SRS (quoted in FINAL_REPORT App. A Q11) | — (guest mode by design) | Documented deviation: personalization is preference-based, not account-based | 📝 Documented deviation | None unless owner re-opens scope |
| R19 | PostgreSQL mode with CSV fallback | FINAL_REPORT §4; README | `database/schema.sql` (6 tables), `src/hotel_assistant/db.py`, `backend/main.py` (`DATA_SOURCE`) | DB mode verified vs real PostgreSQL 2026-10-20; `/health` reports `data_source` | ✅ Complete | None |
| R20 | Docker deployment | FINAL_REPORT §6; README | `Dockerfile.backend`, `frontend/Dockerfile`, `docker-compose.yml` | Files exist + YAML parses; **never run-verified** (no Docker on audit machine) | 🟡 Partial | Build + run verification (Phase 11); change `changeme` DB passwords |
| R21 | Automated tests: 90 passing | FINAL_REPORT §5.6 | `tests/` (8 files, 675 lines) | **90 passed, 9 warnings** — re-run 2026-12-10 | ✅ Complete | Fix 9 `fillna` warnings (Phase 9/10) |
| R22 | SDD target: P@10 ≥ 0.70 | SDD (quoted FINAL_REPORT §5.1) | `evaluation/EVALUATION_RESULTS.md` | Blend P@10 **0.425** — not met; coverage-bound (Karachi/Peshawar unrated) | 🔴 Not met | Enrichment (Phase 2) + evaluation re-run (Phase 10) |
| R23 | SDD target: NDCG@10 ≥ 0.65 | SDD (quoted FINAL_REPORT §5.1) | `evaluation/EVALUATION_RESULTS.md` | Blend NDCG@10 **0.758** — met; 1.000 on five queries | ✅ Complete | None (re-verify after evaluation re-run) |
| R24 | Human spot-check of relevance (15 labels) | FINAL_REPORT §6; `evaluation/SPOT_CHECK.md` | `evaluation/SPOT_CHECK.md` | **5/15 filled** (Query 1 complete, all 5 agree with proxy); Queries 4 + 10 empty | 🟡 Partial | Owner fills remaining 10 labels (~7 min) |
| R25 | Live deployment | FINAL_REPORT §6 | Vercel project `intelligent-hotel-assistant` | Homepage 200 + `/api/health` 200 re-verified 2026-12-10 | ✅ Complete | Re-run live POST /recommend check (approval timed out in audit) |
| R26 | Thesis-ready documentation | Master prompt Phase 12 | `FINAL_REPORT.md`, `REPORT_NUMBERS.md`, `docs/*.png` | FINAL_REPORT stale in 2 places (Model Lab still described; deployment described as future, not live) | 🟡 Partial | Correct FINAL_REPORT §4 + §6; re-run evaluation and update §5.1 (Phase 12) |

## Summary counts

- ✅ Complete: 10 (R1, R6, R7, R9, R11, R13, R19, R21, R23, R25)
- 🟡 Partial: 10 (R2, R3, R4, R5, R8, R10, R12, R17, R20, R24, R26) — **11**
- 🔴 Missing / Not met: 3 (R14, R16, R22)
- ⛔ Removed by owner order: 1 (R15)
- 📝 Documented deviation: 1 (R18)

**Initial completion (weighted rubric, see PROJECT_AUDIT.md §4): ~64%.**
