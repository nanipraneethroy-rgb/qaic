# SHEI-Q: 3-Minute Demo Script

**Story:** an EV delivery fleet loses charge in the middle of a shift. SHEI-Q finds the problem, re-plans charging and
vehicle-to-vehicle (V2V) energy transfers, and shows the assignment problem solved as a QUBO with QAOA.

## Before you present (5 minutes beforehand)

1. Finish `docs/SETUP.md` sections 3 to 6 (offline mode is fine).
2. Terminal A: `cd backend && uvicorn app.main:app --port 8000`
3. Terminal B: `cd frontend && npm run dev`, then open http://localhost:5173 at **All Andhra Pradesh**.
4. Terminal C: `cd backend` with the venv active, and the command `python -m app.quantum.cli --example 4qubit --compare` typed but not run.
   Run it once beforehand so Qiskit is already loaded.
5. Confirm the map tiles and road lines appear (this needs internet). If they don't, follow the fallback notes below.
6. Zoom the browser to about 110% and make the terminal font large.

## Script

| Time | Screen | Say / do |
| ---- | ------ | -------- |
| **0:00 to 0:20** | Command Center, All Andhra Pradesh | "Electric delivery fleets fail quietly. A van drops below a safe charge, deliveries slip, and dispatchers re-plan by hand. SHEI-Q is a self-healing energy layer for the fleet." Point at the four stat cards: active fleet, dispatch coverage, charging attention, free chargers. |
| **0:20 to 0:50** | Live Fleet | "These are three cities in Andhra Pradesh: Vijayawada, Visakhapatnam and Amaravati." Switch the region to **Vijayawada**. Click a vehicle in the list. "Each van shows its battery state of charge, its health and its assigned deliveries. The lines follow real roads, not straight lines." Point out the box markers (deliveries), the lightning markers (chargers) and the dashed cyan V2V lines. |
| **0:50 to 1:30** | Recovery | "These vans are below 50% charge. For each one, SHEI-Q ranks every charging station by distance, wait time and price, and the top option is marked BEST." Point at the recommended stop on one card. Scroll to **Nearby V2V charging**. "When there's no good charger nearby, a van with spare charge drives over and transfers 5 kWh. Pairs are limited to 18 km, so the trip is worth the energy." |
| **1:30 to 2:30** | Terminal C | "The core decision, which van takes which delivery, is a combinatorial optimization problem. We encode it as a QUBO and solve it four ways." Run the CLI. While it runs: "Four qubits: two vans and two deliveries. Constraint violations are added as penalty terms." When the table prints, point out that greedy, bruteforce, annealing and **qaoa_aer** all reach objective `0.5961` with `approx 1.000`, that QAOA uses a depth-8 circuit, and that `p_opt` is about 0.49: "about half of QAOA's samples land on the optimal plan." Show the decoded plan: EV-1 to D-1, EV-2 to D-2, zero late deliveries. |
| **2:30 to 2:50** | Quantum Lab (browser) | "In the product, this sits behind the Quantum Lab. Bruteforce verifies small cases exactly, and QAOA runs on the Aer simulator today, with IBM hardware as the next target." Click **Optimize routes** to show the trace panel. |
| **2:50 to 3:00** | Command Center | "Everything you saw runs offline from sample data. Connect Supabase, and the same dashboard updates live through Realtime. SHEI-Q: the fleet heals itself before deliveries slip." |

## Accuracy notes for the presenter

- The **Quantum Lab** and **Recovery** run buttons in the dashboard are UI previews and are not wired to the solver yet.
  The real QAOA result is the CLI run at 1:30, so always show the CLI.
- IBM hardware is not called yet. A token only flips `ibm_configured` in `/api/health`. Present it as the next step.
- The CLI output is deterministic with `--seed 42`. `p_opt` and runtime may vary slightly between machines.

## Fallbacks

| Problem | Recovery |
| ------- | -------- |
| No internet (blank map, no routes) | Stay on Recovery. The station rankings and V2V pairs come from the backend and still load. Say "the map needs tiles; the decisions don't." |
| Dashboard shows "Backend not reachable" | Restart terminal A, then refresh. Meanwhile, open http://localhost:8000/api/demo?city=Vijayawada to show the raw plan. |
| CLI is slow or Qiskit is missing | Run `python -m app.quantum.cli --example 4qubit` (without `--compare`). It prints the exact QUBO optimum and plan without QAOA. |
| Short on time | Skip Live Fleet. Go from Command Center to Recovery, then the CLI. |
