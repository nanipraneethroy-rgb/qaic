from app.core.config import get_settings

KEYS = [
    "SUPABASE_URL", "SUPABASE_ANON_KEY", "SUPABASE_SERVICE_ROLE_KEY",
    "IBM_QUANTUM_TOKEN", "IBM_BACKEND", "OFFLINE_MODE",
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
