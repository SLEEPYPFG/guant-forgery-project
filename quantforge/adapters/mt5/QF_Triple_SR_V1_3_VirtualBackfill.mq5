// QuantForge Triple SR V1.3.0-RC1 historical VIRTUAL execution backfill.
// READ-ONLY SCRIPT: no broker order API, no position/order modification.
// Adds ER14 efficiency-ratio entry filter (>=InpErMin) to the V1.2.2 logic.
// Exits set to HX002 profile (SL12/TP12/lock1/delay12/trig3/step4/max60).
// Produces a CSV that must be reconciled to bit-parity with
// core/canonical_runs.py run_triple_v1_3_rc1() before any demo step.
#property strict
#property version "1.300"
#property script_show_inputs

input string InpSymbol="XAUUSD_o";
input ENUM_TIMEFRAMES InpTimeframe=PERIOD_M5;
input datetime InpFromServer=D'2026.06.01 04:00';
input datetime InpToServer=0;            // 0 = now
input int InpServerUtcOffsetHours=3;
input double InpLots=0.01;
input double InpSpreadPrice=0.22;        // real-median observed; use 0.35 for mock
input double InpSlippagePrice=0.03;
input double InpRoundTurnCommissionPerLot=10.0;
// --- HX002 exits ---
input double InpStopDistance=12.0;
input double InpActivationDistance=12.0;
input double InpRunnerLock=1.0;
input int InpTrailDelayBars=12;
input double InpTrailTrigger=3.0;
input double InpTrailStep=4.0;
input int InpMaxHoldBars=60;
// --- V1.3 ER filter ---
input int InpErLength=14;
input double InpErMin=0.20;
input string InpCsvFile="QF_Triple_SR_V1_3_VirtualBackfill.csv";
// --- Signal (unchanged from V1.2.2) ---
input int InpTiaLength=52;
input int InpFastHalfTrend=2;
input int InpSlowHalfTrend=4;
input int InpMovementLength=10;
input double InpMovementMinimum=20.0;
input int InpAtrLength=14;
input double InpMaxTiaExtensionAtr=1.5;

string gs="";int fh=INVALID_HANDLE;
bool pos=false,runner=false;int side=0,bars=0,actbars=0;
double entry=0,stop=0,extreme=0;
int signals=0,entries=0,exits=0,rejected=0,rollflat=0;
bool closedThisBar=false;
double swapAccrued=0.0;datetime lastSwapCheck=0;

double HH(const MqlRates&r[],int i,int l){int a=MathMax(0,i-l+1);double x=r[a].high;for(int k=a+1;k<=i;k++)if(r[k].high>x)x=r[k].high;return x;}
double LL(const MqlRates&r[],int i,int l){int a=MathMax(0,i-l+1);double x=r[a].low;for(int k=a+1;k<=i;k++)if(r[k].low<x)x=r[k].low;return x;}
double SMAH(const MqlRates&r[],int i,int l){if(i<l-1)return EMPTY_VALUE;double x=0;for(int k=i-l+1;k<=i;k++)x+=r[k].high;return x/l;}
double SMAL(const MqlRates&r[],int i,int l){if(i<l-1)return EMPTY_VALUE;double x=0;for(int k=i-l+1;k<=i;k++)x+=r[k].low;return x/l;}
void HT(const MqlRates&r[],int n,int a,int&d[]){ArrayResize(d,n);d[0]=0;int next=0;double maxl=r[0].low,minh=r[0].high;for(int i=1;i<n;i++){double hi=HH(r,i,a),lo=LL(r,i,a),h=SMAH(r,i,a),l=SMAL(r,i,a);if(next==1){maxl=MathMax(maxl,lo);if(h!=EMPTY_VALUE&&h<maxl&&r[i].close<r[i-1].low){d[i]=1;next=0;minh=r[i].high;}else d[i]=d[i-1];}else{minh=MathMin(minh,hi);if(l!=EMPTY_VALUE&&l>minh&&r[i].close>r[i-1].high){d[i]=0;next=1;maxl=r[i].low;}else d[i]=d[i-1];}}}
double ER(const MqlRates&r[],int i,int len){if(i<len)return 0.0;double net=MathAbs(r[i].close-r[i-len].close),sum=0.0;for(int k=i-len+1;k<=i;k++)sum+=MathAbs(r[k].close-r[k-1].close);if(sum<1e-9)return 0.0;return net/sum;}
void Log(const string ev,datetime st,double px,const string note){datetime ut=st-InpServerUtcOffsetHours*3600;string sd=(side==1?"LONG":side==-1?"SHORT":"FLAT");if(fh!=INVALID_HANDLE)FileWrite(fh,ev,TimeToString(st,TIME_DATE|TIME_MINUTES),TimeToString(ut,TIME_DATE|TIME_MINUTES),sd,px,entry,stop,bars,(runner?"true":"false"),note);}
void AccrueSwap(datetime from,datetime to){if(!pos||to<=from)return;datetime d=StringToTime(TimeToString(from,TIME_DATE));for(d+=86400;d<=to;d+=86400){MqlDateTime st;TimeToStruct(d,st);int mult=(st.day_of_week==3?3:1);double points=(side==1?-89.136:3.45);swapAccrued+=points*InpLots*mult;Log("VIRTUAL_SWAP",d,0,"accrued="+DoubleToString(swapAccrued,4));}}
void CloseVirtual(datetime t,double px,const string why){double pnl=(px-entry)*side*InpLots*100.0-InpRoundTurnCommissionPerLot*InpLots+swapAccrued;Log("VIRTUAL_EXIT_"+why,t,px,"pnl="+DoubleToString(pnl,2));pos=false;runner=false;side=0;bars=0;actbars=0;closedThisBar=true;swapAccrued=0.0;lastSwapCheck=0;exits++;if(why=="ROLLOVER_FLAT")rollflat++;}
void ProcessBar(const MqlRates&b){if(!pos)return;bars++;bool sh=(side==1?b.low<=stop:b.high>=stop),ah=(!runner&&(side==1?b.high>=entry+InpActivationDistance:b.low<=entry-InpActivationDistance));if(sh){CloseVirtual(b.time,stop-side*InpSlippagePrice,(ah?"STOP_TIE":"STOP"));return;}if(!runner&&ah){runner=true;actbars=0;extreme=(side==1?b.high:b.low);stop=entry+side*InpRunnerLock;Log("RUNNER_ACTIVATED",b.time,stop,"stop live next bar");}else if(runner){actbars++;extreme=(side==1?MathMax(extreme,b.high):MathMin(extreme,b.low));if(actbars>=InpTrailDelayBars){double p=(extreme-entry)*side;int st=(p>=InpTrailTrigger?(int)MathFloor(p/InpTrailTrigger):0);double cand=entry+side*(InpRunnerLock+st*InpTrailStep);stop=(side==1?MathMax(stop,MathMin(cand,extreme-_Point)):MathMin(stop,MathMax(cand,extreme+_Point)));Log("TRAIL_UPDATE",b.time,stop,"virtual");}}if(pos&&bars>=InpMaxHoldBars)CloseVirtual(b.time,b.close-side*InpSlippagePrice,"TIME");}

void OnStart(){if(InpTimeframe!=PERIOD_M5){Print("QF_V1_3_BACKFILL ERROR M5 only");return;}gs=(InpSymbol==""?_Symbol:InpSymbol);if(!SymbolSelect(gs,true)){Print("QF_V1_3_BACKFILL ERROR symbol");return;}MqlRates r[];ArraySetAsSeries(r,false);datetime toSv=(InpToServer==0?iTime(gs,InpTimeframe,0):InpToServer);int n=CopyRates(gs,InpTimeframe,InpFromServer,toSv,r);if(n<250){Print("QF_V1_3_BACKFILL ERROR bars="+IntegerToString(n));return;}
 FileDelete(InpCsvFile);fh=FileOpen(InpCsvFile,FILE_WRITE|FILE_CSV|FILE_ANSI,',');if(fh==INVALID_HANDLE){Print("QF_V1_3_BACKFILL CSV ERROR");return;}FileWrite(fh,"event","server_time","utc_time","side","virtual_price","entry","stop","bars","runner","note");
 double ho[],hc[],hh[],hl[],to[],tc[],th[],tl[],at[];ArrayResize(ho,n);ArrayResize(hc,n);ArrayResize(hh,n);ArrayResize(hl,n);ArrayResize(to,n);ArrayResize(tc,n);ArrayResize(th,n);ArrayResize(tl,n);ArrayResize(at,n);double ae=2.0/(InpTiaLength+1.0),aa=1.0/InpAtrLength;
 for(int i=0;i<n;i++){hc[i]=(r[i].open+r[i].high+r[i].low+r[i].close)/4.0;ho[i]=(i==0?(r[i].open+r[i].close)/2.0:(ho[i-1]+hc[i-1])/2.0);hh[i]=MathMax(r[i].high,MathMax(ho[i],hc[i]));hl[i]=MathMin(r[i].low,MathMin(ho[i],hc[i]));to[i]=(i==0?ho[i]:to[i-1]+ae*(ho[i]-to[i-1]));tc[i]=(i==0?hc[i]:tc[i-1]+ae*(hc[i]-tc[i-1]));th[i]=(i==0?hh[i]:th[i-1]+ae*(hh[i]-th[i-1]));tl[i]=(i==0?hl[i]:tl[i-1]+ae*(hl[i]-tl[i-1]));double tr=(i==0?r[i].high-r[i].low:MathMax(r[i].high-r[i].low,MathMax(MathAbs(r[i].high-r[i-1].close),MathAbs(r[i].low-r[i-1].close))));at[i]=(i==0?tr:at[i-1]+aa*(tr-at[i-1]));}
 int f[],s[];HT(r,n,InpFastHalfTrend,f);HT(r,n,InpSlowHalfTrend,s);bool lf=false,sf=false;PrintFormat("QF_V1_3_BACKFILL BEGIN symbol=%s bars=%d ER>=%.2f exits SL%.0f/TP%.0f/lock%.0f/d%db/tr%.0f/st%.0f/m%db",gs,n,InpErMin,InpStopDistance,InpActivationDistance,InpRunnerLock,InpTrailDelayBars,InpTrailTrigger,InpTrailStep,InpMaxHoldBars);
 for(int i=200;i<n;i++){closedThisBar=false;if(pos){AccrueSwap(lastSwapCheck,r[i].time);lastSwapCheck=r[i].time;}MqlDateTime now;TimeToStruct(r[i].time,now);if(pos&&now.hour==23&&now.min==55)CloseVirtual(r[i].time,r[i].open-side*(InpSpreadPrice/2.0+InpSlippagePrice),"ROLLOVER_FLAT");else ProcessBar(r[i]);int b=i-1;if(f[b]!=0||s[b]!=0)lf=false;if(f[b]!=1||s[b]!=1)sf=false;double mv=HH(r,b,InpMovementLength)-LL(r,b,InpMovementLength),blo=MathMin(r[b].open,r[b].close),bhi=MathMax(r[b].open,r[b].close),le=(blo-th[b])/at[b],se=(tl[b]-bhi)/at[b];bool lq=f[b]==0&&s[b]==0&&tc[b]>to[b]&&blo>tc[b]&&blo>th[b]&&mv>InpMovementMinimum&&le<=InpMaxTiaExtensionAtr;bool sq=f[b]==1&&s[b]==1&&tc[b]<=to[b]&&bhi<tc[b]&&bhi<tl[b]&&mv>InpMovementMinimum&&se<=InpMaxTiaExtensionAtr;int sig=0;double ex=EMPTY_VALUE;if(lq&&!lf){sig=1;ex=le;lf=true;}else if(sq&&!sf){sig=-1;ex=se;sf=true;}if(sig!=0){signals++;double er=ER(r,b,InpErLength);if(er<InpErMin){Log("VIRTUAL_SIGNAL_FILTERED_ER",r[i].time,0,"er="+DoubleToString(er,3)+" ext="+DoubleToString(ex,6));}else if(now.hour==23&&now.min==55){Log("SIGNAL_BLOCKED_ROLLOVER",r[i].time,0,"extension="+DoubleToString(ex,6));}else if(pos){rejected++;Log("SIGNAL_REJECT_ACTIVE",r[i].time,0,"extension="+DoubleToString(ex,6));}else if(closedThisBar){rejected++;Log("SIGNAL_REJECT_EXIT_SAME_BAR",r[i].time,0,"causal no-reentry");}else{pos=true;side=sig;entry=r[i].open+side*(InpSpreadPrice/2.0+InpSlippagePrice);stop=entry-side*InpStopDistance;extreme=entry;bars=0;runner=false;swapAccrued=0.0;lastSwapCheck=r[i].time;entries++;Log("VIRTUAL_ENTRY",r[i].time,entry,"er="+DoubleToString(er,3)+" extension="+DoubleToString(ex,6));}}}
 if(pos)Log("VIRTUAL_OPEN_AT_END",r[n-1].time,r[n-1].close,"unrealized");FileClose(fh);PrintFormat("QF_V1_3_BACKFILL END signals=%d entries=%d exits=%d rejected=%d rollover_flat=%d csv=%s (read-only; no orders sent)",signals,entries,exits,rejected,rollflat,InpCsvFile);}
