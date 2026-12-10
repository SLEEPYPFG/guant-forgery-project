"""Canonical stress-test grid for QuantForge strategies.

Tests a strategy under a standardized matrix of adverse friction scenarios and
produces percentile-aware results. This is part of the project's
analysis-and-improvement protocol (Charter §A hypothesis lifecycle), not a
one-off research script.

Standard scenarios (hardest rules = worst realistic conditions):
  - BASE:     spread $0.30, slippage $0.10  (normal London/NY)
  - SPREAD+:  spread $0.50, slippage $0.10  (pre-news/wide)
  - SLIP+:    spread $0.30, slippage $0.30  (fast market/NFP)
  - WORST:    spread $0.65, slippage $0.30  (combined shock)
  - (Optional) COMM+: spread $0.30, slip $0.10, commission $15/RT lot

Gate definitions (per user):
  - Fixed-lot gate: >= 10%/month simple return on BASE; DD <= 20% in WORST.
  - Compounded gate: >= $100/month on $1k; realized DD vs Q-start <= 20%.

Usage:
    from core.stress_test import run_stress_grid, STANDARD_SCENARIOS
    results = run_stress_grid(signal_builder, configs)
"""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from typing import Callable
import copy
import numpy as np
import pandas as pd

from .execution_lab import CostModel, ExecutionProfile, run_execution_lab
from .money_management import PeriodicWithdrawalConfig, run_with_money_manager
from .litefinance_mock import LiteFinanceMockProfile
from .percentile_report import trade_percentile_report


@dataclass
class Scenario:
    name: str
    spread: float
    slippage: float
    commission_per_lot: float = 10.0


@dataclass
class StrategyConfig:
    name: str
    tier_mult: dict | None = None  # None = no tiering/filter (vanilla); dict = tiered sizing + B-block
    compound: bool = False
    period_days: int | None = None  # None = no WD; integer = periodic WD period
    wd_fraction: float = 0.75
    retain_fraction: float = 0.25
    base_risk_pct: float = 0.016
    initial_equity: float = 1000.0
    circuit_brake_pct: float = 0.80


STANDARD_SCENARIOS: list[Scenario] = [
    Scenario("BASE (normal)",       0.30, 0.10),
    Scenario("SPREAD+ ($0.50)",     0.50, 0.10),
    Scenario("SLIP+ (3x slippage)", 0.30, 0.30),
    Scenario("WORST ($0.65 + 3x)",  0.65, 0.30),
]


def make_costs(scenario: Scenario) -> CostModel:
    """Build a CostModel from a Scenario, inheriting swap/contract/point config from the frozen base."""
    base = LiteFinanceMockProfile().costs()
    return CostModel(
        spread=scenario.spread,
        slippage=scenario.slippage,
        commission_per_lot=scenario.commission_per_lot,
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


def _run_fixed(signals: pd.DataFrame, profile: ExecutionProfile, costs: CostModel,
               cfg: StrategyConfig) -> dict:
    """Run fixed-lot test (no compounding, no WD). Optionally apply Tier-B block and tiered sizing from FIXED initial equity."""
    if cfg.tier_mult is None:
        # pure vanilla — run_execution_lab uses FIXED lots sized off initial equity (no compounding)
        ledger, s = run_execution_lab(
            signals, profile, costs,
            initial_equity=cfg.initial_equity, risk_pct=cfg.base_risk_pct)
        ledger = ledger.copy()
        ledger['equity_at_entry'] = cfg.initial_equity
        t0 = signals['time'].iloc[0]; t1 = signals['time'].iloc[-1]
        months = (t1 - t0).total_seconds() / 86400 / 30.44
        final_eq = cfg.initial_equity * (1 + s['return_pct'] / 100)
        total_profit = final_eq - cfg.initial_equity
        w = ledger[ledger.pnl > 0]; l = ledger[ledger.pnl <= 0]
        wr = len(w) / len(ledger) * 100 if len(ledger) else 0
        pf = float(w.pnl.sum() / abs(l.pnl.sum())) if len(l) and l.pnl.sum() < 0 else float('nan')
        # normalize ledger to include 'tier' column (vanilla = all tier-3 base)
        if 'tier' not in ledger.columns:
            ledger['tier'] = 3
        summary = {
            'trades': s['trades'],
            'return_pct': s['return_pct'],
            'max_drawdown_pct': s['max_drawdown_pct'],
            'win_rate': wr,
            'profit_factor': pf,
            'total_profit': total_profit,
            'final_equity': final_eq,
            'total_withdrawn': 0.0,
            'trades_per_month': s['trades'] / months if months else 0,
            'avg_pnl_per_trade': float(ledger.pnl.mean()) if len(ledger) else 0,
            'avg_win': float(w.pnl.mean()) if len(w) else 0,
            'avg_loss': float(l.pnl.mean()) if len(l) else 0,
            'monthly_profit': total_profit / months if months else 0,
            'monthly_pct': s['return_pct'] / months if months else 0,
            'months': months,
            'compounded_monthly_pct': ((final_eq / cfg.initial_equity) ** (1 / months) - 1) * 100 if final_eq > 0 and months else 0,
        }
        return {'ledger': ledger, 'summary': summary}
    else:
        return _run_fixed_tiered(signals, profile, costs, cfg)


def _run_fixed_tiered(signals: pd.DataFrame, profile: ExecutionProfile, costs: CostModel,
                      cfg: StrategyConfig) -> dict:
    """Fixed balance, but with tiered sizing (lots sized off INITIAL equity, not current)."""
    from core.execution_lab import _distance, _swap_between
    equity = float(cfg.initial_equity); initial = equity
    pos = None; ledger = []
    rows = list(signals.itertuples())
    ta = signals['tier'].values.astype(np.int8) if 'tier' in signals.columns else np.ones(len(rows), dtype=np.int8)
    pf = profile.partial_fraction
    peak = equity; maxdd = 0.0
    for k, row in enumerate(rows):
        sig = int(getattr(row, 'exec_signal', 0))
        if pos is not None:
            sw, _, _ = _swap_between(pos['lsc'], row.time, pos['side'], pos['lots'], costs)
            if sw: equity += sw; pos['swp'] += sw
            pos['bars'] += 1; pos['lsc'] = row.time
            side = pos['side']; stop = pos['stop']; tgt = pos['target']
            sh = row.low <= stop if side == 1 else row.high >= stop
            th = tgt is not None and (row.high >= tgt if side == 1 else row.low <= tgt)
            ex = None; rsn = None
            ir = (profile.rollover_flat_utc_hour is not None and
                  row.time.hour == profile.rollover_flat_utc_hour and
                  row.time.minute == profile.rollover_flat_utc_minute)
            if ir: ex = row.open - side*(costs.spread/2+costs.slippage); rsn = 'rollover_flat'
            if ex is None and sh:
                ex = stop - side*costs.slippage; rsn = 'stop_tie' if th else 'stop'
            elif ex is None and th and not pos.get('part'):
                qa = pos['lots']*pf
                p = (tgt-pos['entry'])*side*qa*costs.contract_size - costs.commission_per_lot*qa
                equity += p; pos['rp'] += p; pos['part'] = True; pos['pb'] = k
                if profile.breakeven_r is not None:
                    pos['stop'] = pos['entry'] + side*profile.breakeven_r*pos['risk']
                pos['ext'] = row.high if side == 1 else row.low
            elif ex is None and pos.get('part') and profile.trail_mode != 'none':
                ext = max(pos['ext'], row.high) if side == 1 else min(pos['ext'], row.low)
                pos['ext'] = ext
                if k - pos['pb'] >= profile.trail_delay_bars:
                    if profile.trail_mode == 'step':
                        prog = (ext-pos['entry'])*side
                        steps = max(0, int(prog/profile.trail_step_trigger))
                        rc = pos['entry'] + side*steps*profile.trail_step_size
                        cand = min(rc, ext-costs.tick_size) if side == 1 else max(rc, ext+costs.tick_size)
                    else: cand = row.close - side*row.atr*profile.trail_atr_mult
                    pos['stop'] = max(pos['stop'], cand) if side == 1 else min(pos['stop'], cand)
            if ex is None and pos['bars'] >= profile.max_hold_bars:
                ex = row.close - side*costs.slippage; rsn = 'time'
            if ex is None and sig == -side and profile.reverse_mode in ('exit_only', 'reverse'):
                ex = row.open - side*(costs.spread/2+costs.slippage); rsn = 'opposite'
            if ex is not None:
                q = pos['lots']*(1-pf if pos.get('part') else 1)
                p = (ex-pos['entry'])*side*q*costs.contract_size - costs.commission_per_lot*q
                equity += p; tot = pos.get('rp',0)+p+pos.get('swp',0)
                ledger.append({'entry_time': pos['t'], 'exit_time': row.time, 'side': side,
                               'pnl': tot, 'tier': pos['tier'], 'bars': pos['bars'], 'reason': rsn,
                               'equity_at_entry': pos['equity_at_entry']})
                pos = None
        elif sig and pd.notna(row.atr):
            side = sig; t = int(ta[k])
            mult = cfg.tier_mult.get(t if t != 0 else 3, 1.0)
            if mult > 0:
                dist = _distance(row, side, profile)
                # KEY for fixed: size from INITIAL, not current equity
                rd = initial * cfg.base_risk_pct * mult
                lots = max(0.01, rd/(dist*costs.contract_size))
                entry = row.open + side*(costs.spread/2+costs.slippage)
                tgt = None if profile.target_mode == 'none' else entry + side*(
                    profile.target_value if profile.target_mode == 'fixed' else profile.target_value*dist)
                pos = {'side': side, 'entry': entry, 't': row.time, 'risk': dist,
                       'stop': entry-side*dist, 'target': tgt, 'lots': lots, 'part': False,
                       'bars': 0, 'swp': 0.0, 'rp': 0.0, 'lsc': row.time, 'pb': 0,
                       'ext': entry, 'tier': t if t != 0 else 3, 'equity_at_entry': initial}
        peak = max(peak, equity)
        maxdd = max(maxdd, (peak-equity)/peak*100 if peak else 0)
    if pos is not None:
        row = rows[-1]; side = pos['side']; ex = row.close - side*costs.slippage
        q = pos['lots']*(1-pf if pos.get('part') else 1)
        p = (ex-pos['entry'])*side*q*costs.contract_size - costs.commission_per_lot*q
        equity += p; tot = pos.get('rp',0)+p+pos.get('swp',0)
        ledger.append({'entry_time': pos['t'], 'exit_time': row.time, 'side': side,
                       'pnl': tot, 'tier': pos['tier'], 'bars': pos['bars'], 'reason': 'eod',
                       'equity_at_entry': pos['equity_at_entry']})
    tr = pd.DataFrame(ledger)
    months = (rows[-1].time - rows[0].time).total_seconds()/86400/30.44
    if len(tr):
        w = tr[tr.pnl > 0]; l = tr[tr.pnl <= 0]
        pf_ = float(w.pnl.sum()/abs(l.pnl.sum())) if len(l) and l.pnl.sum() < 0 else float('nan')
        summary = {
            'trades': len(tr),
            'return_pct': (equity/initial-1)*100,
            'max_drawdown_pct': maxdd,
            'win_rate': len(w)/len(tr)*100 if len(tr) else 0,
            'profit_factor': pf_,
            'total_profit': equity - initial,
            'final_equity': equity,
            'total_withdrawn': 0.0,
            'trades_per_month': len(tr)/months,
            'avg_pnl_per_trade': float(tr.pnl.mean()),
            'avg_win': float(w.pnl.mean()) if len(w) else 0,
            'avg_loss': float(l.pnl.mean()) if len(l) else 0,
            'monthly_profit': (equity-initial)/months,
            'monthly_pct': ((equity/initial-1)*100)/months,
            'months': months,
            'compounded_monthly_pct': ((equity/initial)**(1/months)-1)*100 if equity>0 else 0,
        }
    else:
        summary = {'trades': 0, 'win_rate': 0, 'total_profit': 0, 'monthly_profit': 0, 'monthly_pct': 0, 'avg_monthly_profit': 0}
    return {'ledger': tr, 'summary': summary}


def _run_compound(signals: pd.DataFrame, profile: ExecutionProfile, costs: CostModel,
                  cfg: StrategyConfig) -> dict:
    mmc = PeriodicWithdrawalConfig(
        period_days=cfg.period_days or 90,
        wd_fraction=cfg.wd_fraction,
        retain_fraction=cfg.retain_fraction,
        base_risk_pct=cfg.base_risk_pct,
        tier_mult=cfg.tier_mult if cfg.tier_mult else {1:1.0, 2:1.0, 3:1.0},
        circuit_brake_pct=cfg.circuit_brake_pct,
        initial_equity=cfg.initial_equity,
    )
    # Need equity_at_entry in the ledger: run with a wrapped variant that tracks it.
    ledger, wds, eq, summary = _run_money_manager_tracked(signals, profile, costs, mmc)
    summary['monthly_profit'] = summary['total_profit']/summary['months']
    summary['compounded_monthly_pct'] = ((1+summary['return_pct']/100)**(1/summary['months'])-1)*100
    return {'ledger': ledger, 'withdrawals': wds, 'equity_curve': eq, 'summary': summary}


def _run_money_manager_tracked(signals, profile, costs, mmc):
    """Thin wrapper around run_with_money_manager that adds equity_at_entry to every trade row."""
    # Re-implement to add tracking — reuse core logic but instrument entry equity.
    from core.execution_lab import _distance, _swap_between
    cash = float(mmc.initial_equity); initial = cash; pos = None
    ledger = []; wds = []; eq = []
    rows = list(signals.itertuples())
    ta = signals['tier'].values.astype(np.int8) if 'tier' in signals.columns else np.ones(len(rows), dtype=np.int8)
    pf = profile.partial_fraction
    t0 = rows[0].time; pst = t0; psb = cash; p_peak = cash; p_mdd = 0.0; pi = 0
    total_wd = 0.0; stopped = False
    for k, row in enumerate(rows):
        if stopped: break
        bt = row.time; dp = (bt-pst).total_seconds()/86400
        if dp >= mmc.period_days:
            if pos is not None:
                s = pos['side']; ex = row.open-s*(costs.spread/2+costs.slippage)
                q = pos['lots']*(1-pf if pos.get('part') else 1)
                p = (ex-pos['entry'])*s*q*costs.contract_size-costs.commission_per_lot*q
                cash += p; tot = pos.get('rp',0)+p+pos.get('swp',0)
                ledger.append({'entry_time': pos['t'], 'exit_time': bt, 'side': s, 'pnl': tot,
                               'tier': pos['tier'], 'bars': pos['bars'], 'reason': 'period_close', 'period': pi,
                               'equity_at_entry': pos['equity_at_entry']})
                pos = None
            pp_ = cash-psb
            if pp_ > 0: w = mmc.wd_fraction*pp_; r = mmc.retain_fraction*pp_; cash = psb+r; total_wd += w
            else: w = 0.0; r = 0.0
            cb_hit = cash < mmc.circuit_brake_pct*initial
            wds.append({'period': pi, 'time': bt, 'start': psb, 'pre_wd': psb+pp_,
                        'profit': pp_, 'wd': w, 'ret': r, 'next': cash, 'pmdd': p_mdd, 'circuit_brake': cb_hit})
            pi += 1; psb = cash; pst = bt; p_peak = cash; p_mdd = 0.0
            if cb_hit: stopped = True; continue
        sig = int(getattr(row, 'exec_signal', 0))
        if pos is not None:
            sw,_,_ = _swap_between(pos['lsc'], bt, pos['side'], pos['lots'], costs)
            if sw: cash += sw; pos['swp'] += sw
            pos['bars'] += 1; pos['lsc'] = bt
            side = pos['side']; stop = pos['stop']; tgt = pos['target']
            sh = row.low<=stop if side==1 else row.high>=stop
            th = tgt is not None and (row.high>=tgt if side==1 else row.low<=tgt)
            ex=None; rsn=None
            ir=(profile.rollover_flat_utc_hour is not None and
                bt.hour==profile.rollover_flat_utc_hour and
                bt.minute==profile.rollover_flat_utc_minute)
            if ir: ex=row.open-side*(costs.spread/2+costs.slippage); rsn='rollover_flat'
            if ex is None and sh: ex=stop-side*costs.slippage; rsn='stop_tie' if th else 'stop'
            elif ex is None and th and not pos.get('part'):
                qa=pos['lots']*pf
                p=(tgt-pos['entry'])*side*qa*costs.contract_size-costs.commission_per_lot*qa
                cash+=p; pos['rp']+=p; pos['part']=True; pos['pb']=k
                if profile.breakeven_r is not None: pos['stop']=pos['entry']+side*profile.breakeven_r*pos['risk']
                pos['ext']=row.high if side==1 else row.low
            elif ex is None and pos.get('part') and profile.trail_mode!='none':
                ext=max(pos['ext'],row.high) if side==1 else min(pos['ext'],row.low); pos['ext']=ext
                if k-pos['pb']>=profile.trail_delay_bars:
                    if profile.trail_mode=='step':
                        prog=(ext-pos['entry'])*side; steps=max(0,int(prog/profile.trail_step_trigger))
                        rc=pos['entry']+side*steps*profile.trail_step_size
                        cand=min(rc,ext-costs.tick_size) if side==1 else max(rc,ext+costs.tick_size)
                    else: cand=row.close-side*row.atr*profile.trail_atr_mult
                    pos['stop']=max(pos['stop'],cand) if side==1 else min(pos['stop'],cand)
            if ex is None and pos['bars']>=profile.max_hold_bars:
                ex=row.close-side*costs.slippage; rsn='time'
            if ex is None and sig==-side and profile.reverse_mode in ('exit_only','reverse'):
                ex=row.open-side*(costs.spread/2+costs.slippage); rsn='opposite'
            if ex is not None:
                q=pos['lots']*(1-pf if pos.get('part') else 1)
                p=(ex-pos['entry'])*side*q*costs.contract_size-costs.commission_per_lot*q
                cash+=p; tot=pos.get('rp',0)+p+pos.get('swp',0)
                ledger.append({'entry_time':pos['t'],'exit_time':bt,'side':side,'pnl':tot,
                               'tier':pos['tier'],'bars':pos['bars'],'reason':rsn,'period':pi,
                               'equity_at_entry':pos['equity_at_entry']})
                pos=None
        elif sig and pd.notna(row.atr):
            side=sig; t=int(ta[k]); mult=mmc.tier_mult.get(t if t!=0 else 3, 1.0)
            if mult>0:
                dist=_distance(row,side,profile)
                rd=cash*mmc.base_risk_pct*mult
                lots=max(0.01,rd/(dist*costs.contract_size))
                entry=row.open+side*(costs.spread/2+costs.slippage)
                tgt=None if profile.target_mode=='none' else entry+side*(
                    profile.target_value if profile.target_mode=='fixed' else profile.target_value*dist)
                pos={'side':side,'entry':entry,'t':bt,'risk':dist,'stop':entry-side*dist,'target':tgt,
                     'lots':lots,'part':False,'bars':0,'swp':0.0,'rp':0.0,'lsc':bt,'pb':0,
                     'ext':entry,'tier':t if t!=0 else 3,'equity_at_entry':cash}
        if pos is None: mtm=cash
        else:
            qty=pos['lots']*(1-pf if pos.get('part') else 1)
            mtm=cash+(row.close-pos['entry'])*pos['side']*qty*costs.contract_size
        p_peak=max(p_peak,mtm)
        if p_peak>0: p_mdd=max(p_mdd,(p_peak-mtm)/p_peak*100)
        eq.append({'time':bt,'cash':cash,'mtm':mtm,'period':pi})
    if pos is not None:
        row=rows[-1]; bt=row.time; side=pos['side']; ex=row.close-side*costs.slippage
        q=pos['lots']*(1-pf if pos.get('part') else 1)
        p=(ex-pos['entry'])*side*q*costs.contract_size-costs.commission_per_lot*q
        cash+=p; tot=pos.get('rp',0)+p+pos.get('swp',0)
        ledger.append({'entry_time':pos['t'],'exit_time':bt,'side':side,'pnl':tot,
                       'tier':pos['tier'],'bars':pos['bars'],'reason':'eod','period':pi,
                       'equity_at_entry':pos['equity_at_entry']})
    tr=pd.DataFrame(ledger); w=pd.DataFrame(wds); eq=pd.DataFrame(eq)
    months=(rows[-1].time-t0).total_seconds()/86400/30.44
    total_profit=total_wd+cash-initial
    # per-period DD
    period_dds=[]
    for pi_ in sorted(eq.period.unique()):
        sub=eq[eq.period==pi_]
        if len(sub)==0: continue
        if len(w) and pi_ < len(w):
            ps=float(w[w.period==pi_].start.iloc[0])
        elif len(w):
            ps=float(w.iloc[-1].next)
        else:
            ps=initial
        tr_=sub.mtm.min()
        period_dds.append((ps-tr_)/ps*100 if tr_<ps else 0)
    worst_qdd = max(period_dds) if period_dds else 0
    if len(tr):
        wn=tr[tr.pnl>0]; ls=tr[tr.pnl<=0]
        pf_=float(wn.pnl.sum()/abs(ls.pnl.sum())) if len(ls) and ls.pnl.sum()<0 else float('nan')
        summary={
            'trades':len(tr),'win_rate':len(wn)/len(tr)*100 if len(tr) else 0,'profit_factor':pf_,
            'final_equity':cash,'total_withdrawn':total_wd,
            'total_profit':total_profit,'return_pct':total_profit/initial*100,
            'worst_realized_dd_pct':worst_qdd,
            'trades_per_month':len(tr)/months,'avg_pnl_per_trade':float(tr.pnl.mean()),
            'avg_win':float(wn.pnl.mean()) if len(wn) else 0,'avg_loss':float(ls.pnl.mean()) if len(ls) else 0,
            'months':months,'monthly_profit':total_profit/months,'avg_monthly_profit':total_profit/months,
            'compounded_monthly_pct':((1+total_profit/initial)**(1/months)-1)*100 if (1+total_profit/initial)>0 else 0,
            'withdrawal_events':len(w),'circuit_brake_hit':stopped,
        }
    else:
        summary={'trades':0,'total_profit':0,'monthly_profit':0,'avg_monthly_profit':0}
    return tr, w, eq, summary


def run_stress_grid(signals: pd.DataFrame,
                    profile: ExecutionProfile,
                    configs: list[StrategyConfig],
                    scenarios: list[Scenario] | None = None,
                    include_percentiles: bool = True) -> pd.DataFrame:
    """Run every (config x scenario) pair and return a DataFrame of results.

    Each row includes raw summary metrics PLUS (if include_percentiles) full
    percentile breakdowns of per-trade P&L in dollars AND as % of equity at entry.
    """
    scenarios = scenarios or STANDARD_SCENARIOS
    rows = []
    for cfg in configs:
        for sc in scenarios:
            costs = make_costs(sc)
            if cfg.compound:
                res = _run_compound(signals, profile, costs, cfg)
            else:
                res = _run_fixed(signals, profile, costs, cfg)
            s = res['summary']
            row = {
                'config': cfg.name, 'scenario': sc.name,
                'spread': sc.spread, 'slippage': sc.slippage,
                'compound': cfg.compound, 'period_days': cfg.period_days,
                'tier_mult': str(cfg.tier_mult),
                **{k: v for k, v in s.items()},
            }
            if include_percentiles and 'ledger' in res and len(res['ledger']) > 0:
                pct = trade_percentile_report(res['ledger'])
                # flatten key percentile metrics into columns
                if 'pnl_pct_equity' in pct:
                    row['loss_pct_p05'] = pct['pnl_pct_equity']['losses']['p05'] if pct['pnl_pct_equity']['losses'] else None
                    row['loss_pct_median'] = pct['pnl_pct_equity']['losses']['median'] if pct['pnl_pct_equity']['losses'] else None
                    row['loss_pct_worst'] = pct['pnl_pct_equity']['losses']['min'] if pct['pnl_pct_equity']['losses'] else None
                    row['win_pct_p95'] = pct['pnl_pct_equity']['wins']['p95'] if pct['pnl_pct_equity']['wins'] else None
                if 'pnl_dollar' in pct:
                    row['loss_dollar_p05'] = pct['pnl_dollar']['losses']['p05'] if pct['pnl_dollar']['losses'] else None
                    row['loss_dollar_worst'] = pct['pnl_dollar']['losses']['min'] if pct['pnl_dollar']['losses'] else None
                if 'streaks' in pct:
                    row['longest_loss_streak'] = pct['streaks']['longest_loss_streak']
                    row['worst_consec_loss_pct'] = pct['streaks']['worst_consecutive_loss_pct']
                    if 10 in pct['streaks']['worst_rolling_windows']:
                        row['worst_10trade_pct'] = pct['streaks']['worst_rolling_windows'][10]['pct_of_start_eq']
                row['_percentile_report'] = pct  # full dict for downstream
            # gate checks
            if cfg.compound:
                # compounded paths populate monthly_profit/avg_monthly_profit directly
                mp = s.get('avg_monthly_profit', s.get('monthly_profit', 0))
                cmpct = s.get('compounded_monthly_pct', 0)
                row['gate_dollar_per_month'] = mp >= 100
                row['gate_dd_under_20'] = s.get('worst_realized_dd_pct', 0) <= 20
            else:
                mp = s.get('monthly_profit', 0)
                cmpct = s.get('monthly_pct', 0)
                row['gate_pct_per_month'] = cmpct >= 10
                row['gate_dd_under_20'] = s.get('max_drawdown_pct', 0) <= 20
            row['gate_pass'] = bool(row.get('gate_dollar_per_month' if cfg.compound else 'gate_pct_per_month')) and bool(row.get('gate_dd_under_20'))
            rows.append(row)
    return pd.DataFrame(rows)


def format_stress_table(df: pd.DataFrame) -> str:
    """Pretty-print the stress grid result. All columns, percentiles visible."""
    lines = []
    for config_name, grp in df.groupby('config'):
        lines.append(f"\n{'='*130}")
        lines.append(f"# {config_name}")
        lines.append(f"{'='*130}")
        header = (f"  {'Scenario':22s} {'Tr':>4} {'WR%':>5} {'PF':>5} {'Net$':>10} {'Ret%':>7} "
                  f"{'DD%':>6} {'$/mo':>8} {'%/mo':>7} {'W-loss%':>8} {'W-loss$':>9} "
                  f"{'Streak':>6} {'W-10T%':>7} {'Pass':>5}")
        lines.append(header)
        lines.append("  "+"-"*(len(header)-2))
        for _, r in grp.iterrows():
            wl_pct = r.get('loss_pct_worst', 0) or 0
            wl_dol = r.get('loss_dollar_worst', 0) or 0
            streak = r.get('longest_loss_streak', '-')
            w10 = r.get('worst_10trade_pct', 0) or 0
            cmpct_key = 'compounded_monthly_pct' if r['compound'] else 'monthly_pct'
            cmpct = r.get(cmpct_key, 0) or 0
            mp_key = 'avg_monthly_profit' if r['compound'] else 'monthly_profit'
            mp = r.get(mp_key, 0) or 0
            dd_key = 'worst_realized_dd_pct' if r['compound'] else 'max_drawdown_pct'
            pass_str = '✅' if r.get('gate_pass') else '❌'
            lines.append(
                f"  {r['scenario']:22s} {int(r['trades']):4d} {r['win_rate']:5.1f} {r['profit_factor']:5.2f} "
                f"{r['total_profit']:>+10,.0f} {r['return_pct']:6.0f}% {r[dd_key]:5.2f}% "
                f"{mp:>+8,.0f} "
                f"{cmpct:6.1f}% {wl_pct:7.2f}% {wl_dol:>+8,.0f} {str(streak):>6s} {w10:6.2f}% {pass_str:>5s}"
            )
        # percentile detail block
        lines.append(f"\n  Per-trade percentiles (BASE scenario):")
        base_row = grp[grp['scenario'].str.startswith('BASE')]
        if len(base_row) and '_percentile_report' in base_row.columns:
            pr = base_row.iloc[0]['_percentile_report']
            if pr and 'pnl_pct_equity' in pr:
                for bucket in ['all', 'wins', 'losses']:
                    stats = pr['pnl_pct_equity'][bucket]
                    if stats:
                        lines.append(
                            f"    {bucket:7s}  mean={stats['mean']:+.2f}% median={stats['median']:+.2f}% "
                            f"p05={stats['p05']:+.2f}% p95={stats['p95']:+.2f}% "
                            f"worst={stats['min']:+.2f}% best={stats['max']:+.2f}%")
                if 'by_tier' in pr:
                    lines.append(f"    by tier:")
                    for t, ts in sorted(pr['by_tier'].items()):
                        lines.append(f"      Tier {t}: {ts['trades']} tr  WR {ts['win_rate']:.1f}%  "
                                     f"avg pnl {ts['pnl_pct_mean']:+.2f}%  "
                                     f"worst loss {ts['loss_pct_worst']:.2f}%")
        lines.append("")
    return "\n".join(lines)
