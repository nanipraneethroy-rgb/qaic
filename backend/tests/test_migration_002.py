"""Validate supabase/migrations/002_quantum.sql structure statically."""
from __future__ import annotations

import re

from app.core.config import ROOT

MIGRATION_002 = ROOT / "supabase" / "migrations" / "002_quantum.sql"


def _sql() -> str:
    return MIGRATION_002.read_text(encoding="utf-8")


def _columns(sql: str, table: str) -> set[str]:
    block = re.search(rf"create table if not exists {table} \((.*?)\n\);", sql, re.S).group(1)
    lines = [line.strip() for line in block.splitlines()]
    return {line.split()[0] for line in lines if line and not line.startswith("--")}


def test_zones_table_columns():
    cols = _columns(_sql(), "zones")
    assert {"id", "plan_id", "vehicle_ids", "delivery_ids", "n_qubits"} <= cols


def test_benchmarks_table_columns():
    cols = _columns(_sql(), "benchmarks")
    assert {
        "id", "n_qubits", "solver", "variant", "trial",
        "objective", "approx_ratio", "p_optimal", "runtime_ms", "feasible", "created_at",
    } <= cols


def test_solver_runs_quantum_columns_and_values():
    sql = _sql()
    expected_cols = [
        "module", "zone_id", "warm_start", "cvar_alpha", "reps", "optimizer",
        "shots", "circuit_depth", "approx_ratio", "p_optimal",
        "convergence", "histogram", "circuit_text", "qubo_meta",
    ]
    for col in expected_cols:
        assert f"add column if not exists {col} " in sql
    for solver in ("greedy", "bruteforce", "annealing", "qaoa_aer", "qaoa_noisy", "qaoa_ibm", "vqe_aer"):
        assert f"'{solver}'" in sql
    for module in ("assignment", "charging", "routing"):
        assert f"'{module}'" in sql


def test_rls_and_realtime_enabled():
    sql = _sql()
    assert "'zones'" in sql and "'benchmarks'" in sql
    assert "enable row level security" in sql
    assert "supabase_realtime" in sql
