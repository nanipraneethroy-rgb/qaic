from app.core.config import get_settings

KEYS = [
    "SUPABASE_URL", "SUPABASE_ANON_KEY", "SUPABASE_SERVICE_ROLE_KEY",
    "IBM_QUANTUM_TOKEN", "IBM_BACKEND", "OFFLINE_MODE",
    "MAX_QUBITS", "QAOA_REPS", "QAOA_SHOTS", "QAOA_MAXITER",
    "CVAR_ALPHA", "USE_NOISY_SIM", "SEED",
]


def _clear(monkeypatch):
    for key in KEYS:
        monkeypatch.delenv(key, raising=False)


def test_offline_when_supabase_keys_missing(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv("OFFLINE_MODE", "false")
    s = get_settings()
    assert s.offline_mode and not s.supabase_configured and not s.ibm_configured


def test_online_only_with_keys_and_flag_off(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "dummy")
    monkeypatch.setenv("OFFLINE_MODE", "false")
    assert not get_settings().offline_mode
    monkeypatch.setenv("OFFLINE_MODE", "true")
    assert get_settings().offline_mode


def test_quantum_defaults_and_overrides(monkeypatch):
    _clear(monkeypatch)
    s = get_settings()
    assert s.max_qubits == 14
    assert s.qaoa_reps == 2
    assert s.qaoa_shots == 4000
    assert s.qaoa_maxiter == 100
    assert s.cvar_alpha == 0.2
    assert s.use_noisy_sim is True
    assert s.seed == 42

    monkeypatch.setenv("MAX_QUBITS", "12")
    monkeypatch.setenv("QAOA_REPS", "3")
    monkeypatch.setenv("QAOA_SHOTS", "1024")
    monkeypatch.setenv("QAOA_MAXITER", "50")
    monkeypatch.setenv("CVAR_ALPHA", "0.25")
    monkeypatch.setenv("USE_NOISY_SIM", "false")
    monkeypatch.setenv("SEED", "7")
    s2 = get_settings()
    assert (s2.max_qubits, s2.qaoa_reps, s2.qaoa_shots, s2.qaoa_maxiter) == (12, 3, 1024, 50)
    assert s2.cvar_alpha == 0.25
    assert s2.use_noisy_sim is False
    assert s2.seed == 7
