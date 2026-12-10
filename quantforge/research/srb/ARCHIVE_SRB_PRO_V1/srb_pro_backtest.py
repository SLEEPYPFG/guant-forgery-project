"""
SRB Pro Paper Backtest - QuantForge research harness (optimized).
"""
import pandas as pd
import numpy as np
from dataclasses import dataclass
from typing import List, Dict, Optional
import json, os
from itertools import product

POINT = 0.01
LOT_SIZE = 0.01
RT_COMM = 10.0 * LOT_SIZE      # $10 RT per lot → $0.10 per trade at 0.01 lots
ADVERSE_SLIP = 0.03

SESSIONS = {
    'London':       (10*60,    11*60,    19*60),
    'NewYork':      (16*60,    17*60,    24*60),
    'Overlap':      (16*60,    16*60+30, 19*60),
    'London_to_NY': (10*60,    13*60,    24*60),
}

# ---------- fast numpy indicators ----------
def wma_np(x, p):
    n=len(x); out=np.full(n,np.nan); w=np.arange(1,p+1,dtype=float); ws=w.sum()
    for i in range(p-1,n):
        out[i]=x[i-p+1:i+1]@w/ws
    return out
def hma_np(x, p):
    h=max(1,p//2); sq=int(np.sqrt(p))
    return wma_np(2*wma_np(x,h)-wma_np(x,p), sq)
def ema_np(x, p):
    n=len(x); out=np.full(n,np.nan)
    if n<p: return out
    out[p-1]=x[:p].mean(); a=2/(p+1)
    for i in range(p,n): out[i]=a*x[i]+(1-a)*out[i-1]
    return out

def ha_transform(df):
    out=pd.DataFrame(index=df.index)
    c=(df['open']+df['high']+df['low']+df['close'])/4
    o=np.zeros(len(df)); o[0]=df['open'].iloc[0]
    for i in range(1,len(df)): o[i]=(o[i-1]+c.iloc[i-1])/2
    out['open']=o; out['close']=c.values
    out['high']=np.maximum(df['high'].values, np.maximum(o,c.values))
    out['low']=np.minimum(df['low'].values, np.minimum(o,c.values))
    out['tickvol']=df['tickvol'].values; out['spread']=df['spread'].values
    out['dt']=df['dt'].values
    return out

def trend_ali_arr(closes, length=60, mult=6.0):
    period=int(length*mult); hull=hma_np(closes, period)
    n=len(closes); out=np.full(n,None,object)
    for i in range(2,n):
        if np.isnan(hull[i]) or np.isnan(hull[i-2]): continue
        out[i]='long' if hull[i]>hull[i-2] else 'short'
    return out
def hma_slope_arr(closes, period=55):
    hull=hma_np(closes,period); n=len(closes); out=np.full(n,None,object)
    for i in range(1,n):
        if np.isnan(hull[i]) or np.isnan(hull[i-1]): continue
        out[i]='long' if hull[i]>hull[i-1] else 'short'
    return out

# ---------- data ----------
def load_raw(path):
    df=pd.read_csv(path,sep='\t')
    df.columns=['date','time','open','high','low','close','tickvol','vol','spread']
    df['dt']=pd.to_datetime(df['date']+' '+df['time'])
    return df.sort_values('dt').reset_index(drop=True)[['dt','open','high','low','close','tickvol','spread']]
def resample(df,m):
    d=df.set_index('dt')
    return d.resample(f'{m}min',label='right',closed='right').agg(
        {'open':'first','high':'max','low':'min','close':'last',
         'tickvol':'sum','spread':'last'}).dropna().reset_index()

@dataclass
class Trade:
    entry_time: pd.Timestamp; exit_time: pd.Timestamp; side: str
    entry: float; exit_: float; sl: float; tp: float
    pnl: float; commission: float; reason: str; bars: int

def pnl_dol(side,e,x,lot=LOT_SIZE):
    return (x-e)*100*lot if side=='long' else (e-x)*100*lot

# ---------- core loop ----------
def run_srb(df_raw, m18_ha, h1_ha, tf_minutes, candle_type, session_name,
            use_ta, use_hma, use_rav, use_chop, ta_length=60, ta_mult=6.0,
            chop_bars=10, chop_min=10.0, rr=2.0):
    df=df_raw.reset_index(drop=True).copy()
    rH=df['high'].values; rL=df['low'].values    # raw OHLC for chop/box
    if candle_type=='ha':
        df=ha_transform(df)
    c=df['close'].values.astype(float); h=df['high'].values; l=df['low'].values
    sp=df['spread'].values if 'spread' in df.columns else np.full(len(df),10)
    dt=pd.DatetimeIndex(df['dt'].values)
    mod=(dt.hour*60+dt.minute).values; dates=dt.date

    # Pre-compute ravand lookups: for every bar index, determine whether M18+H1 HA align long/short
    # Build arrays aligned by time
    if use_rav:
        m18c=m18_ha['close'].values; m18o=m18_ha['open'].values; m18t=pd.to_datetime(m18_ha['dt'].values)
        h1c=h1_ha['close'].values;    h1o=h1_ha['open'].values;    h1t=pd.to_datetime(h1_ha['dt'].values)
        # Use searchsorted for fast "last bar before t"
        rav=np.full(len(c),None,object)
        for i in range(len(c)):
            t=dt[i]
            j18=int(m18t.searchsorted(t,'left'))-1
            j1=int(h1t.searchsorted(t,'left'))-1
            if j18<0 or j1<0: continue
            bull=(m18c[j18]>m18o[j18]) and (h1c[j1]>h1o[j1])
            bear=(m18c[j18]<m18o[j18]) and (h1c[j1]<h1o[j1])
            if bull: rav[i]='long'
            elif bear: rav[i]='short'
    else:
        rav=None

    ta=trend_ali_arr(c,ta_length,ta_mult) if use_ta else None
    hm=hma_slope_arr(c,55) if use_hma else None

    bs,be,de = SESSIONS[session_name]
    trades=[]; skipped=0; boxes=0; n=len(c); i=0

    # For speed, pre-group date→index ranges
    # We'll walk by unique dates rather than per-bar
    dates_arr=np.asarray(dates)
    uniq_dates=[]; day_ranges=[]
    if n==0: pass
    else:
        cur=dates_arr[0]; s=0
        for i_d in range(1,n):
            if dates_arr[i_d]!=cur:
                uniq_dates.append(cur); day_ranges.append((s,i_d-1))
                cur=dates_arr[i_d]; s=i_d
        uniq_dates.append(cur); day_ranges.append((s,n-1))

    for di,(ds,de_i) in enumerate(day_ranges):
        # bar indices for this date are ds..de_i
        m=mod[ds:de_i+1]
        # m is a numpy array of minute-of-day
        m = np.asarray(m)
        # box indices within this date slice
        box_mask = (m>=bs)&(m<be)
        if box_mask.sum()<3: continue
        b_hi=rH[ds:de_i+1][box_mask].max(); b_lo=rL[ds:de_i+1][box_mask].min()
        b_rng=b_hi-b_lo
        if b_rng<=0: continue
        boxes+=1
        # trade mask
        t_mask=(m>=be)&(m<de)
        if t_mask.sum()<2: continue
        t_idx=np.where(t_mask)[0]+ds  # absolute indices

        in_trade=False; side=None; ep=None; sl_=None; tp_=None; ei=None
        closed=False
        for gi in t_idx:
            hi=h[gi]; li=l[gi]; ci=c[gi]
            if in_trade:
                if side=='long':
                    if li<=sl_:
                        p=pnl_dol('long',ep,sl_); trades.append(Trade(dt[ei],dt[gi],'long',ep,sl_,sl_,tp_,p-RT_COMM,RT_COMM,'sl',gi-ei)); in_trade=False; closed=True; break
                    if hi>=tp_:
                        p=pnl_dol('long',ep,tp_); trades.append(Trade(dt[ei],dt[gi],'long',ep,tp_,sl_,tp_,p-RT_COMM,RT_COMM,'tp',gi-ei)); in_trade=False; closed=True; break
                else:
                    if hi>=sl_:
                        p=pnl_dol('short',ep,sl_); trades.append(Trade(dt[ei],dt[gi],'short',ep,sl_,sl_,tp_,p-RT_COMM,RT_COMM,'sl',gi-ei)); in_trade=False; closed=True; break
                    if li<=tp_:
                        p=pnl_dol('short',ep,tp_); trades.append(Trade(dt[ei],dt[gi],'short',ep,tp_,sl_,tp_,p-RT_COMM,RT_COMM,'tp',gi-ei)); in_trade=False; closed=True; break
                continue
            # filters
            if use_chop:
                s0=max(ds,gi-chop_bars+1)
                if rH[s0:gi+1].max()-rL[s0:gi+1].min()<chop_min: continue
            ok=True
            if use_ta:
                if ta[gi] != ('long' if (ci>b_hi) else 'short'): ok=False
            if use_hma and ok:
                # direction depends on breakout direction
                want='long' if (ci>b_hi) else 'short'
                if hm[gi]!=want: ok=False
            if use_rav and ok:
                want='long' if (ci>b_hi) else 'short'
                if rav[gi]!=want: ok=False
            if not ok:
                skipped+=1; continue

            # breakout long
            if ci>b_hi:
                spt=sp[gi] if sp[gi]>0 else 10
                ep=ci+(spt*POINT/2)+ADVERSE_SLIP
                sl_=b_lo; tp_=ep+b_rng*rr; ei=gi; in_trade=True; side='long'; continue
            if ci<b_lo:
                spt=sp[gi] if sp[gi]>0 else 10
                ep=ci-(spt*POINT/2)-ADVERSE_SLIP
                sl_=b_hi; tp_=ep-b_rng*rr; ei=gi; in_trade=True; side='short'; continue
        if in_trade:
            gi=t_idx[-1]; ex=c[gi]; p=pnl_dol(side,ep,ex)
            trades.append(Trade(dt[ei],dt[gi],side,ep,ex,sl_,tp_,p-RT_COMM,RT_COMM,'eod',gi-ei))

    return _stats(trades,boxes,skipped,tf_minutes,candle_type,session_name,use_ta,use_hma,use_rav,use_chop,ta_length)

def _stats(trades,boxes,skipped,tf,ct,sess,ta_,hm_,rv_,ch_,ta_len):
    if not trades:
        return dict(config=dict(tf=f'M{tf}',candle_type=ct,session=sess,trend_ali=ta_,hma=hm_,ravand=rv_,chop=ch_,ta_len=ta_len),
                    n_trades=0,n_boxes=boxes,skipped=skipped)
    p=np.array([t.pnl for t in trades])
    w=p[p>0]; ls=p[p<=0]; n=len(p); gw=w.sum(); gl=abs(ls.sum())
    eq=np.cumsum(p); mdd=-(eq-np.maximum.accumulate(eq)).min()
    reasons={}; sides={}
    for t in trades: reasons[t.reason]=reasons.get(t.reason,0)+1; sides[t.side]=sides.get(t.side,0)+1
    span=(pd.Timestamp(trades[-1].exit_time)-pd.Timestamp(trades[0].entry_time)).days or 90
    return dict(config=dict(tf=f'M{tf}',candle_type=ct,session=sess,trend_ali=ta_,hma=hm_,ravand=rv_,chop=ch_,ta_len=ta_len),
                n_trades=n,n_wins=len(w),n_losses=len(ls),
                wr=round(len(w)/n*100,1), pf=round(gw/gl,2) if gl>0 else 9.99,
                total_pnl=round(p.sum(),2), max_dd=round(mdd,2),
                avg_win=round(w.mean(),2) if len(w) else 0,
                avg_loss=round(ls.mean(),2) if len(ls) else 0,
                best=round(p.max(),2), worst=round(p.min(),2),
                avg_bars=round(np.mean([t.bars for t in trades]),1),
                tpm=round(n/max(span/30,0.5),1),
                n_boxes=boxes, skipped=skipped, reasons=reasons, sides=sides,
                expectancy=round(p.mean(),2))

def main():
    base=os.path.dirname(os.path.abspath(__file__))
    data=os.path.join(base,'..','..','data')
    m5=load_raw(os.path.join(data,'raw','GOLD m5.txt'))
    m1=load_raw(os.path.join(data,'raw','GOLD m1.txt'))
    t_min=max(m5['dt'].min(),m1['dt'].min()); t_max=min(m5['dt'].max(),m1['dt'].max())
    m5=m5[(m5['dt']>=t_min)&(m5['dt']<=t_max)].reset_index(drop=True)
    m1=m1[(m1['dt']>=t_min)&(m1['dt']<=t_max)].reset_index(drop=True)
    print(f"Range: {t_min} → {t_max}  ({len(m5)} M5, {len(m1)} M1)")
    m3=resample(m1,3); m18=resample(m5,18); h1=resample(m5,60)
    m18_ha=ha_transform(m18); h1_ha=ha_transform(h1)

    def fr(tf): return m3 if tf==3 else m5
    tfs=[3,5]; cts=['ca','ha']; sess=list(SESSIONS.keys())

    R={}
    def run(name, ta_len=60, ta_mult=6.0, ta_on=True, hm_on=True, rv_on=True, ch_on=True):
        res=[]
        for tf,ct,ss in product(tfs,cts,sess):
            r=run_srb(fr(tf),m18_ha,h1_ha,tf,ct,ss,ta_on,hm_on,rv_on,ch_on,ta_length=ta_len,ta_mult=ta_mult)
            res.append(r); _pr(r,label=name)
        R[name]=res
        print()

    print("="*120)
    print("BASELINE (no filters, just box breakout)")
    print("="*120)
    run("baseline", ta_on=False,hm_on=False,rv_on=False,ch_on=False)

    print("="*120)
    print("ALL FILTERS — trend_ali default L=60*6=360, HMA slope L=55, RAVAND M18+H1 HA, chop 10bars>=$10")
    print("="*120)
    run("all_default_ta360", ta_len=60, ta_mult=6.0)

    print("="*120)
    print("ALL FILTERS — trend_ali shorter L=14*6=84, rest same")
    print("="*120)
    run("all_short_ta84", ta_len=14, ta_mult=6.0)

    print("="*120)
    print("ALL FILTERS — trend_ali L=20*6=120 (10h on M5, 6h on M3), rest same")
    print("="*120)
    run("all_med_ta120", ta_len=20, ta_mult=6.0)

    # Ablation on best TF/ctype/session candidate (M5 ca London_to_NY)
    print("="*120)
    print("ABLATION: M5 ca London_to_NY with default TA=360")
    print("="*120)
    abl=[]
    for ta,hm,rv,ch in [(0,0,0,0),(1,0,0,0),(0,1,0,0),(0,0,1,0),(0,0,0,1),
                        (1,1,0,0),(1,0,1,0),(1,0,0,1),(0,1,1,1),(1,1,1,1)]:
        r=run_srb(m5,m18_ha,h1_ha,5,'ca','London_to_NY',bool(ta),bool(hm),bool(rv),bool(ch),ta_length=60,ta_mult=6.0)
        abl.append(r); _pr(r,label=f'TA={ta} HMA={hm} RAV={rv} CHP={ch}')
    R['ablation_m5_ca_l2ny']=abl

    out=os.path.join(base,'srb_pro_results.json')
    def _ser(o):
        if isinstance(o,(np.floating,np.integer)): return float(o)
        if isinstance(o,np.ndarray): return o.tolist()
        if isinstance(o,dict): return {str(k):_ser(v) for k,v in o.items()}
        if isinstance(o,list): return [_ser(x) for x in o]
        if isinstance(o,(pd.Timestamp,)): return str(o)
        return o
    with open(out,'w') as f: json.dump(_ser(R),f,indent=2,default=str)
    print(f"\nSaved → {out}")

def _pr(r,label=''):
    c=r['config']
    if r.get('n_trades',0)==0:
        print(f"  {c['tf']:>3} {c['candle_type']:>2} {c['session']:<14} {label:<24} n=0     boxes={r.get('n_boxes',0):>3}  skipped={r.get('skipped',0)}")
        return
    print(f"  {c['tf']:>3} {c['candle_type']:>2} {c['session']:<14} {label:<24} "
          f"n={r['n_trades']:>4}  WR={r['wr']:>5.1f}%  PF={r['pf']:>5.2f}  "
          f"PnL=${r['total_pnl']:>9.2f}  DD=${r['max_dd']:>7.2f}  "
          f"TPM={r['tpm']:>5.1f}  E/T=${r['expectancy']:>6.2f}  "
          f"avW=${r['avg_win']:>6.2f} avL=${r['avg_loss']:>6.2f}  {r['reasons']}")

if __name__=='__main__': main()
