"""App settings, read from the repo-root .env (see .env.example)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]  # the sheiq/ folder

try:  # python-dotenv is optional here; real environment variables still work
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
except ImportError:
    pass


def _env(name: str) -> str:
    return os.getenv(name, "").strip()


def _env_int(name: str, default: int) -> int:
    raw = _env(name)
    return int(raw) if raw else default


def _env_float(name: str, default: float) -> float:
    raw = _env(name)
    return float(raw) if raw else default


def _env_bool(name: str, default: bool) -> bool:
    raw = _env(name).lower()
    if not raw:
        return default
    return raw in {"1", "true", "yes"}


@dataclass(frozen=True)
class Settings:
    supabase_url: str
    supabase_anon_key: str
    supabase_service_role_key: str
    ibm_quantum_token: str
    ibm_backend: str
    offline_requested: bool
    max_qubits: int = 14
    qaoa_reps: int = 2
    qaoa_shots: int = 4000
    qaoa_maxiter: int = 100
    cvar_alpha: float = 0.2
    use_noisy_sim: bool = True
    seed: int = 42

    @property
    def supabase_configured(self) -> bool:
        return bool(self.supabase_url and self.supabase_service_role_key)

    @property
    def ibm_configured(self) -> bool:
        return bool(self.ibm_quantum_token)

    @property
    def offline_mode(self) -> bool:
        """Offline if requested, or if Supabase keys are missing (fallback)."""
        return self.offline_requested or not self.supabase_configured


def get_settings() -> Settings:
    """Read settings fresh from the environment (easy to override in tests)."""
    return Settings(
        supabase_url=_env("SUPABASE_URL"),
        supabase_anon_key=_env("SUPABASE_ANON_KEY"),
        supabase_service_role_key=_env("SUPABASE_SERVICE_ROLE_KEY"),
        ibm_quantum_token=_env("IBM_QUANTUM_TOKEN"),
        ibm_backend=_env("IBM_BACKEND"),
        offline_requested=_env_bool("OFFLINE_MODE", False),
        max_qubits=_env_int("MAX_QUBITS", 14),
        qaoa_reps=_env_int("QAOA_REPS", 2),
        qaoa_shots=_env_int("QAOA_SHOTS", 4000),
        qaoa_maxiter=_env_int("QAOA_MAXITER", 100),
        cvar_alpha=_env_float("CVAR_ALPHA", 0.2),
        use_noisy_sim=_env_bool("USE_NOISY_SIM", True),
        seed=_env_int("SEED", 42),
    )
