import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.config import DATA_FOLDERS, REPO_ROOT, resolve_data_dir
from backend.app.main import create_app

BASE_URL = "http://127.0.0.1:9058"
API = "/api/v1"
SAFETY = {
    "mode": "PAPER",
    "live_enabled": False,
    "auto_execution_enabled": False,
    "exchange_connections": [],
    "ai_provider": "not_configured",
    "credentials": "not_configured",
}


def client_for(data_dir: Path, frontend_dist: Path | None = None) -> TestClient:
    return TestClient(
        create_app(data_dir, frontend_dist or data_dir / "dist"),
        base_url=BASE_URL,
        client=("127.0.0.1", 12345),
    )


def authorize(client: TestClient) -> dict[str, str]:
    response = client.get(f"{API}/session")
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_health_info_status_and_defaults(tmp_path: Path) -> None:
    with client_for(tmp_path) as client:
        response = client.get(f"{API}/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}

        auth = authorize(client)
        assert client.get(f"{API}/system/info", headers=auth).json() == {
            "name": "ALBTSystem",
            "version": "1.0.0",
        }
        assert client.get(f"{API}/system/status", headers=auth).json() == {
            **SAFETY,
            "status": "ok",
            "database": "ok",
            "migration_version": 1,
        }
        assert client.get(f"{API}/system/config", headers=auth).json() == {
            **SAFETY,
            "language": None,
            "ai_output_language": "follow",
            "appearance": "system",
        }


@pytest.mark.parametrize("route", ["info", "status", "config"])
def test_protected_system_reads(tmp_path: Path, route: str) -> None:
    with client_for(tmp_path) as client:
        missing = client.get(f"{API}/system/{route}")
        invalid = client.get(f"{API}/system/{route}", headers={"Authorization": "Bearer invalid"})
        for response in (missing, invalid):
            assert response.status_code == 401
            assert response.json() == {"error": {"code": "session_required"}}
            assert response.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.parametrize(
    "headers",
    [
        {"Host": "attacker.example:9058"},
        {"Origin": "https://attacker.example"},
        {"Origin": "null"},
        {"Sec-Fetch-Site": "cross-site"},
        {"Sec-Fetch-Site": "same-site"},
    ],
)
def test_local_access_rejects_cross_origin_and_untrusted_host(tmp_path: Path, headers: dict[str, str]) -> None:
    with client_for(tmp_path) as client:
        for route in ("health", "session", "system/config"):
            response = client.get(f"{API}/{route}", headers=headers)
            assert response.status_code == 403
            assert response.json() == {"error": {"code": "local_access_denied"}}


def test_dev_proxy_origin_and_remote_peer(tmp_path: Path) -> None:
    with client_for(tmp_path) as client:
        assert client.get(
            f"{API}/session",
            headers={"Origin": "http://127.0.0.1:5173", "Sec-Fetch-Site": "same-origin"},
        ).status_code == 200

    with TestClient(create_app(tmp_path), base_url=BASE_URL, client=("192.0.2.1", 12345)) as remote:
        denied = remote.get(f"{API}/session", headers={"X-Forwarded-For": "127.0.0.1"})
        assert denied.status_code == 403


def test_patch_persistence_and_migration_idempotence(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ALBT_DATA_DIR", str(tmp_path))
    assert resolve_data_dir() == tmp_path.resolve()
    with TestClient(create_app(), base_url=BASE_URL, client=("127.0.0.1", 12345)) as client:
        first_auth = authorize(client)
        config_url = f"{API}/system/config"
        assert client.patch(config_url, json={"language": "en"}).status_code == 401
        assert client.patch(
            config_url,
            headers=first_auth,
            json={"language": "zh-CN", "ai_output_language": "en"},
        ).status_code == 200
        expected = {**SAFETY, "language": "zh-CN", "ai_output_language": "en", "appearance": "dark"}
        assert client.patch(config_url, headers=first_auth, json={"appearance": "dark"}).json() == expected

    with client_for(tmp_path) as restarted:
        assert restarted.get(config_url, headers=first_auth).status_code == 401
        assert restarted.get(config_url, headers=authorize(restarted)).json() == expected

    assert all((tmp_path / folder).is_dir() for folder in DATA_FOLDERS)
    with sqlite3.connect(tmp_path / "database" / "albt.sqlite3") as connection:
        versions = connection.execute("SELECT version FROM migration_history").fetchall()
        events = connection.execute("SELECT event_type FROM system_events ORDER BY id").fetchall()
        assert versions == [(1,)]
        assert events == [("app_started",), ("settings_updated",), ("settings_updated",), ("app_started",)]


@pytest.mark.parametrize(
    "payload",
    [
        {"language": "fr"},
        {"language": None},
        {"ai_output_language": "fr"},
        {"appearance": "neon"},
        {"language": "en", "live_enabled": True},
        {"mode": "LIVE"},
        {"auto_execution_enabled": True},
        {"api_key": "excluded-validation-input"},
    ],
)
def test_invalid_patch_is_atomic_and_does_not_echo_input(tmp_path: Path, payload: dict) -> None:
    with client_for(tmp_path) as client:
        auth = authorize(client)
        config_url = f"{API}/system/config"
        response = client.patch(config_url, headers=auth, json=payload)
        assert response.status_code == 422
        assert response.json() == {"error": {"code": "invalid_request"}}
        assert client.get(config_url, headers=auth).json()["language"] is None


def test_status_reports_database_failure(tmp_path: Path) -> None:
    with client_for(tmp_path) as client:
        auth = authorize(client)
        (tmp_path / "database" / "albt.sqlite3").unlink()
        response = client.get(f"{API}/system/status", headers=auth)
        assert response.status_code == 503
        assert response.json() == {"error": {"code": "database_unavailable"}}
        assert not (tmp_path / "database" / "albt.sqlite3").exists()


def test_same_origin_spa_and_reserved_paths(tmp_path: Path) -> None:
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<title>ALBTSystem</title>", encoding="utf-8")
    (dist / "assets" / "app.js").write_text("void 0", encoding="utf-8")

    with client_for(tmp_path, dist) as client:
        assert client.get("/").text == "<title>ALBTSystem</title>"
        assert client.get("/settings").text == "<title>ALBTSystem</title>"
        assert client.get("/assets/app.js").text == "void 0"
        for url in ("/assets/missing.js", "/api/v1/missing", "/ws", "/%2E%2E/database/albt.sqlite3"):
            response = client.get(url)
            assert response.status_code == 404
            assert response.json() == {"error": {"code": "not_found"}}


@pytest.mark.parametrize("repo_path", [REPO_ROOT, REPO_ROOT / "phase0-runtime"])
def test_data_directory_rejects_paths_inside_repository(monkeypatch: pytest.MonkeyPatch, repo_path: Path) -> None:
    monkeypatch.setenv("ALBT_DATA_DIR", str(repo_path))
    with pytest.raises(ValueError, match="outside the source repository"):
        resolve_data_dir()
