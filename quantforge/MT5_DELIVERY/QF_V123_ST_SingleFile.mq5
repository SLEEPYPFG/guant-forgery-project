// QuantForge Triple SR V1.2.3 FULL STACK -- Strategy Tester parity EA (SINGLE FILE).
// NO ORDERS. NO DEAL/POSITION/BALANCE API CALLS. Purely computes the
// strategy on the tester's historical bars and writes golden-schema CSVs
// for the Python parity gate.
//
// IMPORTANT: This is a SINGLE-FILE build. It contains the tier classifier
// inline. Do NOT also place QF_V1_2_3_Conviction.mqh anywhere -- it is not
// needed. Save this ONE file, compile it, run it.
//
// Outputs (MQL5/Files/QF_V123_ST_<scenario>/):
//   Ledger.csv   one row per closed virtual trade
//   Periods.csv  one row per quarterly 75/25 WD event
//   Equity.csv   one row per closed bar (cash/mtm/period)
//   Summary.txt  aggregate stats
//
// Set input InpScenario to "BEST", "BASE", "MID", or "WORST".
#property strict
#property version   "1.236"
#property description "QF V1.2.3 Full Stack Strategy-Tester parity EA (no orders, single file)"

#define V1_2_3_PARITY_VERSION "1.236"

// --- Inputs (locked defaults; scenario presets override spread/slip) ---
input string InpSymbol="";
input ENUM_TIMEFRAMES InpTimeframe=PERIOD_M5;
input int    InpLookbackBars=200000;
input string InpScenario="BASE";     // "BEST" | "BASE" | "MID" | "WORST"

// V1.2.2 parity-locked (frozen)
input int    InpTiaLength=52;
input int    InpFastHalfTrend=2;
input int    InpSlowHalfTrend=4;
input int    InpMovementLength=10;
input double InpMovementMinimum=20.0;
input int    InpAtrLength=14;
input double InpMaxTiaExtensionAtr=1.5;
input double InpStopDistance=16.0;
input double InpActivationDistance=16.0;
input double InpRunnerLock=1.0;
input int    InpTrailDelayBars=5;
input double InpTrailTrigger=3.0;
input double InpTrailStep=4.0;
input int    InpMaxHoldBars=72;

// V1.2.3 money management (frozen)
input double InpStartingEquity=1000.0;
input double InpBaseRiskPct=0.016;
input double InpTierAMult=2.0;
input double InpTierBMult=0.0;
input double InpTierCMult=1.0;
input int    InpPeriodDays=90;
input double InpWdFraction=0.75;
input double InpRetainFraction=0.25;
input double InpCircuitBrakePct=0.80;
input int    InpContractSizeOz=100;
input double InpMinLot=0.01;
input double InpLotStep=0.01;
input double InpMaxLot=1.0;

// Cost model (defaults; overridden by scenario into gSpread/gSlip below)
input double InpMockSpreadPrice=0.35;
input double InpAdverseSlippagePrice=0.03;
input double InpRoundTurnCommissionPerLot=10.0;
input double InpSwapLongPointsPerLot=-89.136;
input double InpSwapShortPointsPerLot=3.45;
input int    InpServerUtcOffsetHours=3;

double gSpread;   // set by ApplyScenario (live cost used in the engine)
double gSlip;     // set by ApplyScenario

// Conviction parameters (frozen)
input int    InpTrendAliHmaLength=360;
input int    InpTrendAliCompareShift=2;
input int    InpRavandH1Minutes=60;
input int    InpRavandM18Minutes=18;

// Reporting
input bool   InpDrawObjects=false;
input bool   InpWriteLedger=true;

// =====================================================================
//  INLINE CONVICTION (Tier classifier) - normally lives in the .mqh
// =====================================================================
double g_ta[];
int    g_rv[];
int    g_conv_n;

void WMA_array(const double &x[], int n, int p, double &out[]){
   ArrayResize(out,n); ArrayInitialize(out,EMPTY_VALUE);
   if(p<1||n<p) return;
   double denom=p*(p+1.0)/2.0;
   for(int i=p-1;i<n;i++){double num=0.0;for(int k=0;k<p;k++)num+=(k+1)*x[i-p+1+k];out[i]=num/denom;}
}
void HMA_array(const double &x[], int n, int p, double &out[]){
   ArrayResize(out,n); ArrayInitialize(out,EMPTY_VALUE);
   if(p<1) return;
   int h=MathMax(1,p/2), sq=(int)MathSqrt(p);   // CP-C-022: truncate, matches SRB lib int(np.sqrt()) + core/conviction_filters.py
   double wf[],wh[]; WMA_array(x,n,p,wf); WMA_array(x,n,h,wh);
   double diff[]; ArrayResize(diff,n); ArrayInitialize(diff,EMPTY_VALUE);
   int start=MathMax(p-1,h-1);
   for(int i=start;i<n;i++){if(wf[i]==EMPTY_VALUE||wh[i]==EMPTY_VALUE){diff[i]=EMPTY_VALUE;continue;}diff[i]=2*wh[i]-wf[i];}
   WMA_array(diff,n,sq,out);
}
void ComputeTrendAli(const double &cl[], int n, int len, int shift, double &ta[]){
   ArrayResize(ta,n); ArrayInitialize(ta,0);
   double hma[]; HMA_array(cl,n,len,hma);
   for(int i=len+shift;i<n;i++){if(hma[i]==EMPTY_VALUE||hma[i-shift]==EMPTY_VALUE){ta[i]=0;continue;}ta[i]=(hma[i]>hma[i-shift]?1.0:-1.0);}
}
void ComputeRavand(const MqlRates &r[], int n, int htf_minutes, int &out[]){
   ArrayResize(out,n); ArrayInitialize(out,0);
   if(n<50) return;
   int per_sec=htf_minutes*60;
   double htf_o=0,htf_h=0,htf_l=0,htf_c=0;
   bool htf_open=false; long htf_bucket=-1;
   double hao=0,hac=0; bool ha_init=false; int last_completed=0;
   for(int i=0;i<n;i++){
      datetime t=r[i].time; long sec=(long)t; long bucket=(sec-1)/per_sec;  // CP-C-022: closed='right' bucketing to match pandas resample(label='right',closed='right')
      if(!htf_open){htf_o=r[i].open;htf_h=r[i].high;htf_l=r[i].low;htf_c=r[i].close;htf_bucket=bucket;htf_open=true;}
      else if(bucket==htf_bucket){if(r[i].high>htf_h)htf_h=r[i].high;if(r[i].low<htf_l)htf_l=r[i].low;htf_c=r[i].close;}
      else{
         double hac_new=(htf_o+htf_h+htf_l+htf_c)/4.0;
         double hao_new=ha_init?(hao+hac)/2.0:(htf_o+htf_c)/2.0;
         last_completed=(hac_new>hao_new?1:-1);
         hao=hao_new;hac=hac_new;ha_init=true;
         htf_o=r[i].open;htf_h=r[i].high;htf_l=r[i].low;htf_c=r[i].close;htf_bucket=bucket;
      }
      out[i]=last_completed;
   }
}
void ComputeConviction(const MqlRates &r[], int n, int &tier[]){
   ArrayResize(tier,n); ArrayInitialize(tier,0);
   if(n<400) return;
   double cl[]; ArrayResize(cl,n); for(int i=0;i<n;i++)cl[i]=r[i].close;
   double ta[]; ComputeTrendAli(cl,n,InpTrendAliHmaLength,InpTrendAliCompareShift,ta);
   int rv18[]; ComputeRavand(r,n,InpRavandM18Minutes,rv18);
   int rv60[]; ComputeRavand(r,n,InpRavandH1Minutes,rv60);
   g_conv_n=n; ArrayResize(g_ta,n); ArrayResize(g_rv,n);
   for(int i=0;i<n;i++){g_ta[i]=ta[i];g_rv[i]=(rv18[i]==rv60[i]?rv18[i]:0);}
}
int TierOf(int i_entry, int side){
   int j=i_entry-1; if(j<1) return 3;
   double ta=(j<g_conv_n?g_ta[j]:0); int rv=(j<g_conv_n?g_rv[j]:0);
   int want=side; bool ta_match=(ta==want); bool rv_match=(rv==want); bool rv_oppose=(rv==-want);
   if(ta_match&&rv_match) return 1;
   if(ta_match&&rv_oppose) return 2;
   return 3;
}

// =====================================================================
//  EA STATE
// =====================================================================
string gSym; double gPoint; int gDigits;
datetime gLastBar=0;
bool     gPos=false; bool gRunner=false;
int      gSide=0; int gBars=0; int gActBars=0; int gTier=0;
double   gEntry=0; double gStop=0; double gExtreme=0; datetime gEntryTime=0;
double   gLots=0; double gSwapAcc=0; datetime gLastSwap=0;
double   gEntryAtr=0;
int      gTradeIdx=0;

double   gCash=0; double gTrackedPeak=0; double gInitial=0; double gDdDollar=0;
datetime gPeriodStart=0; double gPeriodStartCash=0; int gPeriodIdx=0;
double   gTotalWithdrawn=0; bool gCircuitBroken=false; string gCircuitReason="";
int      gTrades=0,gWins=0,gLosses=0; double gWinPnl=0,gLossPnl=0;
int      gStops=0,gTies=0,gRollovers=0,gTimeExits=0,gPeriodCloses=0,gEod=0;

int      gCsv=INVALID_HANDLE, gPer=INVALID_HANDLE, gEq=INVALID_HANDLE;
int      gTierArr[];

// =====================================================================
//  UTILITIES
// =====================================================================
void Log(string line){ Print("QF_V123_ST "+line); }
input datetime InpPeriodAnchorSrv  = 0;    // CP-C-023: 0 = first processed bar. Set to the Python
                                            // dataset's first bar in SERVER time for parity runs.
input bool   InpRoundLotsHalfUp     = true;  // CP-C-021: round-half-up to lot step (Python parity). false = legacy floor.
input bool   InpBlockSameBarReentry = false; // CP-C-021: legacy LP-004 rule. Python has no such rule; false = parity.
double RoundLot(double l){
   double q = InpRoundLotsHalfUp ? MathFloor(l/InpLotStep + 0.5) : MathFloor(l/InpLotStep);
   return NormalizeDouble(MathMax(InpMinLot,MathMin(InpMaxLot,q*InpLotStep)),2);}
string SrvFmt(datetime t){return TimeToString(t,TIME_DATE|TIME_MINUTES);}

// =====================================================================
//  INDICATOR HELPERS (V1.2.2 parity)
// =====================================================================
double HH(const MqlRates &r[],int i,int l){int a=MathMax(0,i-l+1);double x=r[a].high;for(int k=a+1;k<=i;k++)if(r[k].high>x)x=r[k].high;return x;}
double LL(const MqlRates &r[],int i,int l){int a=MathMax(0,i-l+1);double x=r[a].low;for(int k=a+1;k<=i;k++)if(r[k].low<x)x=r[k].low;return x;}
double SMAH(const MqlRates &r[],int i,int l){if(i<l-1)return EMPTY_VALUE;double x=0;for(int k=i-l+1;k<=i;k++)x+=r[k].high;return x/l;}
double SMAL(const MqlRates &r[],int i,int l){if(i<l-1)return EMPTY_VALUE;double x=0;for(int k=i-l+1;k<=i;k++)x+=r[k].low;return x/l;}
void HT(const MqlRates &r[],int n,int a,int &d[]){ArrayResize(d,n);d[0]=0;int nx=0;double ml=r[0].low,mh=r[0].high;
   for(int i=1;i<n;i++){double hi=HH(r,i,a),lo=LL(r,i,a),h=SMAH(r,i,a),l=SMAL(r,i,a);
      if(nx==1){ml=MathMax(ml,lo);if(h!=EMPTY_VALUE&&h<ml&&r[i].close<r[i-1].low){d[i]=1;nx=0;mh=r[i].high;}else d[i]=d[i-1];}
      else{mh=MathMin(mh,hi);if(l!=EMPTY_VALUE&&l>mh&&r[i].close>r[i-1].high){d[i]=0;nx=1;ml=r[i].low;}else d[i]=d[i-1];}}}

void ComputeSignalAndAtr(const MqlRates &r[],int n,double &out_atr,double &out_ext,int &out_sig){
   double ho[],hc[],hh[],hl[],tio[],tc[],th[],tl[],at[];
   ArrayResize(ho,n);ArrayResize(hc,n);ArrayResize(hh,n);ArrayResize(hl,n);
   ArrayResize(tio,n);ArrayResize(tc,n);ArrayResize(th,n);ArrayResize(tl,n);ArrayResize(at,n);
   double ae=2.0/(InpTiaLength+1.0), aa=1.0/InpAtrLength;
   for(int i=0;i<n;i++){
      hc[i]=(r[i].open+r[i].high+r[i].low+r[i].close)/4.0;
      ho[i]=(i==0?(r[i].open+r[i].close)/2.0:(ho[i-1]+hc[i-1])/2.0);
      hh[i]=MathMax(r[i].high,MathMax(ho[i],hc[i]));
      hl[i]=MathMin(r[i].low,MathMin(ho[i],hc[i]));
      tio[i]=(i==0?ho[i]:tio[i-1]+ae*(ho[i]-tio[i-1]));
      tc[i]=(i==0?hc[i]:tc[i-1]+ae*(hc[i]-tc[i-1]));
      th[i]=(i==0?hh[i]:th[i-1]+ae*(hh[i]-th[i-1]));
      tl[i]=(i==0?hl[i]:tl[i-1]+ae*(hl[i]-tl[i-1]));
      double tr=(i==0?r[i].high-r[i].low:MathMax(r[i].high-r[i].low,MathMax(MathAbs(r[i].high-r[i-1].close),MathAbs(r[i].low-r[i-1].close))));
      at[i]=(i==0?tr:at[i-1]+aa*(tr-at[i-1]));
   }
   int f[],s[]; HT(r,n,InpFastHalfTrend,f); HT(r,n,InpSlowHalfTrend,s);
   bool lf=false,sff=false; out_sig=0; out_ext=0; out_atr=(n>=2?at[n-2]:0);
   for(int i=200;i<n;i++){int b=i-1;
      if(f[b]!=0||s[b]!=0)lf=false;
      if(f[b]!=1||s[b]!=1)sff=false;
      double mv=HH(r,b,InpMovementLength)-LL(r,b,InpMovementLength),blo=MathMin(r[b].open,r[b].close),bhi=MathMax(r[b].open,r[b].close);
      bool bull=(tc[b]>tio[b]);
      double le=(blo-th[b])/at[b],se=(tl[b]-bhi)/at[b];
      bool lq=f[b]==0&&s[b]==0&&bull&&blo>tc[b]&&blo>th[b]&&mv>InpMovementMinimum&&le<=InpMaxTiaExtensionAtr;
      bool sq=f[b]==1&&s[b]==1&&!bull&&bhi<tc[b]&&bhi<tl[b]&&mv>InpMovementMinimum&&se<=InpMaxTiaExtensionAtr;
      if(lq&&!lf){if(i==n-1){out_sig=1;out_ext=le;}lf=true;}
      else if(sq&&!sff){if(i==n-1){out_sig=-1;out_ext=se;}sff=true;}
   }
}

double AccrueSwap(datetime from,datetime to,int side,double lots){
   if(to<=from||lots<=0) return 0.0;
   double pts=(side==1?InpSwapLongPointsPerLot:InpSwapShortPointsPerLot);
   double per_pt=gPoint*InpContractSizeOz*lots; double total=0.0;
   datetime d=StringToTime(TimeToString(from,TIME_DATE));
   for(d+=86400;d<=to;d+=86400){MqlDateTime s;TimeToStruct(d,s);int m=(s.day_of_week==3?3:1);total+=pts*per_pt*m;}
   return total;
}

// =====================================================================
//  MONEY MANAGEMENT
// =====================================================================
double LotsFor(int tier){
   double mult=1.0;
   if(tier==1)mult=InpTierAMult; else if(tier==2)mult=InpTierBMult; else mult=InpTierCMult;
   if(mult<=0)return 0.0;
   double rd=gCash*InpBaseRiskPct*mult;
   return RoundLot(rd/(InpStopDistance*InpContractSizeOz));
}
void StartNewPeriod(datetime t,double cash){
   gPeriodStart=t;gPeriodStartCash=cash;gTrackedPeak=cash;
   if(gPer!=INVALID_HANDLE){FileWrite(gPer,IntegerToString(gPeriodIdx),SrvFmt(t),DoubleToString(cash,2),"START","0.00","0.00","0.00",DoubleToString(cash,2),"0.00","ok");FileFlush(gPer);}
   Log("PERIOD_START idx="+IntegerToString(gPeriodIdx)+" cash=$"+DoubleToString(cash,2));
}
void EndPeriod(datetime t,bool force_close,string reason){
   if(gPos&&force_close){ExitV(t,gStop-gSide*gSlip,"PERIOD_CLOSE_"+reason);}
   double profit=gCash-gPeriodStartCash; double wd=0,ret=0,next_cash=gCash;
   if(profit>0){wd=InpWdFraction*profit;ret=InpRetainFraction*profit;next_cash=gPeriodStartCash+ret;}
   gTotalWithdrawn+=wd;
   if(gPer!=INVALID_HANDLE){FileWrite(gPer,IntegerToString(gPeriodIdx),SrvFmt(t),DoubleToString(gPeriodStartCash,2),reason,DoubleToString(profit,2),DoubleToString(wd,2),DoubleToString(ret,2),DoubleToString(next_cash,2),DoubleToString(0.0,2),(gCircuitBroken?"BROKEN":"ok"));FileFlush(gPer);}
   Log("PERIOD_END idx="+IntegerToString(gPeriodIdx)+" profit=$"+DoubleToString(profit,2)+" WD=$"+DoubleToString(wd,2)+" next=$"+DoubleToString(next_cash,2));
   gCash=next_cash; gPeriodIdx++; StartNewPeriod(t,next_cash);
   if(gCash<InpCircuitBrakePct*gInitial){gCircuitBroken=true;gCircuitReason="cash $"+DoubleToString(gCash,2)+" < "+DoubleToString(InpCircuitBrakePct*100,0)+"% initial";Log("CIRCUIT_BREAKER "+gCircuitReason);}
}

// =====================================================================
//  VIRTUAL ENTRY / EXIT
// =====================================================================
void EnterV(datetime t,int side,double entry,double stop,double atr,double sp,int tier,double ext){
   double lots=LotsFor(tier); if(lots<=0){Log("SIG_BLOCKED tier="+IntegerToString(tier));return;}
   gPos=true;gSide=side;gEntry=entry;gStop=stop;gExtreme=entry;gBars=0;gRunner=false;gActBars=0;gSwapAcc=0;
   gEntryTime=t;gLastSwap=t;gLots=lots;gTier=tier;gEntryAtr=atr;gTradeIdx++;
   Log("ENTRY #"+IntegerToString(gTradeIdx)+" "+(side==1?"LONG":"SHORT")+" tier="+IntegerToString(tier)+" px=$"+DoubleToString(entry,gDigits)+" sl=$"+DoubleToString(stop,gDigits)+" lots="+DoubleToString(lots,2));
}
void ExitV(datetime t,double px,string why){
   if(!gPos)return;
   double sw=AccrueSwap(gLastSwap,t,gSide,gLots); gSwapAcc+=sw;
   double pnl=(px-gEntry)*gSide*gLots*InpContractSizeOz - InpRoundTurnCommissionPerLot*gLots + gSwapAcc;
   gCash+=pnl; gTrades++;
   if(pnl>0){gWins++;gWinPnl+=pnl;}else{gLosses++;gLossPnl-=pnl;}
   if(gCash>gTrackedPeak)gTrackedPeak=gCash; else{double d=gTrackedPeak-gCash;if(d>gDdDollar)gDdDollar=d;}
   if(why=="STOP")gStops++; else if(why=="STOP_TIE")gTies++; else if(why=="ROLLOVER_FLAT")gRollovers++;
   else if(why=="TIME")gTimeExits++; else if(StringFind(why,"PERIOD_CLOSE")==0)gPeriodCloses++; else if(why=="eod")gEod++;
   Log("EXIT #"+IntegerToString(gTradeIdx)+" "+why+" px=$"+DoubleToString(px,gDigits)+" pnl=$"+DoubleToString(pnl,2)+" bars="+IntegerToString(gBars)+" cash=$"+DoubleToString(gCash,2));
   if(gCsv!=INVALID_HANDLE){
      FileWrite(gCsv,IntegerToString(gTradeIdx),SrvFmt(gEntryTime),SrvFmt(t),(gSide==1?"LONG":"SHORT"),IntegerToString(gTier),DoubleToString(gLots,2),DoubleToString(gEntry,gDigits),DoubleToString(px,gDigits),DoubleToString(gStop,gDigits),IntegerToString(gBars),why,IntegerToString(gPeriodIdx),DoubleToString(pnl,2));
      FileFlush(gCsv);
   }
   if(gCash<InpCircuitBrakePct*gInitial){gCircuitBroken=true;gCircuitReason="post-exit $"+DoubleToString(gCash,2);Log("CIRCUIT_BREAKER "+gCircuitReason);}
   gPos=false;gRunner=false;gSide=0;gBars=0;gActBars=0;gLots=0;gTier=0;gSwapAcc=0;
}

// =====================================================================
//  PER-BAR PROCESSING
// =====================================================================
void ProcessBar(const MqlRates &b){
   if(!gPos)return;
   gSwapAcc+=AccrueSwap(gLastSwap,b.time,gSide,gLots); gLastSwap=b.time; gBars++;
   bool stopHit=(gSide==1?b.low<=gStop:b.high>=gStop);
   bool actHit=(!gRunner&&(gSide==1?b.high>=gEntry+InpActivationDistance:b.low<=gEntry-InpActivationDistance));
   if(stopHit){ExitV(b.time,gStop-gSide*gSlip,(actHit?"STOP_TIE":"STOP"));return;}
   if(!gRunner&&actHit){gRunner=true;gActBars=0;gExtreme=(gSide==1?b.high:b.low);gStop=gEntry+gSide*InpRunnerLock;double mfe=(gExtreme-gEntry)*gSide*gLots*InpContractSizeOz;Log("RUNNER_ACTIVATED new_sl=$"+DoubleToString(gStop,gDigits));}
   else if(gRunner){gActBars++;gExtreme=(gSide==1?MathMax(gExtreme,b.high):MathMin(gExtreme,b.low));
      if(gActBars>=InpTrailDelayBars){double prog=(gExtreme-gEntry)*gSide;int steps=(prog>=InpTrailTrigger?(int)MathFloor(prog/InpTrailTrigger):0);double cand=gEntry+gSide*(InpRunnerLock+steps*InpTrailStep);double clamped=(gSide==1?MathMin(cand,gExtreme-gPoint):MathMax(cand,gExtreme+gPoint));double newStop=(gSide==1?MathMax(gStop,clamped):MathMin(gStop,clamped));if(newStop!=gStop)gStop=newStop;}}
   if(gPos&&gBars>=InpMaxHoldBars)ExitV(b.time,b.close-gSide*gSlip,"TIME");
}

void WriteEquityRow(datetime bar_t){
   if(gEq==INVALID_HANDLE)return;
   FileWrite(gEq,SrvFmt(bar_t),DoubleToString(gCash,2),DoubleToString(gCash,2),IntegerToString(gPeriodIdx),(gPos?IntegerToString(gTier):"0"));
}

// =====================================================================
//  MASTER NEW-BAR LOOP
// =====================================================================
void OnNewBar(){
   MqlRates r[]; ArraySetAsSeries(r,false);
   int n=CopyRates(_Symbol,InpTimeframe,0,InpLookbackBars,r); if(n<400)return;
   if(gCircuitBroken){WriteEquityRow(r[n-2].time);return;}
   ComputeConviction(r,n,gTierArr);
   MqlDateTime nt; TimeToStruct(r[n-1].time,nt);
   bool closedThisBar=false;
   if(gPeriodStart==0) StartNewPeriod(r[n-1].time,gCash);   // CP-C-023 lazy anchor
   if(gPeriodStart!=0){double dp=(double)(r[n-1].time-gPeriodStart)/86400.0;if(dp>=InpPeriodDays)EndPeriod(r[n-1].time,true,"90d");}
   if(gPos&&nt.hour==23&&nt.min==55){double px=r[n-1].open-gSide*(gSpread/2.0+gSlip);ExitV(r[n-1].time,px,"ROLLOVER_FLAT");closedThisBar=true;}
   else if(gPos){ProcessBar(r[n-2]);if(!gPos)closedThisBar=true;}
   double atr_val=0,ext_val=0;int sig=0;
   ComputeSignalAndAtr(r,n,atr_val,ext_val,sig);
   if(nt.hour==23&&nt.min==55&&sig!=0){Log("SIG_BLOCKED_ROLLOVER");sig=0;}
   if(gPos&&sig!=0){Log("SIG_REJECT_ACTIVE");sig=0;}
   if(InpBlockSameBarReentry&&closedThisBar&&sig!=0){Log("SIG_REJECT_EXIT_SAME_BAR");sig=0;}
   WriteEquityRow(r[n-2].time);
   if(sig==0)return;
   int tier=TierOf(n-1,sig);
   if(tier==2){Log("SIG_V123_TIER_B_BLOCKED");return;}
   double mult=(tier==1?InpTierAMult:(tier==2?InpTierBMult:InpTierCMult));
   if(mult<=0){Log("SIG_V123_TIER_ZERO");return;}
   double entry=r[n-1].open+sig*(gSpread/2.0+gSlip);
   double stop=entry-sig*InpStopDistance;
   EnterV(r[n-1].time,sig,entry,stop,atr_val,gSpread,tier,ext_val);
}

// =====================================================================
//  COMMENT
// =====================================================================
void UpdateComment(){
   double pf=(gLossPnl>0?gWinPnl/gLossPnl:(gWinPnl>0?99.0:0.0));
   double wr=(gTrades>0?100.0*gWins/gTrades:0.0);
   string sd="FLAT";if(gSide==1)sd="LONG";else if(gSide==-1)sd="SHORT";
   string cb=(gCircuitBroken?"CIRCUIT_BROKEN":"active");
   Comment(StringFormat("QF V1.2.3 ST %s v=%s\nCash=$%.2f WD=$%.2f Peak=$%.2f DD=$%.2f  Period=%d %s\nTrades=%d WR=%.1f%% PF=%.2f (S=%d T=%d R=%d E=%d P=%d)\nSpread=$%.2f Slip=$%.2f Side=%s",
      InpScenario,V1_2_3_PARITY_VERSION,gCash,gTotalWithdrawn,gTrackedPeak,gDdDollar,gPeriodIdx,cb,
      gTrades,wr,pf,gStops,gTies,gRollovers,gTimeExits,gPeriodCloses,gSpread,gSlip,sd));
}

// =====================================================================
//  SCENARIO PRESET (sets internal gSpread/gSlip -- inputs are const)
// =====================================================================
void ApplyScenario(){
   string s=InpScenario;
   // Accept upper or lower case
   if(StringCompare(s,"BEST",false)==0){gSpread=0.20;gSlip=0.00;}
   else if(StringCompare(s,"BASE",false)==0){gSpread=0.35;gSlip=0.03;}
   else if(StringCompare(s,"MID",false)==0){gSpread=0.50;gSlip=0.10;}
   else if(StringCompare(s,"WORST",false)==0){gSpread=0.65;gSlip=0.30;}
   else{gSpread=0.35;gSlip=0.03;}
   // Also echo the inputs if the user overrode them manually (tester only)
   if(InpMockSpreadPrice!=0.35 || InpAdverseSlippagePrice!=0.03){
      gSpread=InpMockSpreadPrice; gSlip=InpAdverseSlippagePrice;
   }
}

// =====================================================================
//  LIFECYCLE
// =====================================================================
int OnInit(){
   ApplyScenario();
   gSym=(InpSymbol==""?_Symbol:InpSymbol);
   if(!SymbolSelect(gSym,true)){Print("QF_V123_ST INIT_ERROR symbol");return INIT_FAILED;}
   if(InpTimeframe!=PERIOD_M5){Print("QF_V123_ST INIT_ERROR M5 only");return INIT_PARAMETERS_INCORRECT;}
   gDigits=(int)SymbolInfoInteger(gSym,SYMBOL_DIGITS);
   gPoint=SymbolInfoDouble(gSym,SYMBOL_POINT);
   gInitial=InpStartingEquity;gCash=gInitial;gTrackedPeak=gInitial;gDdDollar=0;
   gTrades=0;gWins=0;gLosses=0;gWinPnl=0;gLossPnl=0;
   gStops=0;gTies=0;gRollovers=0;gTimeExits=0;gPeriodCloses=0;gEod=0;
   gTotalWithdrawn=0;gPeriodIdx=0;gCircuitBroken=false;gPos=false;gRunner=false;gTradeIdx=0;
   if(InpDrawObjects)ObjectsDeleteAll(0);
   if(InpWriteLedger){
      string sub="QF_V123_ST_"+InpScenario;
      FolderCreate(sub);
      gCsv=FileOpen(sub+"/Ledger.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
      if(gCsv!=INVALID_HANDLE)FileWrite(gCsv,"trade_idx","entry_time","exit_time","side","tier","lots","entry","exit","stop","bars","reason","period","pnl");
      gPer=FileOpen(sub+"/Periods.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
      if(gPer!=INVALID_HANDLE)FileWrite(gPer,"period_idx","time","cash","reason","profit","wd","ret","next_cash","pmdd_pct","circuit_brake");
      gEq=FileOpen(sub+"/Equity.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
      if(gEq!=INVALID_HANDLE)FileWrite(gEq,"time","cash","mtm","period","tier");
   }
   Print("============================================================");
   Print("QF_V123_ST INIT symbol="+gSym+" tf=M5 scenario="+InpScenario+" orders=NONE v="+V1_2_3_PARITY_VERSION);
   Print("  spread=$"+DoubleToString(gSpread,2)+" slip=$"+DoubleToString(gSlip,2)+" comm=$"+DoubleToString(InpRoundTurnCommissionPerLot,2)+"/lot");
   Print("  MM baseRisk="+DoubleToString(InpBaseRiskPct*100,1)+"% A="+DoubleToString(InpTierAMult,1)+"x B=BLOCKED C="+DoubleToString(InpTierCMult,1)+"x period="+IntegerToString(InpPeriodDays)+"d WD=75%/25% CB=80%");
   Print("============================================================");
   // CP-C-023: do NOT anchor the 90-day clock to r0[0] -- that is the OLDEST bar
   // in the 200,000-bar CopyRates buffer (observed: 2024.01.02), not the first bar
   // of the tested range. It produced a spurious zero-profit period 0 and offset
   // every period index by +1 versus the Python engine.
   //   InpPeriodAnchorSrv == 0  -> anchor lazily to the FIRST BAR ACTUALLY PROCESSED
   //                               (correct for live/demo attachment).
   //   InpPeriodAnchorSrv  > 0  -> explicit server-time anchor, for parity runs where
   //                               the Python dataset starts at a different instant.
   if(InpPeriodAnchorSrv>0) StartNewPeriod(InpPeriodAnchorSrv,gInitial);
   else                     gPeriodStart=0;   // lazy: set on first processed bar
   return INIT_SUCCEEDED;
}

void OnTick(){
   datetime now=iTime(gSym,InpTimeframe,0);
   if(now!=0&&now!=gLastBar){gLastBar=now;OnNewBar();}
   UpdateComment();
}

double OnTester(){
   if(gPos){
      MqlRates r0[];ArraySetAsSeries(r0,false);
      int nn=CopyRates(_Symbol,InpTimeframe,0,InpLookbackBars,r0);
      if(nn>0)ExitV(r0[nn-1].time,r0[nn-1].close-gSide*gSlip,"eod");
   }
   double pf=(gLossPnl>0?gWinPnl/gLossPnl:(gWinPnl>0?99.0:0.0));
   double wr=(gTrades>0?100.0*gWins/gTrades:0.0);
   double net=gCash-gInitial+gTotalWithdrawn;
   PrintFormat("QF_V123_ST SUMMARY scenario=%s trades=%d wins=%d losses=%d WR=%.2f%% PF=%.3f Net=$%.2f WD=$%.2f Final=$%.2f DD=$%.2f (S=%d T=%d R=%d E=%d P=%d) CB=%s",
      InpScenario,gTrades,gWins,gLosses,wr,pf,net,gTotalWithdrawn,gCash,gDdDollar,gStops,gTies,gRollovers,gTimeExits,gPeriodCloses,(gCircuitBroken?"TRIPPED":"ok"));
   string sub="QF_V123_ST_"+InpScenario;
   int sh=FileOpen(sub+"/Summary.txt",FILE_WRITE|FILE_CSV|FILE_ANSI,'\n');
   if(sh!=INVALID_HANDLE){
      FileWrite(sh,"QuantForge V1.2.3 Full Stack Strategy Tester Read-Only Summary");
      FileWrite(sh,"version="+V1_2_3_PARITY_VERSION);
      FileWrite(sh,"scenario="+InpScenario);
      FileWrite(sh,"symbol="+gSym);FileWrite(sh,"timeframe=M5");
      FileWrite(sh,"spread_mock="+DoubleToString(gSpread,2));
      FileWrite(sh,"slippage="+DoubleToString(gSlip,2));
      FileWrite(sh,"commission_RT_per_lot="+DoubleToString(InpRoundTurnCommissionPerLot,2));
      FileWrite(sh,"base_risk_pct="+DoubleToString(InpBaseRiskPct*100,2));
      FileWrite(sh,"trades="+IntegerToString(gTrades));
      FileWrite(sh,"wins="+IntegerToString(gWins));
      FileWrite(sh,"losses="+IntegerToString(gLosses));
      FileWrite(sh,"win_rate_pct="+DoubleToString(wr,2));
      FileWrite(sh,"profit_factor="+DoubleToString(pf,3));
      FileWrite(sh,"net_pnl_after_wd="+DoubleToString(net,2));
      FileWrite(sh,"total_withdrawn="+DoubleToString(gTotalWithdrawn,2));
      FileWrite(sh,"final_cash="+DoubleToString(gCash,2));
      FileWrite(sh,"max_drawdown_dollar="+DoubleToString(gDdDollar,2));
      FileWrite(sh,"exit_stop="+IntegerToString(gStops));
      FileWrite(sh,"exit_stop_tie="+IntegerToString(gTies));
      FileWrite(sh,"exit_rollover="+IntegerToString(gRollovers));
      FileWrite(sh,"exit_time="+IntegerToString(gTimeExits));
      FileWrite(sh,"exit_period_close="+IntegerToString(gPeriodCloses));
      FileWrite(sh,"exit_eod="+IntegerToString(gEod));
      FileWrite(sh,"circuit_broker="+(gCircuitBroken?"TRIPPED":"ok"));
      FileClose(sh);
      Print("Wrote "+sub+"/Summary.txt");
   }
   Comment("");if(InpDrawObjects)ObjectsDeleteAll(0);
   if(gCsv!=INVALID_HANDLE){FileWrite(gCsv,"SUMMARY","","","","","","","","",IntegerToString(gTrades),"WR="+DoubleToString(wr,1)+" PF="+DoubleToString(pf,3)+" PnL=$"+DoubleToString(net,2)+" WD=$"+DoubleToString(gTotalWithdrawn,2)+" DD=$"+DoubleToString(gDdDollar,2));FileClose(gCsv);gCsv=INVALID_HANDLE;}
   if(gPer!=INVALID_HANDLE)FileClose(gPer);
   if(gEq!=INVALID_HANDLE)FileClose(gEq);
   return net;
}

void OnDeinit(const int reason){
   Comment("");if(InpDrawObjects)ObjectsDeleteAll(0);
   if(gCsv!=INVALID_HANDLE){FileClose(gCsv);gCsv=INVALID_HANDLE;}
   if(gPer!=INVALID_HANDLE){FileClose(gPer);}
   if(gEq!=INVALID_HANDLE){FileClose(gEq);}
   Print("QF_V123_ST DEINIT reason="+IntegerToString(reason));
}
