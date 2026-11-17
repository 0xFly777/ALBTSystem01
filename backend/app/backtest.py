"""Frozen-sample fills for a fixed-horizon second-entry research backtest."""

from bisect import bisect_left
from decimal import Decimal, localcontext

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .entry_count import PATTERN_VERSION, STRICT_REARM_VERSION, EntryRule
from .market import Candle
from .rule_comparison import (
    FrozenEntrySample, Timestamp, frozen_metadata, frozen_segments, second_entries, split_segments,
)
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


DAY_MS = 86_400_000
PERIOD_POLICY = {
    "timezone": "UTC",
    "candidate_time": "open_ms",
    "warmup": "earlier_frozen_bars_allowed",
    "cutoff": "candle_end_and_observation_at_or_before_period_end",
    "net_expectancy": "mean_net_pnl_per_completed_trade",
}


class PeriodBounds(BaseModel):
    model_config = ConfigDict(extra="forbid")
    start_ms: Timestamp
    end_exclusive_ms: Timestamp

    @model_validator(mode="after")
    def validate_bounds(self):
        if self.start_ms >= self.end_exclusive_ms or self.start_ms % DAY_MS or self.end_exclusive_ms % DAY_MS:
            raise ValueError("Periods must contain whole UTC days")
        return self


class BacktestPeriods(BaseModel):
    model_config = ConfigDict(extra="forbid")
    research: PeriodBounds
    validation: PeriodBounds

    @model_validator(mode="after")
    def validate_order(self):
        if self.research.end_exclusive_ms > self.validation.start_ms:
            raise ValueError("Research must precede validation")
        return self


class CostScenario(BaseModel):
    model_config = ConfigDict(extra="forbid")
    fee_bps: Decimal = Field(ge=0, lt=10_000, decimal_places=2, allow_inf_nan=False)
    slippage_bps: Decimal = Field(ge=0, lt=10_000, decimal_places=2, allow_inf_nan=False)


DEFAULT_COSTS = CostScenario(fee_bps=FEE_BPS, slippage_bps=SLIPPAGE_BPS)


class EntryBacktestInput(FrozenEntrySample):
    periods: BacktestPeriods | None = None
    cost_scenarios: list[CostScenario] = Field(default_factory=list, max_length=6)

    @model_validator(mode="after")
    def validate_scenarios(self):
        if self.cost_scenarios and self.periods is None:
            raise ValueError("Cost sensitivity requires both periods")
        if len({(row.fee_bps, row.slippage_bps) for row in self.cost_scenarios}) != len(self.cost_scenarios):
            raise ValueError("Cost scenarios must be distinct")
        return self


def simulate_trade(signal: dict, entry: Candle, exit_bar: Candle, costs: CostScenario) -> dict:
    side = 1 if signal["code"] == "H2" else -1
    raw_entry, raw_exit = Decimal(entry.open), Decimal(exit_bar.close)
    slippage = costs.slippage_bps / BASIS_POINTS
    entry_price = raw_entry * (1 + side * slippage)
    exit_price = raw_exit * (1 - side * slippage)
    fees = (entry_price + exit_price) * costs.fee_bps / BASIS_POINTS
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


TradePaths = tuple[list[tuple[dict, Candle, Candle]], list[dict]]
RULES: dict[str, EntryRule] = {"baseline": PATTERN_VERSION, "variant": STRICT_REARM_VERSION}


def plan_backtest(segments: list[list[Candle]], version: EntryRule, *, candidate_start_ms: int = 0) -> TradePaths:
    planned: list[tuple[dict, Candle, Candle]] = []
    skipped: list[dict] = []
    for segment in segments:
        opens = [row.open_ms for row in segment]
        for signal in second_entries([segment], version).values():
            if signal["open_ms"] < candidate_start_ms:
                continue
            index = bisect_left(opens, max(signal["available_ms"], signal["open_ms"] + 1))
            end_index = index + HOLD_BARS - 1
            if index == len(segment) or end_index >= len(segment):
                reason = "no_eligible_entry" if index == len(segment) else "incomplete_exit_window"
                skipped.append({"candidate": signal, "reason": reason})
                continue
            planned.append((signal, segment[index], segment[end_index]))
    return planned, skipped


def price_backtest(paths: TradePaths, version: EntryRule, costs: CostScenario) -> dict:
    planned, skipped = paths
    with localcontext() as context:
        # Preserve exact decimal price and basis-point arithmetic for the input bounds.
        context.prec = 180
        trades = [simulate_trade(signal, entry, exit_bar, costs) for signal, entry, exit_bar in planned]
        totals = {
            key: format(sum((Decimal(row[key]) for row in trades), Decimal(0)), "f")
            for key in ("gross_pnl", "slippage_cost", "fees", "net_pnl")
        }
        net_values = [Decimal(row["net_pnl"]) for row in trades]
        positive = [value for value in net_values if value > 0]
        negative = [value for value in net_values if value < 0]
        expectancy = format(sum(net_values, Decimal(0)) / len(net_values), "f") if net_values else None
        net_distribution = {
            "positive_count": len(positive),
            "zero_count": len(net_values) - len(positive) - len(negative),
            "negative_count": len(negative),
            "positive_sum": format(sum(positive, Decimal(0)), "f"),
            "negative_sum": format(sum(negative, Decimal(0)), "f"),
        }
    return {
        "rule_version": version,
        "candidate_count": len(trades) + len(skipped),
        "completed_count": len(trades),
        "skipped_count": len(skipped),
        "positive_net_count": len(positive),
        "net_expectancy": expectancy,
        "net_distribution": net_distribution,
        **totals,
        "trades": trades,
        "skipped": skipped,
    }


def plan_period(segments: list[list[Candle]], bounds: PeriodBounds) -> dict[str, TradePaths]:
    eligible = split_segments(
        row for segment in segments for row in segment
        if row.end_ms <= bounds.end_exclusive_ms and row.observed_ms <= bounds.end_exclusive_ms
    )
    return {key: plan_backtest(eligible, version, candidate_start_ms=bounds.start_ms) for key, version in RULES.items()}


def price_periods(plans: dict[str, dict[str, TradePaths]], dates: BacktestPeriods, costs: CostScenario) -> dict:
    return {
        period: {
            **getattr(dates, period).model_dump(),
            **{key: price_backtest(path, RULES[key], costs) for key, path in paths.items()},
        }
        for period, paths in plans.items()
    }


@router.post("/entry-backtest")
def compare_backtests(selection: EntryBacktestInput) -> dict:
    try:
        segments = frozen_segments(selection)
    except ValueError as exc:
        raise HTTPException(422, "invalid_request") from exc
    dates = selection.periods
    plans = {
        "research": plan_period(segments, dates.research),
        "validation": plan_period(segments, dates.validation),
    } if dates else {}
    scenarios = [
        {
            "costs": costs.model_dump(mode="json"),
            "periods": price_periods(plans, dates, costs),
        }
        for costs in selection.cost_scenarios
    ] if dates else []
    return {
        "schema_version": "research-entry-backtest-v1",
        **frozen_metadata(selection, segments),
        "execution_policy": EXECUTION_POLICY,
        "period_policy": PERIOD_POLICY if dates else None,
        "periods": price_periods(plans, dates, DEFAULT_COSTS) if dates else None,
        "cost_sensitivity": scenarios,
        **{key: price_backtest(plan_backtest(segments, version), version, DEFAULT_COSTS) for key, version in RULES.items()},
    }
