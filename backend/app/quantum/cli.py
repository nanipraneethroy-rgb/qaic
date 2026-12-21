"""CLI for inspecting SHEI-Q QUBO builders and comparing solvers.

Usage (from backend/):
    python -m app.quantum.cli --example 4qubit
    python -m app.quantum.cli --example 4qubit --compare
"""
from __future__ import annotations

import argparse
import json

from app.quantum.assignment import build_four_qubit_example
from app.quantum.solvers import (
    SolverResult,
    compute_reference_bounds,
    solve_annealing,
    solve_bruteforce,
    solve_greedy,
    solve_qaoa_aer,
)


def _fmt_num(val: float | None, digits: int = 4) -> str:
    return "-" if val is None else f"{val:.{digits}f}"


def print_comparison_table(results: list[SolverResult]) -> None:
    """Print an aligned ASCII comparison table of solver results."""
    header = (
        f"{'solver':<14} {'qubits':>6} {'depth':>6} {'objective':>10} "
        f"{'approx':>8} {'p_opt':>8} {'ms':>9} {'feas':>5} {'bits':>8}"
    )
    print(header)
    print("-" * len(header))
    for r in results:
        depth = "-" if r.circuit_depth is None else str(r.circuit_depth)
        print(
            f"{r.solver:<14} {r.n_qubits:>6} {depth:>6} {r.objective:>10.4f} "
            f"{_fmt_num(r.approx_ratio, 3):>8} {_fmt_num(r.p_optimal, 3):>8} "
            f"{r.runtime_ms:>9.1f} {str(r.feasible):>5} {r.bitstring:>8}"
        )


def run_four_qubit_example(*, compare: bool = False, shots: int = 4000, maxiter: int = 80, seed: int = 42) -> int:
    vehicles, deliveries, cfg, problem = build_four_qubit_example()
    print("=== SHEI-Q 4-Qubit Assignment Example (2 vans x 2 deliveries) ===")
    print(f"Vehicles:   {[v.id for v in vehicles]}")
    print(f"Deliveries: {[d.id for d in deliveries]}")
    print(
        f"QUBO size:  n_vars={problem.n_vars}, n_slack={problem.n_slack}, "
        f"n_qubits={problem.n_qubits}, penalty={problem.penalty:.4f}"
    )
    print(f"Variables:  {problem.var_names}")
    print(f"Ising offset: {problem.ising_offset:.4f}, Pauli terms: {len(problem.ising_op)}\n")

    bf = solve_bruteforce(problem)
    if not compare:
        print(f"Exact QUBO minimum: bitstring={bf.bitstring} (little-endian), energy={bf.objective:.4f}")
        print("Decoded plan:")
        print(json.dumps(bf.plan, indent=2))
        return 0

    ref_opt, ref_worst, opt_bits = compute_reference_bounds(problem)
    results = [
        solve_greedy(problem, ref_optimal=ref_opt, ref_worst=ref_worst, optimal_bits=opt_bits),
        bf,
        solve_annealing(problem, seed=seed, ref_optimal=ref_opt, ref_worst=ref_worst, optimal_bits=opt_bits),
        solve_qaoa_aer(
            problem,
            reps=2,
            shots=shots,
            maxiter=maxiter,
            seed=seed,
            ref_optimal=ref_opt,
            ref_worst=ref_worst,
            optimal_bits=opt_bits,
        ),
    ]
    print_comparison_table(results)
    print("\nBest plan (from QAOA Aer):")
    print(json.dumps(results[-1].plan, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SHEI-Q Quantum QUBO CLI")
    parser.add_argument("--example", choices=["4qubit"], default="4qubit")
    parser.add_argument("--compare", action="store_true", help="Compare greedy, bruteforce, annealing, qaoa_aer")
    parser.add_argument("--shots", type=int, default=4000)
    parser.add_argument("--maxiter", type=int, default=80)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args(argv)
    return run_four_qubit_example(
        compare=args.compare, shots=args.shots, maxiter=args.maxiter, seed=args.seed
    )


if __name__ == "__main__":
    raise SystemExit(main())
