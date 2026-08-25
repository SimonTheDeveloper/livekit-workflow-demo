from shared.config import Settings
from agent import providers


def test_build_vad_returns_none_when_silero_plugin_missing(monkeypatch):
    """If the optional Silero plugin is unavailable, we should degrade
    gracefully instead of crashing at import time."""

    real_import = __import__

    def fake_import(name, globals=None, locals=None, fromlist=(), level=0):
        if name == "livekit.plugins" and "silero" in fromlist:
            raise ImportError("silero plugin missing")
        return real_import(name, globals, locals, fromlist, level)

    monkeypatch.setattr("builtins.__import__", fake_import)

    vad = providers.build_vad(Settings())
    assert vad is None
