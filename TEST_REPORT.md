# Test Report — Intelligent Hotel Assistant (2026-12-10)

## Result: 92 passed, 0 failed

`python -m pytest tests/ -q` → **92 passed in ~15 s** (unit/API
tests; the Playwright browser test adds ~60 s on its own run).
Before this round: 90 passed, 9 warnings. After the `fillna` fix:
**90 passed, 0 warnings**; two new endpoint tests bring the total
to 92.

## Coverage

| Area | Tests |
|---|---|
| Recommender (ranking, weights, cosine, CF, relax) | test_recommender.py |
| Query parser (city, budget, "20k", lakh, amenities, aspects) | test_query_parser.py |
| API (health, hotels, recommend, absa, chat, search, validation) | test_api.py |
| Agent (tool selection, params, Ollama-down 503, rule backend) | test_api.py, test_agent.py |
| New endpoints: GET /evaluation, GET /dataset-stats | test_api.py (2 new tests) |
| Database schema / CSV consistency | test_db.py |
| Collaborative filtering | test_collaborative.py |
| Failure and edge cases | test_failures.py |
| API end-to-end flow | test_e2e.py::test_api_end_to_end_flow |
| Browser end-to-end (Playwright) | test_e2e.py::test_browser_end_to_end |

The two new tests assert live behaviour, not fixtures:
`test_evaluation_endpoint_reads_live_results` checks the blend P@10
is above the pre-enrichment 0.425 and that the CF note says
SIMULATED; `test_dataset_stats_endpoint_is_live_not_hardcoded`
checks rated = 95, priced = 73, Karachi = 555, reviews = 82.

## The e2e failure that was not a regression

During this round the Playwright test failed once with
`Page.wait_for_selector: Timeout 30000ms` (no `.card` elements).
Root cause, found by direct inspection: a leftover TilawatQari
(Quran teacher) backend from earlier work was still listening on
port 8000, so the test's own uvicorn could not bind; the health
check passed against the wrong server, and the browser's
POST /recommend hit the Quran app, which returned 404. Stopping
that process (PID 9867) fixed it — both e2e tests then passed.
Lesson recorded: a health check passing does not prove the right
server is on the port.

## Evaluation runs (not pytest)

- `evaluation/run_evaluation.py` (2026-12-10): blend P@5 0.850 /
  P@10 0.608 / NDCG@10 0.933 / MRR 1.000.
- `evaluation/run_full_evaluation.py` (2026-12-10): RAG Hit@5 0.833 /
  MRR 0.769; agent 1.000, params 32/32; latency p50 /recommend
  26.3 ms, /search 507.6 ms, /chat 40.9 ms.
- `evaluation/run_absa_hybrid_evaluation.py` (2026-12-10): lexicon
  0.8962, DeBERTa 0.9623, blend 0.9717. (Needed two small installs
  in the venv to run: `tiktoken` and `sentencepiece` — the
  DeBERTa-v3 tokenizer reads a SentencePiece vocab; transformers
  5.x routes it through tiktoken otherwise. Both are evaluation-time
  dependencies only, not runtime backend dependencies.)

## Not verified

- Docker (`docker compose up`) — no Docker on this VM. The user's
  PC is the verification path.
- Live Vercel deployment of the 2026-12-10 changes — the deploy was
  QUEUED at the time of writing; verification is the next step.
