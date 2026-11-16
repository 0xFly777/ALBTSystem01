from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.main import create_app
from backend.app.market import Candle, MINUTE_MS
from backend.app.structure import analyze

SYMBOL = "HL:TESTNET:PERP:BTC"


def candle(index: int, high: int = 20, low: int = 10, *, observed: int | None = None,
           closed: bool = True) -> Candle:
    return Candle(SYMBOL, index * MINUTE_MS, "15", str(high), str(low), "15", "1",
                  observed if observed is not None else (index + 1) * MINUTE_MS, closed)


@pytest.mark.parametrize(("pivots", "state", "bounds"), [
    ((24, 6, 26, 8), "uptrend", None),
    ((26, 8, 24, 6), "downtrend", None),
    ((26, 6, 24, 8), "range", {"low": "6", "high": "26"}),
    ((24, 8, 26, 6), "unclear", None),
])
def test_classifies_confirmed_swings(pivots: tuple[int, ...], state: str, bounds: dict | None) -> None:
    bars = [candle(index) for index in range(14)]
    bars[2], bars[5], bars[8], bars[11] = (
        candle(2, high=pivots[0]), candle(5, low=pivots[1]),
        candle(8, high=pivots[2]), candle(11, low=pivots[3]),
    )
    result = analyze(bars)
    assert result["state"] == state
    assert result["bounds"] == bounds
    assert [row["confirmed_ms"] for row in result["swings"]] == [
        index * MINUTE_MS for index in (5, 8, 11, 14)
    ]


def test_requires_two_closed_right_bars_and_drops_pre_gap_context() -> None:
    bars = [candle(0), candle(1), candle(2, high=25), candle(3)]
    assert analyze(bars + [candle(4, closed=False)])["swings"] == []
    confirmed = analyze(bars + [candle(4, observed=10 * MINUTE_MS)])
    assert confirmed["swings"][0]["confirmed_ms"] == 10 * MINUTE_MS
    after_gap = analyze(bars + [candle(4), candle(7), candle(8)])
    assert (after_gap["bar_count"], after_gap["window_start_ms"], after_gap["swings"]) == (2, 7 * MINUTE_MS, [])


def test_ignores_tied_and_ambiguous_extrema() -> None:
    bars = [candle(0), candle(1), candle(2, high=25, low=5), candle(3), candle(4)]
    assert analyze(bars)["swings"] == []
    bars[2], bars[3] = candle(2, high=25), candle(3, high=25)
    assert analyze(bars)["swings"] == []


def test_api_as_of_cannot_use_later_observations(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ALBT_MARKET_DATA", raising=False)
    app = create_app(tmp_path)
    with TestClient(app, base_url="http://127.0.0.1:9058", client=("127.0.0.1", 12345)) as client:
        app.state.market_repository.upsert([
            candle(0), candle(1), candle(2, high=25), candle(3), candle(4, observed=10 * MINUTE_MS),
            candle(5, low=1, closed=False),
        ])
        url = "/api/v1/structure"
        assert client.get(url, params={"instrument": SYMBOL}).status_code == 401
        token = client.get("/api/v1/session").json()["token"]
        auth = {"Authorization": f"Bearer {token}"}
        params = {"instrument": SYMBOL, "as_of_ms": 9 * MINUTE_MS}
        early = client.get(url, headers=auth, params=params).json()
        assert early["bar_count"] == 4 and early["swings"] == []
        late = client.get(url, headers=auth, params=params | {"as_of_ms": 10 * MINUTE_MS}).json()
        assert late["bar_count"] == 5 and len(late["swings"]) == 1
        assert late["swings"][0]["confirmed_ms"] == 10 * MINUTE_MS

def test_chart_and_replay_swings_use_their_own_visible_series(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ALBT_MARKET_DATA", raising=False)
    app = create_app(tmp_path)
    with TestClient(app, base_url="http://127.0.0.1:9058", client=("127.0.0.1", 12345)) as client:
        app.state.market_repository.upsert([
            candle(0), candle(1), candle(2, high=25), candle(3), candle(4), candle(5, closed=False),
        ])
        token = client.get("/api/v1/session").json()["token"]
        auth = {"Authorization": f"Bearer {token}"}
        selection = {"instrument": SYMBOL, "interval": "1m"}
        url = "/api/v1/market/candles"
        assert "swings" not in client.get(url, headers=auth, params=selection).json()
        assert client.get(url, headers=auth, params=selection | {"include_structure": True, "limit": 4}).json()["swings"] == []
        overlay = client.get(url, headers=auth, params=selection | {"include_structure": True}).json()["swings"]
        assert [mark["open_ms"] for mark in overlay] == [2 * MINUTE_MS]
        replay_url = "/api/v1/market/replay"
        start = client.post(replay_url, headers=auth, json=selection).json()
        assert start["swings"] == []
        frame = f"{replay_url}/{start['id']}"
        assert client.get(frame, headers=auth, params={"step": 4}).json()["swings"] == []
        assert client.get(frame, headers=auth, params={"step": 5}).json()["swings"] == overlay
