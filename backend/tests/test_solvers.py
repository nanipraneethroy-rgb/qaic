"""Tests for classical solvers, plain QAOA on Aer, and validator round-trips."""
from __future__ import annotations

import pytest

from app.quantum.assignment import build_four_qubit_example
from app.quantum.solvers import (
    compute_reference_bounds,
    solve_annealing,
    solve_bruteforce,
    solve_greedy,
    solve_qaoa_aer,
)
from app.quantum.validator import validate_plan


def test_classical_solvers_on_four_qubit_example():
    vehicles, deliveries, cfg, problem = build_four_qubit_example()
    ref_opt, ref_worst, opt_bits = compute_reference_bounds(problem)

    bf = solve_bruteforce(problem)
    assert bf.feasible
    assert bf.approx_ratio == pytest.approx(1.0)
    assert bf.p_optimal == pytest.approx(1.0)
    ok, violations = validate_plan(
        problem,
        bf.plan,
        expected_deliveries=[d.id for d in deliveries],
        max_deliveries_per_vehicle=cfg.max_deliveries_per_vehicle,
    )
    assert ok and not violations

    greedy = solve_greedy(problem, ref_optimal=ref_opt, ref_worst=ref_worst, optimal_bits=opt_bits)
    assert greedy.feasible
    assert greedy.objective >= bf.objective - 1e-6

    sa = solve_annealing(problem, seed=42, ref_optimal=ref_opt, ref_worst=ref_worst, optimal_bits=opt_bits)
    assert sa.feasible
    assert sa.approx_ratio is not None and sa.approx_ratio >= 0.95


def test_plain_qaoa_aer_beats_random_on_four_qubit_example():
    vehicles, deliveries, cfg, problem = build_four_qubit_example()
    ref_opt, ref_worst, opt_bits = compute_reference_bounds(problem)

    res = solve_qaoa_aer(
        problem,
        reps=2,
        shots=2000,
        maxiter=60,
        seed=42,
        ref_optimal=ref_opt,
        ref_worst=ref_worst,
        optimal_bits=opt_bits,
    )
    assert res.feasible
    assert res.n_qubits == 4
    assert res.circuit_depth is not None and res.circuit_depth > 0
    assert res.p_optimal is not None and res.p_optimal > (1.0 / 16.0)
    assert len(res.convergence) > 0
    assert len(res.histogram) > 0
    assert res.circuit_text

    ok, violations = validate_plan(
        problem,
        res.plan,
        expected_deliveries=[d.id for d in deliveries],
        max_deliveries_per_vehicle=cfg.max_deliveries_per_vehicle,
    )
    assert ok and not violations
