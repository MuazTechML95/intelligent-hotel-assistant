# Frontend Audit — Intelligent Hotel Assistant (2026-12-10)

## Structure (after the 2026-12-10 rebuild)

Four visible tabs in `App.jsx` — Search | Model Lab | Dataset | Chat.
No 3-dot menu (removed 2026-12-08 at the user's order; the Model Lab
is now a tab, not a hidden menu).

| Component | Purpose | Data source |
|---|---|---|
| `SearchPanel` | Query + filters (city, budget, rating, aspect source, dataset, CF session) | POST /recommend |
| `HotelCard` | Hotel card with 3D tilt, score bar, amenities, why-string | /recommend results |
| `HotelModal` | Detail: ABSA aspect bars, amenities, Leaflet map | GET /hotels/{id}, GET /aspects/{id} |
| `ModelLab` | Evaluation dashboard: recommender variants, CF alpha table, ABSA, sentiment, RAG, agent, latency, global BERT ablation, interactive ABSA tester | GET /evaluation, POST /absa |
| `DatasetDashboard` | Coverage: totals, per-city bars, coverage progress bars, real vs simulated | GET /dataset-stats |
| `ChatPanel` | Agent chat: answer, evidence hotels, expandable tool trace, backend label, response time, suggested questions | POST /chat |

## Checks

- **No hardcoded metrics.** Every number in Model Lab and Dataset
  Dashboard comes from a live API call. A missing evaluation file
  renders as "Evaluation not available", never a made-up number.
- **"Why this hotel?" breakdown** (`HotelCard`): per-factor bars from
  the API's `score_rating` / `score_aspects` / `score_value` /
  `score_tier` / `score_cosine` / `score_cf` fields, with weights
  (0.35 / 0.30 / 0.20 / 0.15 / 0.10 / alpha) shown. A missing factor
  shows as "not recorded", never as 0. Only shown when the API
  returned factor scores (Pakistani results); global results have
  no factor breakdown.
- **Chat honesty**: each answer shows the backend that produced it
  ("rule-based (deterministic fallback, not an LLM)" or the Ollama
  model name), the evidence hotels, and the real tool trace. The
  Ollama option is labelled as needing a locally running Ollama.
- **Search view unchanged**: the existing search UI, theme and 3D
  cards are untouched by the tab rework; the search state is kept
  while switching tabs (state lives in App).
- **Build**: `npm run build` passes (Vite 5.4.21, 42 modules,
  JS 327.81 kB / CSS 39.88 kB).
- **E2E**: Playwright browser test passes — serves the built
  frontend + real backend, searches "hotels in Lahore", expects
  hotel cards. (One failure during this round was an environment
  issue: a leftover TilawatQari backend was holding port 8000, so
  the test's own backend could not bind and /recommend returned
  that app's 404. Stopping the leftover server fixed it; see
  TEST_REPORT.md.)

## Known limits

- No sign-in, no saved favourites, no booking — by design (guest
  mode). The chat follow-up prompts never offer booking or payment.
- The Model Lab ABSA tester uses the lexicon endpoint (POST /absa);
  the hybrid blend's accuracy is shown in the table above it.
- Photos are representative Unsplash images per hotel type (the
  dataset has no photos); the code prefers a real `image_url` if one
  is ever added.
