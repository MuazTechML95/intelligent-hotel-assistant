# Deployment Guide — Intelligent Hotel Assistant

## Local run (development)

```
# backend (terminal 1) — check health first
cd backend && uvicorn main:app --reload
# http://127.0.0.1:8000/health  -> {"status":"ok","hotels":1483,...}

# frontend (terminal 2)
cd frontend && npm run dev
# http://127.0.0.1:5173  (never open dist/index.html directly)
```

Notes: use `127.0.0.1`, not `localhost` (on Windows `localhost`
can resolve to IPv6 while the servers listen on IPv4). Python 3.12,
venv `fyp-venv` on the dev VM (`python3`, never bare `python`).
`DATA_SOURCE=csv` by default; `DATA_SOURCE=db` uses PostgreSQL
with automatic CSV fallback (see `backend/.env.example`).

## Vercel (live)

- Live site: https://intelligent-hotel-assistant.vercel.app
- GitHub repo: https://github.com/MuazTechML95/intelligent-hotel-assistant
  (private, main). Pushes to `main` auto-deploy.
- Project: `intelligent-hotel-assistant`
  (`prj_1eFJljuwSKpBEMQnP8Ni0BT2dfiD`, team `muaztechml95's projects`).
- How it works: `api/index.py` is a thin wrapper (sys.path for
  `backend/` + `src/`, strips the `/api` prefix, copies `chroma_db`
  to `/tmp`, sets `HF_HOME=/tmp`); the repo's own `vercel.json`
  (builds + routes) is correct.
- **Do NOT use the Vercel dashboard "Import multi-service project"**:
  its suggested vercel.json is wrong for this repo (`api/` is only a
  wrapper; `backend/` needs sibling `src/` + `data/`).
- Frontend build needs `VITE_API_URL=/api` (set in the Vercel
  project env vars) so the browser calls the same origin.
- The live backend is rule-based only (no Ollama on Vercel); the
  chat UI labels it as such.
- `evaluation/results/*.csv` are tracked in git (see `.gitignore`)
  so GET /evaluation has data on Vercel. Without them the Model Lab
  shows "Evaluation not available".
- Verify a deployment live before calling it done: homepage 200,
  `/api/health` 200 with 1,483 hotels, POST `/api/recommend`
  (Lahore ≤ 50000 → Royal Swiss first), `/api/evaluation`,
  `/api/dataset-stats`, and the Model Lab tab in the browser.

## CORS

`CORS_ORIGINS` env var restricts origins
(e.g. `http://127.0.0.1:5173`). The default is `*` so local
development works out of the box. For a production deployment,
set `CORS_ORIGINS` to the site's own origin only.

## Docker (not run-verified)

`Dockerfile.backend`, `frontend/Dockerfile`, `docker-compose.yml`
exist and the compose file parses, but they were **never
run-verified** (no Docker on the dev VM). Verify on a machine with
Docker before claiming it works. The compose DB passwords are
placeholder `changeme` — change them before any real deployment.
