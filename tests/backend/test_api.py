import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.config import DATA_FOLDERS, REPO_ROOT, resolve_data_dir
from backend.app.database import SCHEMA_VERSION
from backend.app.main import create_app
from backend.app.market import Candle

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
            "migration_version": SCHEMA_VERSION,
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


def test_external_link_can_open_app_shell_but_cannot_access_api(tmp_path: Path) -> None:
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<title>ALBTSystem</title>", encoding="utf-8")
    navigation = {
        "Sec-Fetch-Site": "cross-site",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Dest": "document",
    }
    with client_for(tmp_path, dist) as client:
        response = client.get("/", headers=navigation)
        assert response.status_code == 200
        assert response.text == "<title>ALBTSystem</title>"
        assert response.headers["X-Frame-Options"] == "DENY"
        for path in ("/api/v1/session", "/api/v1/system/config", "/index.html"):
            assert client.get(path, headers=navigation).status_code == 403
        for override in (
            {"Sec-Fetch-Dest": "iframe"},
            {"Sec-Fetch-Mode": "cors"},
            {"Host": "attacker.example:9058"},
            {"Origin": "https://attacker.example"},
        ):
            assert client.get("/", headers={**navigation, **override}).status_code == 403
        assert client.post("/", headers=navigation).status_code == 403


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
        assert versions == [(version,) for version in range(1, SCHEMA_VERSION + 1)]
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


def test_market_api_reads_local_cache_without_network(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ALBT_MARKET_DATA", raising=False)
    with client_for(tmp_path) as client:
        assert client.get(f"{API}/market/status").status_code == 401
        auth = authorize(client)
        status = client.get(f"{API}/market/status", headers=auth).json()
        assert (status["network"], status["state"]) == ("testnet", "disabled")

        symbol = "HL:TESTNET:PERP:BTC"
        url = f"{API}/market/candles"
        params = {"instrument": symbol, "interval": "1m"}
        assert client.get(url, headers=auth, params=params).json()["candles"] == []
        client.app.state.market_repository.upsert([
            Candle(symbol, 0, "10.001", "10.002", "10", "10.002", "0.1", 60_000, True),
            Candle(symbol, 120_000, "10.1", "10.2", "10", "10.1", "0.2", 180_000, True),
        ])
        response = client.get(url, headers=auth, params=params)
        assert response.status_code == 200
        payload = response.json()
        assert payload["source"] == "hyperliquid_testnet"
        assert payload["candles"][0]["open"] == "10.001"
        assert payload["gaps"] == [{"start_ms": 60_000, "end_ms": 120_000, "missing": 1}]
        for invalid in ({"interval": "2m"}, {"limit": 501}, {"start_ms": 10, "end_ms": 10}):
            assert client.get(url, headers=auth, params=params | invalid).status_code == 422


def test_market_migration_preserves_phase_zero_settings(tmp_path: Path) -> None:
    folder = tmp_path / "database"
    folder.mkdir()
    with sqlite3.connect(folder / "albt.sqlite3") as connection:
        connection.executescript("""
            CREATE TABLE app_settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            INSERT INTO app_settings VALUES ('language', 'zh-CN');
            CREATE TABLE system_events (id INTEGER PRIMARY KEY, event_type TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE migration_history (version INTEGER PRIMARY KEY,
                applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
            INSERT INTO migration_history (version) VALUES (1);
        """)
    with client_for(tmp_path) as client:
        auth = authorize(client)
        assert client.get(f"{API}/system/config", headers=auth).json()["language"] == "zh-CN"
        assert client.get(f"{API}/system/status", headers=auth).json()["migration_version"] == SCHEMA_VERSION

def test_replay_returns_only_frozen_closed_prefix(tmp_path: Path) -> None:
    symbol = "HL:TESTNET:PERP:BTC"
    route = f"{API}/market/replay"
    selection = {"instrument": symbol, "interval": "1m"}
    with client_for(tmp_path) as client:
        repository = client.app.state.market_repository
        repository.upsert([
            Candle(symbol, 0, "10", "11", "9", "10", "1", 240_000, True),
            Candle(symbol, 120_000, "20", "21", "19", "20", "1", 180_000, True),
            Candle(symbol, 180_000, "30", "31", "29", "30", "1", 181_000, False),
        ])
        assert client.post(route, json=selection).status_code == 401
        auth = authorize(client)
        initial = client.post(route, headers=auth, json=selection).json()
        assert initial["step"] == 0 and initial["total"] == 2
        assert initial["clock_ms"] is None and initial["candles"] == [] and initial["gaps"] == []

        url = f"{route}/{initial['id']}"
        assert client.get(url, params={"step": 1}).status_code == 401
        first = client.get(url, headers=auth, params={"step": 1}).json()
        assert first["clock_ms"] == 240_000 and first["gaps"] == []
        assert [row["close"] for row in first["candles"]] == ["10"]

        repository.upsert([
            Candle(symbol, 0, "15", "16", "14", "15", "1", 300_000, True),
            Candle(symbol, 180_000, "30", "31", "29", "30", "1", 301_000, True),
        ])
        latest = client.get(url, headers=auth, params={"step": 2}).json()
        assert latest["clock_ms"] == 240_000
        assert [row["close"] for row in latest["candles"]] == ["10", "20"]
        assert latest["gaps"] == [{"start_ms": 60_000, "end_ms": 120_000, "missing": 1}]
        assert client.get(url, headers=auth, params={"step": 1}).json() == first
        for invalid in (-1, 3, 501):
            assert client.get(url, headers=auth, params={"step": invalid}).status_code == 422
        assert client.get(f"{route}/unknown", headers=auth, params={"step": 1}).status_code == 404
        assert client.post(route, headers=auth, json=selection | {"start_ms": 10, "end_ms": 10}).status_code == 422
        assert client.post(route, headers=auth, json=selection | {"limit": 501}).status_code == 422

def test_market_directory_and_watch_require_local_auth(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from backend.app.hyperliquid import Instrument, MarketCollector

    monkeypatch.delenv("ALBT_MARKET_DATA", raising=False)
    with client_for(tmp_path) as client:
        directory = f"{API}/market/instruments"
        watch = f"{API}/market/watch/chart-one"
        assert client.get(directory).status_code == 401
        assert client.put(watch, json={"instrument": "HL:TESTNET:PERP:OTHER"}).status_code == 401
        auth = authorize(client)
        assert client.get(directory, headers=auth).json() == {"instruments": [], "state": "disabled"}

        collector = MarketCollector(client.app.state.market_repository)
        other = Instrument("perpetual", "OTHER", "USDC", "OTHER")
        collector.catalog = {other.symbol: other}
        client.app.state.market_collector = collector
        assert client.get(directory, headers=auth).json()["instruments"][0]["state"] == "available"
        assert collector.feeds == ()
        assert client.put(watch, json={"instrument": other.symbol}, headers=auth).json()["state"] == "selected"
        assert client.get(directory, headers=auth).json()["instruments"][0]["state"] == "starting"
        assert client.delete(watch, headers=auth).json()["state"] == "released"
        assert collector.feeds == ()



def test_replay_anchor_starts_at_closed_candle_and_retains_later_steps(tmp_path: Path) -> None:
    symbol = "HL:TESTNET:PERP:BTC"
    route = f"{API}/market/replay"
    selection = {"instrument": symbol, "interval": "1m", "anchor_open_ms": 120_000, "limit": 4}
    with client_for(tmp_path) as client:
        client.app.state.market_repository.upsert([
            Candle(symbol, index * 60_000, "10", "11", "9", "10", "1", (index + 1) * 60_000, True)
            for index in range(5)
        ])
        auth = authorize(client)
        response = client.post(route, headers=auth, json=selection)
        assert response.status_code == 200
        frame = response.json()
        assert (frame["step"], frame["total"]) == (3, 4)
        assert [row["open_ms"] for row in frame["candles"]] == [0, 60_000, 120_000]
        next_step = client.get(f"{route}/{frame['id']}", headers=auth, params={"step": 4}).json()
        assert next_step["candles"][-1]["open_ms"] == 180_000
        one = client.post(route, headers=auth, json=selection | {"limit": 1}).json()
        assert (one["step"], one["total"], one["candles"][0]["open_ms"]) == (1, 1, 120_000)
        assert client.post(route, headers=auth, json=selection | {"anchor_open_ms": 300_000}).status_code == 404
        assert client.post(route, headers=auth, json=selection | {"anchor_open_ms": 120_001}).status_code == 422
        assert client.post(route, headers=auth, json=selection | {"start_ms": 0}).status_code == 422
