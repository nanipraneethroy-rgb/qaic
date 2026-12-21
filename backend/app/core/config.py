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


@dataclass(frozen=True)
class Settings:
    supabase_url: str
    supabase_anon_key: str
    supabase_service_role_key: str
    ibm_quantum_token: str
    ibm_backend: str
    offline_requested: bool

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
        offline_requested=_env("OFFLINE_MODE").lower() in {"1", "true", "yes"},
    )
