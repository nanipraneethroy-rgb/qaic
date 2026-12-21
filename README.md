# SHEI-Q | Energy-aware EV dispatch

**Self-Healing Energy Intelligence for EV fleets** is a hackathon-ready dispatch prototype for balancing delivery coverage, battery reserve, charging access and vehicle-to-vehicle (V2V) recovery. The demo currently ships with deterministic sample scenarios for Vijayawada, Visakhapatnam and Amaravati.

## What the demo shows

- **Command Center:** fleet health, assignment coverage, battery watchlist and route map.
- **Live Fleet:** scenario vehicle telemetry, assigned delivery stops, charging stations and road-network routes.
- **Charge & Route Planner:** station options ranked by distance, wait and energy cost, plus nearby V2V recommendations.
- **Quantum Lab:** QUBO assignment and energy modules in the backend; the UI labels the trace as illustrative until a solver endpoint is connected.
- **Offline-first operation:** the API works with local scenario data and no account keys.

All current fleet and charger values are illustrative demo data, not live vehicle telemetry or guaranteed operational savings. OSRM road geometry and OpenStreetMap tiles need internet access; the rest of the scenario dashboard can run locally.

## Run in VS Code

Requirements: Python 3.11+ (3.12 recommended) and Node.js 18+.

1. Open this folder in VS Code and copy `.env.example` to `.env`. Leave `OFFLINE_MODE=true` for the no-account demo.
2. Open a terminal and start the API:

   ```powershell
   cd backend
   py -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   uvicorn app.main:app --reload --port 8000
   ```

3. Open a second terminal and start the web app:

   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

4. Open `http://localhost:5173`. API documentation is at `http://localhost:8000/docs`.

## Configuration and key safety

The included `.env.example` documents optional Supabase and IBM Quantum settings. Keep real credentials in a local `.env` or your hosting provider's secret-variable settings. `.env` is ignored by Git and excluded from the delivery ZIP. Never put `SUPABASE_SERVICE_ROLE_KEY` or `IBM_QUANTUM_TOKEN` in a `VITE_*` variable: Vite variables are bundled into browser code. Only a Supabase anon key is suitable for browser use, with database row-level security enabled.

No real secrets are included. Before cloud deployment, configure only the required server-side keys in the chosen provider and set `CORS_ORIGINS` to the deployed frontend origin.

## Build and deployment

```powershell
cd frontend
npm run build
```

`Dockerfile` and `railway.toml` provide a Railway-compatible backend/full-stack container setup. `frontend/vercel.json` supports client-side route fallback on Vercel. Deployment needs an authenticated hosting account and a configured project; no provider credentials are included in this package. For a Vercel frontend, set `VITE_API_URL` to the public backend URL. For Railway, the service uses the included Dockerfile and `/api/health` health check.

### Deploy free on Render

The included `render.yaml` creates one free Docker web service that serves both the React frontend and FastAPI backend at the same public URL. Free services can spin down when idle and may take time to wake on the first request.

1. Push this project to a GitHub repository you control.
2. Sign in to Render, choose **New → Blueprint**, and connect that repository.
3. Review the `shei-q` service and deploy. Keep `OFFLINE_MODE=true` for the sample demo; no secret keys are needed.
4. Open the generated `onrender.com` URL. The health endpoint is `/api/health`.

The frontend is built inside the Docker image, so the hosted app and API use the same origin. Optional secrets can later be added under the service's environment settings; never commit them to Git.

## Project layout

```text
backend/app/       FastAPI API, scenario dispatch and QUBO modules
frontend/src/      React dashboard, route map and API client
data/              Sample scenario
supabase/          Optional database schema and migrations
```
