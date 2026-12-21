"""Load data/sample_scenario.json and seed Supabase (or dry-run offline).

Usage, from backend/:  python -m app.db.seed [--dry-run]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from app.core.config import ROOT, Settings, get_settings
from app.core.models import Scenario

SCENARIO_PATH = ROOT / "data" / "sample_scenario.json"

# Children first, so foreign keys never block a delete.
TABLES_TO_CLEAR = [
    "agent_logs", "solver_runs", "plans", "disruptions",
    "deliveries", "vehicles", "charging_stations",
]
# Parents first, so deliveries can point at vehicles.
TABLES_TO_FILL = ["vehicles", "charging_stations", "deliveries"]


def load_scenario(path: Path = SCENARIO_PATH) -> Scenario:
    """Read and validate the scenario file."""
    if not path.exists():
        raise FileNotFoundError(f"Scenario file not found: {path}")
    return Scenario.model_validate_json(path.read_text(encoding="utf-8"))


def scenario_rows(s: Scenario) -> dict[str, list[dict[str, Any]]]:
    """Scenario -> one list of DB-shaped rows per table."""
    return {
        "vehicles": [v.model_dump() for v in s.vehicles],
        "charging_stations": [c.model_dump() for c in s.charging_stations],
        "deliveries": [d.model_dump() for d in s.deliveries],
    }


def seed_supabase(client: Any, s: Scenario) -> dict[str, int]:
    """Clear all tables, then insert the scenario. Returns rows per table."""
    for table in TABLES_TO_CLEAR:  # a filter is required; "id is not null" matches all
        client.table(table).delete().not_.is_("id", "null").execute()
    rows = scenario_rows(s)
    for table in TABLES_TO_FILL:
        client.table(table).insert(rows[table]).execute()
    return {table: len(rows[table]) for table in TABLES_TO_FILL}


def make_client(settings: Settings) -> Any:
    """Supabase client with the service role key (backend only)."""
    from supabase import create_client

    return create_client(settings.supabase_url, settings.supabase_service_role_key)


def print_summary(s: Scenario) -> None:
    total_kg = sum(d.weight_kg for d in s.deliveries)
    print(f"Scenario: {s.name} ({s.city})")
    print(f"  vehicles           {len(s.vehicles)}")
    print(f"  deliveries         {len(s.deliveries)}  ({total_kg:.0f} kg total)")
    print(f"  charging_stations  {len(s.charging_stations)}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Seed the SHEI-Q sample scenario.")
    parser.add_argument("--dry-run", action="store_true", help="validate and print only")
    args = parser.parse_args(argv)

    try:
        scenario = load_scenario()
    except Exception as exc:  # missing file, bad JSON or failed validation
        print(f"ERROR: cannot load scenario: {exc}", file=sys.stderr)
        return 1
    print_summary(scenario)

    settings = get_settings()
    if args.dry_run or settings.offline_mode:
        if args.dry_run:
            reason = "--dry-run"
        elif settings.offline_requested:
            reason = "OFFLINE_MODE=true"
        else:
            reason = "Supabase keys missing"
        print(f"Offline ({reason}): nothing written to Supabase.")
        return 0

    try:
        counts = seed_supabase(make_client(settings), scenario)
    except Exception as exc:
        print(
            f"ERROR: Supabase seed failed: {exc}\n"
            "Tip: run supabase/schema.sql first, or set OFFLINE_MODE=true.",
            file=sys.stderr,
        )
        return 1
    print("Seeded Supabase: " + ", ".join(f"{t}={n}" for t, n in counts.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
