"""Directional candle quality at the time a candidate becomes available."""

from decimal import Decimal, ROUND_HALF_UP

from .market import Candle

RULE_VERSION = "signal-bar-v1"


def signal_bar_quality(bar: Candle, bullish: bool) -> dict:
    opened, high, low, close = map(Decimal, (bar.open, bar.high, bar.low, bar.close))
    width = high - low
    body = max(Decimal(0), close - opened if bullish else opened - close)
    close_position = close - low if bullish else high - close
    rejection_wick = min(opened, close) - low if bullish else high - max(opened, close)

    def points(length: Decimal, weight: int) -> int:
        return int((length * weight / width).quantize(Decimal(1), rounding=ROUND_HALF_UP)) if width else 0

    components = {
        "body": points(body, 50),
        "close_position": points(close_position, 30),
        "rejection_wick": points(rejection_wick, 20),
    }
    return {
        "rule_version": RULE_VERSION,
        "open_ms": bar.open_ms,
        "direction": "up" if bullish else "down",
        "score": sum(components.values()),
        **components,
    }
