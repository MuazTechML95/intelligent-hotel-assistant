# Audit & Fix Report (2026-10-20)

Scope: the whole project in `intelligent-hotel-assistant-COMPLETE.zip` — backend, core package,
frontend, SQL schema, config, dependencies, data integrity, docs. Every bug below was reproduced
**before** it was fixed, and the new tests fail on the original code and pass on the fixed code.

## Bugs fixed

| # | Severity | Problem (root cause) | Files |
|---|---|---|---|
| 1 | **Critical** | The main **"Get recommendations" button never worked**: `onClick={onSearch}` passed the click *event* in as the query, `JSON.stringify` threw on it, and the UI showed "Could not connect to the backend" without sending a request (only the Enter key worked). | `frontend/src/components/SearchPanel.jsx`, `frontend/src/App.jsx` |
| 2 | **Critical** | **PostgreSQL setup failed as documented**: `hotels.hotel_name` was `NOT NULL` but one hotel (BWP-003) has no name, and `total_review_count` was `INTEGER` while the CSV stores `108.0` (77 rows). The `\copy hotels` aborted, then every other table failed on its foreign key. | `database/schema.sql` |
| 3 | **High** | **`backend/.env` was never loaded**: `python-dotenv` searched from `src/hotel_assistant/` (never reaching `backend/`) and `DATA_SOURCE` was read before it ran anyway. DB mode could not be enabled through `.env`. | `src/hotel_assistant/db.py`, `backend/main.py` |
| 4 | **High** | **Ollama tool calling never executed**: the regex `[^{}]*` cannot match the documented call format (it contains a nested `args` object), so tool calls were returned as plain text. Also unhandled `JSONDecodeError`/connection errors → HTTP 500; `localhost` vs IPv6 on Windows. | `src/hotel_assistant/agent.py` |
| 5 | **High** | **`/chat` crashed (KeyError → 500)** when a recommendation had no match, because the recommender returned the *unfiltered* hotel schema for an empty result. | `recommender.py`, `agent.py` |
| 6 | **High** | The "no negative reviews" filter turned on for **any query mentioning Islamabad / Faisalabad / Hyderabad** (`bad` matched inside the word). | `agent.py` |
| 7 | **High** | **Query parser errors**: `under 50 thousand` → Rs 50; `between 20k and 50k` → max 20 000; bare `Lahore 8000` and `1.5 lakh` ignored (the docstring promised them); `ac` matched inside "**Kar**ac**hi**", "place", "spacious" (bogus AC filter); `5-star` not recognised. | `query_parser.py` |
| 8 | **High** | The **rating filter did nothing for the Global dataset**: UI stars (0–5) were compared to 0–10 reviewer scores (min 5.12). 4★+ returned 1465 hotels, same as no filter. | `global_data.py` |
| 9 | Medium | `min_price` ("between X and Y") was parsed but never applied. | `recommender.py`, `main.py` |
| 10 | Medium | **No input validation**: `top_n=-1` returned 1481 hotels, `limit=-3` returned 1479, invalid `dataset`/`aspect_source`/`backend` values silently accepted, negative prices accepted. Now `422`. | `main.py` |
| 11 | Medium | Semantic search (`/search`, agent tool) could return **permanently closed** hotels (all other paths exclude them). | `main.py`, `agent.py` |
| 12 | Medium | Missing embedding model / Ollama down → raw HTTP 500. Now a clear `503`. `hybrid_search` opened a new Chroma client on every call, and `/search?mode=hybrid` ignored the parsed tier/aspect preferences. | `rag.py`, `main.py`, `agent.py` |
| 13 | Medium | `/health` reported a **hardcoded** `1492` for the global dataset. | `main.py` |
| 14 | Medium | Unnamed hotel rendered as `nan is a hotel…` in RAG text and a blank card title. Now labelled "Unnamed hotel" (data itself stays NULL). | `data_loader.py` |
| 15 | Medium | `requirements.txt` listed **`sentence-transformers` and `scikit-learn`, which nothing imports** (installing them pulls PyTorch, ~2 GB — it even filled the disk during this audit). Removed; `chromadb`/`pandas`/`numpy` given tested ranges. | `backend/requirements.txt` |
| 16 | Low | DB fallback to CSV was **silent** (wrong password looked like it worked). Now prints the reason. `pandas.read_sql` on a raw psycopg2 connection emitted a warning and is officially untested → replaced with a cursor read + table-name whitelist. | `data_loader.py`, `db.py` |
| 17 | Low | Frontend: API URL hard-coded (now `VITE_API_URL`), HTTP errors were shown as "could not connect", missing viewport meta tag. CORS origins configurable (`CORS_ORIGINS`). | `utils.js`, `App.jsx`, `index.html`, `main.py` |
| 18 | Low | Docs: README listed a non-existent notebook and omitted half the modules/endpoints; `REPORT_NUMBERS.md` quoted recommender weights that match no code (corrected). | `README.md`, `REPORT_NUMBERS.md` |

Packaging: added `.gitignore`, `requirements-dev.txt`, `frontend/.env.example`; `frontend/dist/` (a reproducible build) is no longer shipped.

## What was verified (actually executed)

- `compileall` on all Python; `npm ci` + `vite build` succeed.
- **68 backend pytest checks pass, 1 skipped** (`tests/`). The skip is the semantic-search test, which needs the ChromaDB embedding model download (no internet in the audit sandbox).
- **5 frontend tests pass** (`frontend/tests/`): mocked button/Enter regression test + 3 tests driving the real React app against the real running backend (search → results → detail modal; global dataset; error banner).
- Real `uvicorn` run + CORS preflight check.
- **Real PostgreSQL**: schema applied (and re-applied), all 4 CSVs imported with `\copy` (1483 / 82 / 88 / 71 rows), backend started with `DATA_SOURCE=db` from `backend/.env`, `/health` = `postgresql`, results identical to CSV mode; DB-down fallback path covered.
- Recommender regression: 7 scenarios give **identical** rankings before and after the refactor.
- Dataset figures in `REPORT_NUMBERS.md` (1,483 hotels, city counts, 64 prices, 76 ratings, 1,492 global hotels, 71 aspect pairs / 29 hotels, 197 comparison rows) were re-checked against the CSVs — all correct.

## Not verified / limitations

- **Windows**: audit ran on Linux. Commands are standard, but not executed on Windows.
- **Semantic search on a fresh query**: needs the ONNX embedding model download (blocked in the sandbox). Verified instead: the shipped index loads (1483 docs), retrieval by a stored embedding works, and the offline failure returns a clean 503.
- **Ollama / real LLM**: not available; the tool-call loop was tested with a stubbed model reply, and the "unreachable" path with a real closed port.
- **Browser rendering** (CSS, 3D tilt, Leaflet map tiles) was not checked in a real browser — only React behaviour in jsdom.
- **BERT model** (`models/`): present, not loaded by the backend (by design, see `BERT_INTEGRATION_PLAN.md`); not exercised.
- **Colab notebooks**: validated as JSON only (need GPU/Drive). `scripts/preprocess_dataset.py` compiles, but its raw input folder (`data/new_hotel_dataset/`) is not in the project, so it cannot be run.
- The app has no authentication/user accounts, so there was nothing to test there. CORS defaults to `*` and there is no rate limiting — fine for local/FYP use, restrict before any public deployment.
