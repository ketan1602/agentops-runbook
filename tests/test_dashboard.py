import json

import pytest
from fastapi.testclient import TestClient

import study.results
from dashboard.app import app


@pytest.fixture
def results_path(tmp_path, monkeypatch):
    path = tmp_path / "agentops_results.json"
    monkeypatch.setattr(study.results, "RESULTS_PATH", path)
    return path


def test_pages_render_with_no_results_file(results_path):
    client = TestClient(app)
    assert client.get("/").status_code == 200
    assert client.get("/metrics").status_code == 200
    assert client.get("/api/metrics/data").json()["status"] == "not_run"


def test_pages_render_with_results_file(results_path):
    results_path.write_text(json.dumps({"status": "live", "modes": {}}))
    client = TestClient(app)
    assert client.get("/").status_code == 200
    assert client.get("/metrics").status_code == 200
    assert client.get("/api/metrics/data").json()["status"] == "live"
