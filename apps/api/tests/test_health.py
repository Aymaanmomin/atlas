from pathlib import Path

from fastapi.testclient import TestClient

from atlas_api import __version__
from atlas_api.main import app
from scripts.export_openapi import OUT, render

client = TestClient(app)


def test_health_returns_ok() -> None:
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["version"] == __version__


def test_routes_are_versioned() -> None:
    assert client.get("/health").status_code == 404


def test_index_entrypoint_exposes_app() -> None:
    import index

    assert index.app is app


def test_committed_openapi_schema_is_current() -> None:
    # The web app's TypeScript types are generated from this file; it must not drift.
    assert Path(OUT).read_text() == render(), "run: uv run python -m scripts.export_openapi"
