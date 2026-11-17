from dataclasses import replace
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.candidate_context import candidate_context_score
from backend.app.main import create_app
from backend.app.market import Candle, MINUTE_MS
from backend.app.signal_bar import signal_bar_quality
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
    assert result[-1]["signal_bar_quality"] == signal_bar_quality(bars[17], not bearish)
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

def range_bars() -> list[Candle]:
    bars = [candle(index) for index in range(14)]
    bars[2], bars[5], bars[8], bars[11] = (
        candle(2, high=26), candle(5, low=6), candle(8, high=24), candle(11, low=8),
    )
    return bars


def close_bar(index: int, close: int, *, closed: bool = True) -> Candle:
    end = (index + 1) * MINUTE_MS
    return Candle(SYMBOL, index * MINUTE_MS, "15", str(max(20, close + 1)), str(min(10, close - 1)),
                  str(close), "1", end, closed)


@pytest.mark.parametrize("close,direction,reentry", [(28, "up", 26), (4, "down", 6)])
def test_range_break_and_failure_use_frozen_bounds(close: int, direction: str, reentry: int) -> None:
    prefix = range_bars()
    assert analyze(prefix)["chart_range"] == {"low": "6", "high": "26", "kind": "confirmed_range"}
    assert analyze(prefix + [candle(14, high=29)])["range_breaks"] == []
    assert analyze(prefix + [close_bar(14, close, closed=False)])["range_breaks"] == []
    breakout = analyze(prefix + [close_bar(14, close)])["range_breaks"]
    assert len(breakout) == 1 and breakout[0]["direction"] == direction
    assert (breakout[0]["low"], breakout[0]["high"]) == ("6", "26")
    assert all(row["confirmed_ms"] <= prefix[-1].end_ms for row in breakout[0]["context_swings"])

    events = analyze(prefix + [close_bar(14, close), close_bar(15, close), close_bar(16, reentry)])["range_breaks"]
    assert events[:1] == breakout
    assert events[-1]["kind"] == "failed_breakout"
    assert events[-1]["breakout_open_ms"] == 14 * MINUTE_MS
    assert events[-1]["bars_since_break"] == 2 and events[-1]["close"] == str(reentry)
    assert (events[-1]["low"], events[-1]["high"]) == ("6", "26")


def test_failure_window_expires_and_gap_prevents_reentry_match() -> None:
    series = range_bars() + [close_bar(index, 28) for index in range(14, 18)]
    assert [row["kind"] for row in analyze(series + [close_bar(18, 20)])["range_breaks"]] == ["breakout"]
    assert [row["kind"] for row in analyze(series[:17] + [close_bar(17, 20)])["range_breaks"]] == [
        "breakout", "failed_breakout"
    ]
    assert analyze(series[:15] + [close_bar(16, 20)])["range_breaks"] == []
    assert [row["kind"] for row in analyze(series[:15] + [close_bar(15, 4), close_bar(16, 20)])["range_breaks"]] == [
        "breakout"
    ]


def test_replay_does_not_prefetch_breakout_or_failure(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ALBT_MARKET_DATA", raising=False)
    app = create_app(tmp_path)
    with TestClient(app, base_url="http://127.0.0.1:9058", client=("127.0.0.1", 12345)) as client:
        app.state.market_repository.upsert(range_bars() + [close_bar(14, 28), close_bar(15, 20)])
        token = client.get("/api/v1/session").json()["token"]
        auth = {"Authorization": f"Bearer {token}"}
        selection = {"instrument": SYMBOL, "interval": "1m"}
        route = "/api/v1/market/replay"
        start = client.post(route, headers=auth, json=selection).json()
        url = f"{route}/{start['id']}"
        assert start["chart_range"] is None and start["range_breaks"] == []
        for step, expected in [(14, []), (15, ["breakout"]), (16, ["breakout", "failed_breakout"])]:
            frame = client.get(url, headers=auth, params={"step": step}).json()
            assert [row["kind"] for row in frame["range_breaks"]] == expected
            assert all(row["available_ms"] <= frame["clock_ms"] for row in frame["range_breaks"])
        chart = client.get("/api/v1/market/candles", headers=auth,
                           params=selection | {"include_structure": True}).json()
        assert chart["range_breaks"] == frame["range_breaks"]

def double_top_bars(second: int = 25) -> list[Candle]:
    bars = [candle(index) for index in range(11)]
    bars[2], bars[5], bars[8] = candle(2, high=25), candle(5, low=7), candle(8, high=second)
    return bars


def test_double_top_requires_confirmed_pivots_and_later_neckline_close() -> None:
    bars = double_top_bars()
    assert analyze(bars[:-1])["double_turns"] == []
    pattern, = analyze(bars)["double_turns"]
    assert pattern["state"] == "candidate"
    assert [pattern[key]["open_ms"] for key in ("first", "neckline", "second")] == [
        index * MINUTE_MS for index in (2, 5, 8)
    ]
    assert pattern["neckline"]["price"] == "7"
    assert pattern["candidate_available_ms"] == 11 * MINUTE_MS
    assert pattern["context_score"]["trigger_price"] == "7"
    assert analyze(bars + [close_bar(11, 7)])["double_turns"] == [pattern]
    assert analyze(bars + [close_bar(11, 6, closed=False)])["double_turns"] == [pattern]
    confirmed, = analyze(bars + [close_bar(11, 6)])["double_turns"]
    assert (confirmed["state"], confirmed["outcome_close"]) == ("confirmed", "6")
    assert confirmed["outcome_available_ms"] == 12 * MINUTE_MS
    assert confirmed["context_score"] == pattern["context_score"]
    assert analyze(double_top_bars(26))["double_turns"] == []
    assert analyze(bars + [close_bar(11, 26)])["double_turns"][0]["state"] == "invalidated"
    assert analyze(bars + [candle(i) for i in range(11, 31)])["double_turns"][0]["state"] == "expired"
    assert analyze(bars + [close_bar(12, 6)])["double_turns"] == []


def test_double_bottom_mirrors_neckline_and_does_not_backdate_break() -> None:
    bars = [candle(i, high=30 - int(row.low), low=30 - int(row.high)) for i, row in enumerate(double_top_bars())]
    pattern, = analyze(bars)["double_turns"]
    assert (pattern["kind"], pattern["state"], pattern["neckline"]["price"]) == ("double_bottom", "candidate", "23")
    assert analyze(bars + [close_bar(11, 23)])["double_turns"] == [pattern]
    assert analyze(bars + [close_bar(11, 24)])["double_turns"][0]["state"] == "confirmed"
    assert analyze(bars[:-1] + [close_bar(10, 24)])["double_turns"] == []


def test_double_turn_replay_does_not_expose_confirmation_before_break(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ALBT_MARKET_DATA", raising=False)
    app = create_app(tmp_path)
    with TestClient(app, base_url="http://127.0.0.1:9058", client=("127.0.0.1", 12345)) as client:
        app.state.market_repository.upsert(double_top_bars() + [close_bar(11, 6)])
        token = client.get("/api/v1/session").json()["token"]
        auth = {"Authorization": f"Bearer {token}"}
        selection = {"instrument": SYMBOL, "interval": "1m"}
        start = client.post("/api/v1/market/replay", json=selection, headers=auth).json()
        assert start["double_turns"] == []
        url = f"/api/v1/market/replay/{start['id']}"
        assert client.get(url, params={"step": 10}, headers=auth).json()["double_turns"] == []
        waiting, = client.get(url, params={"step": 11}, headers=auth).json()["double_turns"]
        finished = client.get(url, params={"step": 12}, headers=auth).json()
        assert waiting["state"] == "candidate" and waiting["outcome_available_ms"] is None
        assert finished["double_turns"][0]["outcome_available_ms"] == finished["clock_ms"]
        assert finished["double_turns"][0]["state"] == "confirmed"
        live = client.get("/api/v1/market/candles", params=selection | {"include_structure": True}, headers=auth).json()
        assert live["double_turns"] == finished["double_turns"]

def channel_bar(index: int, high: int, low: int, close: int, *, closed: bool = True) -> Candle:
    return Candle(SYMBOL, index * MINUTE_MS, str(close), str(high), str(low), str(close), "1",
                  (index + 1) * MINUTE_MS, closed)


def wedge_bars() -> list[Candle]:
    bars = [channel_bar(index, 27, 24, 25) for index in range(17)]
    updates = [(2, 29, 24, 26), (5, 27, 10, 20), (8, 32, 24, 26), (11, 27, 22, 25),
               (14, 34, 24, 26), (16, 33, 24, 33)]
    for row in updates:
        bars[row[0]] = channel_bar(*row)
    return bars


def mirror_channel(rows: list[Candle], pivot: int) -> list[Candle]:
    return [channel_bar(row.open_ms // MINUTE_MS, pivot - int(row.low), pivot - int(row.high),
                        pivot - int(row.close), closed=row.closed) for row in rows]


@pytest.mark.parametrize("mirrored,kind,direction", [(False, "rising_wedge", "down"), (True, "falling_wedge", "up")])
def test_wedge_uses_confirmed_pivots_and_later_close(mirrored, kind, direction) -> None:
    bars = wedge_bars() + [channel_bar(17, 35, 28, 30)]
    if mirrored:
        bars = mirror_channel(bars, 100)
    assert analyze(bars[:16])["channel_patterns"] == []
    candidate, = analyze(bars[:17])["channel_patterns"]
    assert (candidate["kind"], candidate["direction"], candidate["state"]) == (kind, direction, "candidate")
    assert candidate["candidate_available_ms"] == 17 * MINUTE_MS
    assert len(candidate["upper"]) == 2 and len(candidate["lower"]) == 2 and len(candidate["pivots"]) == 5
    forming = bars[-1]
    assert analyze(bars[:-1] + [channel_bar(17, int(forming.high), int(forming.low), int(forming.close), closed=False)])["channel_patterns"] == [candidate]
    finished, = analyze(bars)["channel_patterns"]
    assert finished["state"] == "confirmed"
    assert finished["outcome_available_ms"] == 18 * MINUTE_MS
    assert finished["context_score"] == candidate["context_score"]
    assert float(finished["outcome_line"]) == (66 if mirrored else 34)
    assert analyze(bars[:16] + bars[17:])["channel_patterns"] == []


def flag_bars() -> list[Candle]:
    bars = [channel_bar(index, 84, 83, 83) for index in range(17)]
    updates = [(2, 100, 83, 90), (5, 84, 80, 82), (8, 85, 83, 84), (11, 84, 82, 83),
               (14, 88, 83, 84), (16, 87, 84, 86)]
    for row in updates:
        bars[row[0]] = channel_bar(*row)
    return bars


@pytest.mark.parametrize("mirrored,kind", [(False, "bear_flag"), (True, "bull_flag")])
def test_flag_uses_impulse_and_closes_through_the_correct_rail(mirrored, kind) -> None:
    bars = flag_bars() + [channel_bar(17, 87, 81, 83)]
    if mirrored:
        bars = mirror_channel(bars, 180)
    candidate, = analyze(bars[:-1])["channel_patterns"]
    assert (candidate["kind"], candidate["state"]) == (kind, "candidate")
    finished, = analyze(bars)["channel_patterns"]
    assert finished["state"] == "confirmed"
    assert finished["outcome_close"] == ("97" if mirrored else "83")


def test_channel_replay_reveals_confirmation_only_on_trigger_step(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ALBT_MARKET_DATA", raising=False)
    app = create_app(tmp_path)
    with TestClient(app, base_url="http://127.0.0.1:9058", client=("127.0.0.1", 12345)) as client:
        app.state.market_repository.upsert(wedge_bars() + [channel_bar(17, 35, 28, 30)])
        token = client.get("/api/v1/session").json()["token"]
        auth = {"Authorization": f"Bearer {token}"}
        selection = {"instrument": SYMBOL, "interval": "1m"}
        start = client.post("/api/v1/market/replay", json=selection, headers=auth).json()
        url = f"/api/v1/market/replay/{start['id']}"
        assert client.get(url, params={"step": 16}, headers=auth).json()["channel_patterns"] == []
        before = client.get(url, params={"step": 17}, headers=auth).json()
        after = client.get(url, params={"step": 18}, headers=auth).json()
        assert before["channel_patterns"][0]["outcome_open_ms"] is None
        assert after["channel_patterns"][0]["outcome_available_ms"] == after["clock_ms"]
        live = client.get("/api/v1/market/candles", params=selection | {"include_structure": True}, headers=auth).json()
        assert live["channel_patterns"] == after["channel_patterns"]


def test_signal_bar_quality_mirrors_direction_and_handles_zero_range() -> None:
    bullish = Candle(SYMBOL, 0, "12", "20", "10", "18", "1", MINUTE_MS, True)
    bearish = Candle(SYMBOL, 0, "18", "20", "10", "12", "1", MINUTE_MS, True)
    up = signal_bar_quality(bullish, True)
    down = signal_bar_quality(bearish, False)
    assert up == {**down, "direction": "up"}
    assert up == {
        "rule_version": "signal-bar-v1", "open_ms": 0, "direction": "up",
        "score": 58, "body": 30, "close_position": 24, "rejection_wick": 4,
    }
    assert signal_bar_quality(bullish, False)["body"] == 0
    assert signal_bar_quality(candle(0, 15, 15), True)["score"] == 0


def test_context_score_records_structure_position_and_trigger_distance() -> None:
    score = candidate_context_score("range", "range", True, "21", low="10", high="20", trigger="20")
    assert score == {
        "rule_version": "candidate-context-v1",
        "state": "range",
        "expected_state": "range",
        "score": 94,
        "state_points": 40,
        "position_points": 27,
        "distance_points": 27,
        "low": "10",
        "high": "20",
        "close": "21",
        "trigger_price": "20",
        "distance": "1",
        "position_percent": "110",
    }
    mirrored = candidate_context_score("range", "range", False, "9", low="10", high="20", trigger="10")
    assert mirrored["score"] == score["score"]
    assert mirrored["position_percent"] == "-10"
    reversal = candidate_context_score("uptrend", "reversal", False, "11", low="10", high="20", trigger="10")
    assert (reversal["expected_state"], reversal["score"]) == ("uptrend", 97)



@pytest.mark.parametrize("bearish", [False, True])
def test_strict_rearm_comparison_is_reproducible_and_versioned(tmp_path, bearish):
    def bar(index, high, low):
        return candle(index, 30 - low, 30 - high) if bearish else candle(index, high, low)

    route = "/api/v1/research/entry-rule-comparison"
    code = "L2" if bearish else "H2"
    original = entry_bars(bearish)
    with TestClient(create_app(tmp_path), base_url="http://127.0.0.1:9058", client=("127.0.0.1", 12345)) as client:
        token = client.get("/api/v1/session").json()["token"]
        headers = {"Authorization": f"Bearer {token}"}

        def payload(rows):
            return {"instrument": SYMBOL, "interval": "1m", "clock_ms": rows[-1].observed_ms,
                    "candles": [row.as_dict() for row in rows]}

        shifted = payload(original + [bar(19, 18, 8.5), bar(20, 19, 9)])
        assert client.post(route, json=shifted).status_code == 401
        response = client.post(route, json=shifted, headers=headers)
        assert response.status_code == 200
        assert client.post(route, json=shifted, headers=headers).content == response.content
        report = response.json()
        assert report["baseline"]["rule_version"] == "entry-count-v1"
        assert report["variant"]["rule_version"] == "entry-count-strict-rearm-v1"
        assert [(row["code"], row["open_ms"]) for row in report["removed"]] == [(code, 18 * MINUTE_MS)]
        assert [(row["code"], row["open_ms"]) for row in report["added"]] == [(code, 20 * MINUTE_MS)]
        assert not report["changed"]

        delayed_rearm = payload(original[:18] + [bar(18, 17, 8.5), bar(19, 19, 9)])
        changed = client.post(route, json=delayed_rearm, headers=headers).json()
        assert changed["input_sha256"] != report["input_sha256"]
        assert not changed["added"] and not changed["removed"]
        diff, = changed["changed"]
        assert diff["fields"] == ["rearm_open_ms"]
        assert diff["baseline"]["rearm_open_ms"] == 17 * MINUTE_MS
        assert diff["variant"]["rearm_open_ms"] == 18 * MINUTE_MS

        shifted["candles"][-1]["closed"] = False
        assert client.post(route, json=shifted, headers=headers).status_code == 422



@pytest.mark.parametrize(("bearish", "direction"), [(False, "long"), (True, "short")])
def test_fixed_horizon_backtest_models_availability_and_costs(tmp_path, bearish, direction):
    bars = entry_bars(bearish)
    bars[-1] = replace(bars[-1], observed_ms=21 * MINUTE_MS + 1)
    bars += [candle(index) for index in range(19, 33)]
    route = "/api/v1/research/entry-backtest"

    def payload(rows):
        return {"instrument": SYMBOL, "interval": "1m", "clock_ms": max(row.observed_ms for row in rows),
                "candles": [row.as_dict() for row in rows]}

    with TestClient(create_app(tmp_path), base_url="http://127.0.0.1:9058", client=("127.0.0.1", 12345)) as client:
        request = payload(bars)
        assert client.post(route, json=request).status_code == 401
        auth = {"Authorization": f"Bearer {client.get('/api/v1/session').json()['token']}"}
        result = client.post(route, json=request, headers=auth)
        assert result.status_code == 200
        assert result.content == client.post(route, json=request, headers=auth).content
        report = result.json()
        comparison = client.post("/api/v1/research/entry-rule-comparison", json=request, headers=auth).json()
        assert comparison["input_sha256"] == report["input_sha256"]
        assert comparison["baseline"]["candidate_count"] == report["baseline"]["candidate_count"]
        assert report["variant"]["completed_count"] == 0
        trade, = report["baseline"]["trades"]
        assert trade["direction"] == direction
        assert trade["entry"]["fill_ms"] == 22 * MINUTE_MS
        assert trade["entry"]["notice_ms"] == 23 * MINUTE_MS
        assert trade["exit"]["fill_ms"] == 32 * MINUTE_MS
        assert trade["exit"]["notice_ms"] == 32 * MINUTE_MS
        assert Decimal(trade["fees"]) == Decimal("0.015")
        assert Decimal(trade["slippage_cost"]) == Decimal("0.006")
        assert Decimal(trade["net_pnl"]) == Decimal("-0.021")

        for prefix, reason in [(bars[:22], "no_eligible_entry"), (bars[:31], "incomplete_exit_window"),
                               (bars[:23] + bars[24:], "incomplete_exit_window")]:
            incomplete = client.post(route, json=payload(prefix), headers=auth).json()["baseline"]
            assert incomplete["trades"] == []
            assert incomplete["skipped"][0]["reason"] == reason



def test_period_backtest_excludes_late_observations_before_simulating(tmp_path):
    day = 1440 * MINUTE_MS

    def segment(offset):
        bars = entry_bars() + [candle(index) for index in range(19, 33)]
        return [replace(row, open_ms=row.open_ms + offset, observed_ms=row.observed_ms + offset) for row in bars]

    early = segment(day - 29 * MINUTE_MS)
    later = segment(day + 60 * MINUTE_MS)
    periods = {"research": {"start_ms": 0, "end_exclusive_ms": day},
               "validation": {"start_ms": day, "end_exclusive_ms": day * 2}}
    route = "/api/v1/research/entry-backtest"
    with TestClient(create_app(tmp_path), base_url="http://127.0.0.1:9058", client=("127.0.0.1", 12345)) as client:
        token = client.get("/api/v1/session").json()["token"]
        auth = {"Authorization": f"Bearer {token}"}

        def run(rows, windows):
            return client.post(route, headers=auth, json={
                "instrument": SYMBOL, "interval": "1m", "clock_ms": max(row.observed_ms for row in rows),
                "candles": [row.as_dict() for row in rows], "periods": windows,
            })

        exact = run(early + later, periods)
        assert exact.status_code == 200
        assert exact.json()["periods"]["research"]["baseline"]["trades"][0]["exit"]["notice_ms"] == day
        early[28] = replace(early[28], observed_ms=day + 1)
        response = run(early + later, periods)
        assert response.status_code == 200
        assert response.content == run(early + later, periods).content
        data = response.json()
        assert data["baseline"]["completed_count"] == 2
        research = data["periods"]["research"]["baseline"]
        assert research["completed_count"] == 0
        assert research["skipped"][0]["reason"] == "incomplete_exit_window"
        assert research["net_expectancy"] is None
        validation = data["periods"]["validation"]["baseline"]
        assert validation["completed_count"] == 1
        assert Decimal(validation["net_expectancy"]) == Decimal("-0.021")
        assert validation["net_distribution"]["negative_count"] == 1
        for key, period in data["periods"].items():
            for name in ("baseline", "variant"):
                assert all(periods[key]["start_ms"] <= trade["candidate"]["open_ms"] and
                           trade["exit"]["notice_ms"] <= periods[key]["end_exclusive_ms"]
                           for trade in period[name]["trades"])
        overlap = periods | {"validation": {"start_ms": 0, "end_exclusive_ms": day * 2}}
        assert run(early + later, overlap).status_code == 422



def test_cost_sensitivity_prices_identical_paths_in_both_periods(tmp_path):
    day = 1440 * MINUTE_MS
    first = entry_bars()
    first[17] = candle(17, 18, 8.5)
    first += [candle(index) for index in range(19, 33)]
    later = [replace(row, open_ms=row.open_ms + day, observed_ms=row.observed_ms + day) for row in first]
    periods = {"research": {"start_ms": 0, "end_exclusive_ms": day},
               "validation": {"start_ms": day, "end_exclusive_ms": day * 2}}
    costs = [
        {"fee_bps": "0", "slippage_bps": "0"},
        {"fee_bps": "5", "slippage_bps": "0"},
        {"fee_bps": "0", "slippage_bps": "2"},
        {"fee_bps": "5", "slippage_bps": "2"},
    ]
    request = {"instrument": SYMBOL, "interval": "1m", "clock_ms": later[-1].observed_ms,
               "candles": [row.as_dict() for row in first + later], "periods": periods, "cost_scenarios": costs}
    route = "/api/v1/research/entry-backtest"
    with TestClient(create_app(tmp_path), base_url="http://127.0.0.1:9058", client=("127.0.0.1", 12345)) as client:
        headers = {"Authorization": f"Bearer {client.get('/api/v1/session').json()['token']}"}

        def run(body):
            return client.post(route, json=body, headers=headers)

        response = run(request)
        assert response.status_code == 200
        assert response.content == run(request).content
        report = response.json()
        assert [row["costs"] for row in report["cost_sensitivity"]] == costs
        for period in periods:
            for rule in ("baseline", "variant"):
                default, = report["periods"][period][rule]["trades"]
                for index, scenario in enumerate(report["cost_sensitivity"]):
                    run_result = scenario["periods"][period][rule]
                    trade, = run_result["trades"]
                    assert trade["candidate"] == default["candidate"]
                    for fill in ("entry", "exit"):
                        for key in ("fill_ms", "notice_ms", "reference_price"):
                            assert trade[fill][key] == default[fill][key]
                    assert run_result["skipped"] == report["periods"][period][rule]["skipped"]
                    assert Decimal(run_result["net_expectancy"]) == Decimal(("0", "-0.015", "-0.006", "-0.021")[index])
                    assert run_result["net_distribution"]["negative_count"] == int(index > 0)
        assert run(request | {"periods": None}).status_code == 422
        assert run(request | {"cost_scenarios": costs + [costs[0]]}).status_code == 422
        assert run(request | {"cost_scenarios": [{"fee_bps": "-1", "slippage_bps": "0"}]}).status_code == 422
