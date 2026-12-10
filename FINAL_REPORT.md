# Intelligent Hotel Assistant: A Hybrid Approach using RAG and Personalized Recommendation Systems

**Final Year Project — Final Report (updated 2026-12-10; first draft 2026-11-17)**

Student: Muhammad Muaz · Supervisor: Mr. Suhail Sajid
Programme: BS Data Science, The Islamia University of Bahawalpur

> This report describes the system as it actually stands. Every number in
> it is traceable to a file in this repository (see `REPORT_NUMBERS.md`).
> Simulated data is labelled simulated wherever it appears.

---

## 1. Introduction

Travellers choosing a hotel in Pakistan face scattered information:
listings without prices, reviews without structure, and search tools that
match keywords rather than needs. This project builds an intelligent
hotel assistant for Pakistani hotels that (a) recommends hotels from
structured preferences (city, budget, rating, amenities, aspect
priorities such as cleanliness or food), (b) explains every
recommendation with a score breakdown, (c) answers free-text questions
through a tool-calling agent grounded in the project's own data, and
(d) supports the same pipeline on a large European review corpus to
demonstrate scale.

**What "Hybrid" means in this system** (the definition used throughout):
the final ranking combines **content-based filtering** (hotel attributes,
ratings, ABSA aspect sentiment, price/value), a **cosine preference
match** between the user's aspect priorities and each hotel's aspect
profile, and — when interaction history exists for a session —
**collaborative filtering** (item–item cosine over user interactions),
blended as `final = alpha * CBF + (1 - alpha) * CF`. A Retrieval-Augmented
Generation layer (ChromaDB semantic search) feeds the conversational
agent. Aspect sentiment and popularity signals are part of the
content-based score, applied once, before the CF blend.

## 2. Related work

Fifteen verified papers (2023–2026) are compared in
`FYP_15_Papers_Comparison.xlsx` (kept with the project documents). The
base paper is Ho et al. (2024), who align ABSA aspect profiles of hotels
with user preferences — this project extends that idea with a
self-collected Pakistani dataset, a self-trained BERT sentiment feature,
a lexicon/DeBERTa ABSA blend, RAG, a tool-calling agent, collaborative
filtering, and a formal evaluation. Karlović et al. (2025) cover
RAG + local LLMs for tourism; Öztürk & Soygazi (2026) use cosine
similarity over aspect embeddings for hotel similarity.

## 3. Data

**Pakistani dataset (primary, self-collected).** 1,483 hotels in 9
cities (Karachi 555, Islamabad 293, Lahore 232, Rawalpindi 140,
Faisalabad 80, Peshawar 76, Multan 45, Bahawalpur 31, Murree 31),
collected from OpenStreetMap and enriched with real Google Hotels /
published web rates. **510 hotels carry ratings (503 active; seven
rated rows sit on duplicate rows) and 213 carry exact PKR price
snapshots (210 active)** — up from 199 / 112 after a third December
2026 enrichment round, which researched 1,158 hotels in Karachi,
Islamabad, Lahore and Rawalpindi with per-value source URLs (see
`DATASET_QUALITY_REPORT.md`), each with source and date provenance.
Eight rows are flagged duplicates (KHI-293, FSD-012, KHI-435,
KHI-124, ISB-015, ISB-128, ISB-135, ISB-183) and excluded from
search, chat and recommendations; fourteen hotels are flagged
permanently closed, so 1,461 of 1,483 hotels are active. No hotel
is unnamed anymore.
82 real reviews covering 29 hotels feed the ABSA profiles. Amenities were the weakest
field; a gap-closing round (2026-11-17) researched all 31 Bahawalpur
hotels and the top-20 rated Lahore hotels from Google/OTA listings:
218 amenity values are now known with per-hotel provenance
(`amenities_source_url`, `amenities_date_checked`,
`amenities_verification_status`); the rest honestly remain `Unknown`.

**Global dataset (supporting).** 515,738 Booking.com reviews (Kaggle
515K Hotel Reviews) cleaned to 491,150 and aggregated to 1,492 European
hotels in 6 countries. The source carries no prices; a clearly labelled
simulated price layer (`price_source = synthetic_demo`) was added at the
owner's direction for demonstration. It is never presented as real.

**Interaction data (simulated, labelled).** The system has no real users
yet, so collaborative filtering is demonstrated on a reproducible,
seeded simulation: 12 traveller personas generated 300 sessions and
9,775 interactions (`data/interactions_simulated.csv`, every row
`source = 'simulated'`). This is stated wherever CF results appear.

## 4. System design

Architecture and ER diagrams: `docs/architecture.png`,
`docs/er_diagram.png` (regenerable via `scripts/make_diagrams.py`).

- **Frontend** — React + Vite, dark 3D theme; hotel search with filters,
  hotel detail with ABSA aspect bars and an OpenStreetMap/Leaflet map,
  and a Model Lab **dashboard tab** (restored 2026-12-10 at the owner's
  order after a brief removal; it was a side ⋯ menu before, which is
  gone) showing live evaluation scores from `GET /evaluation`, a
  dataset dashboard from `GET /dataset-stats`, and a chat tab where
  the agent's answer shows its evidence hotels, tool trace, backend
  label and response time. Hotel cards show an expandable "Why this
  hotel?" per-factor breakdown.
- **Backend** — FastAPI. `POST /recommend`, `POST /search` (RAG),
  `POST /chat` (agent), `GET /hotels`, `GET /hotels/{id}`,
  `GET /aspects/{hotel_id}`, `GET /health`, plus `GET /evaluation`
  (verified metrics read live from `evaluation/results/*.csv`) and
  `GET /dataset-stats` (live coverage). Data source is switchable:
  CSV by default, PostgreSQL when `DATA_SOURCE=db` (schema in
  `database/schema.sql`, 6 tables, with automatic CSV fallback).
- **Query understanding** — a deterministic parser extracts city, PKR
  budget ranges (including "20k", "1.5 lakh", "between X and Y"),
  star/rating filters, price-tier preference, amenities, and aspect
  focus from free text.
- **Recommender (Pakistani)** — weighted score: rating 0.35, ABSA
  aspects 0.30, value-for-money 0.20, price-tier match 0.15; plus a
  cosine preference match blended at 0.10 when the user states an aspect
  focus. Amenity requests are hard filters over verified values; any
  filter (amenity or rating) that would empty the result set relaxes
  with a user-visible notice instead of returning a silent empty list.
- **Collaborative filtering (Gap 1)** — item–item cosine CF over
  implicit interaction scores (view 1, click 2, like 3, bookmark 4,
  rating = its 1–5 value, dislike −2). Sessions with fewer than 3
  positive interactions are cold-start and receive pure CBF ranking.
  Blend weight `alpha` is configurable via the `HYBRID_ALPHA`
  environment variable (default 0.7).
- **ABSA** — aspect sentiment for food, cleanliness, staff, location,
  room and value, computed as a blend (0.4 lexicon + 0.6 pre-trained
  DeBERTa-v3 ABSA). The lexicon component is transparent and
  hand-auditable.
- **BERT sentiment** — a bert-base-uncased classifier fine-tuned on the
  full 491,150 cleaned reviews (label: Reviewer_Score ≥ 7), test
  accuracy 87.37%. Its per-hotel mean positive probability is merged
  into the global recommender as a fifth feature (weight 0.10).
- **RAG + agent** — hotel documents (profile + aspect summary + review
  text) are embedded with all-MiniLM-L6-v2 (ONNX) in ChromaDB (cosine
  space). Retrieval fetches 3k semantic candidates and re-ranks them
  as 0.7 × semantic + 0.3 × keyword overlap. The agent exposes four
  tools over the project's own data —
  `recommend_hotels`, `search_hotels`, `get_hotel_aspects`,
  `get_hotel_details` — and runs either as a deterministic rule-based
  orchestrator (default, honestly labelled "not an LLM") or through a
  local Ollama LLM (qwen2.5:1.5b verified on the project PC). Answers
  are English-only, enforced by a language guard with template fallback.
  The agent's prompts are version-controlled in `prompts/`
  (system prompt + 9 templates with a Nine Elements mapping); the
  system prompt is loaded from `prompts/ollama_system.md` at import,
  with an inline fallback.

## 5. Results

### 5.1 Recommender evaluation (formal, re-run 2026-12-10)

12 test queries × 3 system variants, proxy relevance labels (disclosed
in `evaluation/EVALUATION_RESULTS.md`), reproduced independently on the
project PC, and re-measured after the December 2026 enrichment:

| Variant | P@5 | P@10 | NDCG@10 | MRR |
|---|---|---|---|---|
| Blend (this system) | 1.000 | 0.967 | **0.924** | 1.000 |
| Transformer ABSA only | 1.000 | 0.967 | 0.909 | 1.000 |
| Lexicon baseline | 1.000 | 0.967 | 0.919 | 1.000 |

The November 2026 run (before enrichment) gave blend 0.617 / 0.425 /
0.758 / 0.778. The first December 2026 enrichment round gave 0.850 /
0.608 / 0.933 / 1.000; the second round gave 0.917 / 0.783 / 0.905 /
1.000; the third round (1,158 more hotels researched in the four
big cities) gives **1.000 / 0.967 / 0.924 / 1.000**. **P@5 is now
1.000 and P@10 0.967, far above the SDD target of 0.70.** NDCG@10
0.924 meets the 0.65 target. Ten of the twelve queries now score
P@10 1.0; the weakest are Q3 budget Bahawalpur (0.9) and Q12
Rawalpindi under 20000 (0.7), where missing prices still bind —
only 3 of 120 top-10 slots are now excluded for missing price data
(was 15 of 115 after round 2).

### 5.2 CF vs CBF vs Hybrid (simulated interactions, 2026-11-17)

Sampled leave-one-out over 51 held-out sessions
(`evaluation/CF_EVALUATION.md`):

| Method | P@10 | R@10 | NDCG@10 |
|---|---|---|---|
| CF only (alpha 0.0) | 0.045 | 0.451 | 0.223 |
| Hybrid (alpha 0.5) | 0.071 | 0.706 | 0.472 |
| CBF only (alpha 1.0) | 0.098 | 0.980 | **0.724** |

On this simulated data CBF is strongest — expected, because the
personas were generated from the same hotel features the CBF scores.
The hybrid mechanism works end-to-end and is ready for real interaction
data; **no claim is made that Hybrid beats CBF**.

### 5.3 ABSA evaluation (2026-11-17 lexicon; 2026-12-10 hybrid)

106 (clause, aspect) pairs hand-labelled from the real collected
reviews (95 Positive / 7 Neutral / 4 Negative): lexicon ABSA accuracy
**0.896**; Positive P/R/F1 = 0.967 / 0.916 / 0.941; Negative F1 = 1.000
(support 4, indicative only); Neutral F1 = 0.421. Detail:
`evaluation/ABSA_EVALUATION.md`.

In December 2026 the production blend was measured independently on
the same gold set with the same label rule: DeBERTa-v3 alone 0.962,
**hybrid blend (0.4 lexicon + 0.6 DeBERTa) 0.972** (Positive F1
0.985, Neutral F1 0.727, Negative F1 1.000). The 0.896 figure belongs
to the lexicon-only system; the blend's measured accuracy is 0.972.
Detail: `evaluation/ABSA_HYBRID_EVALUATION.md`.

### 5.4 Sentiment evaluation (2026-11-17)

35 real reviews carrying the reviewer's own embedded rating
(31 Positive / 4 Negative): lexicon accuracy 0.943 (Negative recall
0.50); BERT accuracy 0.886, predicting all 35 positive on this
cross-domain set. This is a small sanity check; BERT's headline metric
remains 87.37% on its own 515K test split. Detail:
`evaluation/SENTIMENT_EVALUATION.md`.

### 5.5 RAG, agent and latency (re-measured 2026-12-10)

- RAG retrieval (30 questions, programmatic relevance): Hit@5 **0.833**,
  MRR **0.769** (up from 0.667 / 0.584 after the keyword re-rank and
  the enriched index rebuild).
- Agent (rule-based backend, 30 queries): tool-selection accuracy
  **1.000**, parameter extraction **32/32**, sentiment-filter queries
  called the aspect tool in 100% of cases needing it.
- Latency (in-process, warm, re-measured 2026-12-10 after the third
  enrichment round): /recommend p50 118.1 ms, /chat p50
  121.4 ms, /search p50 1406.5 ms (embedding-bound).
Detail: `evaluation/FULL_EVALUATION.md`.

### 5.6 Testing

92 automated tests pass (pytest), covering the recommender, parser,
API, agent, database schema/CSV consistency, collaborative filtering,
failure and edge cases, an API end-to-end flow, and a Playwright
browser end-to-end test — plus 2 tests for the new /evaluation and
/dataset-stats endpoints.

## 6. Limitations and future work

- **Rating/price coverage** is still the binding constraint: 510
  of 1,483 Pakistani hotels are rated (34.4%) and 213 priced (up
  from 199 / 112 after the third December 2026 enrichment round).
  Every city now has real coverage (Islamabad 130, Karachi 89,
  Lahore 110, Rawalpindi 37 rated). The remaining gap is the
  long tail: 973 hotels still unrated — mostly small guest houses,
  student hostels and private residences with no public listing.
  More verified enrichment rounds are the highest-value future
  work; the audit's 1,200-rating target is not achievable without
  a paid API.
- **ABSA coverage**: aspect profiles exist for the 29 hotels that have
  collected review text. Collecting more real reviews (with provenance)
  extends this directly.
- **CF is demonstrated on simulated data.** With real users, the same
  code consumes the `interactions` table unchanged; the alpha sweep
  should then be re-run.
- **Amenities** are known for a minority of hotels (218 values); the
  remaining `Unknown`s reflect absent public sources, not missing
  effort — all 31 Bahawalpur and the top-20 Lahore hotels were checked.
- **Human spot-check** of recommendation relevance is 5/15 filled in
  `evaluation/SPOT_CHECK.md`; the remaining 10 labels need the
  student's own judgements, so the proxy-vs-human agreement figure is
  still open.
- **Deployment**: the system is live on Vercel since 2026-12-07
  (https://intelligent-hotel-assistant.vercel.app, rule-based backend
  only); Docker files are provided (`docker-compose.yml`) but were not
  run-verified on the development machine (no Docker there).
- The global dataset's prices are simulated (labelled) and must never
  be quoted as real rates.

## 7. Conclusion

The delivered system is a working hybrid hotel assistant: a real,
provenance-tracked Pakistani dataset (510 rated, 213 priced hotels);
an explainable content-based recommender extended with cosine
preference matching and collaborative filtering; lexicon + DeBERTa
ABSA (blend accuracy 0.972 measured); a self-trained BERT sentiment
model integrated into ranking; RAG retrieval (Hit@5 0.833); and a
tool-calling agent with an optional local LLM — all covered by formal
evaluation and 92 automated tests, with limitations stated as plainly
as the results. The December 2026 audit programme raised the
weighted completion score from ~64% to 88% (see
`FINAL_COMPLETION_REPORT.md`).

---

## Appendix A — Viva questions and model answers

1. **Why not pure cosine similarity for ranking?** Cosine is
   scale-invariant: a mediocre hotel whose aspect profile points the
   same way as the user's preference vector would outrank a much better
   hotel. Cosine is used only for preference *matching* at weight 0.10,
   on top of the weighted quality score.
2. **What does "hybrid" mean in your system?** CBF + cosine preference
   match + item–item CF blended by alpha, with RAG feeding the agent.
   (Section 1 definition.)
3. **Your CF evaluation shows CBF beating Hybrid. Is CF useless?** On
   simulated data generated from CBF features, CBF has a structural
   advantage (circularity, disclosed). CF's value appears with real
   interaction data, which the system now collects in the right schema.
4. **Why did P@10 miss its 0.70 target?** It no longer misses: after
   the third December 2026 enrichment round P@10 is 0.967 and P@5 is
   1.000 (was 0.608 / 0.425 before the rounds). Ten of twelve queries
   now score P@10 1.0; the weakest are Q3 budget Bahawalpur (0.9)
   and Q12 Rawalpindi under 20000 (0.7), where missing prices —
   not ranking — still bind.
5. **Is your BERT model aspect-based?** No. It is a binary sentiment
   classifier (Reviewer_Score ≥ 7), 87.37% test accuracy. Aspect-level
   sentiment comes from the lexicon + DeBERTa-v3 blend. The distinction
   is stated wherever the model is described.
6. **Did you fine-tune DeBERTa?** No — it is a pre-trained ABSA model
   applied to our reviews, blended 0.6/0.4 with the lexicon.
7. **Why Ollama / a local LLM?** Free, offline, no account, data stays
   on the user's machine. The LLM is a pluggable component: the
   rule-based backend is the default and the recommender does the
   ranking in both cases.
8. **How does the agent avoid inventing hotels?** It can only format
   tool results; tools query the dataset directly, and permanently
   closed hotels are filtered out in every path. Chat answers now also
   return the exact evidence hotels used.
9. **What happens when a filter matches nothing?** It relaxes with a
   visible notice (e.g. "5 star hotel in Karachi") instead of a silent
   empty list — a defect found in evaluation and fixed.
10. **How do you handle missing data?** Unknown stays `Unknown`/NULL
    with provenance (source, date, verification status). Nothing is
    fabricated; the one exception — global prices — is labelled
    `synthetic_demo` in the data itself.
11. **Why is there no login?** Out of scope by design; personalization
    is session/preference-based. The SRS deviation is documented.
12. **How would this scale?** The CSV/PostgreSQL switch already exists;
    ChromaDB persists its index; the backend is stateless per request.
13. **What is your strongest result?** P@5 1.000 and P@10 0.967
    against a 0.70 target, NDCG@10 0.924 against 0.65,
    reproduced independently; MRR 1.000; and a BERT model
    trained on the full 491K reviews integrated into live ranking.
14. **What would you do with one more month?** A fourth verified
    enrichment round for the long tail (973 hotels still unrated —
    mostly small guest houses and hostels with no public listing),
    real-user interaction collection for CF, and the human
    spot-check to replace proxy labels.
15. **How are amenities handled?** Researched per hotel from public
    listings with provenance, stored both as columns and in a
    normalized `hotel_amenities` table, and applied as hard filters
    with relax notices.

## Appendix B — Running the system

```
# backend (terminal 1)
cd backend && uvicorn main:app --reload        # http://127.0.0.1:8000/health
# frontend (terminal 2)
cd frontend && npm run dev                     # http://127.0.0.1:5173
# tests
python -m pytest tests/                        # 92 passed
# docker (optional)
docker compose up --build
```
