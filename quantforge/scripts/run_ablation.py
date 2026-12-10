"""
Component ablation study for V1.2.3.

Tests the marginal effect of adding/removing each component one at a time:
  - Tier-B block (M1): remove the 31 negative-E/T trades
  - Conviction-tiered sizing A=2.0/C=1.0 (M2): size up Tier A
  - Compounding (M3): lots resize with current equity
  - Quarterly 75/25 WD (M4): bank profits, retain 25%

Runs both FORWARD-ADDITION (vanilla -> full stack) and LEAVE-ONE-OUT
(full stack minus each component) under BASE and WORST scenarios,
so you can see exactly how many dollars each rule adds or subtracts
and how much DD each rule costs/saves.
"""
from __future__ import annotations
import sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
import pandas as pd

from core.canonical_runs import TRIPLE_V1_2_PROFILE
from core.triple_v1_2 import build as build_triple
from core.canonical_runs import _apply_rollover_signal_block
from core.conviction_filters import classify_tiers
from core.stress_test import (
    StrategyConfig, STANDARD_SCENARIOS, make_costs,
    _run_fixed, _run_compound,
)
from core.litefinance_mock import LiteFinanceMockProfile
from core.percentile_report import trade_percentile_report


def load():
    df = pd.read_csv('data/raw/GOLD m5.txt', sep='\t')
    df.columns = ['date', 'time', 'open', 'high', 'low', 'close', 'tv', 'vol', 'sp']
    df['time'] = pd.to_datetime(df['date'] + ' ' + df['time'])
    m5 = df.sort_values('time').reset_index(drop=True)[['time','open','high','low','close']]
    profile = TRIPLE_V1_2_PROFILE()
    signals = build_triple(m5, server_utc_offset_hours=3)
    signals = _apply_rollover_signal_block(signals, profile.rollover_flat_utc_hour, profile.rollover_flat_utc_minute)
    signals = signals.copy()
    signals['tier'] = classify_tiers(signals, m5)
    return signals, profile, m5


def run_one(signals, profile, costs, cfg, label):
    """Run a single config and return a flat dict of headline stats."""
    if cfg.compound:
        res = _run_compound(signals, profile, costs, cfg)
        dd_key = 'worst_realized_dd_pct'
        mp_key = 'avg_monthly_profit'
        rp = res['summary'].get('compounded_monthly_pct', 0)
    else:
        res = _run_fixed(signals, profile, costs, cfg)
        dd_key = 'max_drawdown_pct'
        mp_key = 'monthly_profit'
        rp = res['summary'].get('monthly_pct', 0)
    s = res['summary']
    # Percentile audit (as % of equity)
    pct = trade_percentile_report(res['ledger']) if 'ledger' in res and len(res['ledger']) > 0 else {}
    loss_worst_pct = pct.get('pnl_pct_equity', {}).get('losses', {}).get('min', None)
    loss_mean_pct  = pct.get('pnl_pct_equity', {}).get('losses', {}).get('mean', None)
    win_mean_pct   = pct.get('pnl_pct_equity', {}).get('wins', {}).get('mean', None)
    return {
        'label': label,
        'block_b': cfg.tier_mult is not None and cfg.tier_mult.get(2, 1.0) == 0.0,
        'tiered':  cfg.tier_mult is not None and cfg.tier_mult.get(1, 1.0) != 1.0,
        'compound': cfg.compound,
        'wd': cfg.compound and cfg.period_days is not None and cfg.period_days < 9999 and cfg.wd_fraction > 0,
        'trades': int(s['trades']),
        'win_rate': s['win_rate'],
        'pf': s['profit_factor'],
        'total_profit': s['total_profit'],
        'return_pct': s['return_pct'],
        'monthly_dol': s.get(mp_key, 0),
        'cagr_pct': rp,
        'dd_pct': s.get(dd_key, 0),
        'total_withdrawn': s.get('total_withdrawn', 0),
        'final_equity': s.get('final_equity', 1000 + s['total_profit']),
        'worst_loss_pct_eq': loss_worst_pct,
        'mean_loss_pct_eq': loss_mean_pct,
        'mean_win_pct_eq': win_mean_pct,
    }


def run_ablation(signals, profile):
    """Build forward-addition and leave-one-out ladders for BASE and WORST scenarios."""
    base_risk = 0.016
    # Forward-addition ladder
    ladder = [
        ("A0: V1.2.2 VANILLA (no filters, fixed lots, no compound, no WD)",
         StrategyConfig(name="A0", tier_mult=None, compound=False, base_risk_pct=base_risk)),
        ("A1: + Tier-B block only (B=0, flat sizing, no compound)",
         StrategyConfig(name="A1", tier_mult={1:1.0, 2:0.0, 3:1.0}, compound=False, base_risk_pct=base_risk)),
        ("A2: + Tiered sizing (A=2.0/C=1.0) on top of B-block (fixed balance)",
         StrategyConfig(name="A2", tier_mult={1:2.0, 2:0.0, 3:1.0}, compound=False, base_risk_pct=base_risk)),
        ("A3: + Compounding (no WD yet)",
         StrategyConfig(name="A3", tier_mult={1:2.0, 2:0.0, 3:1.0}, compound=True, period_days=99999,
                        wd_fraction=0.0, retain_fraction=1.0, base_risk_pct=base_risk)),
        ("A4: + Quarterly 75/25 WD (= V1.2.3 FULL STACK)",
         StrategyConfig(name="A4", tier_mult={1:2.0, 2:0.0, 3:1.0}, compound=True, period_days=90,
                        wd_fraction=0.75, retain_fraction=0.25, base_risk_pct=base_risk)),
    ]
    # Leave-one-out from full stack
    loo = [
        ("L0: V1.2.3 FULL STACK (reference)",
         StrategyConfig(name="L0", tier_mult={1:2.0, 2:0.0, 3:1.0}, compound=True, period_days=90,
                        wd_fraction=0.75, retain_fraction=0.25, base_risk_pct=base_risk)),
        ("L1: − Tier-B block (allow B trades through with 1.0×)",
         StrategyConfig(name="L1", tier_mult={1:2.0, 2:1.0, 3:1.0}, compound=True, period_days=90,
                        wd_fraction=0.75, retain_fraction=0.25, base_risk_pct=base_risk)),
        ("L2: − Tiered sizing (flat 1.0×, keep B-block)",
         StrategyConfig(name="L2", tier_mult={1:1.0, 2:0.0, 3:1.0}, compound=True, period_days=90,
                        wd_fraction=0.75, retain_fraction=0.25, base_risk_pct=base_risk)),
        ("L3: − Compounding (fixed balance, everything else on)",
         StrategyConfig(name="L3", tier_mult={1:2.0, 2:0.0, 3:1.0}, compound=False, base_risk_pct=base_risk)),
        ("L4: − WD (compound only, never bank profits)",
         StrategyConfig(name="L4", tier_mult={1:2.0, 2:0.0, 3:1.0}, compound=True, period_days=99999,
                        wd_fraction=0.0, retain_fraction=1.0, base_risk_pct=base_risk)),
    ]
    rows = []
    for scen in [STANDARD_SCENARIOS[0], STANDARD_SCENARIOS[3]]:  # BASE, WORST
        costs = make_costs(scen)
        for label, cfg in ladder + loo:
            row = run_one(signals, profile, costs, cfg, label)
            row['scenario'] = scen.name
            rows.append(row)
    return pd.DataFrame(rows)


def format_ablation_table(df):
    """Pretty-print the ablation results as a markdown table."""
    out = []
    for scenario_name, grp in df.groupby('scenario', sort=False):
        out.append(f"### Scenario: {scenario_name}")
        out.append("")
        out.append("| Config | B-block | Tiered | Compound | Qtr WD | Trades | WR% | PF | Net $ | Ret% | $/mo | DD% | Worst loss %eq |")
        out.append("|---|:---:|:---:|:---:|:---:|---:|---:|---:|---:|---:|---:|---:|---:|")
        for _, r in grp.iterrows():
            def yn(b): return "✅" if b else "—"
            wl = f"{r['worst_loss_pct_eq']:.2f}%" if r['worst_loss_pct_eq'] is not None else "—"
            out.append(
                f"| {r['label']} | {yn(r['block_b'])} | {yn(r['tiered'])} | {yn(r['compound'])} | {yn(r['wd'])} | "
                f"{int(r['trades'])} | {r['win_rate']:.1f}% | {r['pf']:.2f} | ${r['total_profit']:+,.0f} | "
                f"{r['return_pct']:.0f}% | ${r['monthly_dol']:+,.0f} | {r['dd_pct']:.2f}% | {wl} |"
            )
        # Marginal-contribution analysis (ladder only, not LOO)
        out.append("")
        out.append("**Marginal $ contribution of each step (ladder):**")
        out.append("")
        ladder = grp[grp['label'].str.startswith(('A0','A1','A2','A3','A4'))].sort_values('label')
        prev = None
        for _, r in ladder.iterrows():
            if prev is None:
                out.append(f"- {r['label'].split(':',1)[1].strip()}: **${r['total_profit']:+,.0f}** baseline")
            else:
                delta = r['total_profit'] - prev['total_profit']
                dd_delta = r['dd_pct'] - prev['dd_pct']
                sign = "+" if delta >= 0 else ""
                dd_sign = "+" if dd_delta >= 0 else ""
                out.append(f"- {r['label'].split(':',1)[1].strip()}: **{sign}${delta:,.0f}** profit, DD {dd_sign}{dd_delta:.2f}pp vs previous step")
            prev = r
        # LOO: damage from removing each component
        out.append("")
        out.append("**Damage if you REMOVE each component (leave-one-out, vs L0 full stack):**")
        out.append("")
        loo = grp[grp['label'].str.startswith(('L0','L1','L2','L3','L4'))].sort_values('label')
        l0 = loo[loo['label'].str.startswith('L0')].iloc[0]
        for _, r in loo.iterrows():
            if r['label'].startswith('L0'):
                continue
            delta = r['total_profit'] - l0['total_profit']
            dd_delta = r['dd_pct'] - l0['dd_pct']
            out.append(f"- {r['label'].split(':',1)[1].strip()}: **${delta:+,.0f}** profit delta vs full stack, DD delta {dd_delta:+.2f}pp")
        out.append("")
    return "\n".join(out)


if __name__ == '__main__':
    t0 = time.time()
    print("Loading data...")
    signals, profile, m5 = load()
    print(f"  {len(m5):,} bars; raw signals: {int((signals.exec_signal!=0).sum())}, Tier-A: {(signals.tier==1).sum()}, Tier-B (blocked): {(signals.tier==2).sum()}, Tier-C: {(signals.tier==3).sum()}")
    print("Running ablation ladder (5 forward + 5 leave-one-out) × 2 scenarios = 20 runs...")
    df = run_ablation(signals, profile)
    print(format_ablation_table(df))
    os.makedirs('reports', exist_ok=True)
    df.to_csv('reports/V123_ABLATION_GRID.csv', index=False)
    print(f"\nCSV saved to reports/V123_ABLATION_GRID.csv ({time.time()-t0:.1f}s)")
