"""Classical constraint validator for QUBO bitstrings and decoded plans."""
from __future__ import annotations

from typing import Any

from app.quantum.qubo_base import QuboProblem, bits_to_var_map


def is_bitstring_feasible(problem: QuboProblem, bitstring: str) -> bool:
    """Check whether a bitstring satisfies all original QP constraints and pairwise rules."""
    if len(bitstring) != problem.n_qubits:
        return False
    x = problem.bits_array(bitstring)

    # Check linear constraints on the original QuadraticProgram (excluding slack vars).
    x_orig = x[: problem.n_vars]
    for constraint in problem.qp.linear_constraints:
        lhs = float(constraint.linear.to_array() @ x_orig)
        rhs = float(constraint.rhs)
        sense = constraint.sense.name
        if sense == "EQ" and abs(lhs - rhs) > 1e-6:
            return False
        if sense == "LE" and lhs > rhs + 1e-6:
            return False
        if sense == "GE" and lhs < rhs - 1e-6:
            return False

    # Check module-specific pairwise (no-slack) constraints.
    var_map = bits_to_var_map(bitstring, problem.var_names)
    if problem.module == "assignment":
        # At most one donor per stranded receiver.
        receivers: dict[str, int] = {}
        for name, val in var_map.items():
            if val == 1 and name.startswith("y_"):
                parts = name.split("_", 2)
                if len(parts) == 3:
                    receivers[parts[2]] = receivers.get(parts[2], 0) + 1
                    if receivers[parts[2]] > 1:
                        return False
    elif problem.module == "charging":
        # At most one vehicle per charging slot.
        slots: dict[str, int] = {}
        for name, val in var_map.items():
            if val == 1 and name.startswith("x_"):
                parts = name.split("_", 2)
                if len(parts) == 3:
                    slots[parts[2]] = slots.get(parts[2], 0) + 1
                    if slots[parts[2]] > 1:
                        return False

    return True


def validate_plan(
    problem: QuboProblem,
    plan: dict[str, Any],
    *,
    expected_deliveries: list[str] | None = None,
    expected_vehicles: list[str] | None = None,
    max_deliveries_per_vehicle: int | None = None,
) -> tuple[bool, list[str]]:
    """Validate a decoded plan dict and return (feasible, list_of_violations)."""
    violations: list[str] = []
    module = plan.get("module", problem.module)

    if module == "assignment":
        assignments = plan.get("assignments", [])
        seen_deliveries: dict[str, int] = {}
        per_vehicle: dict[str, int] = {}
        for a in assignments:
            d_id = a["delivery_id"]
            v_id = a["vehicle_id"]
            seen_deliveries[d_id] = seen_deliveries.get(d_id, 0) + 1
            per_vehicle[v_id] = per_vehicle.get(v_id, 0) + 1

        for d_id, count in seen_deliveries.items():
            if count != 1:
                violations.append(f"delivery {d_id} assigned {count} times")
        if expected_deliveries is not None:
            missing = set(expected_deliveries) - set(seen_deliveries)
            if missing:
                violations.append(f"unassigned deliveries: {sorted(missing)}")
        if max_deliveries_per_vehicle is not None:
            for v_id, count in per_vehicle.items():
                if count > max_deliveries_per_vehicle:
                    violations.append(
                        f"vehicle {v_id} has {count} deliveries (max {max_deliveries_per_vehicle})"
                    )

        receivers: dict[str, int] = {}
        for t in plan.get("v2v_transfers", []):
            r_id = t["receiver"]
            receivers[r_id] = receivers.get(r_id, 0) + 1
            if receivers[r_id] > 1:
                violations.append(f"stranded vehicle {r_id} has {receivers[r_id]} donors")

    elif module == "charging":
        charging = plan.get("charging", [])
        per_vehicle: dict[str, int] = {}
        per_slot: dict[str, int] = {}
        for c in charging:
            v_id = c["vehicle_id"]
            s_id = c["slot_id"]
            per_vehicle[v_id] = per_vehicle.get(v_id, 0) + 1
            per_slot[s_id] = per_slot.get(s_id, 0) + 1

        for v_id, count in per_vehicle.items():
            if count != 1:
                violations.append(f"vehicle {v_id} assigned {count} charging slots")
        if expected_vehicles is not None:
            missing = set(expected_vehicles) - set(per_vehicle)
            if missing:
                violations.append(f"vehicles without charging slot: {sorted(missing)}")
        for s_id, count in per_slot.items():
            if count > 1:
                violations.append(f"slot {s_id} assigned to {count} vehicles")

    return len(violations) == 0, violations


def evaluate_original_objective(problem: QuboProblem, bitstring: str) -> float:
    """Evaluate the original (unpenalized) objective on a bitstring."""
    x_orig = problem.bits_array(bitstring)[: problem.n_vars]
    return float(problem.qp.objective.evaluate(x_orig))
