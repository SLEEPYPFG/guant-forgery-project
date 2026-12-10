from pathlib import Path
import sys,json,importlib.util,numpy as np
ROOT=Path(__file__).parents[2];sys.path.insert(0,str(ROOT))
from core.data import load_ohlc
s=importlib.util.spec_from_file_location('v8',ROOT/'research/indicators/test_v8_live.py');v8=importlib.util.module_from_spec(s);s.loader.exec_module(v8)
def sim(df, name, sl,tp,delay):
 equity=10000.;peak=equity;maxdd=0.;tr=[];pos=None; sig=df.exec_signal.to_numpy();o,h,l,c=[df[k].to_numpy() for k in ('open','high','low','close')]
 spread=.30;slip=.10;contract=100.;riskpct=.005
 for i in range(1,len(df)):
  if pos:
   pos['bars']+=1;side=pos['side']; stop=pos['stop'];target=pos['target'];stop_hit=(l[i]<=stop if side==1 else h[i]>=stop);target_hit=(h[i]>=target if side==1 else l[i]<=target)
   exit_px=None;reason=None
   # Existing stop is evaluated before any current-bar trail change.
   if stop_hit: exit_px=stop-side*slip;reason='stop_tie' if target_hit and not pos['partial'] else 'stop'
   elif target_hit and not pos['partial']:
    a=pos['lots']*.20; pnl=(target-pos['entry'])*side*a*contract-5*a;equity+=pnl;pos['realized']=pnl;pos['partial']=True;pos['tpbar']=i;pos['stop']=pos['entry']+side*1.;pos['extreme']=h[i] if side==1 else l[i]
   elif pos['partial']:
    # Trail updated after stop check, becomes live next candle.
    extreme=max(pos['extreme'],h[i]) if side==1 else min(pos['extreme'],l[i]);pos['extreme']=extreme
    if i-pos['tpbar']>=delay:
     adv=(extreme-pos['entry'])*side;steps=int((adv-3)/3)+1 if adv>=3 else 0;candidate=pos['entry']+side*(1+steps*4)
     if side==1: pos['stop']=max(pos['stop'],min(candidate,extreme-1))
     else: pos['stop']=min(pos['stop'],max(candidate,extreme+1))
   if exit_px is None and pos['bars']>=120: exit_px=c[i]-side*slip;reason='time'
   if exit_px is not None:
    lots=pos['lots']*(.8 if pos['partial'] else 1); pnl=(exit_px-pos['entry'])*side*lots*contract-5*lots;equity+=pnl;total=pos.get('realized',0)+pnl;tr.append(total);pos=None
  elif sig[i]!=0:
   side=int(sig[i]);lots=10000*riskpct/(sl*contract);entry=o[i]+side*(spread/2+slip);pos={'side':side,'entry':entry,'stop':entry-side*sl,'target':entry+side*tp,'lots':lots,'partial':False,'bars':0}
  peak=max(peak,equity);maxdd=max(maxdd,(peak-equity)/peak*100 if peak else 0)
 arr=np.array(tr);wins=arr[arr>0];loss=arr[arr<0];return {'profile':name,'trades':len(arr),'return_pct':(equity/10000-1)*100,'max_drawdown_pct':maxdd,'win_rate':len(wins)/len(arr) if len(arr) else 0,'pf':wins.sum()/abs(loss.sum()) if len(loss) else None,'end_equity':equity}
df,m=load_ohlc(ROOT/'data/raw/GOLD m5.txt');x=v8.build(df,False);out={'data':m,'method':'Common causal V8 entry stream. Fixed-risk 20/80 barbell, next-bar entry, cost model, stop-first ties. Newly tightened runner stops only become active on a subsequent bar. This is an order-management comparison, not Pine performance certification.','results':[sim(x,'V8 BT: SL24 / TP36 / delay7',24,36,7),sim(x,'V8 LIVE: SL8 / TP8 / delay0',8,8,0)]};p=ROOT/'reports/indicator_audits/V8_BT_vs_LIVE_order_test.json';p.write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
