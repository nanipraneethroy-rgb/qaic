import re

import pytest

from app.core.config import ROOT
from app.db.seed import load_scenario, scenario_rows, seed_supabase

SCHEMA = ROOT / "supabase" / "schema.sql"


def schema_columns(table: str) -> set[str]:
    """Column names declared for a table in schema.sql."""
    sql = SCHEMA.read_text(encoding="utf-8")
    block = re.search(rf"create table if not exists {table} \((.*?)\n\);", sql, re.S).group(1)
    lines = [line.strip() for line in block.splitlines()]
    return {line.split()[0] for line in lines if line and not line.startswith("--")}


class FakeTable:
    def __init__(self, log, name):
        self.log, self.name = log, name

    def delete(self):
        self.log.append(("delete", self.name))
        return self

    def insert(self, rows):
        self.log.append(("insert", self.name))
        return self

    def is_(self, *_):
        return self

    @property
    def not_(self):
        return self

    def execute(self):
        return self


class FakeClient:
    def __init__(self):
        self.log = []

    def table(self, name):
        return FakeTable(self.log, name)


def test_counts():
    s = load_scenario()
    assert (len(s.vehicles), len(s.deliveries), len(s.charging_stations)) == (5, 6, 3)


def test_deliveries_start_unassigned():
    assert all(d.assigned_vehicle is None and d.status == "pending" for d in load_scenario().deliveries)


@pytest.mark.parametrize("table", ["vehicles", "charging_stations", "deliveries"])
def test_rows_match_schema(table):
    row = scenario_rows(load_scenario())[table][0]
    assert set(row) <= schema_columns(table)


def test_seed_clears_children_first_and_inserts_parents_first():
    client = FakeClient()
    counts = seed_supabase(client, load_scenario())
    assert counts == {"vehicles": 5, "charging_stations": 3, "deliveries": 6}
    ops = [op for op, _ in client.log]
    deletes = [t for op, t in client.log if op == "delete"]
    inserts = [t for op, t in client.log if op == "insert"]
    assert "delete" not in ops[ops.index("insert"):]  # everything cleared before any insert
    assert deletes.index("solver_runs") < deletes.index("plans") < deletes.index("disruptions")
    assert deletes.index("deliveries") < deletes.index("vehicles")
    assert inserts.index("vehicles") < inserts.index("deliveries")
