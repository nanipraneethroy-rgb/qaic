"""Tests for energy model and QUBO builders (assignment + charging)."""
from __future__ import annotations

import itertools
import random

import pytest

from app.core.models import ChargingStation, Delivery, ScenarioConfig, Vehicle
from app.quantum.assignment import (
    _pair_cost,
    build_assignment_qubo,
    build_four_qubit_example,
)
from app.quantum.charging import build_charging_qubo
from app.quantum.energy import estimate_energy_kwh, haversine_km


def _qubo_exact_min(problem) -> tuple[str, float]:
    best_bits, best_val = "", float("inf")
    for tup in itertools.product("01", repeat=problem.n_qubits):
        bits = "".join(tup)
        val = problem.evaluate_qubo(bits)
        if val < best_val:
            best_val = val
            best_bits = bits
    return best_bits, best_val


def _original_assignment_exact_min(
    vehicles: list[Vehicle],
    deliveries: list[Delivery],
    cfg: ScenarioConfig,
) -> float:
    """Brute-force minimum of the original assignment problem (feasible only)."""
    best = float("inf")
    for assign in itertools.product(vehicles, repeat=len(deliveries)):
        counts: dict[str, int] = {}
        ok = True
        total = 0.0
        for v, d in zip(assign, deliveries):
            counts[v.id] = counts.get(v.id, 0) + 1
            if counts[v.id] > cfg.max_deliveries_per_vehicle:
                ok = False
                break
            energy, late, _ = _pair_cost(v, d, cfg, cfg.congestion_default)
            avail = max(0.0, (v.battery_soc - cfg.reserve_soc_pct) / 100.0 * v.capacity_kwh)
            if v.status == "stranded" or v.battery_soc <= cfg.reserve_soc_pct:
                ok = False
                break
            if v.load_kg + d.weight_kg > cfg.max_payload_kg or energy > avail:
                ok = False
                break
            total += energy + cfg.w_lateness * late
        if ok and total < best:
            best = total
    return best


def test_energy_model_formula():
    assert estimate_energy_kwh(0.0) == 0.0
    assert estimate_energy_kwh(10.0, congestion=0.0, load_kg=0.0) == pytest.approx(2.0)
    assert estimate_energy_kwh(10.0, congestion=1.0, load_kg=2000.0) == pytest.approx(6.0)
    assert haversine_km(12.97, 77.59, 12.97, 77.59) == pytest.approx(0.0)


def test_four_qubit_example_exact():
    vehicles, deliveries, cfg, problem = build_four_qubit_example()
    assert problem.n_vars == 4
    assert problem.n_slack == 0
    assert problem.n_qubits == 4

    best_bits, best_qubo = _qubo_exact_min(problem)
    orig_opt = _original_assignment_exact_min(vehicles, deliveries, cfg)
    assert best_qubo == pytest.approx(orig_opt, abs=1e-6)

    plan = problem.decode(best_bits)
    assert len(plan["assignments"]) == 2
    assert {a["delivery_id"] for a in plan["assignments"]} == {"D-1", "D-2"}


def test_infeasible_pairs_removed_before_qubo():
    cfg = ScenarioConfig(reserve_soc_pct=10, max_payload_kg=600, max_deliveries_per_vehicle=2)
    vehicles = [
        Vehicle(
            id="EV-LOW", name="Low Battery", lat=12.95, lng=77.60,
            battery_soc=8, battery_soh=90, capacity_kwh=40, load_kg=0, status="idle",
        ),
        Vehicle(
            id="EV-OK", name="Healthy", lat=12.95, lng=77.60,
            battery_soc=85, battery_soh=96, capacity_kwh=40, load_kg=0, status="idle",
        ),
    ]
    deliveries = [
        Delivery(
            id="D-1", dest_lat=12.96, dest_lng=77.61,
            weight_kg=50, deadline_min=60, priority=1,
        ),
    ]
    problem = build_assignment_qubo(vehicles, deliveries, cfg, include_v2v=False)
    assert problem.var_names == ["x_EV-OK_D-1"]
    assert problem.metadata["removed_infeasible_pairs"] == 1


@pytest.mark.parametrize("seed", range(20))
def test_twenty_random_assignment_instances_qubo_matches_original(seed: int):
    rng = random.Random(100 + seed)
    cfg = ScenarioConfig(
        reserve_soc_pct=10,
        max_deliveries_per_vehicle=2,
        max_payload_kg=600,
        avg_speed_kmh=30,
        congestion_default=rng.choice([0.0, 0.2, 0.5]),
        w_lateness=0.1,
    )
    vehicles = [
        Vehicle(
            id=f"EV-{i}",
            name=f"Van {i}",
            lat=12.90 + rng.uniform(0, 0.08),
            lng=77.55 + rng.uniform(0, 0.08),
            battery_soc=rng.uniform(55, 95),
            battery_soh=95,
            capacity_kwh=40,
            load_kg=0,
            status="idle",
        )
        for i in range(2)
    ]
    deliveries = [
        Delivery(
            id=f"D-{j}",
            dest_lat=12.90 + rng.uniform(0, 0.08),
            dest_lng=77.55 + rng.uniform(0, 0.08),
            weight_kg=rng.uniform(30, 150),
            deadline_min=120,
            priority=rng.randint(1, 3),
        )
        for j in range(2)
    ]

    orig_opt = _original_assignment_exact_min(vehicles, deliveries, cfg)
    problem = build_assignment_qubo(vehicles, deliveries, cfg, include_v2v=False)
    assert problem.n_qubits == 4

    best_bits, qubo_opt = _qubo_exact_min(problem)
    assert qubo_opt == pytest.approx(orig_opt, abs=1e-6)
    plan = problem.decode(best_bits)
    assert {a["delivery_id"] for a in plan["assignments"]} == {"D-0", "D-1"}


def test_charging_qubo_exact_and_no_slack_qubits():
    vehicles = [
        Vehicle(
            id="EV-1", name="Low 1", lat=12.95, lng=77.60,
            battery_soc=25, battery_soh=90, capacity_kwh=40, load_kg=0, status="idle",
        ),
        Vehicle(
            id="EV-2", name="Low 2", lat=12.96, lng=77.61,
            battery_soc=35, battery_soh=92, capacity_kwh=40, load_kg=0, status="idle",
        ),
    ]
    stations = [
        ChargingStation(
            id="CS-1", name="Hub 1", lat=12.955, lng=77.605,
            total_chargers=2, free_chargers=2, rate_kw=50, wait_min=2,
        ),
    ]
    problem = build_charging_qubo(
        vehicles,
        stations,
        vehicle_priorities={"EV-1": 2.0, "EV-2": 1.0},
    )
    assert problem.n_vars == 4
    assert problem.n_slack == 0
    assert problem.n_qubits == 4

    best_bits, best_val = _qubo_exact_min(problem)
    plan = problem.decode(best_bits)
    chosen_slots = [c["slot_id"] for c in plan["charging"]]
    assert len(chosen_slots) == 2
    assert len(set(chosen_slots)) == 2  # at most one vehicle per slot
    assert best_val == pytest.approx(plan["total_cost"], abs=1e-4)
