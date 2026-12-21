"""Charging slot allocation QUBO builder.

Decision variables:
  - x[v,s] = 1 if vehicle v is assigned to charging slot s

Cost:
  wait_time * priority_weight + energy_price

Penalties:
  - Each vehicle needing a charge gets exactly one slot: P * (sum_s x[v,s] - 1)^2
  - Each slot holds at most one vehicle (pairwise, zero slack qubits):
      P * x[v1,s] * x[v2,s]  for v1 < v2
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from qiskit_optimization import QuadraticProgram

from app.core.models import ChargingStation, Vehicle
from app.quantum.energy import haversine_km, travel_time_min
from app.quantum.qubo_base import (
    QuboProblem,
    bits_to_var_map,
    compute_penalty,
    finalize_qubo,
)

DEFAULT_PRICE_PER_KWH = 17.0


@dataclass(frozen=True)
class ChargingSlot:
    """One bookable charger bay at a station."""

    slot_id: str
    station_id: str
    station_name: str
    lat: float
    lng: float
    rate_kw: float
    wait_min: float
    price_per_kwh: float


def expand_charging_slots(
    stations: list[ChargingStation],
    *,
    default_price_per_kwh: float = DEFAULT_PRICE_PER_KWH,
    prices_by_station: dict[str, float] | None = None,
    max_slots_per_station: int | None = None,
) -> list[ChargingSlot]:
    """Expand stations' free chargers into individual bookable slots."""
    prices = prices_by_station or {}
    slots: list[ChargingSlot] = []
    for st in stations:
        count = st.free_chargers
        if max_slots_per_station is not None:
            count = min(count, max_slots_per_station)
        price = prices.get(st.id, default_price_per_kwh)
        for idx in range(count):
            slots.append(
                ChargingSlot(
                    slot_id=f"{st.id}_S{idx + 1}",
                    station_id=st.id,
                    station_name=st.name,
                    lat=st.lat,
                    lng=st.lng,
                    rate_kw=st.rate_kw,
                    wait_min=st.wait_min,
                    price_per_kwh=price,
                )
            )
    return slots


def build_charging_qubo(
    vehicles: list[Vehicle],
    stations: list[ChargingStation],
    *,
    target_soc_pct: float = 80.0,
    avg_speed_kmh: float = 30.0,
    congestion: float = 0.0,
    vehicle_priorities: dict[str, float] | None = None,
    default_price_per_kwh: float = DEFAULT_PRICE_PER_KWH,
    prices_by_station: dict[str, float] | None = None,
    max_slots: int | None = None,
) -> QuboProblem:
    """Build the charging slot QUBO with pairwise at-most-one-per-slot penalties."""
    slots = expand_charging_slots(
        stations,
        default_price_per_kwh=default_price_per_kwh,
        prices_by_station=prices_by_station,
    )
    if max_slots is not None:
        slots = slots[:max_slots]

    if not vehicles:
        raise ValueError("No vehicles need charging")
    if len(slots) < len(vehicles):
        raise ValueError(
            f"Not enough free charging slots ({len(slots)}) for {len(vehicles)} vehicles"
        )

    priorities = vehicle_priorities or {}
    qp = QuadraticProgram(name="sheiq_charging_slots")
    linear: dict[str, float] = {}
    quadratic: dict[tuple[str, str], float] = {}
    x_info: dict[str, dict[str, Any]] = {}
    slot_vars: dict[str, list[str]] = {s.slot_id: [] for s in slots}

    for v in vehicles:
        prio = float(priorities.get(v.id, 1.0))
        energy_needed = max(0.0, (target_soc_pct - v.battery_soc) / 100.0 * v.capacity_kwh)
        for s in slots:
            name = f"x_{v.id}_{s.slot_id}"
            qp.binary_var(name=name)
            km = haversine_km(v.lat, v.lng, s.lat, s.lng)
            eta_min = travel_time_min(km, avg_speed_kmh=avg_speed_kmh, congestion=congestion)
            wait_total = s.wait_min + eta_min
            energy_price = energy_needed * s.price_per_kwh
            cost = wait_total * prio + energy_price
            linear[name] = cost
            slot_vars[s.slot_id].append(name)
            x_info[name] = {
                "vehicle_id": v.id,
                "slot_id": s.slot_id,
                "station_id": s.station_id,
                "station_name": s.station_name,
                "wait_min": round(wait_total, 2),
                "energy_kwh": round(energy_needed, 3),
                "energy_price": round(energy_price, 2),
                "cost": round(cost, 4),
            }

    var_names = [v.name for v in qp.variables]
    penalty = compute_penalty(list(linear.values()))

    # Pairwise penalty: at most one vehicle per charging slot (zero slack qubits).
    for names in slot_vars.values():
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                key = (names[i], names[j])
                quadratic[key] = quadratic.get(key, 0.0) + penalty

    qp.minimize(linear=linear, quadratic=quadratic)

    # Hard constraint: each vehicle needing a charge gets exactly one slot.
    for v in vehicles:
        v_vars = [f"x_{v.id}_{s.slot_id}" for s in slots]
        qp.linear_constraint(
            linear={name: 1.0 for name in v_vars},
            sense="==",
            rhs=1.0,
            name=f"charge_{v.id}",
        )

    def decode(bitstring: str) -> dict[str, Any]:
        values = bits_to_var_map(bitstring, var_names)
        charging = [dict(x_info[name]) for name in x_info if values.get(name, 0) == 1]
        return {
            "module": "charging",
            "assignments": [],
            "v2v_transfers": [],
            "charging": charging,
            "total_cost": round(sum(c["cost"] for c in charging), 4),
        }

    return finalize_qubo(
        qp,
        penalty=penalty,
        n_vars=len(var_names),
        var_names=var_names,
        decode=decode,
        module="charging",
        metadata={
            "n_vehicles": len(vehicles),
            "n_slots": len(slots),
            "n_stations": len(stations),
        },
    )
