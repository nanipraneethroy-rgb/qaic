# SHEI-Q

Self-Healing Energy Intelligence for EV fleets, with quantum optimization (QAOA on Aer and IBM hardware).

- **[Setup guide](docs/SETUP.md)**: environment variables, backend, frontend, quantum CLI, Supabase, IBM, deployment, troubleshooting
- **[3-minute demo script](docs/DEMO.md)**: timed walkthrough, presenter notes and fallbacks

Quick start:

```bash
cp .env.example .env              # OFFLINE_MODE=true works with no accounts

cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -r requirements-quantum.txt   # Qiskit/Aer for the QAOA solver
python -m app.db.seed --dry-run   # validate data/sample_scenario.json
python -m pytest
uvicorn app.main:app --reload --port 8000

cd ../frontend                    # second terminal
npm install && npm run dev        # http://localhost:5173
```

Compare solvers: `python -m app.quantum.cli --example 4qubit --compare` (from `backend/`).

To use Supabase: run `supabase/schema.sql` then `supabase/migrations/002_quantum.sql` in the SQL editor, fill in the keys in `.env`,
set `OFFLINE_MODE=false`, then run `python -m app.db.seed` (without `--dry-run`).
