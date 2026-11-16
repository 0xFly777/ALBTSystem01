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

def entry_bars(bearish: bool = False) -> list[Candle]:
    values = [(20, 10)] * 19
    for index, high, low in [(2, 24, 10), (5, 20, 6), (8, 26, 10), (11, 20, 8),
                              (14, 18, 9), (15, 19, 9), (16, 19, 9), (17, 18, 9), (18, 19, 9)]:
        values[index] = (high, low)
    return [
        candle(index, 30 - low, 30 - high) if bearish else candle(index, high, low)
        for index, (high, low) in enumerate(values)
    ]


@pytest.mark.parametrize(("bearish", "first", "second", "trigger", "observed"), [
    (False, "H1", "H2", "18", "19"),
    (True, "L1", "L2", "12", "11"),
])
def test_counts_only_distinct_attempts_and_preserves_prefix(bearish, first, second, trigger, observed) -> None:
    bars = entry_bars(bearish)
    result = analyze(bars)["candidates"]
    assert [row["code"] for row in result] == [first, second]
    assert analyze(bars[:18])["candidates"] == result[:1]
    assert analyze(bars[:15])["candidates"] == []
    assert result[-1]["rearm_open_ms"] == 17 * MINUTE_MS
    assert result[-1]["trigger_price"] == trigger and result[-1]["observed_price"] == observed
    assert result[-1]["available_ms"] == 19 * MINUTE_MS
    assert len(result[-1]["context_swings"]) == 4
    assert all(row["confirmed_ms"] <= result[-1]["available_ms"] for row in result[-1]["context_swings"])


def test_no_second_candidate_without_rearm_or_with_ambiguous_or_forming_bar() -> None:
    bars = entry_bars()
    assert [row["code"] for row in analyze(bars[:17] + [candle(17, 19, 9), candle(18, 19, 9)])["candidates"]] == ["H1"]
    assert [row["code"] for row in analyze(bars[:18] + [candle(18, 19, 8)])["candidates"]] == ["H1"]
    assert [row["code"] for row in analyze(bars[:18] + [candle(18, 19, 9, closed=False)])["candidates"]] == ["H1"]
    assert analyze(bars[:17] + bars[18:])["candidates"] == []


def test_replay_candidate_appears_only_at_trigger_step(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ALBT_MARKET_DATA", raising=False)
    app = create_app(tmp_path)
    with TestClient(app, base_url="http://127.0.0.1:9058", client=("127.0.0.1", 12345)) as client:
        app.state.market_repository.upsert(entry_bars())
        token = client.get("/api/v1/session").json()["token"]
        auth = {"Authorization": f"Bearer {token}"}
        route = "/api/v1/market/replay"
        selection = {"instrument": SYMBOL, "interval": "1m"}
        initial = client.post(route, headers=auth, json=selection).json()
        assert initial["candidates"] == []
        url = f"{route}/{initial['id']}"
        before = client.get(url, headers=auth, params={"step": 18}).json()
        after = client.get(url, headers=auth, params={"step": 19}).json()
        assert [row["code"] for row in before["candidates"]] == ["H1"]
        assert [row["code"] for row in after["candidates"]] == ["H1", "H2"]
        assert after["candidates"][-1]["available_ms"] <= after["clock_ms"]
        live = client.get("/api/v1/market/candles", headers=auth,
                          params=selection | {"include_structure": True}).json()
        assert live["candidates"] == after["candidates"]
