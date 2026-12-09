# PROJECT AUDIT — Intelligent Hotel Assistant (FYP)

**Audit date:** 2026-12-10
**Auditor:** Muse (Senior AI/ML Engineer role, per master prompt)
**Scope:** `~/workspace/intelligent-hotel-assistant/` — full recursive inspection (code, data, models, evaluation artifacts, docs, deployment)
**Method:** read-only inspection + independent re-computation of dataset statistics + re-running the full test suite + live deployment check. No files were modified during Phase 1.
**Git state at audit:** clean tree, HEAD `8ad45f4` ("Remove 3-dot menu and Model Lab from frontend entirely").

---

## 1. Baseline verification — claimed vs independently verified

| Claim (from FINAL_REPORT.md / REPORT_NUMBERS.md) | Verified value | Evidence | Verdict |
|---|---|---|---|
| Pakistani hotels: 1,483 in 9 cities | 1,483 (Karachi 555, Islamabad 293, Lahore 232, Rawalpindi 140, Faisalabad 80, Peshawar 76, Multan 45, Bahawalpur 31, Murree 31) | `data/hotels_processed.csv` row count + city value counts | ✅ Confirmed |
| Hotels with ratings: 76 | 76 non-null `overall_rating` | same file | ✅ Confirmed |
| Hotels with exact PKR prices: 64 | 64 non-null `price_pkr_snapshot` | same file | ✅ Confirmed |
| Hotels with real reviews: 29 / 82 reviews | 29 distinct hotels, 82 rows | `data/hotel_reviews.csv` | ✅ Confirmed |
| Amenity values known: 218 | 218 (per REPORT_NUMBERS §8; `data/hotel_amenities.csv` = 8,898 rows = 1,483 × 6) | `data/hotel_amenities.csv` | ✅ Confirmed (value count taken from report; row structure verified) |
| Global hotels: 1,492 | 1,492 rows | `data/global/hotel_bert_sentiment.csv` (1,492) | ✅ Confirmed |
| Simulated interactions: 9,775 / 300 sessions | 9,775 rows | `data/interactions_simulated.csv` | ✅ Confirmed |
| BERT test accuracy 87.37% | 87.37% (from `TRAINING_RESULTS.md`, Colab run 2026-10-20; model checkpoint present: `models/bert-hotel-515k-final/model.safetensors`, 437,958,624 bytes) | checkpoint on disk + training record | ✅ Confirmed (artifact exists; training itself was run by the owner on Colab, not re-run here) |
| Blend P@5 0.617 / P@10 0.425 / NDCG@10 0.758 / MRR 0.778 | Matches `evaluation/results/pakistani_eval_summary.csv` (36 rows, 12 queries × 3 variants) | CSV re-read | ✅ Confirmed |
| CF: CBF-only NDCG@10 0.7239, hybrid best 0.4719, CF-only 0.2231 | Matches `evaluation/results/cf_evaluation.csv` (11 alpha rows) | CSV re-read | ✅ Confirmed |
| ABSA lexicon accuracy 0.8962 (Neutral F1 0.4211) | Matches `evaluation/results/absa_evaluation.csv` | CSV re-read | ✅ Confirmed |
| Sentiment: lexicon 0.9429, BERT 0.8857 (35 reviews) | Recomputed from `evaluation/results/sentiment_evaluation.csv`: lexicon (31×1.0 + 4×0.5)/35 = 0.9429; BERT 31/35 = 0.8857 | CSV re-read + recomputation | ✅ Confirmed |
| RAG Hit@5 0.667, MRR 0.584 | `evaluation/results/rag_evaluation.csv` (30 questions) on disk | CSV present | ✅ Confirmed (file present; headline recomputation not repeated in this pass) |
| Agent tool accuracy 1.000, params 32/32 | `evaluation/results/agent_evaluation.csv` (30 queries, `tool_ok` True throughout sampled rows) | CSV re-read | ✅ Confirmed |
| Latency: /recommend p50 31.6 ms, /chat 42.3 ms, /search 568.6 ms | Matches `evaluation/results/latency_evaluation.csv` | CSV re-read | ✅ Confirmed |
| Tests: 90 passed, 0 failed | **90 passed, 9 warnings in 18.07 s** (pytest re-run 2026-12-10) | live test run | ✅ Confirmed |
| Live deployment (Vercel) | Homepage HTTP 200; `/api/health` 200: `{"status":"ok","hotels":1483,"data_source":"csv","cf_sessions":300,...}` | live curl 2026-12-10 | ✅ Confirmed |
| Live POST /recommend check | **Not re-run in this audit** — the approval for that check timed out; last verified 2026-12-08 (Royal Swiss Lahore PKR 23,999 first) | — | ⏳ Pending approval to re-run |

**Result: every headline number in the report traces to a real artifact. No fabricated metric was found.**

---

## 2. Findings by phase

### Phase 1 — Audit (this document)
- No SRS/SDD document exists in the repository (search found only `requirements.txt` files). Traceability in `REQUIREMENTS_TRACEABILITY.md` is therefore built from FINAL_REPORT objectives + SDD targets quoted in the report. **Finding F1 (medium):** SRS/SDD should be added to the repo (or its location recorded) so the thesis traceability is auditable.
- `evaluation/` is gitignored (repo-cleanliness rule, 2026-12-07). Evaluation evidence therefore exists only locally, not on GitHub. Acceptable, but the thesis must cite the local files. **Note N1.**

### Phase 2 — Dataset
- **F2 (high, known):** rating coverage 76/1,483 (5.1%), price coverage 64/1,483 (4.3%), aspect profiles 29 hotels. Karachi (555 hotels) and Peshawar (76) have **zero** rated hotels. This — not ranking — caps P@10 at 0.425.
- **F3 (medium):** prices are dated snapshots (2026-10-20 era), not live rates. Acceptable if labelled; the frontend shows "Price unknown" for the other 1,419 hotels. Correct behaviour.
- **F4 (low):** one hotel (BWP-003) has no name ("Unnamed hotel"). Honest, but worth one line in the thesis limitations.
- Enrichment targets in the master prompt (1,200 rated / 1,000 priced / 10,000 reviews) are **not achievable** without a paid API (Google Places needs billing) or months of manual research. Feasible scope: targeted manual research (as done for Bahawalpur + top-20 Lahore) + OpenStreetMap for addresses/coordinates. No fabrication, ever.

### Phase 3 — BERT sentiment
- Model checkpoint present and loadable (config + tokenizer + 438 MB weights). Tokenizer was repaired 2026-11-17 (foreign `retrieved_at` line removed, vocab unchanged).
- **F5 (low):** BERT's cross-domain accuracy on the 35 real Pakistani reviews is 0.8857 but it predicted **all 35 positive** (Negative recall 0.0, support 4). Small sample, but the thesis must not over-claim cross-domain strength.
- BERT is a **binary** sentiment classifier, not ABSA — correctly stated everywhere checked. No retraining is justified: the model works and its contribution (Blend A, mean |Δscore| 0.012) is a small, verified refinement.

### Phase 4 — ABSA
- **F6 (medium):** the 89.6% accuracy belongs to the **lexicon-only** component on a skewed gold set (95 Positive / 7 Neutral / 4 Negative, single annotator). The production blend (0.4 lexicon + 0.6 DeBERTa) has **no independent accuracy number**. The prompt's rule applies: do not attribute 89.6% to the full hybrid.
- **F7 (medium):** Neutral F1 0.4211 and location/staff accuracy 0.75 — the weakest aspect signals. More neutral/negative examples are needed, which requires more real review text (see F2).
- DeBERTa-v3 is pre-trained (`yangheng/deberta-v3-base-absa-v1.1`), correctly described as applied, not fine-tuned. No fine-tune is justified on a 106-pair gold set.

### Phase 5 — Recommendation
- **F8 (high, known):** hybrid underperforms CBF-only on simulated data (NDCG@10 0.4719 vs 0.7239) because personas were generated from the same features CBF scores (circularity, disclosed in `CF_EVALUATION.md`). The deployed default (`HYBRID_ALPHA=0.7`, CF only when a session has history) is safe, but the thesis must keep the honest framing: CF is demonstrated, not proven better.
- **F9 (medium):** the evaluation was run 2026-11-08, **before** the rating-relax fix (Gap 5, 2026-11-17). Query 2 ("5 star hotel in Karachi") returned 0 results in the eval, but the live API now relaxes and returns ranked results + notice. The headline P@10/NDCG numbers are therefore **stale relative to current code** — re-running `run_evaluation.py` after the fix is required before the thesis cites them as current.
- **F10 (low):** the three aspect variants are statistically indistinguishable (P@10 0.417–0.425) because only 29 hotels have aspect profiles. The blend stays default for robustness, not because it won. Honest null result — keep it in the thesis.

### Phase 6 — RAG
- **F11 (medium):** Hit@5 0.667 / MRR 0.584 on 30 questions. Failure cases in `rag_evaluation.csv` include amenity queries ("hotel with gym in Lahore" → miss; "hotels with parking in Lahore" → 0 relevant in dataset). Retrieval is embedding-only; no reranker, no hybrid keyword+vector path in the semantic mode.
- **F12 (low):** first `/search` call triggers lazy indexing (slow first response). Acceptable, but the thesis/deployment guide should state it.
- No hallucination guardrail issue found at retrieval level: the agent formats tool output only, and closed hotels are filtered in every path.

### Phase 7 — Agent
- Rule-based backend: tool accuracy 1.000, params 32/32 (30 queries). Ollama path verified on the owner's PC (qwen2.5:1.5b, 2026-11-08). Backend label now reports the actual model (fixed 2026-11-08).
- **F13 (low):** no prompt templates are version-controlled (the prompt's "Nine Elements" templates do not exist as files). The rule-based orchestrator is deterministic; the Ollama path has no stored system prompt. Creating `prompts/` templates is a Phase 7 task.
- Agent is honestly labelled "not an LLM" in the rule-based default. Good.

### Phase 8 — Frontend
- **F14 (high): there is no chatbot UI.** `grep chat frontend/src` returns nothing. The `/chat` agent is API-only (usable via `/docs` or curl). The prompt's §8.4 "Explainable RAG Chatbot" is therefore a **missing feature**, not an improvement of an existing one.
- **F15 (high, blocked on user decision): Model Lab was fully removed 2026-12-08 by explicit user order** (commit `8ad45f4`; 0 mentions in code; verified in this audit). The prompt's §8.2 asks to restore it as a research dashboard. **Do not restore without the user's explicit word.** If the decision is "keep removed", §8.2 is out of scope and the evaluation scores stay in FINAL_REPORT.md / thesis only.
- **F16 (medium):** explainability is partial. `HotelCard` shows a score badge, a score bar, and the backend `why` text string — but there is no expandable per-factor breakdown (rating vs aspects vs value vs CF contribution) and no side-by-side hotel comparison.
- **F17 (low):** no dataset dashboard page exists (§8.3 missing). The results header hardcodes "Pakistani dataset (1,483)" and "Global · 515K reviews · 1,492 hotels" as JSX strings — true constants, but not computed from the API.
- Map (Leaflet + OpenStreetMap) exists in `HotelModal`. Dark/light theme, loading skeletons, error/empty states, and an error boundary exist. No hardcoded fake metrics found in the frontend (0 matches for 0.758 / 87.37 / 0.617).

### Phase 9 — Backend / database / API
- All 7 audited endpoints exist and are validated with Pydantic (`max_length`, `ge`/`le` bounds). 404/503 handling is correct (unknown hotel → 404, unknown global place → empty + notice, DB down → CSV fallback).
- **F18 (low, fixable):** `fillna('')` on float64 columns in `backend/main.py` (lines 144, 220, 311) raises `Pandas4Warning` (9 warnings in the test run). It works today but will break on a future pandas major version. Fix: cast to object dtype before filling.
- **F19 (low):** CORS defaults to `*`. Fine for local dev and for the same-origin Vercel deployment, but the deployment guide should state the production restriction.
- **F20 (low):** no rate limiting, no structured logging (prints only). Acceptable for an FYP; note it.
- PostgreSQL mode: schema has 6 tables; DB mode was verified against a real PostgreSQL server 2026-10-20. CSV fallback works. No secrets in code (scan clean); `.env` is gitignored; Docker passwords are the placeholder `changeme` (see F22).

### Phase 10 — Testing
- 90/90 pass, verified by re-run. Coverage: recommender, parser, API, agent, database, CF, failure/edge cases, API e2e, Playwright browser e2e (skips cleanly without Playwright).
- **F21 (medium):** the human spot-check is **5/15 filled** (Query 1 complete — all 5 labels agree with the proxy; Queries 4 and 10 empty). Correction to the earlier record, which said 0/15. The remaining 10 labels need the owner (~7 minutes). Until then, all evaluation numbers remain proxy-labelled only.
- No frontend unit tests are run in CI (vitest is install-on-demand). Minor.

### Phase 11 — Deployment / MLOps
- Vercel live and verified (homepage 200, `/api/health` 200, 1,483 hotels). `vercel.json` (repo's own, legacy builds+routes) is correct; the dashboard's suggested multi-service config is wrong for this repo — do not use it.
- **F22 (medium):** Docker files exist (`Dockerfile.backend`, `frontend/Dockerfile`, `docker-compose.yml`) but were **never run-verified** (no Docker on this VM). `docker-compose.yml` uses the placeholder password `changeme` for PostgreSQL — must be changed before any real deployment.
- No CI pipeline exists. Acceptable for an FYP; note it.

### Phase 12 — Documentation
- **F23 (medium):** `FINAL_REPORT.md` is stale in two places: §4 still describes the Model Lab as present ("a Model Lab (side ⋯ menu)"), and §6 says a live deployment "would" run the rule-based backend only — the system **is** live on Vercel since 2026-12-07. Both need correction in the documentation phase.
- `REPORT_NUMBERS.md` is accurate and consistent with the artifacts. Diagrams exist (`docs/architecture.png`, `docs/er_diagram.png`).
- **F24 (low):** `FINAL_REPORT.md` §5.1 cites the 2026-11-08 evaluation, which predates the rating-relax fix (see F9). Re-run the evaluation and update §5.1.

---

## 3. Security scan

- No API keys, passwords, or tokens in Python/JS source (grep clean).
- `.env`, `backend/.env`, `frontend/.env` are gitignored; no `.env` file ships in the repo.
- Known pre-existing exposure (outside this repo's code): `capstone_project.zip` contains a real `.env` — strip before sharing, rotate keys. Unchanged by this audit.
- Docker `changeme` passwords are placeholders, not live credentials.

---

## 4. Initial completion percentage (transparent rubric)

Method: each category scored against the master prompt's weighted rubric. A feature counts as complete only when implemented, integrated, tested, and documented. Scores are requirement-level, not file-existence-level.

| Category | Weight | Score | Basis |
|---|---:|---:|---|
| Research and novelty | 10% | 9 | Base paper + 15 verified papers, clear gap, honest framing; supervisor approval of the paper topic still pending (separate research-paper track) |
| Dataset collection and quality | 15% | 6 | Catalogue complete (1,483 real hotels, provenance); quality signals thin: 5.1% rated, 4.3% priced, 29 aspect-profiled; Karachi/Peshawar unrated |
| AI/ML models | 15% | 11 | BERT trained 87.37% and integrated; DeBERTa applied + lexicon blend; ABSA evaluated but gold set skewed, hybrid blend has no independent accuracy |
| Recommendation system | 15% | 9 | CBF + cosine match + CF mechanism all work; NDCG target met, P@10 missed (coverage-bound); CF underperforms CBF on simulated data; evaluation stale after relax fix |
| RAG and AI agent | 10% | 6 | RAG Hit@5 0.667, agent tool accuracy 1.000; no reranker; no chat UI in frontend; no versioned prompt templates |
| Frontend and UI/UX | 10% | 5 | Search + detail + map + theme work; no chat UI, no dataset dashboard, Model Lab removed by user order, explainability partial |
| Backend and database | 5% | 4 | All endpoints validated and working; CSV+PostgreSQL switch; `fillna` warnings, CORS `*`, no rate limiting |
| Testing and evaluation | 10% | 7 | 90/90 tests pass; spot-check 5/15; evaluation artifacts complete but one run is stale (F9); no frontend tests in CI |
| Deployment | 5% | 3 | Vercel live and verified; Docker never run-verified; no CI |
| Documentation | 5% | 3.5 | FINAL_REPORT + REPORT_NUMBERS strong; FINAL_REPORT stale in two places (F23); no SRS/SDD in repo (F1) |
| **Total** | **100%** | **63.5%** | **Initial completion: ~64%** |

**Initial completion: 64%.** The system is a working, honestly evaluated, deployed application whose binding constraint is dataset quality signals, followed by the missing chat UI and the stale evaluation run.

---

## 5. Blockers and decisions needed (not fixable by the auditor alone)

1. **Model Lab (F15):** restore as a research dashboard, or keep removed? Awaiting the owner's decision.
2. **Enrichment scale (F2/F4):** 1,200 ratings / 1,000 prices / 10,000 reviews need a paid API key or months of manual research. Feasible scope without budget: targeted manual enrichment + OpenStreetMap. Owner to confirm scope (or supply a Google Places API key).
3. **Spot-check (F21):** 10 human labels remain — only the owner can fill them (~7 minutes).
4. **Live POST /recommend re-check:** the approval for that check timed out during this audit; re-run needs the owner's approval.

---

## 6. What Phase 1 did NOT do

- No file was modified (read-only audit).
- BERT was not retrained; no model was re-run on GPU (no GPU on this machine; training was the owner's Colab run).
- The evaluation scripts were not re-run (that is a Phase 10 task, after the relax fix is accounted for).
- Docker was not built or run (no Docker on this VM).
- No data was fabricated, and no simulated data was mixed with real data.
