import pytest

from common import live


def test_require_stops_when_model_is_not_configured(monkeypatch):
    for name in live.REQUIRED:
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(SystemExit):
        live.require()


def test_require_passes_when_all_variables_are_set(monkeypatch):
    for name in live.REQUIRED:
        monkeypatch.setenv(name, "set")
    live.require()
