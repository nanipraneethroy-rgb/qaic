# SHEI-Q Setup Guide

This guide takes you from a fresh clone to a running backend, dashboard and quantum solver
comparison. It then covers the optional Supabase, IBM Quantum and deployment setup.

You do not need any accounts. With `OFFLINE_MODE=true`, everything runs from built-in sample data.

---

## 1. Prerequisites

| Tool    | Version       | Used for                                  |
| ------- | ------------- | ----------------------------------------- |
| Python  | 3.12 or newer | FastAPI backend, QUBO builders, solvers   |
| Node.js | 18 or newer   | Vite + React dashboard                    |
| Git     | any           | cloning the repo                          |

The pinned quantum stack (`backend/requirements-quantum.txt`) has been tested on Python 3.13 and 3.14.

## 2. Repository layout

```
.env.example            one .env at the repo root, shared by the backend and the frontend
backend/                FastAPI app (app/), tests (tests/), requirements
  app/api/              /api/health, /api/demo, /api/routes/road
  app/quantum/          QUBO builders, validator, solvers, CLI
  app/db/seed.py        loads data/sample_scenario.json into Supabase (or dry-runs it)
frontend/               Vite + React + Tailwind + Leaflet dashboard
data/sample_scenario.json   Bengaluru sample fleet used by the seed script and tests
supabase/schema.sql     base tables, read-only RLS, Realtime
supabase/migrations/    002_quantum.sql (zones, benchmarks); run after schema.sql
Dockerfile, railway.toml    backend container for Railway
```

## 3. Configure the environment

```bash
cp .env.example .env
```

The defaults work offline. Only change what you need:

| Variable                     | Default | Notes |
| ---------------------------- | ------- | ----- |
| `OFFLINE_MODE`               | `true`  | Uses in-memory sample data. The backend also falls back to offline mode when `SUPABASE_URL` or `SUPABASE_SERVICE_ROLE_KEY` is missing. |
| `SUPABASE_URL`               | empty   | Backend only. |
| `SUPABASE_ANON_KEY`          | empty   | Backend only. |
| `SUPABASE_SERVICE_ROLE_KEY`  | empty   | **Secret.** Backend only. Bypasses RLS, so never put it in a `VITE_*` variable. |
| `IBM_QUANTUM_TOKEN`          | empty   | **Secret.** Optional. `/api/health` shows `ibm_configured: true` once it is set. |
| `IBM_BACKEND`                | empty   | Optional IBM device name. |
| `MAX_QUBITS`                 | `14`    | Upper bound for one QAOA subproblem. |
| `QAOA_REPS`                  | `2`     | QAOA circuit layers (p). |
| `QAOA_SHOTS`                 | `4000`  | Sampling shots. |
| `QAOA_MAXITER`               | `100`   | Classical optimizer iterations. |
| `CVAR_ALPHA`                 | `0.2`   | CVaR fraction used by the QAOA objective. |
| `USE_NOISY_SIM`              | `true`  | Uses a noisy Aer simulator. |
| `SEED`                       | `42`    | Fixed seed so runs can be reproduced. |
| `CORS_ORIGINS`               | empty   | Comma-separated extra origins. `localhost:5173` and `*.vercel.app` are always allowed. |
| `VITE_API_URL`               | empty   | Frontend. Leave empty locally because Vite proxies `/api` to port 8000. Set it to the backend URL in production. |
| `VITE_SUPABASE_URL`          | empty   | Frontend, public. |
| `VITE_SUPABASE_ANON_KEY`     | empty   | Frontend, public. The anon key can only read data. |

Only variables that start with `VITE_` reach the browser. `frontend/vite.config.js` reads the root `.env` through `envDir: ".."`.

## 4. Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -r requirements-quantum.txt   # Qiskit + Aer; required for the QAOA solver
```

Check the install:

```bash
python -m app.db.seed --dry-run   # validates data/sample_scenario.json
python -m pytest                  # all tests should pass
```

Expected dry-run output:

```
Scenario: SHEI-Q sample fleet (Bengaluru)
  vehicles           5
  deliveries         6  (655 kg total)
  charging_stations  3
Offline (--dry-run): nothing written to Supabase.
```

Start the API:

```bash
uvicorn app.main:app --reload --port 8000
```

| Endpoint                     | What it returns |
| ---------------------------- | --------------- |
| `GET /api/health`            | `status`, `offline_mode`, `supabase_configured`, `ibm_configured` (flags only, no secrets) |
| `GET /api/demo?city=...`     | Fleet, deliveries, stations, ranked charging options, V2V recommendations. `city` is `All Andhra Pradesh` (default), `Vijayawada`, `Visakhapatnam` or `Amaravati`. |
| `POST /api/routes/road`      | Road geometry for 2 to 20 `{lat, lng}` waypoints, from the public OSRM server. Requires internet; returns 503 when OSRM is unreachable. |
| `GET /docs`                  | Interactive OpenAPI docs |

## 5. Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173 (strict port)
```

The dashboard has four pages: **Command Center**, **Live Fleet**, **Recovery** and **Quantum Lab**, plus a region selector.
The map tiles (OpenStreetMap) and road-following route lines (OSRM) need internet. Without it, the fleet data,
stats and recovery cards still load, but the map and route lines stay empty.

### Single-port option

If you build the frontend, FastAPI serves it from `frontend/dist`:

```bash
cd frontend && npm run build
cd ../backend && uvicorn app.main:app --port 8000   # dashboard at http://localhost:8000
```

## 6. Quantum solver CLI

Run this from `backend/` with `requirements-quantum.txt` installed:

```bash
python -m app.quantum.cli --example 4qubit            # QUBO details + exact optimum
python -m app.quantum.cli --example 4qubit --compare  # greedy vs bruteforce vs annealing vs QAOA (Aer)
```

Options: `--shots` (default 4000), `--maxiter` (default 80), `--seed` (default 42).
With the default seed, every solver finds the same optimal plan (`bits=1001`: EV-1 takes D-1 and EV-2 takes D-2)
in a few seconds. QAOA also reports its circuit depth and `p_opt`, the probability of sampling the optimum.

## 7. Supabase (optional)

1. Create a Supabase project.
2. In the SQL editor, run `supabase/schema.sql`, then `supabase/migrations/002_quantum.sql`. Both scripts are safe to re-run.
   Together they create the tables, read-only RLS policies for `anon`/`authenticated`, and the Realtime publication.
3. Fill in `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY` in `.env`.
4. Set `OFFLINE_MODE=false`.
5. Seed the data from `backend/`:

   ```bash
   python -m app.db.seed
   ```

   This clears the scenario tables and inserts the sample vehicles, stations and deliveries.
6. Restart uvicorn. `/api/health` should now return `"offline_mode": false, "supabase_configured": true`.

## 8. IBM Quantum (optional)

Add `IBM_QUANTUM_TOKEN` (and optionally `IBM_BACKEND`) to `.env`, then restart the backend. `/api/health` reports
`ibm_configured: true`. QAOA runs on Aer until IBM hardware runs are enabled, so you don't need a token for the demo.

## 9. Deployment

**Backend on Railway.** `railway.toml` builds the root `Dockerfile` and health-checks `/api/health`. Set the backend variables
from section 3 in Railway, plus `CORS_ORIGINS` if the frontend is not served from `*.vercel.app`.
The image installs only `requirements.txt`. To run QAOA in production, add `requirements-quantum.txt` to the Dockerfile.

**Frontend on Vercel.** Set the project root directory to `frontend` (build `npm run build`, output `dist`).
Set `VITE_API_URL` to the Railway URL, and set the `VITE_SUPABASE_*` variables if you use Supabase.
`frontend/vercel.json` rewrites every path to `index.html` so client-side routes work on reload.

## 10. Troubleshooting

| Symptom | Fix |
| ------- | --- |
| Dashboard shows "Backend not reachable on port 8000." | Start uvicorn on port 8000, or set `VITE_API_URL` when the backend runs elsewhere. |
| `Port 5173 is already in use` | Vite uses a strict port. Stop the other process; CORS only allows 5173 by default. |
| Map is blank or has no route lines | Needs internet for OpenStreetMap tiles and OSRM. The data is still served offline. |
| `ModuleNotFoundError: qiskit` | `pip install -r requirements-quantum.txt` inside the venv. |
| Seed fails with a Supabase error | Run `schema.sql` and `002_quantum.sql` first, check the service role key, or set `OFFLINE_MODE=true`. |
| `/api/health` still shows `offline_mode: true` | `OFFLINE_MODE=true` is still set, or `SUPABASE_URL`/`SUPABASE_SERVICE_ROLE_KEY` is empty. Restart uvicorn after editing `.env`. |
| Browser CORS error in production | Add the frontend origin to `CORS_ORIGINS` on the backend. |
