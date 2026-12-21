"""QAOA solver on Qiskit Aer using QAOAAnsatz + SamplerV2 + SciPy COBYLA."""
from __future__ import annotations

import math
import time
from typing import Any

import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import QAOAAnsatz
from qiskit_aer import AerSimulator
from qiskit_aer.primitives import SamplerV2 as AerSamplerV2
from scipy.optimize import minimize

from app.quantum.qubo_base import QuboProblem
from app.quantum.solvers.classical import (
    compute_approx_ratio,
    compute_reference_bounds,
    solve_greedy,
)
from app.quantum.solvers.types import SolverResult
from app.quantum.validator import is_bitstring_feasible


def _cvar_expectation(
    samples: list[tuple[float, float]],
    alpha: float | None,
) -> float:
    """Compute mean energy or CVaR_alpha (mean over lowest-energy alpha fraction).

    Args:
        samples: list of (energy, probability) pairs.
        alpha: fraction in (0, 1] for CVaR; None or 1.0 gives standard expectation.
    """
    if not samples:
        return float("inf")
    if alpha is None or alpha >= 1.0:
        return sum(e * p for e, p in samples)

    alpha = max(1e-4, min(1.0, float(alpha)))
    sorted_samples = sorted(samples, key=lambda pair: pair[0])
    remaining = alpha
    weighted = 0.0
    for energy, prob in sorted_samples:
        take = min(prob, remaining)
        weighted += energy * take
        remaining -= take
        if remaining <= 1e-12:
            break
    return weighted / alpha


def _counts_to_histogram(
    problem: QuboProblem,
    counts: dict[str, int],
    *,
    top_k: int = 10,
) -> tuple[list[dict[str, Any]], float]:
    """Build top-k histogram entries sorted by probability descending."""
    total = max(1, sum(counts.values()))
    items = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    histogram: list[dict[str, Any]] = []
    for bits, count in items[:top_k]:
        prob = count / total
        histogram.append(
            {
                "bitstring": bits,
                "probability": round(prob, 6),
                "feasible": is_bitstring_feasible(problem, bits),
                "objective": round(problem.evaluate_qubo(bits), 6),
            }
        )
    return histogram, float(total)


def _warm_start_angles(
    problem: QuboProblem,
    initial_bits: str,
    epsilon: float = 0.25,
) -> list[float]:
    """Compute Ry initial-state angles biased toward ``initial_bits``."""
    raw = list(reversed(initial_bits))
    angles: list[float] = []
    for i in range(problem.n_qubits):
        c_i = float(raw[i]) if i < len(raw) else 0.5
        if c_i <= epsilon:
            p = epsilon
        elif c_i >= 1.0 - epsilon:
            p = 1.0 - epsilon
        else:
            p = c_i
        angles.append(2.0 * math.asin(math.sqrt(p)))
    return angles


def _build_qaoa_circuit(
    problem: QuboProblem,
    reps: int,
    *,
    warm_start: bool = False,
    epsilon: float = 0.25,
    initial_bits: str | None = None,
) -> QuantumCircuit:
    """Build a parameterized QAOA circuit (plain or biased warm-start)."""
    n = problem.n_qubits
    if warm_start:
        if initial_bits is None:
            initial_bits = solve_greedy(problem).bitstring
        thetas = _warm_start_angles(problem, initial_bits, epsilon=epsilon)

        initial_state = QuantumCircuit(n)
        for q, theta in enumerate(thetas):
            initial_state.ry(theta, q)

        from qiskit.circuit import Parameter

        beta = Parameter("beta_ws")
        mixer = QuantumCircuit(n)
        for q, theta in enumerate(thetas):
            mixer.ry(theta, q)
            mixer.rz(-2.0 * beta, q)
            mixer.ry(-theta, q)

        circuit = QAOAAnsatz(
            cost_operator=problem.ising_op,
            reps=reps,
            initial_state=initial_state,
            mixer_operator=mixer,
        )
    else:
        circuit = QAOAAnsatz(cost_operator=problem.ising_op, reps=reps)

    circuit.measure_all()
    return circuit


def _select_best_bitstring(
    problem: QuboProblem,
    counts: dict[str, int],
) -> tuple[str, float, bool]:
    """Pick the best feasible bitstring among top sampled bitstrings; fallback to best raw."""
    ordered = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    best_feasible_bits: str | None = None
    best_feasible_obj = float("inf")
    for bits, _ in ordered[:25]:
        if is_bitstring_feasible(problem, bits):
            obj = problem.evaluate_qubo(bits)
            if obj < best_feasible_obj:
                best_feasible_obj = obj
                best_feasible_bits = bits
    if best_feasible_bits is not None:
        return best_feasible_bits, best_feasible_obj, True

    top_bits = ordered[0][0]
    return top_bits, problem.evaluate_qubo(top_bits), False


def solve_qaoa_aer(
    problem: QuboProblem,
    *,
    reps: int = 2,
    shots: int = 4000,
    maxiter: int = 100,
    seed: int = 42,
    warm_start: bool = False,
    cvar_alpha: float | None = None,
    epsilon: float = 0.25,
    initial_bits: str | None = None,
    backend: Any | None = None,
    solver_name: str = "qaoa_aer",
    backend_name: str = "aer_simulator",
    ref_optimal: float | None = None,
    ref_worst: float | None = None,
    optimal_bits: set[str] | None = None,
) -> SolverResult:
    """Run QAOA on Aer (or a provided noisy simulator backend) with COBYLA."""
    t0 = time.perf_counter()
    rng = np.random.default_rng(seed)

    if backend is None:
        backend = AerSimulator(seed_simulator=seed)

    ansatz = _build_qaoa_circuit(
        problem,
        reps=reps,
        warm_start=warm_start,
        epsilon=epsilon,
        initial_bits=initial_bits,
    )
    transpiled = transpile(ansatz, backend=backend, optimization_level=1, seed_transpiler=seed)
    circuit_depth = int(transpiled.depth())

    sampler = AerSamplerV2.from_backend(backend)
    n_params = transpiled.num_parameters
    energy_cache: dict[str, float] = {}
    convergence: list[float] = []

    def eval_bits(bits: str) -> float:
        val = energy_cache.get(bits)
        if val is None:
            val = problem.evaluate_qubo(bits)
            energy_cache[bits] = val
        return val

    def objective_fn(params: np.ndarray) -> float:
        job = sampler.run([(transpiled, params)], shots=shots)
        counts = job.result()[0].data.meas.get_counts()
        total = max(1, sum(counts.values()))
        samples = [(eval_bits(b), c / total) for b, c in counts.items()]
        cost = _cvar_expectation(samples, cvar_alpha)
        convergence.append(cost)
        return cost

    x0 = rng.uniform(0.05, math.pi / 2.0, size=n_params)
    opt_res = minimize(
        objective_fn,
        x0,
        method="COBYLA",
        options={"maxiter": maxiter},
    )
    opt_params = [float(p) for p in opt_res.x]

    # Final measurement with the optimized parameters.
    final_job = sampler.run([(transpiled, opt_res.x)], shots=shots)
    final_counts = final_job.result()[0].data.meas.get_counts()

    best_bits, best_obj, feasible = _select_best_bitstring(problem, final_counts)
    histogram, total_shots = _counts_to_histogram(problem, final_counts, top_k=10)

    if ref_optimal is None and problem.n_qubits <= 16:
        ref_optimal, ref_worst, optimal_bits = compute_reference_bounds(problem)

    p_opt = None
    if optimal_bits:
        p_opt = sum(c for b, c in final_counts.items() if b in optimal_bits) / total_shots

    # Render a compact circuit diagram (limit width to avoid giant strings).
    try:
        circuit_text = str(ansatz.decompose(reps=1).draw(output="text", fold=120))
    except Exception:
        circuit_text = str(ansatz.draw(output="text", fold=120))

    runtime_ms = (time.perf_counter() - t0) * 1000.0
    return SolverResult(
        solver=solver_name,
        bitstring=best_bits,
        plan=problem.decode(best_bits),
        n_qubits=problem.n_qubits,
        circuit_depth=circuit_depth,
        objective=best_obj,
        approx_ratio=compute_approx_ratio(best_obj, ref_optimal, ref_worst, feasible),
        p_optimal=p_opt,
        feasible=feasible,
        runtime_ms=runtime_ms,
        convergence=convergence,
        histogram=histogram,
        circuit_text=circuit_text,
        seed=seed,
        warm_start=warm_start,
        cvar_alpha=cvar_alpha,
        reps=reps,
        optimizer="COBYLA",
        shots=shots,
        backend_name=backend_name,
        optimal_params=opt_params,
        qubo_meta=problem.to_meta(),
    )
