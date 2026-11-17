"""Frozen-sample fills for a fixed-horizon second-entry research backtest."""

from bisect import bisect_left
from decimal import Decimal, localcontext

from fastapi import APIRouter, Depends, HTTPException

from .entry_count import PATTERN_VERSION, STRICT_REARM_VERSION, EntryRule
from .market import Candle
from .rule_comparison import FrozenEntrySample, frozen_metadata, frozen_segments, second_entries
from .security import require_session

router = APIRouter(prefix="/api/v1/research", dependencies=[Depends(require_session)])
HOLD_BARS = 10
FEE_BPS = 5
SLIPPAGE_BPS = 2
BASIS_POINTS = Decimal(10_000)
EXECUTION_POLICY = {
    "rule_version": "second-entry-fixed-horizon-v1",
    "entry": "first_later_bar_open_at_or_after_candidate_available_ms",
    "exit": "close_of_tenth_held_bar_in_same_continuous_segment",
    "hold_bars": HOLD_BARS,
    "entry_notice": "entry_bar_observed_ms",
    "exit_notice": "max_entry_notice_and_exit_bar_observed_ms",
    "quantity_base_units": "1",
    "fee_bps_per_fill": FEE_BPS,
    "adverse_slippage_bps_per_fill": SLIPPAGE_BPS,
    "position_handling": "independent_candidate_trades",
    "incomplete_window": "skip_without_recording_fills",
}


def simulate_trade(signal: dict, entry: Candle, exit_bar: Candle) -> dict:
    side = 1 if signal["code"] == "H2" else -1
    raw_entry, raw_exit = Decimal(entry.open), Decimal(exit_bar.close)
    slippage = Decimal(SLIPPAGE_BPS) / BASIS_POINTS
    entry_price = raw_entry * (1 + side * slippage)
    exit_price = raw_exit * (1 - side * slippage)
    fees = (entry_price + exit_price) * FEE_BPS / BASIS_POINTS
    gross = side * (raw_exit - raw_entry)
    execution_pnl = side * (exit_price - entry_price)
    return {
        "candidate": signal,
        "direction": "long" if side == 1 else "short",
        "entry": {
            "fill_ms": entry.open_ms, "notice_ms": entry.observed_ms,
            "reference_price": format(raw_entry, "f"), "fill_price": format(entry_price, "f"),
        },
        "exit": {
            "fill_ms": exit_bar.end_ms, "notice_ms": max(entry.observed_ms, exit_bar.observed_ms),
            "reference_price": format(raw_exit, "f"), "fill_price": format(exit_price, "f"),
        },
        "gross_pnl": format(gross, "f"),
        "slippage_cost": format(gross - execution_pnl, "f"),
        "fees": format(fees, "f"),
        "net_pnl": format(execution_pnl - fees, "f"),
    }


def backtest(segments: list[list[Candle]], version: EntryRule) -> dict:
    trades: list[dict] = []
    skipped: list[dict] = []
    candidates = [(segment, second_entries([segment], version)) for segment in segments]
    with localcontext() as context:
        # Preserve exact decimal price and basis-point arithmetic for the input bounds.
        context.prec = 180
        for segment, signals in candidates:
            opens = [row.open_ms for row in segment]
            for signal in signals.values():
                index = bisect_left(opens, max(signal["available_ms"], signal["open_ms"] + 1))
                end_index = index + HOLD_BARS - 1
                if index == len(segment) or end_index >= len(segment):
                    reason = "no_eligible_entry" if index == len(segment) else "incomplete_exit_window"
                    skipped.append({"candidate": signal, "reason": reason})
                    continue
                trades.append(simulate_trade(signal, segment[index], segment[end_index]))

        totals = {
            key: format(sum((Decimal(row[key]) for row in trades), Decimal(0)), "f")
            for key in ("gross_pnl", "slippage_cost", "fees", "net_pnl")
        }
    return {
        "rule_version": version,
        "candidate_count": len(trades) + len(skipped),
        "completed_count": len(trades),
        "skipped_count": len(skipped),
        "positive_net_count": sum(Decimal(row["net_pnl"]) > 0 for row in trades),
        **totals,
        "trades": trades,
        "skipped": skipped,
    }


@router.post("/entry-backtest")
def compare_backtests(selection: FrozenEntrySample) -> dict:
    try:
        segments = frozen_segments(selection)
    except ValueError as exc:
        raise HTTPException(422, "invalid_request") from exc
    return {
        "schema_version": "research-entry-backtest-v1",
        **frozen_metadata(selection, segments),
        "execution_policy": EXECUTION_POLICY,
        "baseline": backtest(segments, PATTERN_VERSION),
        "variant": backtest(segments, STRICT_REARM_VERSION),
    }
