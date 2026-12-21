# SHEI-Q

Self-Healing Energy Intelligence for EV fleets, with quantum optimization (QAOA on Aer and IBM hardware).

Full setup guide and the 3-minute demo script arrive in Step 7. Quick start for now:

```bash
cp .env.example .env              # OFFLINE_MODE=true works with no accounts

cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m app.db.seed --dry-run   # validate data/sample_scenario.json
python -m pytest
uvicorn app.main:app --reload --port 8000

cd ../frontend                    # second terminal
npm install && npm run dev        # http://localhost:5173
```

To use Supabase: run `supabase/schema.sql` in the SQL editor, fill in the keys in `.env`,
set `OFFLINE_MODE=false`, then run `python -m app.db.seed` (without `--dry-run`).
