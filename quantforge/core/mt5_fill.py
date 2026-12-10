"""MT5 / LiteFinance fill+stop kernel. Used by EVERY sim (D13, A2, SP2L, PaperBroker).

What the broker can send:
  - lots: min 0.01, step 0.01
  - BUY SL < Bid - stops_gap; SELL SL > Ask + stops_gap
  - fill at Bid/Ask (next open ± half spread), never bar extreme
  - if wanted SL is through the quote: flatten at Bid/Ask (Mode 1 trail)
    or SKIP the modify (Mode 2 press parked stop)
  - no 20% of 0.01 (illegal 0.002)
  - no FILE exit at a stop price inside the bar

FILE/ghost (exit at trailSL mid-bar) is opt-in and must be labelled NOT LIVE.
"""
from __future__ import annotations

from dataclasses import dataclass

from .live_realism import BrokerLimits


@dataclass(frozen=True)
class FillResult:
    px: float
    bid: float
    ask: float
    spread: float


def legal_lots(lim: BrokerLimits, lots: float) -> float:
    if lots <= 0:
        return 0.0
    q = round(lots / lim.volume_step) * lim.volume_step
    q = max(lim.volume_min, min(lim.volume_max, q))
    return round(q, 8)


def quotes(close: float, spread: float) -> tuple[float, float]:
    """Bid = close, Ask = close + spread (M5 close as Bid proxy)."""
    return close, close + spread


def fill_entry(side: int, open_px: float, spread: float, slip: float) -> FillResult:
    """Buy at Ask+slip, sell at Bid-slip. Next-bar open as Bid proxy."""
    bid, ask = open_px, open_px + spread
    if side == 1:
        px = ask + slip
    else:
        px = bid - slip
    return FillResult(px=px, bid=bid, ask=ask, spread=spread)


def stops_gap_price(lim: BrokerLimits) -> float:
    pts = max(lim.stops_level_points, lim.freeze_level_points, 1)
    return pts * lim.point


def legal_stop(side: int, fill_px: float, bid: float, ask: float, dist: float,
               lim: BrokerLimits) -> float:
    """Park SL `dist` from fill, clamped to the legal side of the quote."""
    gap = stops_gap_price(lim)
    want = fill_px - side * dist
    if side == 1:
        maxsl = bid - gap
        if want > maxsl:
            want = maxsl
    else:
        minsl = ask + gap
        if want < minsl:
            want = minsl
    return want


def sl_through(side: int, sl: float, bid: float, ask: float, lim: BrokerLimits) -> bool:
    gap = stops_gap_price(lim)
    if side == 1:
        return sl >= bid - gap
    return sl <= ask + gap


def trail_action(side: int, want_sl: float, parked_sl: float,
                 bid: float, ask: float, close: float, lim: BrokerLimits,
                 *, press: bool) -> tuple[str, float]:
    """Return (action, px).
    keep  — leave parked_sl
    move  — new SL = want_sl
    flatten — close at close (Mode 1 through-market)
    """
    if sl_through(side, want_sl, bid, ask, lim):
        if press:
            return "keep", parked_sl
        return "flatten", close
    return "move", want_sl


def hit_hard_sl(side: int, sl: float, high: float, low: float) -> bool:
    if side == 1:
        return low <= sl
    return high >= sl


def illegal_partial(lim: BrokerLimits, lots: float, pct: float) -> bool:
    ok, _ = lim.legal_partial(lots, pct)
    return not ok
