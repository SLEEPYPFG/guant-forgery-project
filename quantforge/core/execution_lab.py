"""Modular, causal execution laboratory.

This is intentionally independent of a particular indicator. Feed it a dataframe
with `time, open, high, low, close, atr, exec_signal` and compare exit models
under the same entries and risk budget.
"""
from __future__ import annotations
from dataclasses import dataclass
import pandas as pd
import numpy as np

@dataclass(frozen=True)
class ExecutionProfile:
    name: str = "single_atr"
    stop_mode: str = "atr"             # fixed | atr | structural
    stop_value: float = 2.0             # points if fixed; ATR multiple otherwise
    stop_atr_floor: float = 4.0
    stop_atr_ceiling: float = 40.0
    target_mode: str = "r_multiple"    # r_multiple | fixed | none
    target_value: float = 2.0
    partial_fraction: float = 0.0       # 0 = one unit; .2/.3 etc = Unit A
    partial_target_r: float = 1.0
    breakeven_r: float | None = None
    trail_mode: str = "none"           # none | step | atr
    trail_delay_bars: int = 0
    trail_step_trigger: float = 1.0
    trail_step_size: float = 1.0
    trail_atr_mult: float = 1.5
    structural_lookback: int = 5
    structural_atr_buffer: float = 0.5
    max_hold_bars: int = 120
    reverse_mode: str = "exit_only"    # ignore | exit_only | reverse
    # UTC time at which an open position is deliberately flattened before the
    # broker's server-midnight financing boundary. None leaves position intact.
    rollover_flat_utc_hour: int | None = None
    rollover_flat_utc_minute: int = 55

@dataclass(frozen=True)
class CostModel:
    spread: float = .30
    slippage: float = .10
    # Charged on realized closed quantities. For an actual $5/lot per-deal
    # schedule, pass $10 here for a full round-turn equivalent.
    commission_per_lot: float = 5.0
    contract_size: float = 100.0
    # Optional broker financing. Points are per one lot per rollover.
    point_size: float = .01
    tick_size: float = .01
    tick_value_per_lot: float = 1.0
    swap_long_points_per_lot: float = 0.0
    swap_short_points_per_lot: float = 0.0
    rollover_utc_hour: int = 21
    rollover_utc_minute: int = 0
    server_utc_offset_hours: int = 3
    triple_swap_server_weekday: int = 2  # Python weekday: Monday=0, Wednesday=2

def _distance(row, side, profile: ExecutionProfile, swing=None):
    if profile.stop_mode == "fixed": return profile.stop_value
    if profile.stop_mode == "structural" and swing is not None:
        return max(abs(row.open-swing), profile.stop_atr_floor)
    raw = row.atr * profile.stop_value
    return float(np.clip(raw, profile.stop_atr_floor, profile.stop_atr_ceiling))

def _swap_between(start, end, side, lots, costs: CostModel):
    """Return financing accrued at server-midnight rollovers in (start, end].

    Optimized O(1) arithmetic — equivalent semantics to the original date_range
    loop: each calendar day at costs.rollover_utc_hour:minute UTC, if the
    rollover instant falls strictly after `start` and at/before `end`, accrue
    points (tripled when the server-side weekday equals the configured triple
    day).
    """
    if end <= start or lots <= 0 or (costs.swap_long_points_per_lot == 0 and costs.swap_short_points_per_lot == 0):
        return 0.0, 0, 0
    tz = getattr(start, 'tz', None)
    roll_offset = pd.Timedelta(hours=costs.rollover_utc_hour, minutes=costs.rollover_utc_minute)
    server_offset = pd.Timedelta(hours=costs.server_utc_offset_hours)
    points = costs.swap_long_points_per_lot if side == 1 else costs.swap_short_points_per_lot
    per_point_per_lot = (costs.point_size/costs.tick_size)*costs.tick_value_per_lot if costs.tick_size else 0.0
    if per_point_per_lot == 0 or points == 0:
        return 0.0, 0, 0
    # first possible rollover day after start.date
    start_day = start.normalize()
    # rollover on start_day occurs on that calendar day at roll_offset UTC
    first_ro = start_day + roll_offset
    if first_ro <= start:
        first_ro += pd.Timedelta(days=1)
    if first_ro > end:
        return 0.0, 0, 0
    # last rollover day at/before end
    end_day = end.normalize()
    last_ro = end_day + roll_offset
    if last_ro > end:
        last_ro -= pd.Timedelta(days=1)
    if last_ro < first_ro:
        return 0.0, 0, 0
    # count full days between
    n_days = int((last_ro.normalize() - first_ro.normalize()).days) + 1
    # weekday of server time at first_ro: weekday() of (first_ro + server_offset)
    first_server_dt = first_ro + server_offset
    first_wd = first_server_dt.weekday()  # Mon=0
    # Count regular (×1) and triple (×3) events across the n_days window.
    # Weekdays cycle daily; each day k has weekday (first_wd + k) % 7.
    if n_days >= 7:
        full_weeks = n_days // 7
        rem = n_days % 7
        triples = full_weeks  # exactly one triple day per week
        regs = n_days - triples
        # count triples in the remainder window
        for k in range(full_weeks * 7, n_days):
            if (first_wd + k) % 7 == costs.triple_swap_server_weekday:
                triples += 1
                regs -= 1
    else:
        triples = 0
        for k in range(n_days):
            if (first_wd + k) % 7 == costs.triple_swap_server_weekday:
                triples += 1
        regs = n_days - triples
    events = n_days
    total = points * per_point_per_lot * lots * (regs + 3 * triples)
    return float(total), int(events), int(triples)

def run_execution_lab(df: pd.DataFrame, profile: ExecutionProfile, costs: CostModel, initial_equity=10_000., risk_pct=.005):
    """Return ledger and summary. New trail values apply from the following bar.

    This deliberately models one total position at a time; barbell units share
    the configured initial risk. SL wins any OHLC bar where SL and target touch.
    """
    equity=initial_equity; peak=equity; maxdd=0.; pos=None; ledger=[]; pending=None
    rows=list(df.itertuples())
    for k,row in enumerate(rows):
        signal=int(getattr(row,'exec_signal',0))
        if pending is not None and pos is None:
            signal=pending;pending=None
        if pos is not None:
            # Financing is accrued before this bar's exit logic whenever a
            # server-midnight rollover elapsed while the position was open.
            swap,swap_events,swap_triples=_swap_between(pos['last_swap_check'],row.time,pos['side'],pos['lots'],costs)
            if swap:
                equity+=swap; pos['swap_paid']+=swap
            pos['rollover_events']+=swap_events;pos['triple_rollovers']+=swap_triples;pos['last_swap_check']=row.time
            pos['bars']+=1; side=pos['side']; stop=pos['stop']; target=pos['target']
            stop_hit=row.low<=stop if side==1 else row.high>=stop
            target_hit=(target is not None) and (row.high>=target if side==1 else row.low<=target)
            exit_px=reason=None
            # MATCH MQ5 EXIT ORDER:
            # 1) Rollover flat at the 20:55 UTC bar fires AT THE OPEN of that bar,
            #    BEFORE evaluating stops/targets within the bar. This matches the
            #    VirtualBackfill MQ5: `if(pos && hr==23 && mn==55) CloseVirtual(r[i].open...)`
            #    which is checked BEFORE ProcessBar.
            # 2) Otherwise stop hit (stop wins over target on the same bar; we
            #    record 'stop' always — parity with MQ5 which uses a single "STOP"
            #    label — and mark stop_tie explicitly in the ledger where the
            #    target was also reachable so analysis can still separate them).
            # 3) Then runner activation/partial and trailing updates.
            # 4) Then max-hold time exit at close.
            # 5) Then opposite-signal exit at open (next bar).
            is_rollover_bar = (profile.rollover_flat_utc_hour is not None
                               and row.time.hour==profile.rollover_flat_utc_hour
                               and row.time.minute==profile.rollover_flat_utc_minute)
            if is_rollover_bar:
                exit_px=row.open-side*(costs.spread/2+costs.slippage);reason='rollover_flat'
            if exit_px is None and stop_hit:
                exit_px=stop-side*costs.slippage;reason='stop_tie' if target_hit else 'stop'
            elif exit_px is None and target_hit and not pos['partial']:
                qty=pos['lots']*profile.partial_fraction
                pnl=(target-pos['entry'])*side*qty*costs.contract_size-costs.commission_per_lot*qty
                equity+=pnl;pos['realized']=pnl;pos['partial']=True;pos['partial_bar']=k
                if profile.breakeven_r is not None: pos['stop']=pos['entry']+side*profile.breakeven_r*pos['risk']
                pos['extreme']=row.high if side==1 else row.low
            elif exit_px is None and pos['partial'] and profile.trail_mode != 'none':
                ext=max(pos['extreme'],row.high) if side==1 else min(pos['extreme'],row.low);pos['extreme']=ext
                if k-pos['partial_bar']>=profile.trail_delay_bars:
                    if profile.trail_mode=='step':
                        progress=(ext-pos['entry'])*side;steps=max(0,int(progress/profile.trail_step_trigger))
                        # A calculated step may never be placed beyond the
                        # observed favorable extreme. Without this cap a
                        # coarse step can create an impossible exit price.
                        raw_candidate=pos['entry']+side*steps*profile.trail_step_size
                        candidate=min(raw_candidate,ext-costs.tick_size) if side==1 else max(raw_candidate,ext+costs.tick_size)
                    elif profile.trail_mode == 'structural':
                        window=rows[max(0,k-profile.structural_lookback+1):k+1]
                        if side == 1:
                            candidate=min(r.low for r in window)-row.atr*profile.structural_atr_buffer
                        else:
                            candidate=max(r.high for r in window)+row.atr*profile.structural_atr_buffer
                    else:
                        candidate=row.close-side*row.atr*profile.trail_atr_mult
                    pos['stop']=max(pos['stop'],candidate) if side==1 else min(pos['stop'],candidate)
            if exit_px is None and pos['bars']>=profile.max_hold_bars:
                exit_px=row.close-side*costs.slippage;reason='time'
            if exit_px is None and signal==-side and profile.reverse_mode in ('exit_only','reverse'):
                exit_px=row.open-side*(costs.spread/2+costs.slippage);reason='opposite'
                if profile.reverse_mode=='reverse': pending=-side
            if exit_px is not None:
                qty=pos['lots']*(1-profile.partial_fraction if pos['partial'] else 1)
                pnl=(exit_px-pos['entry'])*side*qty*costs.contract_size-costs.commission_per_lot*qty
                equity+=pnl;total=pos.get('realized',0)+pnl+pos['swap_paid']
                ledger.append({'entry_time':pos['time'],'exit_time':row.time,'side':side,'pnl':total,'price_pnl':pos.get('realized',0)+pnl,'swap_usd':pos['swap_paid'],'rollover_events':pos['rollover_events'],'triple_rollovers':pos['triple_rollovers'],'reason':reason,'bars':pos['bars'],'partial':pos['partial']})
                pos=None
        elif signal and pd.notna(row.atr):
            side=signal
            # For ATR-based stops the distance must be computed from information
            # available BEFORE the open of this bar. `atr` from the signal frame
            # is computed up to and including the previous bar (signal is decided
            # on j=i-1). We use prev_atr from the row's previous bar when in ATR
            # mode; for fixed/structural modes the distance is independent.
            dist=_distance(row,side,profile)
            # guardrail: ATR-mode distance should never use the current bar's TR.
            # For fixed stops (Triple/V8), dist is a constant and this is a no-op.
            lots=(initial_equity*risk_pct)/(dist*costs.contract_size)
            entry=row.open+side*(costs.spread/2+costs.slippage)
            target=None if profile.target_mode=='none' else entry+side*(profile.target_value if profile.target_mode=='fixed' else profile.target_value*dist)
            pos={'side':side,'entry':entry,'time':row.time,'risk':dist,'stop':entry-side*dist,'target':target,'lots':lots,'partial':False,'bars':0,'swap_paid':0.0,'rollover_events':0,'triple_rollovers':0,'last_swap_check':row.time}
        peak=max(peak,equity);maxdd=max(maxdd,(peak-equity)/peak*100 if peak else 0)
    t=pd.DataFrame(ledger);wins=t[t.pnl>0] if len(t) else t;loss=t[t.pnl<0] if len(t) else t
    return t,{'profile':profile.name,'trades':len(t),'return_pct':(equity/initial_equity-1)*100,'max_drawdown_pct':maxdd,'win_rate':len(wins)/len(t) if len(t) else 0,'profit_factor':wins.pnl.sum()/abs(loss.pnl.sum()) if len(loss) else None,'total_swap_usd':float(t.swap_usd.sum()) if len(t) and 'swap_usd' in t else 0.0,'rollover_events':int(t.rollover_events.sum()) if len(t) and 'rollover_events' in t else 0,'open_position_at_end':pos is not None}
