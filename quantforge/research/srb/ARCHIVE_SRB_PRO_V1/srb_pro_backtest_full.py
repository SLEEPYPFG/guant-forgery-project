"""Run SRB on full M5 dataset (Jan 2025 - Jun 2026, 100k bars ≈ 17 months).
M3 is not supported here (we don't have full-history M1)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from srb_pro_backtest import *
from srb_pro_backtest import _pr

def main():
    base=os.path.dirname(os.path.abspath(__file__))
    data=os.path.join(base,'..','..','data')
    m5_full=load_raw(os.path.join(data,'raw','GOLD m5.txt'))
    print(f"Full M5 range: {m5_full['dt'].min()} → {m5_full['dt'].max()}  ({len(m5_full)} bars, {(m5_full['dt'].max()-m5_full['dt'].min()).days} days)")

    m18=resample(m5_full,18); h1=resample(m5_full,60)
    m18_ha=ha_transform(m18); h1_ha=ha_transform(h1)

    cts=['ca','ha']; sessions=list(SESSIONS.keys())
    R={}
    def run(name, tf, ta_len=60, ta_mult=6.0, ta_on=True, hm_on=True, rv_on=True, ch_on=True):
        res=[]
        for ct,ss in product(cts,sessions):
            r=run_srb(m5_full if tf==5 else None, m18_ha, h1_ha, tf, ct, ss,
                      ta_on,hm_on,rv_on,ch_on, ta_length=ta_len, ta_mult=ta_mult)
            res.append(r); _pr(r,label=name)
        R[name]=res; print()

    print("="*120)
    print("FULL DATASET M5 BASELINE (no filters)")
    print("="*120)
    run("M5_baseline", 5, ta_on=False,hm_on=False,rv_on=False,ch_on=False)

    print("="*120)
    print("FULL DATASET M5 ALL FILTERS (default trend_ali L=60*6=360)")
    print("="*120)
    run("M5_all_default_ta360", 5, ta_len=60, ta_mult=6.0)

    print("="*120)
    print("FULL DATASET M5 ALL FILTERS (trend_ali L=14*6=84)")
    print("="*120)
    run("M5_all_short_ta84", 5, ta_len=14, ta_mult=6.0)

    print("="*120)
    print("FULL DATASET M5 ABLATION (ha London_to_NY with TA=360 filters) — best cell candidate")
    print("="*120)
    abl=[]
    for ta,hm,rv,ch in [(0,0,0,0),(1,0,0,0),(0,1,0,0),(0,0,1,0),(0,0,0,1),
                        (1,1,0,0),(1,0,1,0),(1,0,0,1),(0,1,1,1),(1,1,1,1)]:
        r=run_srb(m5_full,m18_ha,h1_ha,5,'ha','London_to_NY',bool(ta),bool(hm),bool(rv),bool(ch),ta_length=60,ta_mult=6.0)
        abl.append(r); _pr(r,label=f'TA={ta} HMA={hm} RAV={rv} CHP={ch}')
    R['M5_ha_l2ny_ablation']=abl

    print()
    print("="*120)
    print("FULL DATASET M5 ABLATION ca London")
    print("="*120)
    abl2=[]
    for ta,hm,rv,ch in [(0,0,0,0),(1,0,0,0),(1,1,0,0),(1,0,1,0),(1,0,0,1),(1,1,1,1)]:
        r=run_srb(m5_full,m18_ha,h1_ha,5,'ca','London',bool(ta),bool(hm),bool(rv),bool(ch),ta_length=60,ta_mult=6.0)
        abl2.append(r); _pr(r,label=f'TA={ta} HMA={hm} RAV={rv} CHP={ch}')
    R['M5_ca_london_ablation']=abl2

    out=os.path.join(base,'srb_pro_full_results.json')
    def _ser(o):
        if isinstance(o,(np.floating,np.integer)): return float(o)
        if isinstance(o,np.ndarray): return o.tolist()
        if isinstance(o,dict): return {str(k):_ser(v) for k,v in o.items()}
        if isinstance(o,list): return [_ser(x) for x in o]
        return o
    with open(out,'w') as f: json.dump(_ser(R),f,indent=2,default=str)
    print(f"\nSaved → {out}")

if __name__=='__main__': main()
