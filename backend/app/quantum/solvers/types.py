"""Shared result dataclass for classical and quantum solvers."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class SolverResult:
    """Measured output of a single solver run on a QUBO problem."""

    solver: str
    bitstring: str
    plan: dict[str, Any]
    n_qubits: int
    objective: float
    feasible: bool
    runtime_ms: float
    circuit_depth: int | None = None
    approx_ratio: float | None = None
    p_optimal: float | None = None
    convergence: list[float] = field(default_factory=list)
    histogram: list[dict[str, Any]] = field(default_factory=list)
    circuit_text: str | None = None
    seed: int | None = None
    warm_start: bool = False
    cvar_alpha: float | None = None
    reps: int | None = None
    optimizer: str | None = None
    shots: int | None = None
    backend_name: str | None = None
    optimal_params: list[float] | None = None
    qubo_meta: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """JSON-serializable dictionary matching solver_runs columns."""
        return {
            "solver": self.solver,
            "bitstring": self.bitstring,
            "plan": self.plan,
            "n_qubits": self.n_qubits,
            "circuit_depth": self.circuit_depth,
            "objective": round(float(self.objective), 6),
            "approx_ratio": None if self.approx_ratio is None else round(float(self.approx_ratio), 6),
            "p_optimal": None if self.p_optimal is None else round(float(self.p_optimal), 6),
            "feasible": bool(self.feasible),
            "runtime_ms": round(float(self.runtime_ms), 3),
            "convergence": [round(float(v), 6) for v in self.convergence],
            "histogram": self.histogram,
            "circuit_text": self.circuit_text,
            "seed": self.seed,
            "warm_start": bool(self.warm_start),
            "cvar_alpha": self.cvar_alpha,
            "reps": self.reps,
            "optimizer": self.optimizer,
            "shots": self.shots,
            "backend_name": self.backend_name,
            "optimal_params": self.optimal_params,
            "qubo_meta": self.qubo_meta,
        }
