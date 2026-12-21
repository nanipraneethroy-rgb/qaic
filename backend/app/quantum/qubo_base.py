"""Core QUBO dataclass and helpers built on qiskit-optimization."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

import numpy as np
from qiskit.quantum_info import SparsePauliOp
from qiskit_optimization import QuadraticProgram
from qiskit_optimization.converters import QuadraticProgramToQubo


@dataclass
class QuboProblem:
    """Container for a QUBO problem, its Ising mapping, and decoder."""

    qp: QuadraticProgram
    qubo: QuadraticProgram
    ising_op: SparsePauliOp
    ising_offset: float
    decode: Callable[[str], dict[str, Any]]
    n_vars: int
    n_slack: int
    n_qubits: int
    penalty: float
    var_names: list[str]
    module: str
    metadata: dict[str, Any] = field(default_factory=dict)

    def bits_array(self, bitstring: str) -> np.ndarray:
        """Convert a Qiskit little-endian bitstring into a variable vector.

        In Qiskit, the rightmost character corresponds to qubit 0 (var_names[0]).
        """
        if len(bitstring) != self.n_qubits:
            raise ValueError(
                f"Expected bitstring of length {self.n_qubits}, got {len(bitstring)}"
            )
        return np.array([int(ch) for ch in reversed(bitstring)], dtype=float)

    def evaluate_qubo(self, bitstring: str) -> float:
        """Evaluate the QUBO objective (including penalties) on a bitstring."""
        x = self.bits_array(bitstring)
        return float(self.qubo.objective.evaluate(x))

    def to_meta(self) -> dict[str, Any]:
        """Serializable metadata summary for DB storage and API previews."""
        return {
            "module": self.module,
            "n_vars": self.n_vars,
            "n_slack": self.n_slack,
            "n_qubits": self.n_qubits,
            "penalty": round(float(self.penalty), 4),
            "n_ising_terms": len(self.ising_op),
            **self.metadata,
        }


def compute_penalty(costs: list[float], margin: float = 1.5) -> float:
    """Compute a penalty weight strictly larger than the biggest cost difference.

    Using ``margin * max_spread + 1.0`` guarantees every constraint violation
    costs more than any possible objective improvement from breaking it.
    """
    if not costs:
        return 10.0
    max_abs = max(abs(c) for c in costs)
    spread = max(costs) - min(costs)
    # Single-variable flips and multi-term swaps are both covered by max_abs + spread.
    return float(max(max_abs, spread, 1.0) * margin + 1.0)


def bits_to_var_map(bitstring: str, var_names: list[str]) -> dict[str, int]:
    """Map a Qiskit little-endian bitstring to ``{var_name: 0|1}``."""
    bits = list(reversed(bitstring))
    return {name: int(bits[i]) for i, name in enumerate(var_names) if i < len(bits)}


def finalize_qubo(
    qp: QuadraticProgram,
    *,
    penalty: float,
    n_vars: int,
    var_names: list[str],
    decode: Callable[[str], dict[str, Any]],
    module: str,
    metadata: dict[str, Any] | None = None,
) -> QuboProblem:
    """Convert a QuadraticProgram into a QUBO and Ising Hamiltonian."""
    converter = QuadraticProgramToQubo(penalty=penalty)
    qubo = converter.convert(qp)
    ising_op, ising_offset = qubo.to_ising()
    n_qubits = qubo.get_num_vars()
    n_slack = max(0, n_qubits - n_vars)
    return QuboProblem(
        qp=qp,
        qubo=qubo,
        ising_op=ising_op,
        ising_offset=float(ising_offset),
        decode=decode,
        n_vars=n_vars,
        n_slack=n_slack,
        n_qubits=n_qubits,
        penalty=float(penalty),
        var_names=var_names,
        module=module,
        metadata=metadata or {},
    )
