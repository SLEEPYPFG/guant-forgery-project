"""POL-10 — Live-executable simulation gate.

A Python/ST number is not a launch forecast unless every action in the sim
can be sent as a real MT5 ticket on the target symbol.

Standing lesson (2026-09): DASH-13 unitA 20% of 0.01 lot = 0.002, illegal.
Python MATCH clipped 0.2 oz anyway (+$9,336). Live Demo cannot; it does
TP1_NO_PARTIAL + SL to BE+$1 + full 0.01 trail (+$10,590 on the same tape).
Reporting the clip book as "what we will make" was a realism bias.

POL-11 (2026-10-30): a rule that only erases losers in a named window
(e.g. HTF no-buy on Oct 16–30) is bias. See BIAS_PROTOCOL.md / core/bias.py.

Usage:
    from core.live_realism import BrokerLimits, evaluate_spec, print_banner
    lim = BrokerLimits.litefinance_xauusd_o()
    v = evaluate_spec(lim, lots=0.01, partial_pct=0.20, seats=1, broker_tp=False)
    if v.verdict != "APPROVED":
        ...  # do not quote this arm as a live expectation
"""
from __future__ import annotations
from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class BrokerLimits:
    symbol: str
    digits: int
    point: float
    volume_min: float
    volume_step: float
    volume_max: float
    stops_level_points: int
    freeze_level_points: int
    spread_points_typical: int
    commission_rt_per_lot: float  # $ per 1.00 lot round-turn
    filling: str  # IOC | FOK | RETURN
    hedge: bool
    contract_oz_per_lot: float

    @staticmethod
    def litefinance_xauusd_o() -> "BrokerLimits":
        return BrokerLimits(
            symbol="XAUUSD_o",
            digits=2,
            point=0.01,
            volume_min=0.01,
            volume_step=0.01,
            volume_max=50.0,
            stops_level_points=0,
            freeze_level_points=0,
            spread_points_typical=20,  # $0.20 / 0.01 lot typical; file median was 8
            commission_rt_per_lot=10.0,  # $0.10 per 0.01 RT if charged
            filling="IOC",
            hedge=True,
            contract_oz_per_lot=100.0,
        )

    def legal_volume(self, lots: float) -> bool:
        if lots < self.volume_min - 1e-12:
            return False
        if lots > self.volume_max + 1e-12:
            return False
        steps = round(lots / self.volume_step)
        return abs(steps * self.volume_step - lots) < 1e-9

    def legal_partial(self, position_lots: float, pct: float) -> tuple[bool, float]:
        """Return (ok, clip_lots). pct in 0..1."""
        clip = round(position_lots * pct / self.volume_step) * self.volume_step
        clip = round(clip, 8)
        if clip < self.volume_min - 1e-12:
            return False, clip
        remain = round(position_lots - clip, 8)
        if remain > 1e-12 and remain < self.volume_min - 1e-12:
            return False, clip
        return self.legal_volume(clip), clip

    def spread_usd(self, lots: float) -> float:
        return self.spread_points_typical * self.point * lots * self.contract_oz_per_lot

    def commission_usd_rt(self, lots: float) -> float:
        return self.commission_rt_per_lot * lots

    def round_turn_usd(self, lots: float) -> float:
        return self.spread_usd(lots) + self.commission_usd_rt(lots)


@dataclass
class RealismVerdict:
    verdict: str  # APPROVED | REJECTED | CAUTION
    reasons: list
    live_equivalent: str
    extra_rt_cost_usd: float
    spec: dict

    def to_dict(self):
        return asdict(self)


def evaluate_spec(
    lim: BrokerLimits,
    *,
    lots: float,
    partial_pct: float | None = None,
    extra_tickets_per_signal: int = 0,
    seats: int = 1,
    broker_tp: bool = False,
    fill: str = "next_open",  # next_open | signal_close | bar_extreme
    through_market_sl: str = "flatten",  # flatten | retry | ignore
    forming_bar_in_signal: bool = False,
    zero_cost: bool = False,
) -> RealismVerdict:
    reasons = []
    verdict = "APPROVED"

    def reject(msg):
        nonlocal verdict
        reasons.append("REJECT: " + msg)
        verdict = "REJECTED"

    def caution(msg):
        nonlocal verdict
        reasons.append("CAUTION: " + msg)
        if verdict == "APPROVED":
            verdict = "CAUTION"

    if not lim.legal_volume(lots):
        reject(f"lots={lots} illegal (min {lim.volume_min} step {lim.volume_step})")

    live_eq = "full-size trail / no partial"
    if partial_pct is not None and partial_pct > 0:
        ok, clip = lim.legal_partial(lots, partial_pct)
        if not ok:
            reject(
                f"partial {partial_pct*100:.0f}% of {lots} = {clip} lot "
                f"< min {lim.volume_min}. Live cannot clip. Sim must use TP1_NO_PARTIAL "
                f"(SL to BE, full {lots} trails) or this number is not a launch forecast."
            )
            live_eq = f"TP1_NO_PARTIAL; full {lots} trails from BE"
        else:
            live_eq = f"partial {clip} lot then trail remainder"

    if extra_tickets_per_signal > 0:
        extra = extra_tickets_per_signal * lim.round_turn_usd(lots)
        caution(
            f"{extra_tickets_per_signal} extra ticket(s)/signal. "
            f"Cost ≈ ${extra:.2f} per event at typical spread+commission. "
            f"Must be subtracted; cannot be compared raw to one-seat FILE."
        )
    else:
        extra = 0.0

    if seats != 1:
        caution(f"seats={seats}. Floor SKUs are one seat. Hedge account does not authorize two magics on one idea.")

    if broker_tp:
        caution("broker TP on the ticket. D13 FINAL must keep TP=0 (trail). A2 TP=0.")

    if fill == "bar_extreme":
        reject("fill at bar low/high unknown until close (SP2L-author cheat). Live is Bid/Ask now.")
    if fill == "signal_close":
        caution("fill at signal close. Live is next Deal at Bid/Ask. Prefer next_open ± half-spread.")

    if through_market_sl == "ignore":
        reject("SL through the quote ignored. Live = invalid stops. Must flatten TRAIL or skip modify.")
    if through_market_sl == "retry":
        caution("retry invalid stops. Live spam; use flatten-through-market.")

    if forming_bar_in_signal:
        reject("signal uses forming bar. Live must use last closed only.")

    if zero_cost:
        reject("zero spread/commission. Quote 2×-cost as well (acceptance already requires it).")

    if not reasons:
        reasons.append("OK — every action is a legal MT5 ticket on this symbol.")

    return RealismVerdict(
        verdict=verdict,
        reasons=reasons,
        live_equivalent=live_eq,
        extra_rt_cost_usd=extra,
        spec=dict(lots=lots, partial_pct=partial_pct, extra_tickets=extra_tickets_per_signal,
                  seats=seats, broker_tp=broker_tp, fill=fill),
    )


def print_banner(v: RealismVerdict, lim: BrokerLimits) -> None:
    print("---- LIVE_REALISM ----")
    print(f"  symbol={lim.symbol} minLot={lim.volume_min} step={lim.volume_step} "
          f"spread~{lim.spread_points_typical}pt comm=${lim.commission_rt_per_lot}/lot RT")
    print(f"  verdict={v.verdict}  live_equivalent={v.live_equivalent}")
    for r in v.reasons:
        print("  ", r)
    print("--------------------")


if __name__ == "__main__":
    lim = BrokerLimits.litefinance_xauusd_o()
    cases = [
        ("D13 0.01 clip 20%  — ILLEGAL",
         dict(lots=0.01, partial_pct=0.20, extra_tickets_per_signal=0, broker_tp=False, fill="next_open")),
        ("D13 0.01 TP1_NO_PARTIAL live  — LEGAL",
         dict(lots=0.01, partial_pct=None, extra_tickets_per_signal=0, broker_tp=False, fill="next_open")),
        ("D13 0.05 clip 20%  — LEGAL lot",
         dict(lots=0.05, partial_pct=0.20, extra_tickets_per_signal=0, broker_tp=False, fill="next_open")),
        ("close+reopen 1oz extra ticket",
         dict(lots=0.01, partial_pct=None, extra_tickets_per_signal=1, broker_tp=False, fill="next_open")),
        ("SP2L fill at bar extreme",
         dict(lots=0.01, fill="bar_extreme")),
    ]
    for name, kw in cases:
        v = evaluate_spec(lim, **kw)
        print(f"\n{name}: {v.verdict}")
        for r in v.reasons:
            print("  ", r)
