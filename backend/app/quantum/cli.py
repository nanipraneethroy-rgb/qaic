"""CLI for inspecting SHEI-Q QUBO builders.

Usage (from backend/):
    python -m app.quantum.cli --example 4qubit
"""
from __future__ import annotations

import argparse
import itertools
import json

from app.quantum.assignment import build_four_qubit_example
from app.quantum.qubo_base import QuboProblem


def _bruteforce_qubo_min(problem: QuboProblem) -> tuple[str, float]:
    """Enumerate all 2^n bitstrings to find the exact QUBO minimum."""
    best_bits = ""
    best_val = float("inf")
    for bits_tuple in itertools.product("01", repeat=problem.n_qubits):
        bits = "".join(bits_tuple)
        val = problem.evaluate_qubo(bits)
        if val < best_val:
            best_val = val
            best_bits = bits
    return best_bits, best_val


def run_four_qubit_example() -> int:
    vehicles, deliveries, cfg, problem = build_four_qubit_example()
    print("=== SHEI-Q 4-Qubit Assignment Example (2 vans x 2 deliveries) ===")
    print(f"Vehicles:   {[v.id for v in vehicles]}")
    print(f"Deliveries: {[d.id for d in deliveries]}")
    print(
        f"QUBO size:  n_vars={problem.n_vars}, n_slack={problem.n_slack}, "
        f"n_qubits={problem.n_qubits}, penalty={problem.penalty:.4f}"
    )
    print(f"Variables:  {problem.var_names}")
    print(f"Ising offset: {problem.ising_offset:.4f}, Pauli terms: {len(problem.ising_op)}")

    best_bits, best_val = _bruteforce_qubo_min(problem)
    plan = problem.decode(best_bits)
    print(f"\nExact QUBO minimum: bitstring={best_bits} (little-endian), energy={best_val:.4f}")
    print("Decoded plan:")
    print(json.dumps(plan, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SHEI-Q Quantum QUBO CLI")
    parser.add_argument(
        "--example",
        choices=["4qubit"],
        default="4qubit",
        help="Built-in example to build and solve exactly",
    )
    args = parser.parse_args(argv)
    if args.example == "4qubit":
        return run_four_qubit_example()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
