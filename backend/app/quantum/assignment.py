"""Assignment + V2V energy sharing QUBO builder.

Decision variables:
  - x[v,d] = 1 if vehicle v serves delivery d
  - y[a,b] = 1 if donor vehicle a shares energy with stranded vehicle b

Objective:
  minimize  sum e[v,d] * x[v,d]
          + w_late * sum late[v,d] * x[v,d]
          + w_v2v * sum loss[a,b] * y[a,b]
          + P * sum_d (sum_v x[v,d] - 1)^2           (each delivery gets 1 vehicle)
          + P * sum_{a1 < a2, b} y[a1,b] * y[a2,b]   (<= 1 donor per stranded vehicle)
"""
from __future__ import annotations

from typing import Any

from qiskit_optimization import QuadraticProgram

from app.core.models import Delivery, ScenarioConfig, Vehicle
from app.quantum.energy import estimate_energy_kwh, haversine_km, travel_time_min
from app.quantum.qubo_base import (
    QuboProblem,
    bits_to_var_map,
    compute_penalty,
    finalize_qubo,
)


def _available_kwh(vehicle: Vehicle, reserve_soc_pct: float) -> float:
    return max(0.0, (vehicle.battery_soc - reserve_soc_pct) / 100.0 * vehicle.capacity_kwh)


def _pair_cost(
    vehicle: Vehicle,
    delivery: Delivery,
    cfg: ScenarioConfig,
    congestion: float,
) -> tuple[float, float, float]:
    """Return (energy_kwh, lateness_min, travel_min) for (vehicle, delivery)."""
    km = haversine_km(vehicle.lat, vehicle.lng, delivery.dest_lat, delivery.dest_lng)
    energy = estimate_energy_kwh(km, congestion=congestion, load_kg=vehicle.load_kg + delivery.weight_kg)
    t_min = travel_time_min(km, avg_speed_kmh=cfg.avg_speed_kmh, congestion=congestion)
    late = max(0.0, t_min - delivery.deadline_min)
    return energy, late, t_min


def _is_x_feasible(
    vehicle: Vehicle,
    delivery: Delivery,
    cfg: ScenarioConfig,
    energy_kwh: float,
    travel_min: float,
    *,
    enforce_deadline: bool = True,
) -> bool:
    """Filter infeasible (vehicle, delivery) pairs before building the QUBO."""
    if vehicle.status == "stranded":
        return False
    if vehicle.battery_soc <= cfg.reserve_soc_pct:
        return False
    if vehicle.load_kg + delivery.weight_kg > cfg.max_payload_kg:
        return False
    if energy_kwh > _available_kwh(vehicle, cfg.reserve_soc_pct):
        return False
    if enforce_deadline and travel_min > delivery.deadline_min:
        return False
    return True


def _is_v2v_feasible(donor: Vehicle, receiver: Vehicle, cfg: ScenarioConfig) -> tuple[bool, float]:
    """Return (feasible, loss_kwh) for donor sharing energy with stranded receiver."""
    if donor.id == receiver.id:
        return False, 0.0
    if receiver.status != "stranded":
        return False, 0.0
    if donor.status == "stranded" or donor.battery_soc <= cfg.reserve_soc_pct:
        return False, 0.0

    km = haversine_km(donor.lat, donor.lng, receiver.lat, receiver.lng)
    drive_kwh = estimate_energy_kwh(km, congestion=cfg.congestion_default, load_kg=donor.load_kg)
    needed_from_donor = drive_kwh + cfg.v2v_block_kwh / cfg.v2v_efficiency
    if needed_from_donor > _available_kwh(donor, cfg.reserve_soc_pct):
        return False, 0.0

    loss_kwh = drive_kwh + cfg.v2v_block_kwh * (1.0 / cfg.v2v_efficiency - 1.0)
    return True, loss_kwh


def build_assignment_qubo(
    vehicles: list[Vehicle],
    deliveries: list[Delivery],
    config: ScenarioConfig | None = None,
    *,
    congestion: float | None = None,
    include_v2v: bool = True,
    enforce_capacity_constraint: bool = True,
) -> QuboProblem:
    """Build the assignment + V2V QUBO problem."""
    cfg = config or ScenarioConfig()
    cong = cfg.congestion_default if congestion is None else congestion

    qp = QuadraticProgram(name="sheiq_assignment_v2v")
    linear: dict[str, float] = {}
    quadratic: dict[tuple[str, str], float] = {}

    x_vars: dict[tuple[str, str], str] = {}
    x_info: dict[str, dict[str, Any]] = {}
    removed_x = 0

    for d in deliveries:
        candidates: list[tuple[Vehicle, float, float, float]] = []
        for v in vehicles:
            energy, late, t_min = _pair_cost(v, d, cfg, cong)
            if _is_x_feasible(v, d, cfg, energy, t_min, enforce_deadline=True):
                candidates.append((v, energy, late, t_min))
            else:
                removed_x += 1

        # If strict deadline filtering leaves zero vehicles for a delivery,
        # relax only the deadline check so the delivery remains assignable.
        if not candidates:
            relaxed = 0
            for v in vehicles:
                energy, late, t_min = _pair_cost(v, d, cfg, cong)
                if _is_x_feasible(v, d, cfg, energy, t_min, enforce_deadline=False):
                    candidates.append((v, energy, late, t_min))
                    relaxed += 1
            removed_x = max(0, removed_x - relaxed)

        for v, energy, late, t_min in candidates:
            name = f"x_{v.id}_{d.id}"
            qp.binary_var(name=name)
            cost = energy + cfg.w_lateness * late
            linear[name] = cost
            x_vars[(v.id, d.id)] = name
            x_info[name] = {
                "vehicle_id": v.id,
                "delivery_id": d.id,
                "energy_kwh": round(energy, 4),
                "lateness_min": round(late, 2),
                "travel_min": round(t_min, 2),
            }

    y_vars: dict[tuple[str, str], str] = {}
    y_info: dict[str, dict[str, Any]] = {}
    donors_by_receiver: dict[str, list[str]] = {}
    if include_v2v:
        stranded = [v for v in vehicles if v.status == "stranded"]
        for receiver in stranded:
            for donor in vehicles:
                ok, loss_kwh = _is_v2v_feasible(donor, receiver, cfg)
                if not ok:
                    continue
                name = f"y_{donor.id}_{receiver.id}"
                qp.binary_var(name=name)
                linear[name] = cfg.w_v2v_loss * loss_kwh
                y_vars[(donor.id, receiver.id)] = name
                y_info[name] = {
                    "donor": donor.id,
                    "receiver": receiver.id,
                    "transfer_kwh": round(cfg.v2v_block_kwh, 2),
                    "loss_kwh": round(loss_kwh, 4),
                }
                donors_by_receiver.setdefault(receiver.id, []).append(name)

    var_names = [v.name for v in qp.variables]
    if not var_names:
        raise ValueError("No feasible assignment or V2V variables remain after filtering")

    # Automatic penalty strictly larger than the biggest single-variable cost difference.
    penalty = compute_penalty(list(linear.values()))

    # Pairwise penalty: at most one donor per stranded vehicle (no slack qubits).
    for receiver_id, donor_var_list in donors_by_receiver.items():
        for i in range(len(donor_var_list)):
            for j in range(i + 1, len(donor_var_list)):
                key = (donor_var_list[i], donor_var_list[j])
                quadratic[key] = quadratic.get(key, 0.0) + penalty

    qp.minimize(linear=linear, quadratic=quadratic)

    # Hard constraint: each delivery with at least one candidate gets exactly one vehicle.
    for d in deliveries:
        d_vars = [x_vars[(v.id, d.id)] for v in vehicles if (v.id, d.id) in x_vars]
        if d_vars:
            qp.linear_constraint(
                linear={name: 1.0 for name in d_vars},
                sense="==",
                rhs=1.0,
                name=f"assign_{d.id}",
            )

    # Optional capacity constraint: only add when binding (avoids unnecessary slack qubits).
    if enforce_capacity_constraint:
        for v in vehicles:
            v_vars = [x_vars[(v.id, d.id)] for d in deliveries if (v.id, d.id) in x_vars]
            if len(v_vars) > cfg.max_deliveries_per_vehicle:
                qp.linear_constraint(
                    linear={name: 1.0 for name in v_vars},
                    sense="<=",
                    rhs=float(cfg.max_deliveries_per_vehicle),
                    name=f"cap_{v.id}",
                )

    def decode(bitstring: str) -> dict[str, Any]:
        values = bits_to_var_map(bitstring, var_names)
        assignments = [
            dict(x_info[name]) for name in x_info if values.get(name, 0) == 1
        ]
        v2v_transfers = [
            dict(y_info[name]) for name in y_info if values.get(name, 0) == 1
        ]
        total_energy = sum(a["energy_kwh"] for a in assignments)
        late_count = sum(1 for a in assignments if a["lateness_min"] > 0)
        v2v_loss = sum(t["loss_kwh"] for t in v2v_transfers)
        return {
            "module": "assignment",
            "assignments": assignments,
            "v2v_transfers": v2v_transfers,
            "charging": [],
            "total_energy_kwh": round(total_energy, 4),
            "v2v_loss_kwh": round(v2v_loss, 4),
            "late_deliveries": late_count,
        }

    return finalize_qubo(
        qp,
        penalty=penalty,
        n_vars=len(var_names),
        var_names=var_names,
        decode=decode,
        module="assignment",
        metadata={
            "n_vehicles": len(vehicles),
            "n_deliveries": len(deliveries),
            "n_x_vars": len(x_info),
            "n_y_vars": len(y_info),
            "removed_infeasible_pairs": removed_x,
        },
    )


def build_four_qubit_example() -> tuple[list[Vehicle], list[Delivery], ScenarioConfig, QuboProblem]:
    """Return the canonical 4-qubit example: 2 vans x 2 deliveries (no slack qubits)."""
    cfg = ScenarioConfig(
        reserve_soc_pct=10,
        max_deliveries_per_vehicle=2,
        max_payload_kg=600,
        avg_speed_kmh=30,
        congestion_default=0.0,
        w_lateness=0.1,
        w_v2v_loss=1.0,
    )
    vehicles = [
        Vehicle(
            id="EV-1", name="Van 1", lat=12.9352, lng=77.6245,
            battery_soc=85, battery_soh=97, capacity_kwh=40, load_kg=0, status="idle",
        ),
        Vehicle(
            id="EV-2", name="Van 2", lat=12.9784, lng=77.6408,
            battery_soc=75, battery_soh=95, capacity_kwh=40, load_kg=0, status="idle",
        ),
    ]
    deliveries = [
        Delivery(
            id="D-1", dest_lat=12.9450, dest_lng=77.6150,
            weight_kg=60, deadline_min=60, priority=1,
        ),
        Delivery(
            id="D-2", dest_lat=12.9850, dest_lng=77.6300,
            weight_kg=80, deadline_min=60, priority=2,
        ),
    ]
    problem = build_assignment_qubo(vehicles, deliveries, cfg, include_v2v=False)
    return vehicles, deliveries, cfg, problem
