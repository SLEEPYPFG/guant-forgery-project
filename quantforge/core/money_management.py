"""Compounding + periodic profit-withdrawal money manager.

Used by V1.2.3 / V1.3 Full Stack runs.  Implements the exact rule specified by
the QuantForge stakeholder:

    * Within each period (default 90 days), compound continuously: risk per
      trade is `equity * base_risk_pct * tier_mult[tier]`.
    * At period end:
        - if period P&L > 0: withdraw wd_pct of that profit to bank,
          retain (1 - wd_pct) in working capital.
        - if period P&L <= 0: no withdrawal, loss stays in the account.
    * Next period starts at: prev_start + (1 - wd_pct) * profit (if profit)
      else at the period-end balance.
    * Circuit breaker: halt if balance < circuit_brake_pct * initial_equity.

This is intentionally implemented as a bar-by-bar walker around a signal
frame, so it can be reused from canonical_runs, MQ5-parity validators, and
future live adapters with the same code path.
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import Callable
import numpy as np
import pandas as pd

from .execution_lab import ExecutionProfile, CostModel, _distance, _swap_between


@dataclass
class PeriodicWithdrawalConfig:
    period_days: float = 90.0
    wd_fraction: float = 0.75           # 75% of period profit to bank
    retain_fraction: float = 0.25       # 25% stays in account
    base_risk_pct: float = 0.016        # 1.6% of equity per base-tier trade
    tier_mult: dict = field(default_factory=lambda: {1: 2.0, 2: 0.0, 3: 1.0})
    # tier 2 -> 0.0 means "block Tier B entirely" (V1.2.3 M1 rule)
    circuit_brake_pct: float = 0.80     # halt below 80% of initial
    initial_equity: float = 1000.0
    # --- broker lot quantization (CP-C-021, 2026-08-18) ---
    # Default None preserves the historical continuous-lot behaviour so every
    # previously generated artifact reproduces bit-identically. Set lot_step to
    # the broker step (0.01 for LiteFinance XAUUSD) to model what an account can
    # ACTUALLY trade. lot_round: 'round' | 'floor'. max_lot caps broker size.
    lot_step: float | None = None
    lot_round: str = 'round'
    max_lot: float | None = None


@dataclass
class _Position:
    side: int
    entry: float
    t: pd.Timestamp
    risk: float
    stop: float
    target: float | None
    lots: float
    part: bool = False
    pb: int = 0
    bars: int = 0
    swp: float = 0.0
    rp: float = 0.0
    lsc: pd.Timestamp = None           # last swap check
    ext: float = 0.0                   # extreme favorable excursion
    tier: int = 3


def run_with_money_manager(
    signals: pd.DataFrame,
    profile: ExecutionProfile,
    costs: CostModel,
    mm_cfg: PeriodicWithdrawalConfig,
    tier_col: str = 'tier',
) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Walk `signals` bar-by-bar applying tiered sizing, compounding, and
    periodic withdrawals.

    Returns
    -------
    ledger : DataFrame, one row per closed trade
    wds    : DataFrame, one row per period-end withdrawal event
    summary: dict, aggregate stats
    """
    cash = float(mm_cfg.initial_equity)
    initial = cash
    pos: _Position | None = None
    ledger: list[dict] = []
    wds: list[dict] = []
    eq_rows: list[dict] = []

    rows = list(signals.itertuples())
    has_tier = tier_col in signals.columns
    tier_arr = signals[tier_col].values.astype(np.int8) if has_tier else np.ones(len(rows), dtype=np.int8)
    pf = profile.partial_fraction

    t0 = rows[0].time
    pst = t0                  # period start time
    psb = cash                # period start balance
    p_peak = cash
    p_mdd = 0.0
    pi = 0                    # period index
    total_withdrawn = 0.0
    stopped = False
    stopped_reason = None

    for k, row in enumerate(rows):
        if stopped:
            break
        bt = row.time
        dp = (bt - pst).total_seconds() / 86400.0

        # ---- period boundary ----
        if dp >= mm_cfg.period_days:
            # close open at next bar's open (worst-case liquidity assumption)
            if pos is not None:
                s = pos.side
                ex = row.open - s * (costs.spread / 2 + costs.slippage)
                q = pos.lots * (1 - pf if pos.part else 1)
                p = (ex - pos.entry) * s * q * costs.contract_size - costs.commission_per_lot * q
                cash += p
                tot = pos.rp + p + pos.swp
                ledger.append({'entry_time': pos.t, 'exit_time': bt, 'side': s,
                               'pnl': tot, 'tier': pos.tier, 'bars': pos.bars,
                               'reason': 'period_close', 'period': pi,
                               'lots': pos.lots, 'entry': pos.entry, 'exit': ex, 'stop': pos.stop})
                pos = None
            # compute period P&L and apply WD
            pp_ = cash - psb
            if pp_ > 0:
                w = mm_cfg.wd_fraction * pp_
                r = mm_cfg.retain_fraction * pp_
                cash = psb + r
            else:
                w = 0.0
                r = 0.0
            cb_hit = cash < mm_cfg.circuit_brake_pct * initial
            wds.append({'period': pi, 'time': bt, 'start': psb, 'pre_wd': psb + pp_,
                        'profit': pp_, 'wd': w, 'ret': r, 'next': cash, 'pmdd': p_mdd,
                        'circuit_brake': cb_hit})
            total_withdrawn += w
            pi += 1
            psb = cash
            pst = bt
            p_peak = cash
            p_mdd = 0.0
            if cb_hit:
                stopped = True
                stopped_reason = 'circuit_brake'
                continue

        sig = int(getattr(row, 'exec_signal', 0))

        # ---- manage open position ----
        if pos is not None:
            sw, se, st = _swap_between(pos.lsc, bt, pos.side, pos.lots, costs)
            if sw:
                cash += sw; pos.swp += sw
            pos.bars += 1; pos.lsc = bt
            side = pos.side; stop = pos.stop; tgt = pos.target
            sh = row.low <= stop if side == 1 else row.high >= stop
            th = tgt is not None and (row.high >= tgt if side == 1 else row.low <= tgt)
            ex = None; rsn = None
            ir = (profile.rollover_flat_utc_hour is not None
                  and bt.hour == profile.rollover_flat_utc_hour
                  and bt.minute == profile.rollover_flat_utc_minute)
            if ir:
                ex = row.open - side * (costs.spread / 2 + costs.slippage); rsn = 'rollover_flat'
            if ex is None and sh:
                ex = stop - side * costs.slippage; rsn = 'stop_tie' if th else 'stop'
            elif ex is None and th and not pos.part:
                qa = pos.lots * pf
                p = (tgt - pos.entry) * side * qa * costs.contract_size - costs.commission_per_lot * qa
                cash += p; pos.rp += p; pos.part = True; pos.pb = k
                if profile.breakeven_r is not None:
                    pos.stop = pos.entry + side * profile.breakeven_r * pos.risk
                pos.ext = row.high if side == 1 else row.low
            elif ex is None and pos.part and profile.trail_mode != 'none':
                ext = max(pos.ext, row.high) if side == 1 else min(pos.ext, row.low)
                pos.ext = ext
                if k - pos.pb >= profile.trail_delay_bars:
                    if profile.trail_mode == 'step':
                        prog = (ext - pos.entry) * side
                        steps = max(0, int(prog / profile.trail_step_trigger))
                        rc = pos.entry + side * steps * profile.trail_step_size
                        cand = min(rc, ext - costs.tick_size) if side == 1 else max(rc, ext + costs.tick_size)
                    else:
                        cand = row.close - side * row.atr * profile.trail_atr_mult
                    pos.stop = max(pos.stop, cand) if side == 1 else min(pos.stop, cand)
            if ex is None and pos.bars >= profile.max_hold_bars:
                ex = row.close - side * costs.slippage; rsn = 'time'
            if ex is None and sig == -side and profile.reverse_mode in ('exit_only', 'reverse'):
                ex = row.open - side * (costs.spread / 2 + costs.slippage); rsn = 'opposite'
            if ex is not None:
                q = pos.lots * (1 - pf if pos.part else 1)
                p = (ex - pos.entry) * side * q * costs.contract_size - costs.commission_per_lot * q
                cash += p; tot = pos.rp + p + pos.swp
                ledger.append({'entry_time': pos.t, 'exit_time': bt, 'side': side,
                               'pnl': tot, 'tier': pos.tier, 'bars': pos.bars,
                               'reason': rsn, 'period': pi, 'lots': pos.lots,
                               'entry': pos.entry, 'exit': ex, 'stop': pos.stop})
                pos = None

        # ---- open new position ----
        elif sig and pd.notna(row.atr):
            side = sig; t = int(tier_arr[k])
            mult = mm_cfg.tier_mult.get(t, 0.0)
            if mult > 0:
                dist = _distance(row, side, profile)
                if dist > 0:
                    rd = cash * mm_cfg.base_risk_pct * mult
                    min_lot = 0.01  # LiteFinance XAUUSD
                    lots = max(min_lot, rd / (dist * costs.contract_size))
                    if mm_cfg.lot_step:
                        st = mm_cfg.lot_step
                        q = (math.floor(lots / st) if mm_cfg.lot_round == 'floor'
                             else math.floor(lots / st + 0.5))
                        lots = max(min_lot, q * st)
                        if mm_cfg.max_lot:
                            lots = min(lots, mm_cfg.max_lot)
                        lots = round(lots, 8)
                    entry = row.open + side * (costs.spread / 2 + costs.slippage)
                    tgt = None if profile.target_mode == 'none' else entry + side * (
                        profile.target_value if profile.target_mode == 'fixed' else profile.target_value * dist)
                    pos = _Position(side=side, entry=entry, t=bt, risk=dist,
                                    stop=entry - side * dist, target=tgt, lots=lots,
                                    part=False, bars=0, swp=0.0, rp=0.0, lsc=bt,
                                    pb=0, ext=entry, tier=t)

        # ---- MTM + DD tracking ----
        if pos is None:
            mtm = cash
        else:
            qty = pos.lots * (1 - pf if pos.part else 1)
            mtm = cash + (row.close - pos.entry) * pos.side * qty * costs.contract_size
        p_peak = max(p_peak, mtm)
        if p_peak > 0:
            p_mdd = max(p_mdd, (p_peak - mtm) / p_peak * 100)
        eq_rows.append({'time': bt, 'cash': cash, 'mtm': mtm, 'period': pi})

    # ---- close any open at EOD ----
    if pos is not None:
        row = rows[-1]; bt = row.time
        side = pos.side; ex = row.close - side * costs.slippage
        q = pos.lots * (1 - pf if pos.part else 1)
        p = (ex - pos.entry) * side * q * costs.contract_size - costs.commission_per_lot * q
        cash += p; tot = pos.rp + p + pos.swp
        ledger.append({'entry_time': pos.t, 'exit_time': bt, 'side': side,
                       'pnl': tot, 'tier': pos.tier, 'bars': pos.bars,
                       'reason': 'eod', 'period': pi,
                       'lots': pos.lots, 'entry': pos.entry, 'exit': ex, 'stop': pos.stop})
        mtm = cash
        p_peak = max(p_peak, mtm)
        if p_peak > 0:
            p_mdd = max(p_mdd, (p_peak - mtm) / p_peak * 100)
        eq_rows.append({'time': bt, 'cash': cash, 'mtm': mtm, 'period': pi})

    tr = pd.DataFrame(ledger)
    w = pd.DataFrame(wds)
    eq = pd.DataFrame(eq_rows)

    # ---- aggregate summary ----
    days = (rows[-1].time - t0).total_seconds() / 86400.0
    months = max(days / 30.44, 1e-9)
    if len(tr):
        wn = tr[tr.pnl > 0]; ls = tr[tr.pnl <= 0]
        wr = len(wn) / len(tr) * 100
        pf_ = float(wn.pnl.sum() / abs(ls.pnl.sum())) if len(ls) and ls.pnl.sum() < 0 else float('nan')
        avg_w = float(wn.pnl.mean()) if len(wn) else 0.0
        avg_l = float(ls.pnl.mean()) if len(ls) else 0.0
        et = float(tr.pnl.mean())
        nw = int(len(wn)); nl = int(len(ls))
    else:
        wr = pf_ = avg_w = avg_l = et = 0.0
        nw = nl = 0

    # period-level DD (from period start)
    period_dd = []
    period_ipk = []
    p_starts = [initial] + [float(r['next']) for _, r in w.iterrows()] if len(w) else [initial]
    for pi_ in sorted(eq['period'].unique()):
        sub = eq[eq['period'] == pi_]
        ps = p_starts[pi_] if pi_ < len(p_starts) else p_starts[-1]
        tr_ = sub['mtm'].min()
        period_dd.append((ps - tr_) / ps * 100 if tr_ < ps else 0.0)
        rpk = sub['mtm'].cummax()
        period_ipk.append(float((((rpk - sub['mtm']) / rpk * 100).max())))

    total_profit = total_withdrawn + cash - initial
    summary = {
        'trades': len(tr),
        'wins': nw,
        'losses': nl,
        'win_rate_pct': wr,
        'win_rate': wr / 100.0,
        'profit_factor': pf_,
        'avg_win': avg_w,
        'avg_loss': avg_l,
        'avg_pnl_per_trade': et,
        'final_balance': cash,
        'total_withdrawn': total_withdrawn,
        'total_profit': total_profit,
        'return_pct': total_profit / initial * 100,
        'withdrawal_events': len(w),
        'periods': len(w) + (1 if len(eq) and eq['period'].iloc[-1] == len(w) else 0),
        'worst_realized_dd_pct': max(period_dd) if period_dd else 0.0,
        'worst_intraperiod_mtm_dd_pct': max(period_ipk) if period_ipk else 0.0,
        'max_drawdown_pct': max(period_ipk) if period_ipk else 0.0,
        'trades_per_month': len(tr) / months,
        'avg_monthly_profit': total_profit / months,
        'compounded_monthly_pct': (1 + total_profit / initial) ** (1 / months) - 1 if (1 + total_profit / initial) > 0 else float('nan'),
        'days': days,
        'months': months,
        'circuit_brake_hit': stopped,
        'stopped_reason': stopped_reason,
        'config': {
            'period_days': mm_cfg.period_days,
            'wd_fraction': mm_cfg.wd_fraction,
            'base_risk_pct': mm_cfg.base_risk_pct,
            'tier_mult': dict(mm_cfg.tier_mult),
        },
    }
    return tr, w, eq, summary
