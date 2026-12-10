"""Canonical, parity-verified strategy runs.

Every run here corresponds to a frozen versioned candidate and MUST produce the
same numbers as the matching MQ5 virtual execution monitor/backfill and the
reference CSVs in reports/indicator_audits/. Any change to parameters requires a
version bump; it must NOT silently overwrite a frozen profile.

Run profiles encode what was agreed as the single source of truth — the MQ5
VirtualExecutionMonitor/VirtualBackfill inputs for Triple V1.2.2 and the
research-lock for V8 V1.2.

V1.2.3 / V1.3 "Full Stack" adds the conviction-tier filter (Tier B blocked),
tiered dynamic sizing, per-trade compounding, and a 75/25 quarterly
profit-withdrawal money manager. It is implemented in Python only at this stage
(PREDECLARED, not yet parity-verified in MQ5).
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import pandas as pd

from .conviction_filters import classify_tiers
from .data import load_ohlc, load_preflight_m5
from .execution_lab import (
    CostModel,
    ExecutionProfile,
    run_execution_lab,
)
from .indicators import attach_regime_features
from .litefinance_mock import LiteFinanceMockProfile
from .money_management import PeriodicWithdrawalConfig, run_with_money_manager
from .risk import RiskConfig
from .triple_v1_2 import build as build_triple
from .v8_v1_2 import build as build_v8


# ---------------------------------------------------------------------------
# Frozen profiles
# ---------------------------------------------------------------------------

def TRIPLE_V1_2_PROFILE() -> ExecutionProfile:
    """Parity-verified against QF_Triple_SR_V1_2_2_Virtual{Backfill,ExecutionMonitor}.mq5.

    Fixed $16 SL (1600 broker points), $16 runner activation, +1-point lock after activation,
    delayed 5-bar trailing in steps of 4 points triggered every +3 points of
    favourable progress, 72-bar hard time exit, one position, no reverse-on-opposite,
    forced flat at 20:55 UTC (broker 23:55 UTC+3 rollover boundary).
    """
    return ExecutionProfile(
        name="TRIPLE_SR_V1_2_2_SINGLE_VIRTUAL",
        stop_mode="fixed",
        stop_value=16.0,
        target_mode="fixed",
        target_value=16.0,
        partial_fraction=0.0,           # single unit (barbell dropped)
        partial_target_r=0.0,
        breakeven_r=1.0 / 16.0,         # +1-point lock after runner fires
        trail_mode="step",
        trail_delay_bars=5,
        trail_step_trigger=3.0,
        trail_step_size=4.0,
        max_hold_bars=72,
        reverse_mode="ignore",
        rollover_flat_utc_hour=20,
        rollover_flat_utc_minute=55,
    )


def TRIPLE_V1_2_COSTS() -> CostModel:
    """Cost model for the frozen Triple V1.2.2 virtual run.

    Matches InpSpreadPrice=0.35, InpSlippagePrice=0.03,
    InpRoundTurnCommissionPerLot=10.0 from the V1.2.2 VirtualBackfill and
    LiteFinanceMockProfile's swap/rollover parameters.
    """
    return LiteFinanceMockProfile().costs()


def TRIPLE_V1_2_RISK(initial_equity: float = 1000.0) -> RiskConfig:
    """Account form used for the parity-verified runs: $1,000 reference, 1.6% risk.

    This is the "0.01-equivalent" form: at 16-point stop × 100 oz × 0.01 lot the
    dollar risk is $16 = 1.6% of $1,000. Real-shadow runs should use this exact
    profile for comparability.
    """
    return RiskConfig(
        initial_equity=initial_equity,
        risk_pct=0.016,
        max_drawdown_pct=0.15,
        daily_loss_pct=0.03,
        max_lots=2.0,
        contract_size=100.0,
        min_lot=0.01,
        lot_step=0.01,
    )


def V8_V1_2_PROFILE() -> ExecutionProfile:
    """Parity-verified profile used for V8 V1.2 (archived branch)."""
    return ExecutionProfile(
        name="V8_V1_2_SINGLE_VIRTUAL",
        stop_mode="fixed",
        stop_value=16.0,
        target_mode="fixed",
        target_value=16.0,
        partial_fraction=0.0,
        partial_target_r=0.0,
        breakeven_r=1.0 / 16.0,
        trail_mode="step",
        trail_delay_bars=5,
        trail_step_trigger=3.0,
        trail_step_size=4.0,
        max_hold_bars=72,
        reverse_mode="ignore",
        rollover_flat_utc_hour=20,
        rollover_flat_utc_minute=55,
    )


def V8_V1_2_COSTS() -> CostModel:
    return LiteFinanceMockProfile().costs()


def V8_V1_2_RISK(initial_equity: float = 1000.0) -> RiskConfig:
    return RiskConfig(
        initial_equity=initial_equity,
        risk_pct=0.016,
        max_drawdown_pct=0.15,
        daily_loss_pct=0.03,
        max_lots=2.0,
        contract_size=100.0,
        min_lot=0.01,
        lot_step=0.01,
    )


# ---------------------------------------------------------------------------
# V1.3.0-RC1 research profile (HX-004)
# ---------------------------------------------------------------------------
#
# STATUS: RESEARCH CANDIDATE (PROPOSED), not parity-verified against MQ5 yet.
# DO NOT make this the default; the frozen V1.2.2 defaults remain V1.2.2.
#
# HX-004 = HX002 exits (SL12/TP12, lock=1pt, delay=12 bars, trail 3trig/4step,
# max 60 bars) + Kaufman Efficiency Ratio (ER14) entry filter: er14 >= 0.20.
#
# Rationale: see reports/PHASE3_4_SUMMARY_20260811.md.  Walk-forward mean
# WR=54.5% PF=1.77 TPM=45 DD=15.5% (4 folds Sep25–May26).  Real-spread holdout
# (Jul 22–Aug 11): WR=55.6% PF=1.80 mo=23.2% DD=4.4% TPM=40.  Meets the
# 55% WR / 10% monthly / DD<12% gates on holdout.

V1_3_PARAMS = dict(
    stop=12.0, target=12.0, lock=1.0, delay=12,
    trigger=3.0, step=4.0, max_bars=60,
    er_filter=0.20,
)


def TRIPLE_V1_3_RC1_PROFILE() -> ExecutionProfile:
    p = V1_3_PARAMS
    return ExecutionProfile(
        name="TRIPLE_SR_V1_3_0_RC1",
        stop_mode="fixed", stop_value=p["stop"],
        target_mode="fixed", target_value=p["target"],
        partial_fraction=0.0, partial_target_r=0.0,
        breakeven_r=p["lock"] / p["stop"],
        trail_mode="step",
        trail_delay_bars=int(p["delay"]),
        trail_step_trigger=p["trigger"],
        trail_step_size=p["step"],
        max_hold_bars=int(p["max_bars"]),
        reverse_mode="ignore",
        rollover_flat_utc_hour=20,
        rollover_flat_utc_minute=55,
    )


def _apply_er_filter(df: pd.DataFrame, threshold: float) -> pd.DataFrame:
    """Block entries where er14 at the DECISION BAR (the bar BEFORE the entry bar)
    is below threshold.

    Causal alignment:
      - triple_v1_2.build sets exec_signal=1 on ROW i (the entry bar's open) based
        on the CLOSED decision bar j=i-1.
      - MQ5 ER() is computed on the decision bar b=i-1 (VirtualBackfill calls
        ER(r,b,len) with b=i-1; VirtualExecutionMonitor calls ER(r,n-2,len) = last
        closed bar).
      - Therefore we must read er14 at ROW i-1 to decide entry at ROW i. Using
        er14 at row i would leak close[i] (the entry bar's own close, which is
        unknown at entry time).
    Requires attach_regime_features() to have been called BEFORE build_triple so
    the er14 column is copied through.
    """
    out = df.copy()
    if "er14" not in out.columns:
        raise ValueError("er14 column missing; call attach_regime_features(df) first")
    # er14[i-1] decides whether to block the signal that fires at entry row i.
    er_decision = out["er14"].shift(1)
    mask = er_decision < threshold
    out.loc[mask.fillna(True), "exec_signal"] = 0
    return out


# ---------------------------------------------------------------------------
# Data prep helpers
# ---------------------------------------------------------------------------

def _apply_rollover_signal_block(df: pd.DataFrame, hour: int = 20, minute: int = 55) -> pd.DataFrame:
    """A signal eligible exactly at the rollover-flat bar must be suppressed.

    This models the V1.2.2 EA's "SIGNAL_BLOCKED_ROLLOVER" behavior.
    """
    out = df.copy()
    mask = (out.time.dt.hour == hour) & (out.time.dt.minute == minute)
    out.loc[mask, "exec_signal"] = 0
    return out


def _summarize(ledger: pd.DataFrame, df: pd.DataFrame, run_summary: dict) -> dict:
    days = max((df.time.iloc[-1] - df.time.iloc[0]).total_seconds() / 86400.0, 1.0)
    months = days / 30.4375
    r = dict(run_summary)
    r["monthly_net_pct"] = r["return_pct"] / months
    r["tpm"] = r["trades"] / months
    r["signals"] = int((df.exec_signal != 0).sum())
    r["exit_reasons"] = ledger.reason.value_counts().to_dict() if len(ledger) else {}
    return r


# ---------------------------------------------------------------------------
# Public run functions
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class CanonicalResult:
    name: str
    version: str
    ledger: pd.DataFrame
    curve: object          # placeholder (run_execution_lab returns trades+summary; we add equity separately if needed)
    summary: dict
    signals: pd.DataFrame
    data_meta: dict
    profile: ExecutionProfile
    costs: CostModel
    risk: RiskConfig


def run_triple_v1_2(
    df: pd.DataFrame,
    *,
    costs: CostModel | None = None,
    risk: RiskConfig | None = None,
    initial_equity: float = 1000.0,
    server_utc_offset_hours: int = 3,
) -> CanonicalResult:
    """Run the canonical frozen Triple SR V1.2.2 on an already-loaded OHLC frame.

    `df` must contain time/open/high/low/close (UTC or server TZ depending on the
    builder; the triple_v1_2.build function converts server UTC+3 to UTC when
    `server_utc_offset_hours` is passed). No spread column is required; when
    running on real per-bar spread data use `costs_from_real_spread` below or
    construct a CostModel directly.
    """
    risk = risk or TRIPLE_V1_2_RISK(initial_equity)
    costs = costs or TRIPLE_V1_2_COSTS()
    profile = TRIPLE_V1_2_PROFILE()
    signals = build_triple(df, server_utc_offset_hours=server_utc_offset_hours)
    signals = _apply_rollover_signal_block(signals, profile.rollover_flat_utc_hour, profile.rollover_flat_utc_minute)
    ledger, summary = run_execution_lab(signals, profile, costs,
                                        initial_equity=risk.initial_equity,
                                        risk_pct=risk.risk_pct)
    summary = _summarize(ledger, signals, summary)
    return CanonicalResult(
        name="Triple SR",
        version="V1.2.2",
        ledger=ledger,
        curve=None,
        summary=summary,
        signals=signals,
        data_meta={},
        profile=profile,
        costs=costs,
        risk=risk,
    )


def run_v8_v1_2(
    df: pd.DataFrame,
    *,
    costs: CostModel | None = None,
    risk: RiskConfig | None = None,
    initial_equity: float = 1000.0,
    server_utc_offset_hours: int = 3,
) -> CanonicalResult:
    risk = risk or V8_V1_2_RISK(initial_equity)
    costs = costs or V8_V1_2_COSTS()
    profile = V8_V1_2_PROFILE()
    signals = build_v8(df, server_utc_offset_hours=server_utc_offset_hours)
    signals = _apply_rollover_signal_block(signals, profile.rollover_flat_utc_hour, profile.rollover_flat_utc_minute)
    ledger, summary = run_execution_lab(signals, profile, costs,
                                        initial_equity=risk.initial_equity,
                                        risk_pct=risk.risk_pct)
    summary = _summarize(ledger, signals, summary)
    return CanonicalResult(
        name="V8",
        version="V1.2 (archived)",
        ledger=ledger,
        curve=None,
        summary=summary,
        signals=signals,
        data_meta={},
        profile=profile,
        costs=costs,
        risk=risk,
    )


# ---------------------------------------------------------------------------
# File-level convenience
# ---------------------------------------------------------------------------

def run_triple_v1_2_csv(path: str | Path,
                        *,
                        loader: str = "auto",
                        costs: CostModel | None = None,
                        risk: RiskConfig | None = None,
                        initial_equity: float = 1000.0) -> CanonicalResult:
    """Load a CSV (QuantForge GOLD*.txt, XAUUSD_o*.csv, or QF_Preflight PERIOD_M5_Rates)
    and run Triple V1.2.2. `loader='auto'` picks based on columns."""
    path = Path(path)
    if loader == "auto":
        header = open(path, "r", encoding="utf-8-sig", errors="replace").readline().lower()
        if "server_bar_open" in header:
            df, meta = load_preflight_m5(path)
        else:
            df, meta = load_ohlc(path)
    elif loader == "preflight":
        df, meta = load_preflight_m5(path)
    else:
        df, meta = load_ohlc(path)
    result = run_triple_v1_2(df, costs=costs, risk=risk, initial_equity=initial_equity)
    result.data_meta.update(meta)
    return result


# ---------------------------------------------------------------------------
# Real-spread cost model builder
# ---------------------------------------------------------------------------

def costs_with_real_spread(
    df: pd.DataFrame,
    *,
    base: CostModel | None = None,
    spread_multiplier: float = 1.0,
    adverse_slippage_price: float = 0.03,
    commission_round_turn_per_lot: float = 10.0,
) -> CostModel:
    """Build a CostModel that uses per-bar observed spread from a `spread_points`
    (or `spread_price`) column. If neither exists, fall back to the base cost model.

    NOTE: `execution_lab` currently applies a scalar `costs.spread` at every entry.
    To use per-bar spread the caller must still iterate externally OR we plan to
    extend execution_lab with a per-bar spread column (queued). For now we
    record the intent and return the base with the median spread replaced so
    the entry price reflects the real median. This matches the conservative
    "use median observed spread" convention used by the prior V1.2 reference.
    """
    base = base or TRIPLE_V1_2_COSTS()
    sp = None
    if "spread_price" in df.columns:
        sp = pd.to_numeric(df["spread_price"], errors="coerce").median()
    elif "spread_points" in df.columns:
        # 0.01 is the XAUUSD_o point size; LiteFinanceMockProfile.assumed_point_size.
        sp = pd.to_numeric(df["spread_points"], errors="coerce").median() * 0.01
    if sp is None or pd.isna(sp):
        return base
    # entry uses spread/2 as the half-spread in price terms.
    return CostModel(
        spread=float(sp) * spread_multiplier,
        slippage=adverse_slippage_price,
        commission_per_lot=commission_round_turn_per_lot,
        contract_size=base.contract_size,
        point_size=base.point_size,
        tick_size=base.tick_size,
        tick_value_per_lot=base.tick_value_per_lot,
        swap_long_points_per_lot=base.swap_long_points_per_lot,
        swap_short_points_per_lot=base.swap_short_points_per_lot,
        rollover_utc_hour=base.rollover_utc_hour,
        rollover_utc_minute=base.rollover_utc_minute,
        server_utc_offset_hours=base.server_utc_offset_hours,
        triple_swap_server_weekday=base.triple_swap_server_weekday,
    )


def run_triple_v1_2_3_full_monthly(df, **kw):
    """Convenience wrapper: Full Stack with 30-day (monthly) 75/25 WD."""
    mm = TRIPLE_V1_2_3_FULL_MONTHLY_MONEY_MANAGER(kw.pop('initial_equity', 1000.0))
    return run_triple_v1_2_3_fullstack(df, mm_cfg=mm, **kw)


REGISTRY: dict[str, Callable[..., CanonicalResult | FullStackResult]] = {
    "triple": run_triple_v1_2,
    "triple_v1_2": run_triple_v1_2,
    "v8": run_v8_v1_2,
    "v8_v1_2": run_v8_v1_2,
    "triple_v1_2_3_full": lambda df, **kw: run_triple_v1_2_3_fullstack(df, preset="full", **kw),
    "triple_v1_2_3_conservative": lambda df, **kw: run_triple_v1_2_3_fullstack(df, preset="conservative", **kw),
    "triple_v1_2_3_full_monthly": run_triple_v1_2_3_full_monthly,
}


def run_triple_v1_3_rc1(
    df: pd.DataFrame,
    *,
    costs: CostModel | None = None,
    risk: RiskConfig | None = None,
    initial_equity: float = 1000.0,
    server_utc_offset_hours: int = 3,
) -> CanonicalResult:
    """Run Triple V1.3.0-RC1 research candidate on an OHLC frame.

    STATUS: PROPOSED. Not parity-verified against MQ5. Do NOT make this the
    default; V1.2.2 remains the canonical default.

    Adds ER14 efficiency-ratio filter (er14 >= 0.20) to the HX002 exit profile.
    """
    risk = risk or TRIPLE_V1_2_RISK(initial_equity)
    costs = costs or TRIPLE_V1_2_COSTS()
    profile = TRIPLE_V1_3_RC1_PROFILE()
    # Attach causal regime features BEFORE building signals so filter is causal
    df_feat = attach_regime_features(df)
    signals = build_triple(df_feat, server_utc_offset_hours=server_utc_offset_hours)
    signals = _apply_rollover_signal_block(signals, profile.rollover_flat_utc_hour, profile.rollover_flat_utc_minute)
    signals = _apply_er_filter(signals, V1_3_PARAMS["er_filter"])
    ledger, summary = run_execution_lab(signals, profile, costs,
                                        initial_equity=risk.initial_equity,
                                        risk_pct=risk.risk_pct)
    summary = _summarize(ledger, signals, summary)
    return CanonicalResult(
        name="Triple SR",
        version="V1.3.0-RC1 (PROPOSED)",
        ledger=ledger,
        curve=None,
        summary=summary,
        signals=signals,
        data_meta={"er_filter_threshold": V1_3_PARAMS["er_filter"]},
        profile=profile,
        costs=costs,
        risk=risk,
    )


# ---------------------------------------------------------------------------
# V1.2.3 Full Stack — conviction-tier filter + tiered sizing + compounding
#                        + quarterly 75/25 profit withdrawal
# ---------------------------------------------------------------------------
#
# STATUS: PREDECLARED / OFFLINE_TESTED. Python-only at this stage; the MQ5 EA
# has NOT been coded yet and therefore parity (D-008 / D-009) is not yet
# established. Do NOT promote to default until MQ5 parity is demonstrated at
# L1 demo.
#
# Tier multipliers (base risk 1.6%):
#   Tier A (TA + trend_ali + ravand all agree):  2.0x -> 3.2% per trade
#   Tier B (TA + trend_ali agree, ravand OPPOSES): 0.0x -> BLOCKED
#   Tier C (other):                               1.0x -> 1.6% per trade
#
# Money management: compound continuously (lots scale with current equity),
# at end of each 90-day period withdraw 75% of period profit to bank, retain
# 25% in account.  Circuit breaker: halt if balance < $800 (80% of $1,000).

V1_2_3_TIER_MULT_FULL = {1: 2.0, 2: 0.0, 3: 1.0}
V1_2_3_TIER_MULT_CONSERVATIVE = {1: 1.5, 2: 0.0, 3: 0.8}


def TRIPLE_V1_2_3_FULL_MONEY_MANAGER(initial_equity: float = 1000.0) -> PeriodicWithdrawalConfig:
    return PeriodicWithdrawalConfig(
        period_days=90.0,
        wd_fraction=0.75,
        retain_fraction=0.25,
        base_risk_pct=0.016,
        tier_mult=dict(V1_2_3_TIER_MULT_FULL),
        circuit_brake_pct=0.80,
        initial_equity=initial_equity,
    )


def TRIPLE_V1_2_3_CONSERVATIVE_MONEY_MANAGER(initial_equity: float = 1000.0) -> PeriodicWithdrawalConfig:
    return PeriodicWithdrawalConfig(
        period_days=90.0,
        wd_fraction=0.75,
        retain_fraction=0.25,
        base_risk_pct=0.016,
        tier_mult=dict(V1_2_3_TIER_MULT_CONSERVATIVE),
        circuit_brake_pct=0.80,
        initial_equity=initial_equity,
    )


def TRIPLE_V1_2_3_FULL_MONTHLY_MONEY_MANAGER(initial_equity: float = 1000.0) -> PeriodicWithdrawalConfig:
    """Monthly (30-day) variant of Full Stack — for comparison research only."""
    return PeriodicWithdrawalConfig(
        period_days=30.0,
        wd_fraction=0.75,
        retain_fraction=0.25,
        base_risk_pct=0.016,
        tier_mult=dict(V1_2_3_TIER_MULT_FULL),
        circuit_brake_pct=0.80,
        initial_equity=initial_equity,
    )


@dataclass
class FullStackResult:
    name: str
    version: str
    preset: str  # "full" | "conservative"
    ledger: pd.DataFrame
    withdrawals: pd.DataFrame
    equity_curve: pd.DataFrame
    summary: dict
    signals: pd.DataFrame
    profile: ExecutionProfile
    costs: CostModel
    mm_cfg: PeriodicWithdrawalConfig


def run_triple_v1_2_3_fullstack(
    df: pd.DataFrame,
    preset: str = "full",
    *,
    costs: CostModel | None = None,
    profile: ExecutionProfile | None = None,
    initial_equity: float = 1000.0,
    server_utc_offset_hours: int = 3,
    mm_cfg: PeriodicWithdrawalConfig | None = None,
) -> FullStackResult:
    """Run V1.2.3 Full Stack through the project's canonical data path.

    Presets
    -------
    "full"         : A=2.0x/3.2%, Tier-B blocked, C=1.0x/1.6%, quarterly 75/25
    "conservative" : A=1.5x/2.4%, Tier-B blocked, C=0.8x/1.3%, quarterly 75/25

    Entry generation uses the FROZEN V1.2.2 `build_triple` (no indicator
    changes). Conviction tiering is applied as a post-build filter/sizing
    overlay, so the underlying signal stream is identical to V1.2.2 — any
    performance change comes strictly from Tier-B blocking, tiered sizing,
    compounding, and the quarterly withdrawal schedule.
    """
    costs = costs or TRIPLE_V1_2_COSTS()
    profile = profile or TRIPLE_V1_2_PROFILE()
    if mm_cfg is None:
        if preset == "full":
            mm_cfg = TRIPLE_V1_2_3_FULL_MONEY_MANAGER(initial_equity)
        elif preset == "conservative":
            mm_cfg = TRIPLE_V1_2_3_CONSERVATIVE_MONEY_MANAGER(initial_equity)
        else:
            raise ValueError(f"Unknown preset '{preset}'; use 'full' or 'conservative'")

    signals = build_triple(df, server_utc_offset_hours=server_utc_offset_hours)
    signals = _apply_rollover_signal_block(signals, profile.rollover_flat_utc_hour, profile.rollover_flat_utc_minute)
    signals = signals.copy()
    signals['tier'] = classify_tiers(signals, df)

    ledger, wds, eq, summary = run_with_money_manager(signals, profile, costs, mm_cfg, tier_col='tier')
    return FullStackResult(
        name="Triple SR Full Stack",
        version="V1.2.3",
        preset=preset,
        ledger=ledger,
        withdrawals=wds,
        equity_curve=eq,
        summary=summary,
        signals=signals,
        profile=profile,
        costs=costs,
        mm_cfg=mm_cfg,
    )
