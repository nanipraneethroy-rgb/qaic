"""Classical solvers: greedy, brute-force (exact), and simulated annealing on QUBO."""
from __future__ import annotations

import itertools
import math
import time
from typing import Any

import numpy as np

from app.quantum.qubo_base import QuboProblem
from app.quantum.solvers.types import SolverResult
from app.quantum.validator import is_bitstring_feasible


def compute_approx_ratio(
    found: float,
    optimal: float | None,
    worst_feasible: float | None,
    feasible: bool,
) -> float | None:
    """Compute approx_ratio = (worst_feasible - found) / (worst_feasible - optimal).

    1.0 means optimal; 0.0 means worst feasible. Returns None if reference bounds are unavailable.
    """
    if optimal is None or worst_feasible is None:
        return None
    if not feasible:
        return 0.0
    denom = worst_feasible - optimal
    if abs(denom) < 1e-9:
        return 1.0 if abs(found - optimal) < 1e-6 else 0.0
    return float((worst_feasible - found) / denom)


def _qubo_matrices(problem: QuboProblem) -> tuple[float, np.ndarray, np.ndarray]:
    """Return (constant, linear, quadratic) arrays for fast QUBO evaluation."""
    obj = problem.qubo.objective
    constant = float(obj.constant)
    linear = np.asarray(obj.linear.to_array(), dtype=float)
    quadratic = np.asarray(obj.quadratic.to_array(), dtype=float)
    return constant, linear, quadratic


def _vector_to_bitstring(x: np.ndarray) -> str:
    """Convert variable vector (index 0 = qubit 0) into Qiskit little-endian bitstring."""
    return "".join(str(int(round(v))) for v in reversed(x))


def compute_reference_bounds(
    problem: QuboProblem,
    *,
    max_qubits: int = 16,
) -> tuple[float | None, float | None, set[str]]:
    """Compute (optimal_obj, worst_feasible_obj, optimal_bitstrings) exactly when small."""
    n = problem.n_qubits
    if n > max_qubits:
        return None, None, set()

    best_val = float("inf")
    worst_val = float("-inf")
    optimal_bits: set[str] = set()
    tol = 1e-6

    for tup in itertools.product("01", repeat=n):
        bits = "".join(tup)
        if not is_bitstring_feasible(problem, bits):
            continue
        val = problem.evaluate_qubo(bits)
        if val < best_val - tol:
            best_val = val
            optimal_bits = {bits}
        elif abs(val - best_val) <= tol:
            optimal_bits.add(bits)
        if val > worst_val:
            worst_val = val

    if not optimal_bits:
        return None, None, set()
    return best_val, worst_val, optimal_bits


def solve_bruteforce(
    problem: QuboProblem,
    *,
    max_qubits: int = 22,
) -> SolverResult:
    """Exhaustive exact solver for QUBO problems with n_qubits <= max_qubits."""
    if problem.n_qubits > max_qubits:
        raise ValueError(
            f"bruteforce supports up to {max_qubits} qubits, got {problem.n_qubits}"
        )

    t0 = time.perf_counter()
    best_bits = ""
    best_val = float("inf")
    worst_val = float("-inf")
    best_feasible = False
    optimal_bits: set[str] = set()
    tol = 1e-6

    for tup in itertools.product("01", repeat=problem.n_qubits):
        bits = "".join(tup)
        if not is_bitstring_feasible(problem, bits):
            continue
        val = problem.evaluate_qubo(bits)
        if not best_feasible or val < best_val - tol:
            best_val = val
            best_bits = bits
            best_feasible = True
            optimal_bits = {bits}
        elif abs(val - best_val) <= tol:
            optimal_bits.add(bits)
        if val > worst_val:
            worst_val = val

    # Fallback if no feasible bitstring exists at all.
    if not best_feasible:
        for tup in itertools.product("01", repeat=problem.n_qubits):
            bits = "".join(tup)
            val = problem.evaluate_qubo(bits)
            if val < best_val:
                best_val = val
                best_bits = bits

    runtime_ms = (time.perf_counter() - t0) * 1000.0
    plan = problem.decode(best_bits)
    approx = compute_approx_ratio(
        best_val,
        best_val if best_feasible else None,
        worst_val if best_feasible else None,
        best_feasible,
    )
    return SolverResult(
        solver="bruteforce",
        bitstring=best_bits,
        plan=plan,
        n_qubits=problem.n_qubits,
        objective=best_val,
        feasible=best_feasible,
        runtime_ms=runtime_ms,
        approx_ratio=approx,
        p_optimal=1.0 if best_feasible else 0.0,
        histogram=[
            {
                "bitstring": best_bits,
                "probability": 1.0,
                "feasible": best_feasible,
                "objective": round(best_val, 6),
            }
        ],
        backend_name="exact_enumeration",
        qubo_meta=problem.to_meta(),
    )


def solve_greedy(
    problem: QuboProblem,
    *,
    ref_optimal: float | None = None,
    ref_worst: float | None = None,
    optimal_bits: set[str] | None = None,
) -> SolverResult:
    """Fast deterministic greedy solver over the original decision variables."""
    t0 = time.perf_counter()
    x = np.zeros(problem.n_qubits, dtype=float)
    linear = np.asarray(problem.qp.objective.linear.to_array(), dtype=float)

    # Pick lowest-cost variable satisfying each equality constraint greedily.
    used_slots: set[str] = set()
    used_receivers: set[str] = set()
    for constraint in problem.qp.linear_constraints:
        if constraint.sense.name != "EQ" or abs(float(constraint.rhs) - 1.0) > 1e-6:
            continue
        coeffs = constraint.linear.to_array()
        candidates = [i for i, c in enumerate(coeffs) if abs(c - 1.0) < 1e-6]
        # Avoid double-booking charging slots or stranded receivers when possible.
        filtered = []
        for idx in candidates:
            name = problem.var_names[idx]
            if problem.module == "charging" and name.startswith("x_"):
                slot_id = name.split("_", 2)[2]
                if slot_id in used_slots:
                    continue
            if problem.module == "assignment" and name.startswith("y_"):
                recv_id = name.split("_", 2)[2]
                if recv_id in used_receivers:
                    continue
            filtered.append(idx)
        pool = filtered if filtered else candidates
        if not pool:
            continue
        best_idx = min(pool, key=lambda idx: linear[idx])
        x[best_idx] = 1.0
        best_name = problem.var_names[best_idx]
        if problem.module == "charging" and best_name.startswith("x_"):
            used_slots.add(best_name.split("_", 2)[2])
        if problem.module == "assignment" and best_name.startswith("y_"):
            used_receivers.add(best_name.split("_", 2)[2])

    bits = _vector_to_bitstring(x)
    feasible = is_bitstring_feasible(problem, bits)
    obj = problem.evaluate_qubo(bits)
    runtime_ms = (time.perf_counter() - t0) * 1000.0

    if ref_optimal is None and problem.n_qubits <= 16:
        ref_optimal, ref_worst, optimal_bits = compute_reference_bounds(problem)

    p_opt = None
    if optimal_bits:
        p_opt = 1.0 if bits in optimal_bits else 0.0

    return SolverResult(
        solver="greedy",
        bitstring=bits,
        plan=problem.decode(bits),
        n_qubits=problem.n_qubits,
        objective=obj,
        feasible=feasible,
        runtime_ms=runtime_ms,
        approx_ratio=compute_approx_ratio(obj, ref_optimal, ref_worst, feasible),
        p_optimal=p_opt,
        histogram=[
            {
                "bitstring": bits,
                "probability": 1.0,
                "feasible": feasible,
                "objective": round(obj, 6),
            }
        ],
        backend_name="classical_greedy",
        qubo_meta=problem.to_meta(),
    )


def solve_annealing(
    problem: QuboProblem,
    *,
    seed: int = 42,
    steps: int = 1500,
    restarts: int = 6,
    t_start: float = 5.0,
    t_end: float = 0.02,
    ref_optimal: float | None = None,
    ref_worst: float | None = None,
    optimal_bits: set[str] | None = None,
) -> SolverResult:
    """Simulated annealing directly on the QUBO using NumPy."""
    t0 = time.perf_counter()
    rng = np.random.default_rng(seed)
    constant, linear, quadratic = _qubo_matrices(problem)
    q_sym = quadratic + quadratic.T  # For delta-energy on single-bit flip
    diag = np.diag(quadratic)
    n = problem.n_qubits

    def eval_vec(v: np.ndarray) -> float:
        return float(constant + linear @ v + v @ quadratic @ v)

    best_x = np.zeros(n, dtype=float)
    best_e = float("inf")
    best_feas = False
    convergence: list[float] = []
    counts: dict[str, int] = {}

    ratio = (t_end / t_start) ** (1.0 / max(1, steps - 1))
    for _ in range(restarts):
        x = rng.integers(0, 2, size=n).astype(float)
        e = eval_vec(x)
        temp = t_start
        for s in range(steps):
            idx = int(rng.integers(0, n))
            delta_x = 1.0 - 2.0 * x[idx]
            # Change in c + l.x + x^T Q x when flipping bit idx:
            delta_e = delta_x * (linear[idx] + q_sym[idx] @ x - diag[idx] * x[idx]) + diag[idx] * (
                1.0 if x[idx] == 0.0 else 0.0
            )
            # Re-verify exact delta with symmetric form: x_new^2 = x_new for binary
            # Compute cleanly for zero ambiguity
            old_val = x[idx]
            x[idx] = 1.0 - old_val
            new_e = eval_vec(x)
            d_e = new_e - e
            if d_e <= 0.0 or rng.random() < math.exp(-d_e / max(temp, 1e-9)):
                e = new_e
            else:
                x[idx] = old_val
            temp *= ratio
            if s % max(1, steps // 15) == 0:
                convergence.append(e)

        bits = _vector_to_bitstring(x)
        counts[bits] = counts.get(bits, 0) + 1
        feas = is_bitstring_feasible(problem, bits)
        if (feas and not best_feas) or (feas == best_feas and e < best_e):
            best_x = x.copy()
            best_e = e
            best_feas = feas

    best_bits = _vector_to_bitstring(best_x)
    runtime_ms = (time.perf_counter() - t0) * 1000.0

    if ref_optimal is None and problem.n_qubits <= 16:
        ref_optimal, ref_worst, optimal_bits = compute_reference_bounds(problem)

    total = max(1, sum(counts.values()))
    histogram = [
        {
            "bitstring": b,
            "probability": round(c / total, 6),
            "feasible": is_bitstring_feasible(problem, b),
            "objective": round(problem.evaluate_qubo(b), 6),
        }
        for b, c in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:10]
    ]
    p_opt = None
    if optimal_bits:
        p_opt = sum(c for b, c in counts.items() if b in optimal_bits) / total

    return SolverResult(
        solver="annealing",
        bitstring=best_bits,
        plan=problem.decode(best_bits),
        n_qubits=problem.n_qubits,
        objective=best_e,
        feasible=best_feas,
        runtime_ms=runtime_ms,
        approx_ratio=compute_approx_ratio(best_e, ref_optimal, ref_worst, best_feas),
        p_optimal=p_opt,
        convergence=convergence,
        histogram=histogram,
        seed=seed,
        optimizer="simulated_annealing",
        shots=restarts,
        backend_name="numpy_sa",
        qubo_meta=problem.to_meta(),
    )
