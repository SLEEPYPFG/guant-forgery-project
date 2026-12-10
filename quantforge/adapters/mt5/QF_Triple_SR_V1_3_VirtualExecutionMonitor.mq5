// QuantForge Triple SR V1.3.0-RC1 -- READ-ONLY virtual execution monitor.
// It never sends, modifies, or closes broker orders. It writes a virtual ledger.
// V1.3 = V1.2.2 signal logic + HX002 exits (SL12/TP12/lock1/delay12/trig3/step4/max60)
//        + ER14 >= 0.20 efficiency-ratio entry filter.
#property strict
#property version "1.300"
#property description "Read-only virtual execution monitor V1.3. No broker orders."

input string InpSymbol="XAUUSD_o";
input ENUM_TIMEFRAMES InpTimeframe=PERIOD_M5;
input int InpLookbackBars=1200;
input int InpServerUtcOffsetHours=3;
input double InpVirtualLots=0.01;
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
// --- Costs ---
input double InpAdverseSlippagePrice=0.03;
input double InpRoundTurnCommissionPerLot=10.0;
input bool InpWriteCsv=true;
input string InpCsvFile="QF_Triple_SR_V1_3_VirtualMonitor.csv";
// --- Signal (unchanged) ---
input int InpTiaLength=52;
input int InpFastHalfTrend=2;
input int InpSlowHalfTrend=4;
input int InpMovementLength=10;
input double InpMovementMinimum=20.0;
input int InpAtrLength=14;
input double InpMaxTiaExtensionAtr=1.5;

string gSymbol=""; datetime gLastBar=0;
bool gPos=false,gRunner=false,closedThisBar=false; int gSide=0,gBars=0,gActivationBars=0;
double gEntry=0,gStop=0,gExtreme=0,gSwap=0;datetime gLastSwapCheck=0;
datetime gEntryTime=0;

void Csv(const string event_name,const datetime server_time,const string side,const double price,const string note)
{
 datetime utc=server_time-InpServerUtcOffsetHours*3600;
 PrintFormat("QF_TRIPLE_V13 event=%s server=%s utc=%s side=%s price=%.5f %s",event_name,TimeToString(server_time,TIME_DATE|TIME_MINUTES),TimeToString(utc,TIME_DATE|TIME_MINUTES),side,price,note);
 if(!InpWriteCsv)return;
 int h=FileOpen(InpCsvFile,FILE_READ|FILE_WRITE|FILE_CSV|FILE_ANSI,',');if(h==INVALID_HANDLE){Print("QF_TRIPLE_V13 CSV_ERROR="+IntegerToString(GetLastError()));return;}
 if(FileSize(h)==0)FileWrite(h,"event","server_time","utc_time","symbol","side","virtual_price","entry","stop","bars","runner","swap_usd","note");
 FileSeek(h,0,SEEK_END);FileWrite(h,event_name,TimeToString(server_time,TIME_DATE|TIME_MINUTES),TimeToString(utc,TIME_DATE|TIME_MINUTES),gSymbol,side,price,gEntry,gStop,gBars,(gRunner?"true":"false"),gSwap,note);FileClose(h);
}
double HH(const MqlRates &r[],const int i,const int len){int a=MathMax(0,i-len+1);double x=r[a].high;for(int k=a+1;k<=i;k++)if(r[k].high>x)x=r[k].high;return x;}
double LL(const MqlRates &r[],const int i,const int len){int a=MathMax(0,i-len+1);double x=r[a].low;for(int k=a+1;k<=i;k++)if(r[k].low<x)x=r[k].low;return x;}
double SMAH(const MqlRates &r[],const int i,const int len){if(i<len-1)return EMPTY_VALUE;double s=0;for(int k=i-len+1;k<=i;k++)s+=r[k].high;return s/len;}
double SMAL(const MqlRates &r[],const int i,const int len){if(i<len-1)return EMPTY_VALUE;double s=0;for(int k=i-len+1;k<=i;k++)s+=r[k].low;return s/len;}
void HT(const MqlRates &r[],const int n,const int amp,int &d[])
{ ArrayResize(d,n);d[0]=0;int next=0;double maxl=r[0].low,minh=r[0].high;
 for(int i=1;i<n;i++){double hi=HH(r,i,amp),lo=LL(r,i,amp),hma=SMAH(r,i,amp),lma=SMAL(r,i,amp);
  if(next==1){maxl=MathMax(lo,maxl);if(hma!=EMPTY_VALUE&&hma<maxl&&r[i].close<r[i-1].low){d[i]=1;next=0;minh=r[i].high;}else d[i]=d[i-1];}
  else{minh=MathMin(hi,minh);if(lma!=EMPTY_VALUE&&lma>minh&&r[i].close>r[i-1].high){d[i]=0;next=1;maxl=r[i].low;}else d[i]=d[i-1];}}}
double ER(const MqlRates &r[],int i,int len){if(i<len)return 0.0;double net=MathAbs(r[i].close-r[i-len].close),sum=0.0;for(int k=i-len+1;k<=i;k++)sum+=MathAbs(r[k].close-r[k-1].close);if(sum<1e-9)return 0.0;return net/sum;}
int Candidate(const MqlRates &r[],const int n,double &extension,double &er_value)
{
 int current=n-1;double hao[],hac[],hah[],hal[],to[],tc[],th[],tl[],at[];
 ArrayResize(hao,n);ArrayResize(hac,n);ArrayResize(hah,n);ArrayResize(hal,n);ArrayResize(to,n);ArrayResize(tc,n);ArrayResize(th,n);ArrayResize(tl,n);ArrayResize(at,n);
 double ae=2.0/(InpTiaLength+1.0),aa=1.0/InpAtrLength;
 for(int i=0;i<n;i++){hac[i]=(r[i].open+r[i].high+r[i].low+r[i].close)/4.0;hao[i]=(i==0?(r[i].open+r[i].close)/2.0:(hao[i-1]+hac[i-1])/2.0);hah[i]=MathMax(r[i].high,MathMax(hao[i],hac[i]));hal[i]=MathMin(r[i].low,MathMin(hao[i],hac[i]));to[i]=(i==0?hao[i]:to[i-1]+ae*(hao[i]-to[i-1]));tc[i]=(i==0?hac[i]:tc[i-1]+ae*(hac[i]-tc[i-1]));th[i]=(i==0?hah[i]:th[i-1]+ae*(hah[i]-th[i-1]));tl[i]=(i==0?hal[i]:tl[i-1]+ae*(hal[i]-tl[i-1]));double tr=(i==0?r[i].high-r[i].low:MathMax(r[i].high-r[i].low,MathMax(MathAbs(r[i].high-r[i-1].close),MathAbs(r[i].low-r[i-1].close))));at[i]=(i==0?tr:at[i-1]+aa*(tr-at[i-1]));}
 int f[],s[];HT(r,n,InpFastHalfTrend,f);HT(r,n,InpSlowHalfTrend,s);bool lf=false,sf=false;int out=0;extension=EMPTY_VALUE;er_value=EMPTY_VALUE;
 for(int i=200;i<=current;i++){int b=i-1;if(f[b]!=0||s[b]!=0)lf=false;if(f[b]!=1||s[b]!=1)sf=false;double mv=HH(r,b,InpMovementLength)-LL(r,b,InpMovementLength),blo=MathMin(r[b].open,r[b].close),bhi=MathMax(r[b].open,r[b].close),le=(blo-th[b])/at[b],se=(tl[b]-bhi)/at[b];bool lq=f[b]==0&&s[b]==0&&tc[b]>to[b]&&blo>tc[b]&&blo>th[b]&&mv>InpMovementMinimum&&le<=InpMaxTiaExtensionAtr;bool sq=f[b]==1&&s[b]==1&&tc[b]<=to[b]&&bhi<tc[b]&&bhi<tl[b]&&mv>InpMovementMinimum&&se<=InpMaxTiaExtensionAtr;
  if(lq&&!lf){if(i==current){out=1;extension=le;er_value=ER(r,b,InpErLength);}lf=true;}
  else if(sq&&!sf){if(i==current){out=-1;extension=se;er_value=ER(r,b,InpErLength);}sf=true;}}
 return out;
}
void AccrueSwap(const datetime from,const datetime to){if(!gPos||to<=from)return;datetime d=StringToTime(TimeToString(from,TIME_DATE));for(d+=86400;d<=to;d+=86400){MqlDateTime st;TimeToStruct(d,st);int mult=(st.day_of_week==3?3:1);double points=(gSide==1?-89.136:3.45);gSwap+=points*InpVirtualLots*mult;Csv("VIRTUAL_SWAP",d,(gSide==1?"LONG":"SHORT"),0,"accrued="+DoubleToString(gSwap,4));}}
void ExitVirtual(const datetime t,const double px,const string reason)
{ double pnl=(px-gEntry)*gSide*InpVirtualLots*100.0-InpRoundTurnCommissionPerLot*InpVirtualLots+gSwap;string side=(gSide==1?"LONG":"SHORT");
 Csv("VIRTUAL_EXIT_"+reason,t,side,px,"pnl="+DoubleToString(pnl,2));gPos=false;gRunner=false;gSide=0;gBars=0;gActivationBars=0;closedThisBar=true;}
void ProcessClosedBar(const MqlRates &b)
{ if(!gPos)return;gBars++;bool stopHit=(gSide==1?b.low<=gStop:b.high>=gStop);bool activateHit=(!gRunner&&(gSide==1?b.high>=gEntry+InpActivationDistance:b.low<=gEntry-InpActivationDistance));
 if(stopHit){double px=gStop-gSide*InpAdverseSlippagePrice;ExitVirtual(b.time,px,(activateHit?"STOP_TIE":"STOP"));return;}
 if(!gRunner&&activateHit){gRunner=true;gActivationBars=0;gExtreme=(gSide==1?b.high:b.low);gStop=gEntry+gSide*InpRunnerLock;Csv("RUNNER_ACTIVATED",b.time,(gSide==1?"LONG":"SHORT"),gStop,"stop becomes live next bar");}
 else if(gRunner){gActivationBars++;gExtreme=(gSide==1?MathMax(gExtreme,b.high):MathMin(gExtreme,b.low));
  if(gActivationBars>=InpTrailDelayBars){double progress=(gExtreme-gEntry)*gSide;int steps=(progress>=InpTrailTrigger?(int)MathFloor(progress/InpTrailTrigger):0);
   double candidate=gEntry+gSide*(InpRunnerLock+steps*InpTrailStep);
   gStop=(gSide==1?MathMax(gStop,MathMin(candidate,gExtreme-_Point)):MathMin(gStop,MathMax(candidate,gExtreme+_Point)));
   Csv("TRAIL_UPDATE",b.time,(gSide==1?"LONG":"SHORT"),gStop,"virtual only");}}
 if(gPos&&gBars>=InpMaxHoldBars)ExitVirtual(b.time,b.close-gSide*InpAdverseSlippagePrice,"TIME");
}
void OnTick()
{ datetime now=iTime(gSymbol,InpTimeframe,0);if(now==0||now==gLastBar)return;gLastBar=now;
 MqlRates r[];ArraySetAsSeries(r,false);int n=CopyRates(gSymbol,InpTimeframe,0,InpLookbackBars,r);if(n<250)return;
 closedThisBar=false;if(gPos){AccrueSwap(gLastSwapCheck,r[n-1].time);gLastSwapCheck=r[n-1].time;}
 // V1.2.2 parity: rollover_flat fires AT BAR OPEN of 23:55 server = 20:55 UTC, BEFORE stop_hit.
 MqlDateTime nt;TimeToStruct(now,nt);MqlTick tick;SymbolInfoTick(gSymbol,tick);
 if(gPos&&nt.hour==23&&nt.min==55){double px=(gSide==1?tick.bid:tick.ask)-gSide*InpAdverseSlippagePrice;ExitVirtual(now,px,"ROLLOVER_FLAT");}
 ProcessClosedBar(r[n-2]);
 double ext=EMPTY_VALUE,er=EMPTY_VALUE;int side=Candidate(r,n,ext,er);if(side==0)return;
 if(er<InpErMin){Csv("SIGNAL_FILTERED_ER",now,(side==1?"LONG":"SHORT"),0,"er="+DoubleToString(er,3));return;}
 if(nt.hour==23&&nt.min==55){Csv("SIGNAL_BLOCKED_ROLLOVER",now,(side==1?"LONG":"SHORT"),0,"entry boundary blocked");return;}
 if(gPos){Csv("SIGNAL_REJECT_ACTIVE",now,(side==1?"LONG":"SHORT"),0,"one virtual position");return;}
 if(closedThisBar){Csv("SIGNAL_REJECT_EXIT_SAME_BAR",now,(side==1?"LONG":"SHORT"),0,"causal no-reentry");return;}
 gPos=true;gSide=side;gEntry=(side==1?tick.ask:tick.bid)+side*InpAdverseSlippagePrice;gStop=gEntry-side*InpStopDistance;gExtreme=gEntry;gBars=0;gRunner=false;gSwap=0;gLastSwapCheck=now;gEntryTime=now;
 Csv("VIRTUAL_ENTRY",now,(side==1?"LONG":"SHORT"),gEntry,"er="+DoubleToString(er,3)+" extension="+DoubleToString(ext,6));
}
int OnInit(){gSymbol=(InpSymbol==""?_Symbol:InpSymbol);if(!SymbolSelect(gSymbol,true)||InpTimeframe!=PERIOD_M5)return INIT_FAILED;Print("QF_TRIPLE_V13_VIRTUAL INIT read-only; no orders; symbol="+gSymbol);return INIT_SUCCEEDED;}
void OnDeinit(const int reason){Print("QF_TRIPLE_V13_VIRTUAL DEINIT reason="+IntegerToString(reason));}
