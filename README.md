# Intelligent Hotel Assistant (FYP)

Hybrid approach: **RAG + personalized recommendation** with aspect-based sentiment analysis (ABSA).
Two datasets: 🇵🇰 **Pakistani hotels** (1,483, primary) and 🌍 **Global** (1,492 European hotels from 515K reviews).

## Project structure

```
intelligent-hotel-assistant/
├── src/hotel_assistant/     # core Python package
│   ├── data_loader.py       # CSV / PostgreSQL loading, aspect blend
│   ├── db.py                # PostgreSQL connection + backend/.env loading
│   ├── absa.py              # baseline ABSA (lexicon)
│   ├── recommender.py       # hybrid recommender
│   ├── query_parser.py      # English + Roman Urdu query parsing
│   ├── rag.py               # ChromaDB semantic search (ONNX MiniLM embeddings)
│   ├── agent.py             # tool-calling agent (rule-based or Ollama LLM)
│   └── global_data.py       # 515K-review global dataset adapter
├── backend/                 # FastAPI app
│   ├── main.py              # /health /hotels /recommend /search /chat /absa /aspects /countries
│   ├── requirements.txt
│   └── .env.example         # copy to backend/.env
├── frontend/                # React + Vite UI (src/, tests/)
├── database/schema.sql      # PostgreSQL schema (optional DB mode)
├── tests/                   # pytest suite (backend)
├── data/                    # CSVs, ChromaDB index, global dataset
├── models/                  # trained BERT sentiment model (its per-hotel output is merged into the global recommender; see below)
├── colab/                   # notebooks 04-10 (run on Colab GPU)
└── scripts/                 # preprocessing script
```

## Setup on Windows (PowerShell)

Requirements: **Python 3.10 – 3.13** (tested on 3.12) and **Node.js 18+**.

```powershell
# ---- 1. Backend (terminal 1) ----
cd backend
py -m venv .venv
.venv\Scripts\Activate.ps1        # if blocked: Set-ExecutionPolicy -Scope Process Bypass
pip install -r requirements.txt
uvicorn main:app --reload
# -> http://127.0.0.1:8000/docs
# -> http://127.0.0.1:8000/health  must show {"status":"ok", ...}

# ---- 2. Frontend (terminal 2) ----
cd frontend
npm install
npm run dev
# -> http://127.0.0.1:5173
```

macOS / Linux: use `python3 -m venv .venv` and `source .venv/bin/activate`.

**Always use `127.0.0.1`, not `localhost`.** On Windows `localhost` can resolve to IPv6 and the page stays blank.

### First run needs internet (only for semantic search)

`/search` and the agent's semantic tool use ChromaDB's built-in embedding model
(all-MiniLM-L6-v2, ONNX, ~80 MB). ChromaDB downloads it **once**, on the first semantic query.
Without internet that call returns a clear `503` message; **everything else works offline**
(recommendations, hotel details, ABSA, global dataset, rule-based chat on filter queries).

## Running the tests

```powershell
pip install -r requirements-dev.txt
python -m pytest tests -q
```

The one semantic-search test is skipped automatically when the embedding model is not available.

Frontend tests (optional, installed on demand so `npm install` stays light):

```powershell
cd frontend
npm i --no-save vitest@2 jsdom@24 @testing-library/react@16 @testing-library/dom@10
npx vitest run tests --environment jsdom      # integration tests need the backend running
```

## Configuration (`backend/.env`)

```powershell
cd backend
copy .env.example .env            # then edit .env
```

| Variable | Default | Meaning |
|---|---|---|
| `DATA_SOURCE` | `csv` | `csv` = bundled files, `db` = PostgreSQL (falls back to CSV, and prints why, if the DB is unreachable) |
| `DB_HOST/PORT/NAME/USER/PASSWORD` | localhost / 5432 / hotel_assistant / postgres / – | only for `DATA_SOURCE=db` |
| `CORS_ORIGINS` | `*` | comma-separated list of allowed browser origins |

Real environment variables always win over `.env`. Never commit `.env`.
Optional frontend setting: `VITE_API_URL` in `frontend/.env` (default `http://127.0.0.1:8000`).

## Database (PostgreSQL) — optional

Run these from the **project root** so the relative CSV paths resolve:

```powershell
psql -U postgres -c "CREATE DATABASE hotel_assistant;"
psql -U postgres -d hotel_assistant -f database/schema.sql
psql -U postgres -d hotel_assistant -c "\copy hotels FROM 'data/hotels_processed.csv' WITH (FORMAT csv, HEADER true)"
psql -U postgres -d hotel_assistant -c "\copy hotel_reviews FROM 'data/hotel_reviews.csv' WITH (FORMAT csv, HEADER true)"
psql -U postgres -d hotel_assistant -c "\copy hotel_aspect_sentiment FROM 'data/hotel_aspect_sentiment.csv' WITH (FORMAT csv, HEADER true)"
psql -U postgres -d hotel_assistant -c "\copy hotel_aspect_transformer FROM 'data/hotel_aspect_transformer.csv' WITH (FORMAT csv, HEADER true)"
```

Import in that order (the other tables reference `hotels`). Then set `DATA_SOURCE=db` and your
`DB_PASSWORD` in `backend/.env` and restart the backend — `/health` should report
`"data_source": "postgresql"`.

## Optional: LLM chat with Ollama

`POST /chat` with `"backend": "ollama"` uses a local LLM. Install Ollama, run `ollama serve` and
`ollama pull llama3.1`. If Ollama is not running the API answers `503` with instructions.
The default `"backend": "rule"` is a deterministic orchestrator (not an LLM) and needs nothing extra.

## Trained BERT model

`models/bert-hotel-515k-final/` is a binary sentiment classifier (87.37% test accuracy).
It is integrated as the 5th feature of the global recommender: notebook 11 ran it over all
491,150 cleaned reviews and merged the per-hotel mean positive probability
(`data/global/hotel_bert_sentiment.csv`, weight 0.10 in Blend A). The backend reads that CSV —
it does not load the raw model at runtime. To run the model yourself you additionally need
`pip install torch transformers` (not part of `requirements.txt` on purpose).

## Hybrid recommender (CBF + CF)

The Pakistani recommender is content-based (rating / ABSA aspects / value / price tier,
plus a cosine preference match). On top of that, an item-item Collaborative Filtering
component (`src/hotel_assistant/collaborative.py`) can blend in when a request carries a
`session_id` with enough interaction history: `final = alpha * CBF + (1 - alpha) * CF`,
alpha from the `HYBRID_ALPHA` env var (default 0.7). Cold-start sessions fall back to pure
CBF. The interaction data is **simulated** (`data/interactions_simulated.csv`, generated by
`scripts/generate_interactions.py` from traveller personas) because the system has no real
users yet — CF evaluation numbers on it are indicative only (see `evaluation/CF_EVALUATION.md`).

## Colab notebooks

`colab/04`–`10` are run by you on Colab (GPU where needed): preprocessing, lexicon baseline,
DeBERTa-v3 ABSA, RAG, agent tool-calling, global 515K preprocessing, global BERT training.

## Data honesty rules

- Unknown → NULL / `Unknown`. No fabrication.
- Pakistani prices: Google Hotels snapshot (date-stamped), not live rates. Every row has source + verification_status.
- Global prices are **simulated** (`price_source = synthetic_demo`) and must be described as such.
- Hotels flagged `permanently_closed` are never recommended or returned by search.
- One OpenStreetMap-sourced hotel (BWP-003) has no name; it is shown as "Unnamed hotel".

See `AUDIT_REPORT.md` for the list of bugs fixed in the latest audit.
