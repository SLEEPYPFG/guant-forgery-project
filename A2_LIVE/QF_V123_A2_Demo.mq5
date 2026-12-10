// QuantForge V1.2.3 A2 — DEMO TRADING EA   (single file)
// Same engine as the A2 tester you ran (123 test / +$5,664 / DD $242).
//   Tier A 2.0x / B BLOCKED / C 1.0x
//   FIXED lots off InpStartingEquity. NO compounding. NO 25/75.
// PLACES REAL ORDERS when InpAllowTrading=true.
// Default is SHADOW (no orders). Flip the input on DEMO only.
#property strict
#property version   "1.247"
#property description "QF V1.2.3 A2 DEMO v1.247. Day lock 80/50 (new entries only). Shared 10/20 on ACCOUNT equity. Type origin 1000."

#define GV_KILL_INIT "QF_KILL_INIT_BAL"
#define GV_KILL_EQ   "QF_KILL_EQ_LATCH"
#define GV_KILL_TRIP "QF_KILL_TRIPPED"
#define GV_KILL_CEIL "QF_KILL_CEILING"
#define GV_KILL_STEP "QF_KILL_STEPS"
#define GV_KILL_CEIL_OLD "QF_A2_KILL_CEILING"
#define GV_KILL_STEP_OLD "QF_A2_KILL_STEPS"

#define LEVEL "A2"
#define MODE  "A2_DEMO"
#define V1_2_3_PARITY_VERSION "1.247-A2-DEMO"

// --- Inputs --------------------------------------------------------------
input string   InpSymbol="";
input ENUM_TIMEFRAMES InpTimeframe=PERIOD_M5;
input int      InpLookbackBars=8000;             // live: 8k is enough; 200k made tester crawl
input int      InpServerUtcOffsetHours=3;

// --- Safety gates --------------------------------------------------------
input bool     InpAllowTrading=false;            // MUST be true to trade
input bool     InpKillSwitch=true;               // Kill switch
input double   InpKillPct=20.0;                  // 20% of last ACCOUNT step. Do not type the steps.
input double   InpKillGrowthPct=10.0;            // +10% of account. Automatic. Do not type the steps.
input double   InpKillInitial=551.0;             // Ladder origin ONLY (same 551 on both). Rebased to real account 2026-08-18. Walks up to current equity.
input int      InpMaxSpreadPoints=50;            // refuse entry above 50pt=$0.50
input double   InpMaxLotSize=0.02;               // A2: C=0.01 A=0.02
input double   InpAdverseSlippagePrice=0.03;     // max adverse slip, price units
input ulong    InpMagicNumber=260816;            // A2 demo — distinct from L1 260815
input bool     InpDayLock=true;                  // 80/50: skip NEW A2 entries only. Open seat still trails.
input double   InpDayLockArm=80.0;               // Arm when today's closed A2 P&L (this magic) >= $80
input double   InpDayLockGive=50.0;              // Then no new entries if day <= peak-$50. Next server day resets.

// --- V1.2.2 parity-locked parameters -------------------------------------
input int      InpTiaLength=52;
input int      InpFastHalfTrend=2;
input int      InpSlowHalfTrend=4;
input int      InpMovementLength=10;
input double   InpMovementMinimum=20.0;
input int      InpAtrLength=14;
input double   InpMaxTiaExtensionAtr=1.75;
input double   InpStopDistance=16.0;
input double   InpActivationDistance=16.0;
input double   InpRunnerLock=1.0;
input int      InpTrailDelayBars=5;
input double   InpTrailTrigger=3.0;
input double   InpTrailStep=4.0;
input int      InpMaxHoldBars=72;

// --- V1.2.3 money management ---------------------------------------------
input double   InpBaseRiskPct=0.016;             // 1.6% base (1/7 half-Kelly)
input double   InpTierAMult=2.0;
input double   InpTierBMult=0.0;                 // Tier-B PERMANENTLY blocked
input double   InpTierCMult=1.0;
input int      InpPeriodDays=99999;
input double   InpWdFraction=0.0;
input double   InpRetainFraction=1.0;
input double   InpCircuitBrakePct=0.0;
input int      InpContractSizeOz=100;
input double   InpMinLot=0.01;
input double   InpLotStep=0.01;
input double   InpStartingEquityOverride=551.0;  // FIXED A2 book. Rebased to real account 2026-08-18.
input int      InpTrendAliHmaLength=360;
input int      InpTrendAliCompareShift=2;
input int      InpRavandH1Minutes=60;
input int      InpRavandM18Minutes=18;

// --- Cost model (for virtual ledger / comment only) ----------------------
input double   InpRoundTurnCommissionPerLot=10.0;
input double   InpSwapLongPointsPerLot=-89.136;
input double   InpSwapShortPointsPerLot=3.45;

// --- Reporting -----------------------------------------------------------
input bool     InpDrawObjects=true;
input bool     InpWriteLedger=true;
input string   InpLedgerFile="QF_A2/Ledger.csv";
input string   InpEventLog="QF_A2/Events.csv";
input string   InpPeriodFile="QF_L1_V123_Periods.csv";

// --- State ---------------------------------------------------------------
string         gSym; double gPoint; int gDigits;
datetime       gLastBar=0;
bool           gPos=false; bool gRunner=false;
int            gSide=0; int gBars=0; int gActBars=0; int gTier=0;
double         gEntry=0; double gStop=0; double gExtreme=0; datetime gEntryTime=0;
ulong          gTicket=0; double gEntryLots=0; double gEntryAtr=0; double gEntrySpread=0;
double         gEntryExtension=0; string gEntrySession=""; double gMfe=0;
datetime       gLastSwap=0; double gSwapAcc=0;

// EA-tracked book (used for compounding, WD accounting, CB). Tracks real
// cash with broker PLUS virtual WD bookkeeping so the compounding math
// matches Python canonical exactly.
double         gTrackedCash=0;     // broker cash - total virtual WDs
double         gTrackedPeak=0;
double         gTrackedInitial=0;
double         gTotalVirtualWD=0;
datetime       gPeriodStart=0; double gPeriodStartCash=0; int gPeriodIdx=0;
bool           gCircuitBroken=false; string gCircuitReason="";
double         gKillInit=0.0, gKillFloor=0.0, gKillEqLatch=0.0, gKillTripEq=0.0, gKillCeiling=0.0;
int            gKillSteps=0;
int            gTrades=0; int gWins=0; int gLosses=0;
double         gWinPnl=0; double gLossPnl=0; double gClosedDD=0;
datetime       gDayLockDate=0;
double         gDayPnl=0.0, gDayPeak=0.0;
bool           gDayLocked=false;

int            gCsv=INVALID_HANDLE; int gLog=INVALID_HANDLE; int gPer=INVALID_HANDLE;
int            gTierArr[];

// --- Inline conviction (same as A2 tester / CP-C-022) --------------------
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
   int h=MathMax(1,p/2), sq=(int)MathSqrt(p);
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
      datetime t=r[i].time; long sec=(long)t; long bucket=(sec-1)/per_sec;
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

// --- Utilities -----------------------------------------------------------
void Log(string line){
   string ts=TimeToString(TimeCurrent(),TIME_DATE|TIME_MINUTES|TIME_SECONDS);
   Print("QF_L1_V123 "+line);
}

void A2Book(const string ev, const string why, const double px, const double lots, const double pnl)
{
   FolderCreate("QF_A2");
   string path=InpLedgerFile;
   bool exists=FileIsExist(path);
   int h=FileOpen(path,FILE_READ|FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_SHARE_READ,',');
   if(h==INVALID_HANDLE){ h=FileOpen(path,FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_SHARE_READ,','); exists=false; }
   if(h==INVALID_HANDLE) return;
   if(!exists || FileSize(h)==0)
      FileWrite(h,"event","time","magic","ticket","symbol","side","lots","price","entry","sl","reason","pnl","equity","spread","tier","runner","bars","mfe","tracked_cash");
   else FileSeek(h,0,SEEK_END);
   double sp=SpreadPrice();
   FileWrite(h, ev,
             TimeToString(TimeCurrent(),TIME_DATE|TIME_MINUTES|TIME_SECONDS),
             IntegerToString((int)InpMagicNumber),
             IntegerToString((int)gTicket),
             gSym,
             (gSide==1?"LONG":(gSide==-1?"SHORT":"")),
             DoubleToString(lots,2),
             DoubleToString(px,gDigits),
             DoubleToString(gEntry,gDigits),
             DoubleToString(gStop,gDigits),
             why,
             DoubleToString(pnl,2),
             DoubleToString(AccountInfoDouble(ACCOUNT_EQUITY),2),
             DoubleToString(sp,gDigits),
             IntegerToString(gTier),
             (gRunner?"1":"0"),
             IntegerToString(gBars),
             DoubleToString(gMfe,2),
             DoubleToString(gTrackedCash,2));
   FileFlush(h); FileClose(h);
}
void A2Event(const string ev, const string detail)
{
   FolderCreate("QF_A2");
   string path=InpEventLog;
   bool exists=FileIsExist(path);
   int h=FileOpen(path,FILE_READ|FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_SHARE_READ,',');
   if(h==INVALID_HANDLE){ h=FileOpen(path,FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_SHARE_READ,','); exists=false; }
   if(h==INVALID_HANDLE) return;
   if(!exists || FileSize(h)==0)
      FileWrite(h,"time","event","detail","magic","ticket","equity");
   else FileSeek(h,0,SEEK_END);
   FileWrite(h, TimeToString(TimeCurrent(),TIME_DATE|TIME_MINUTES|TIME_SECONDS),
             ev, detail,
             IntegerToString((int)InpMagicNumber),
             IntegerToString((int)gTicket),
             DoubleToString(AccountInfoDouble(ACCOUNT_EQUITY),2));
   FileFlush(h); FileClose(h);
}

double NormPx(double p){ return NormalizeDouble(p,gDigits); }
ENUM_ORDER_TYPE_FILLING FillMode(){
   uint fm=(uint)SymbolInfoInteger(gSym,SYMBOL_FILLING_MODE);
   if((fm & SYMBOL_FILLING_IOC)!=0) return ORDER_FILLING_IOC;
   if((fm & SYMBOL_FILLING_FOK)!=0) return ORDER_FILLING_FOK;
   return ORDER_FILLING_RETURN;
}
input bool   InpRoundLotsHalfUp     = true;  // CP-C-021: round-half-up to lot step (Python parity). false = legacy floor.
input bool   InpBlockSameBarReentry = false; // CP-C-021: legacy LP-004 rule. Python has no equivalent; false = parity.
double RoundLot(double l){
   double q = InpRoundLotsHalfUp ? MathFloor(l/InpLotStep + 0.5) : MathFloor(l/InpLotStep);
   double lots=MathMax(InpMinLot,MathMin(InpMaxLotSize,q*InpLotStep));
   return NormalizeDouble(lots,2);
}
string SessionForTime(datetime t){
   MqlDateTime s; TimeToStruct(t,s);
   int h=s.hour;
   if(h>=16&&h<20) return "NY";
   if(h>=10&&h<15)  return "LONDON";
   if(h>=0&&h<6)    return "ASIA";
   if(h>=22)        return "ASIA";
   return "OVERLAP";
}
double SpreadPrice(){ return (SymbolInfoDouble(gSym,SYMBOL_ASK)-SymbolInfoDouble(gSym,SYMBOL_BID)); }

// --- Indicator helpers ---------------------------------------------------
double HH(const MqlRates &r[],int i,int l){int a=MathMax(0,i-l+1);double x=r[a].high;for(int k=a+1;k<=i;k++)if(r[k].high>x)x=r[k].high;return x;}
double LL(const MqlRates &r[],int i,int l){int a=MathMax(0,i-l+1);double x=r[a].low;for(int k=a+1;k<=i;k++)if(r[k].low<x)x=r[k].low;return x;}
double SMAH(const MqlRates &r[],int i,int l){if(i<l-1)return EMPTY_VALUE;double x=0;for(int k=i-l+1;k<=i;k++)x+=r[k].high;return x/l;}
double SMAL(const MqlRates &r[],int i,int l){if(i<l-1)return EMPTY_VALUE;double x=0;for(int k=i-l+1;k<=i;k++)x+=r[k].low;return x/l;}
void HT(const MqlRates &r[],int n,int a,int &d[]){
   ArrayResize(d,n);d[0]=0;int nx=0;double ml=r[0].low,mh=r[0].high;
   for(int i=1;i<n;i++){
      double hi=HH(r,i,a),lo=LL(r,i,a),h=SMAH(r,i,a),l=SMAL(r,i,a);
      if(nx==1){ml=MathMax(ml,lo);if(h!=EMPTY_VALUE&&h<ml&&r[i].close<r[i-1].low){d[i]=1;nx=0;mh=r[i].high;}else d[i]=d[i-1];}
      else{mh=MathMin(mh,hi);if(l!=EMPTY_VALUE&&l>mh&&r[i].close>r[i-1].high){d[i]=0;nx=1;ml=r[i].low;}else d[i]=d[i-1];}
   }
}

// V1.2.2 signal + ATR + ext, returns sign 0/1/-1.
int ComputeSignalAndAtr(const MqlRates &r[],int n,double &out_atr,double &out_ext){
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
   bool lf=false,sff=false; int sig=0; out_ext=0; out_atr=(n>=2?at[n-2]:0);
   for(int i=200;i<n;i++){
      int b=i-1;
      if(f[b]!=0||s[b]!=0)lf=false;
      if(f[b]!=1||s[b]!=1)sff=false;
      double mv=HH(r,b,InpMovementLength)-LL(r,b,InpMovementLength);
      double blo=MathMin(r[b].open,r[b].close), bhi=MathMax(r[b].open,r[b].close);
      bool bull=(tc[b]>tio[b]);
      double le=(blo-th[b])/at[b], se=(tl[b]-bhi)/at[b];
      bool lq=f[b]==0&&s[b]==0&&bull&&blo>tc[b]&&blo>th[b]&&mv>InpMovementMinimum&&le<=InpMaxTiaExtensionAtr;
      bool sq=f[b]==1&&s[b]==1&&!bull&&bhi<tc[b]&&bhi<tl[b]&&mv>InpMovementMinimum&&se<=InpMaxTiaExtensionAtr;
      if(lq&&!lf){if(i==n-1){sig=1;out_ext=le;}lf=true;}
      else if(sq&&!sff){if(i==n-1){sig=-1;out_ext=se;}sff=true;}
   }
   return sig;
}

// Swap accrual (for comment only — real swaps come from broker)
double AccrueSwapEstimate(datetime from,datetime to,int side,double lots){
   if(to<=from||lots<=0) return 0.0;
   double pts=(side==1?InpSwapLongPointsPerLot:InpSwapShortPointsPerLot);
   double per_pt = gPoint*InpContractSizeOz*lots;
   double total=0.0;
   datetime d=StringToTime(TimeToString(from,TIME_DATE));
   for(d+=86400; d<=to; d+=86400){
      MqlDateTime s; TimeToStruct(d,s);
      int mult=(s.day_of_week==3?3:1);
      total += pts*per_pt*mult;
   }
   return total;
}

// --- Period management (virtual quarterly WD — cash accounting only) -----
void StartNewPeriod(datetime t, double cash){
   gPeriodStart=t; gPeriodStartCash=cash; gTrackedPeak=cash;
   if(gPer!=INVALID_HANDLE){
      FileWrite(gPer,IntegerToString(gPeriodIdx),TimeToString(t,TIME_DATE|TIME_MINUTES),
                DoubleToString(cash,2),"START","0.00","0.00","0.00",DoubleToString(cash,2),
                DoubleToString(AccountInfoDouble(ACCOUNT_EQUITY),2));
      FileFlush(gPer);
   }
   Log("PERIOD_START idx="+IntegerToString(gPeriodIdx)+" tracked=$"+DoubleToString(cash,2)+
       " broker_eq=$"+DoubleToString(AccountInfoDouble(ACCOUNT_EQUITY),2)+" time="+TimeToString(t,TIME_DATE|TIME_MINUTES));
}
void EndPeriod(datetime t, string reason){
   double broker_eq=AccountInfoDouble(ACCOUNT_EQUITY);
   double profit=gTrackedCash-gPeriodStartCash;
   double wd=0.0, ret=0.0, next_tracked=gTrackedCash;
   if(profit>0){
      wd=InpWdFraction*profit;
      ret=InpRetainFraction*profit;
      next_tracked=gPeriodStartCash+ret;
   }
   // NOTE: we do NOT force-close a real position at period end. That would
   // conflict with broker-held runners. We just account: next period
   // starts with tracked cash = period_start + retain% of profit, and
   // you (the human) manually withdraw the wd amount from the broker when
   // flat. gTotalVirtualWD accumulates for display & next-period sizing.
   gTotalVirtualWD+=wd;
   gTrackedCash=next_tracked;
   if(gPer!=INVALID_HANDLE){
      FileWrite(gPer,IntegerToString(gPeriodIdx),TimeToString(t,TIME_DATE|TIME_MINUTES),
                DoubleToString(gPeriodStartCash,2),reason,
                DoubleToString(profit,2),DoubleToString(wd,2),DoubleToString(ret,2),
                DoubleToString(next_tracked,2),DoubleToString(broker_eq,2));
      FileFlush(gPer);
   }
   Log("PERIOD_END idx="+IntegerToString(gPeriodIdx)+" reason="+reason+
       " start=$"+DoubleToString(gPeriodStartCash,2)+" tracked_end=$"+DoubleToString(gTrackedCash+((profit>0)?wd:0),2)+
       " profit=$"+DoubleToString(profit,2)+" VIRTUAL_WD=$"+DoubleToString(wd,2)+
       " next_tracked=$"+DoubleToString(next_tracked,2)+" broker_eq=$"+DoubleToString(broker_eq,2)+
       " *** MANUAL ACTION: withdraw $"+DoubleToString(wd,2)+" to bank when flat ***");
   gPeriodIdx++;
   // CB check against tracked book
   if(gTrackedCash < InpCircuitBrakePct*gTrackedInitial){
      gCircuitBroken=true;
      gCircuitReason="Period-end tracked $"+DoubleToString(gTrackedCash,2)+" < "+DoubleToString(InpCircuitBrakePct*100,0)+"% initial";
      Log("CIRCUIT_BREAKER_TRIPPED "+gCircuitReason);
   }
   StartNewPeriod(t,next_tracked);
}

// --- Position sizing (compound off TRACKED cash, not broker equity) ------
// Sizing formula matches Python canonical: risk$/stop_distance*oz.
double LotsFor(int tier){
   double mult=1.0;
   if(tier==1) mult=InpTierAMult;
   else if(tier==2) mult=InpTierBMult;
   else mult=InpTierCMult;
   if(mult<=0) return 0.0;
   // A2: FIXED off starting equity. Does not grow or shrink with P&L.
   double risk_dollars = InpStartingEquityOverride*InpBaseRiskPct*mult;
   double lots = risk_dollars/(InpStopDistance*InpContractSizeOz);
   return RoundLot(lots);
}

// --- Position detection (survives restart) -------------------------------
bool HasOurPosition(){
   for(int i=PositionsTotal()-1;i>=0;i--){
      ulong tk=PositionGetTicket(i);
      if(tk==0) continue;
      if(!PositionSelectByTicket(tk)) continue;
      if(PositionGetString(POSITION_SYMBOL)!=gSym) continue;
      if(PositionGetInteger(POSITION_MAGIC)!=InpMagicNumber) continue;
      gTicket=tk;
      long t=PositionGetInteger(POSITION_TYPE);
      gSide=(t==POSITION_TYPE_BUY?1:-1);
      gEntry=PositionGetDouble(POSITION_PRICE_OPEN);
      gStop=PositionGetDouble(POSITION_SL);
      gEntryLots=PositionGetDouble(POSITION_VOLUME);
      gPos=true;
      return true;
   }
   gPos=false; gTicket=0; return false;
}

// --- Drawing helpers -----------------------------------------------------
void DrawEntryMark(datetime t,double p,int side){
   if(!InpDrawObjects) return;
   string n="QF_E_"+IntegerToString((int)t); color c=(side==1?clrLime:clrRed); int code=(side==1?233:234);
   if(ObjectFind(0,n)<0) ObjectCreate(0,n,OBJ_ARROW,0,t,p);
   ObjectSetInteger(0,n,OBJPROP_ARROWCODE,code); ObjectSetInteger(0,n,OBJPROP_COLOR,c);
}
void DrawExitMark(datetime t,double p){
   if(!InpDrawObjects) return;
   string n="QF_X_"+IntegerToString((int)t);
   if(ObjectFind(0,n)<0) ObjectCreate(0,n,OBJ_ARROW,0,t,p);
   ObjectSetInteger(0,n,OBJPROP_ARROWCODE,251); ObjectSetInteger(0,n,OBJPROP_COLOR,clrYellow);
}
void DrawStopLine(datetime t,double p){
   if(!InpDrawObjects) return;
   string n="QF_STOP"; datetime t2=t+PeriodSeconds(InpTimeframe)*InpMaxHoldBars;
   if(ObjectFind(0,n)<0) ObjectCreate(0,n,OBJ_TREND,0,t,p,t2,p);
   else{ObjectSetInteger(0,n,OBJPROP_TIME,0,t);ObjectSetDouble(0,n,OBJPROP_PRICE,0,p);
        ObjectSetInteger(0,n,OBJPROP_TIME,1,t2);ObjectSetDouble(0,n,OBJPROP_PRICE,1,p);}
   ObjectSetInteger(0,n,OBJPROP_COLOR,clrOrange); ObjectSetInteger(0,n,OBJPROP_STYLE,STYLE_DASH);
   ObjectSetInteger(0,n,OBJPROP_RAY_RIGHT,false); ObjectSetInteger(0,n,OBJPROP_WIDTH,1);
}

// --- Daily 80/50 giveback lock (A2 magic only). Skip NEW entries. Open seat trails. ---
datetime A2DayStart(datetime t){
   MqlDateTime dt; TimeToStruct(t,dt);
   dt.hour=0; dt.min=0; dt.sec=0;
   return StructToTime(dt);
}
void A2DayLockEval(){
   if(!InpDayLock || InpDayLockArm<=0.0){ gDayLocked=false; return; }
   bool was=gDayLocked;
   gDayLocked=(gDayPeak>=InpDayLockArm-1e-9 && gDayPnl<=gDayPeak-InpDayLockGive+1e-9);
   if(gDayLocked && !was){
      Log("DAY_LOCK peak=$"+DoubleToString(gDayPeak,2)+
          " day=$"+DoubleToString(gDayPnl,2)+
          " give=$"+DoubleToString(gDayPeak-gDayPnl,2)+
          " arm=$"+DoubleToString(InpDayLockArm,0)+
          " maxGive=$"+DoubleToString(InpDayLockGive,0)+
          " — no new A2 entries today (open seat still managed)");
      A2Event("DAY_LOCK", DoubleToString(gDayPnl,2));
   }
}
void A2DayLockRollover(datetime barTime){
   datetime d0=A2DayStart(barTime);
   if(d0==gDayLockDate) return;
   if(gDayLockDate!=0)
      Log("DAY_LOCK_RESET prev_day=$"+DoubleToString(gDayPnl,2)+
          " peak=$"+DoubleToString(gDayPeak,2)+
          " locked="+(gDayLocked?"Y":"N"));
   gDayLockDate=d0; gDayPnl=0.0; gDayPeak=0.0; gDayLocked=false;
}
void A2DayLockAdd(double pnl){
   if(!InpDayLock) return;
   datetime d0=A2DayStart(TimeCurrent());
   if(gDayLockDate==0 || d0!=gDayLockDate) A2DayLockRollover(TimeCurrent());
   gDayPnl+=pnl;
   if(gDayPnl>gDayPeak) gDayPeak=gDayPnl;
   A2DayLockEval();
}
void A2DayLockRebuild(){
   gDayPnl=0.0; gDayPeak=0.0; gDayLocked=false;
   datetime now=TimeCurrent();
   datetime d0=A2DayStart(now);
   gDayLockDate=d0;
   if(!InpDayLock || InpDayLockArm<=0.0) return;
   if(!HistorySelect(d0, now+120)) return;
   datetime tms[]; double pnls[];
   ArrayResize(tms,0); ArrayResize(pnls,0);
   int n=HistoryDealsTotal();
   for(int i=0;i<n;i++){
      ulong dtk=HistoryDealGetTicket(i);
      if(dtk==0) continue;
      if(HistoryDealGetString(dtk,DEAL_SYMBOL)!=gSym) continue;
      if((ulong)HistoryDealGetInteger(dtk,DEAL_MAGIC)!=InpMagicNumber) continue;
      long e=HistoryDealGetInteger(dtk,DEAL_ENTRY);
      if(e!=DEAL_ENTRY_OUT && e!=DEAL_ENTRY_OUT_BY) continue;
      datetime dt=(datetime)HistoryDealGetInteger(dtk,DEAL_TIME);
      if(A2DayStart(dt)!=d0) continue;
      double p=HistoryDealGetDouble(dtk,DEAL_PROFIT)
              +HistoryDealGetDouble(dtk,DEAL_SWAP)
              +HistoryDealGetDouble(dtk,DEAL_COMMISSION);
      int k=ArraySize(tms);
      ArrayResize(tms,k+1); ArrayResize(pnls,k+1);
      tms[k]=dt; pnls[k]=p;
   }
   int m=ArraySize(tms);
   for(int a=0;a<m;a++)
      for(int b=a+1;b<m;b++)
         if(tms[b]<tms[a]){
            datetime tt=tms[a]; tms[a]=tms[b]; tms[b]=tt;
            double pp=pnls[a]; pnls[a]=pnls[b]; pnls[b]=pp;
         }
   for(int i=0;i<m;i++){
      gDayPnl+=pnls[i];
      if(gDayPnl>gDayPeak) gDayPeak=gDayPnl;
   }
   A2DayLockEval();
   Log("DAY_LOCK_REBUILD deals="+IntegerToString(m)+
       " day=$"+DoubleToString(gDayPnl,2)+
       " peak=$"+DoubleToString(gDayPeak,2)+
       " locked="+(gDayLocked?"Y":"N"));
}

// --- Trade execution -----------------------------------------------------
bool SendEntry(int side,double px,double sl,double lots,int tier,double atr,double sp,double ext){
   if(!InpAllowTrading){ Log("ENTRY_BLOCKED AllowTrading=false (shadow mode)"); return false; }
   if(gDayLocked){ Log("ENTRY_BLOCKED DAY_LOCK day=$"+DoubleToString(gDayPnl,2)+" peak=$"+DoubleToString(gDayPeak,2)); return false; }
   if(InpKillSwitch && GlobalVariableCheck(GV_KILL_TRIP) && GlobalVariableGet(GV_KILL_TRIP)>=0.5){ Log("ENTRY_BLOCKED DD_KILL"); return false; }
   if(gCircuitBroken){ Log("ENTRY_BLOCKED circuit breaker: "+gCircuitReason); return false; }
   double bid=SymbolInfoDouble(gSym,SYMBOL_BID),ask=SymbolInfoDouble(gSym,SYMBOL_ASK);
   // Re-check spread at fill time
   double sp2=ask-bid;
   if(sp2>InpMaxSpreadPoints*gPoint){
      Log("ENTRY_REJECT_SPREAD sp="+DoubleToString(sp2,gDigits)+" max="+DoubleToString(InpMaxSpreadPoints*gPoint,gDigits));
      A2Event("ENTRY_REJECT_SPREAD", DoubleToString(sp2,gDigits));
      return false;
   }
   MqlTradeRequest req; MqlTradeResult res; ZeroMemory(req); ZeroMemory(res);
   req.action=TRADE_ACTION_DEAL;
   req.symbol=gSym;
   req.volume=lots;
   req.type=(side==1?ORDER_TYPE_BUY:ORDER_TYPE_SELL);
   req.price=NormPx(px);
   req.sl=NormPx(sl);
   req.tp=0.0;
   req.deviation=(int)MathRound(InpAdverseSlippagePrice/gPoint);
   req.magic=InpMagicNumber;
   req.type_filling=FillMode();
   req.comment="QF_A2_T"+IntegerToString(tier);
   if(!OrderSend(req,res)){ Log("ORDER_SEND_FAIL rc="+IntegerToString(res.retcode)+" side="+(side==1?"BUY":"SELL")+" px="+DoubleToString(px,gDigits)); A2Event("ORDER_SEND_FAIL",IntegerToString(res.retcode)); return false; }
   if(res.retcode!=TRADE_RETCODE_DONE && res.retcode!=TRADE_RETCODE_PLACED){
      Log("ORDER_SEND_REJECT rc="+IntegerToString(res.retcode)); return false;
   }
   gTicket=res.order; gEntry=px; gStop=sl; gSide=side; gPos=true; gRunner=false; gBars=0; gActBars=0;
   gExtreme=px; gEntryLots=lots; gTier=tier; gEntryAtr=atr; gEntrySpread=sp2;
   gEntryExtension=ext; gEntrySession=SessionForTime(iTime(gSym,InpTimeframe,1));
   gEntryTime=iTime(gSym,InpTimeframe,1); gLastSwap=iTime(gSym,InpTimeframe,1); gSwapAcc=0; gMfe=0;
   Log("ENTRY_FILL ticket="+IntegerToString((int)gTicket)+" side="+(side==1?"LONG":"SHORT")+" tier="+IntegerToString(tier)+
       " px=$"+DoubleToString(px,gDigits)+" sl=$"+DoubleToString(sl,gDigits)+" lots="+DoubleToString(lots,2)+
       " atr=$"+DoubleToString(atr,2)+" ext="+DoubleToString(ext,3)+" spread="+DoubleToString(sp2,gDigits));
   if(InpWriteLedger) A2Book("ENTRY","FILL",px,lots,0.0);
   if(InpDrawObjects){ DrawEntryMark(iTime(gSym,InpTimeframe,0),px,side); DrawStopLine(iTime(gSym,InpTimeframe,0),sl); }
   return true;
}
bool SendExit(double px,string reason){
   if(!gPos||gTicket==0) return false;
   if(!InpAllowTrading){
      // Kill switch: even if off, if we ARE in a position (attached mid-trade) close it.
      // This is the documented kill-switch behavior.
      Log("KILL_SWITCH_CLOSE ticket="+IntegerToString((int)gTicket));
   }
   MqlTradeRequest req; MqlTradeResult res; ZeroMemory(req); ZeroMemory(res);
   req.action=TRADE_ACTION_DEAL;
   req.symbol=gSym;
   req.position=gTicket;
   req.volume=PositionGetDouble(POSITION_VOLUME);
   req.type=(gSide==1?ORDER_TYPE_SELL:ORDER_TYPE_BUY);
   req.price=NormPx(px);
   req.deviation=(int)MathRound(InpAdverseSlippagePrice/gPoint);
   req.magic=InpMagicNumber;
   req.type_filling=FillMode();
   req.comment="QF_A2_X_"+reason;
   if(!OrderSend(req,res)){ Log("ORDER_EXIT_FAIL rc="+IntegerToString(res.retcode)+" reason="+reason); return false; }
   // Track PnL from broker history after close (approximated here; exact read via HistorySelect)
   double real_pnl=0.0;
   HistorySelect(gEntryTime,TimeCurrent()+60);
   for(int i=HistoryDealsTotal()-1;i>=0;i--){
      ulong dtk=HistoryDealGetTicket(i);
      if(dtk==0) continue;
      if(HistoryDealGetString(dtk,DEAL_SYMBOL)!=gSym) continue;
      if(HistoryDealGetInteger(dtk,DEAL_MAGIC)!=InpMagicNumber) continue;
      if((ulong)HistoryDealGetInteger(dtk,DEAL_ORDER)!=gTicket &&
         (ulong)HistoryDealGetInteger(dtk,DEAL_POSITION_ID)!=gTicket) continue;
      long e=HistoryDealGetInteger(dtk,DEAL_ENTRY);
      if(e==DEAL_ENTRY_OUT||e==DEAL_ENTRY_OUT_BY){
         real_pnl+=HistoryDealGetDouble(dtk,DEAL_PROFIT)
                  +HistoryDealGetDouble(dtk,DEAL_SWAP)
                  +HistoryDealGetDouble(dtk,DEAL_COMMISSION);
      }
   }
   // Fallback estimate if history miss
   if(real_pnl==0){
      real_pnl=(px-gEntry)*gSide*gEntryLots*InpContractSizeOz - InpRoundTurnCommissionPerLot*gEntryLots + gSwapAcc;
   }
   gTrackedCash+=real_pnl;
   gTrades++;
   if(real_pnl>0){gWins++;gWinPnl+=real_pnl;}else{gLosses++;gLossPnl-=real_pnl;}
   if(gTrackedCash>gTrackedPeak)gTrackedPeak=gTrackedCash;
   else{double d=gTrackedPeak-gTrackedCash; if(d>gClosedDD)gClosedDD=d;}
   A2DayLockAdd(real_pnl);
   Log("EXIT_FILL ticket="+IntegerToString((int)gTicket)+" reason="+reason+" px=$"+DoubleToString(px,gDigits)+
       " real_pnl=$"+DoubleToString(real_pnl,2)+" bars="+IntegerToString(gBars)+
       " tracked=$"+DoubleToString(gTrackedCash,2)+" mfe=$"+DoubleToString(gMfe,2));
   if(InpWriteLedger) A2Book("EXIT",reason,px,gEntryLots,real_pnl);
   if(InpDrawObjects) DrawExitMark(iTime(gSym,InpTimeframe,0),px);
   // CB check
   if(gTrackedCash < InpCircuitBrakePct*gTrackedInitial){
      gCircuitBroken=true;
      gCircuitReason="Post-exit tracked $"+DoubleToString(gTrackedCash,2)+" < "+DoubleToString(InpCircuitBrakePct*100,0)+"% initial";
      Log("CIRCUIT_BREAKER_TRIPPED "+gCircuitReason);
   }
   gPos=false; gRunner=false; gTicket=0; gSide=0; gBars=0; gActBars=0; gEntryLots=0; gTier=0;
   return true;
}
bool ModifyStop(double new_sl){
   if(!gPos||gTicket==0) return false;
   double want=NormPx(new_sl);
   if(MathAbs(want-gStop)<gPoint) return true;
   double bid=SymbolInfoDouble(gSym,SYMBOL_BID), ask=SymbolInfoDouble(gSym,SYMBOL_ASK);
   long stops=(long)SymbolInfoInteger(gSym,SYMBOL_TRADE_STOPS_LEVEL);
   long freeze=(long)SymbolInfoInteger(gSym,SYMBOL_TRADE_FREEZE_LEVEL);
   double gap=MathMax((double)MathMax(stops,freeze),1.0)*gPoint;
   bool through=(gSide==1?(want>=bid-gap):(want<=ask+gap));
   if(through){
      Log("TRAIL_THROUGH_MARKET sl="+DoubleToString(want,gDigits)+
          " bid="+DoubleToString(bid,gDigits)+" ask="+DoubleToString(ask,gDigits)+" — flatten");
      A2Event("TRAIL_THROUGH_MARKET", DoubleToString(want,gDigits));
      double px=(gSide==1?bid:ask);
      return SendExit(px,"TRAIL");
   }
   MqlTradeRequest req; MqlTradeResult res; ZeroMemory(req); ZeroMemory(res);
   req.action=TRADE_ACTION_SLTP;
   req.symbol=gSym;
   req.position=gTicket;
   req.sl=want; req.tp=0.0;
   if(!OrderSend(req,res)){ Log("MODIFY_FAIL rc="+IntegerToString(res.retcode)); return false; }
   if(res.retcode==TRADE_RETCODE_INVALID_STOPS){
      Log("MODIFY_FAIL invalid stops — flatten TRAIL");
      double px=(gSide==1?bid:ask);
      return SendExit(px,"TRAIL");
   }
   gStop=want;
   Log("STOP_MOVED ticket="+IntegerToString((int)gTicket)+" new_sl=$"+DoubleToString(want,gDigits));
   A2Event("STOP_MOVED", DoubleToString(want,gDigits));
   if(InpDrawObjects) DrawStopLine(iTime(gSym,InpTimeframe,0),want);
   return true;
}

// --- Bar processing (real positions) -------------------------------------
void ProcessBar(const MqlRates &b){
   if(!gPos) return;
   gBars++;
   gSwapAcc+=AccrueSwapEstimate(gLastSwap,b.time,gSide,gEntryLots); gLastSwap=b.time;
   bool stopHit=(gSide==1?b.low<=gStop:b.high>=gStop);
   bool actHit=(!gRunner&&(gSide==1?b.high>=gEntry+InpActivationDistance:b.low<=gEntry-InpActivationDistance));

   if(stopHit){
      double fillPx=gStop-gSide*InpAdverseSlippagePrice;
      SendExit(fillPx,actHit?"STOP_TIE":"STOP"); return;
   }
   if(!gRunner&&actHit){
      gRunner=true; gActBars=0;
      gExtreme=(gSide==1?b.high:b.low);
      double newStop=gEntry+gSide*InpRunnerLock;
      ModifyStop(newStop);
      Log("RUNNER_ACTIVATED new_stop=$"+DoubleToString(newStop,gDigits));
   } else if(gRunner){
      gActBars++;
      gExtreme=(gSide==1?MathMax(gExtreme,b.high):MathMin(gExtreme,b.low));
      double mfe=(gExtreme-gEntry)*gSide*gEntryLots*InpContractSizeOz; gMfe=MathMax(gMfe,mfe);
      if(gActBars>=InpTrailDelayBars){
         double prog=(gExtreme-gEntry)*gSide;
         int steps=(prog>=InpTrailTrigger?(int)MathFloor(prog/InpTrailTrigger):0);
         double cand=gEntry+gSide*(InpRunnerLock+steps*InpTrailStep);
         double clamped=(gSide==1?MathMin(cand,gExtreme-gPoint):MathMax(cand,gExtreme+gPoint));
         double newStop=(gSide==1?MathMax(gStop,clamped):MathMin(gStop,clamped));
         if(newStop!=gStop) ModifyStop(newStop);
      }
   }
   if(gPos&&gBars>=InpMaxHoldBars){
      double bid=SymbolInfoDouble(gSym,SYMBOL_BID), ask=SymbolInfoDouble(gSym,SYMBOL_ASK);
      double px=(gSide==1?bid:ask); SendExit(px,"TIME");
   }
}

// --- Intra-bar trail update (when runner is on) --------------------------
void IntraBarTrail(){
   if(!gPos||!InpAllowTrading) return;
   double bid=SymbolInfoDouble(gSym,SYMBOL_BID), ask=SymbolInfoDouble(gSym,SYMBOL_ASK);
   // Lock BE+$1 on tick when MTM hits +$16. Do not wait for M5 close.
   // Buy: Bid >= entry+16. Sell: Ask <= entry-16. Broker SL = fill+$1 (legal, ~$15 from market).
   if(!gRunner){
      bool act=(gSide==1?(bid>=gEntry+InpActivationDistance):(ask<=gEntry-InpActivationDistance));
      if(!act) return;
      gRunner=true; gActBars=0;
      gExtreme=(gSide==1?bid:ask);
      double newStop=gEntry+gSide*InpRunnerLock;
      ModifyStop(newStop);
      Log("RUNNER_ACTIVATED_INTRABAR new_stop=$"+DoubleToString(newStop,gDigits)+
          " bid=$"+DoubleToString(bid,gDigits)+" ask=$"+DoubleToString(ask,gDigits));
      A2Event("RUNNER_INTRABAR", DoubleToString(newStop,gDigits));
      return;
   }
   MqlRates r0[1]; int copied=CopyRates(gSym,InpTimeframe,0,1,r0);
   if(copied==1){
      double h=r0[0].high,l=r0[0].low;
      gExtreme=(gSide==1?MathMax(gExtreme,h):MathMin(gExtreme,l));
      double mfe=(gExtreme-gEntry)*gSide*gEntryLots*InpContractSizeOz; gMfe=MathMax(gMfe,mfe);
      if(gActBars>=InpTrailDelayBars){
         double prog=(gExtreme-gEntry)*gSide;
         int steps=(prog>=InpTrailTrigger?(int)MathFloor(prog/InpTrailTrigger):0);
         double cand=gEntry+gSide*(InpRunnerLock+steps*InpTrailStep);
         double clamped=(gSide==1?MathMin(cand,gExtreme-gPoint):MathMax(cand,gExtreme+gPoint));
         double newStop=(gSide==1?MathMax(gStop,clamped):MathMin(gStop,clamped));
         if(newStop!=gStop) ModifyStop(newStop);
      }
   }
}

// --- New-bar master ------------------------------------------------------
void OnNewBar(){
   MqlRates r[]; ArraySetAsSeries(r,false);
   int n=CopyRates(gSym,InpTimeframe,0,InpLookbackBars,r); if(n<400) return;
   A2DayLockRollover(r[n-1].time);

   // Kill switch: trading turned off while in position → close at market
   bool killed=false;
   if(gPos && !InpAllowTrading){
      double bid=SymbolInfoDouble(gSym,SYMBOL_BID), ask=SymbolInfoDouble(gSym,SYMBOL_ASK);
      double px=(gSide==1?bid:ask);
      SendExit(px,"KILL_SWITCH"); killed=true;
   }

   // Also detect if position closed externally (SL/TP/manual) so state stays in sync
   if(gPos && !HasOurPosition()){
      Log("POSITION_CLOSED_EXTERNALLY ticket="+IntegerToString((int)gTicket));
      // Reconcile PnL from history (best-effort)
      double real_pnl=0.0;
      HistorySelect(gEntryTime,TimeCurrent()+60);
      for(int i=HistoryDealsTotal()-1;i>=0;i--){
         ulong dtk=HistoryDealGetTicket(i);
         if(dtk==0) continue;
         if(HistoryDealGetString(dtk,DEAL_SYMBOL)!=gSym) continue;
         if(HistoryDealGetInteger(dtk,DEAL_MAGIC)!=InpMagicNumber) continue;
         long e=HistoryDealGetInteger(dtk,DEAL_ENTRY);
         if(e==DEAL_ENTRY_OUT||e==DEAL_ENTRY_OUT_BY){
            real_pnl+=HistoryDealGetDouble(dtk,DEAL_PROFIT)+HistoryDealGetDouble(dtk,DEAL_SWAP)+HistoryDealGetDouble(dtk,DEAL_COMMISSION);
         }
      }
      if(real_pnl!=0){
         gTrackedCash+=real_pnl; gTrades++;
         if(real_pnl>0){gWins++;gWinPnl+=real_pnl;}else{gLosses++;gLossPnl-=real_pnl;}
         A2DayLockAdd(real_pnl);
      }
      if(InpWriteLedger) A2Book("EXIT","EXTERNAL",gStop,gEntryLots,real_pnl);
      gPos=false; gRunner=false; gTicket=0; gSide=0; gBars=0; gActBars=0; gEntryLots=0; gTier=0;
      killed=true;
   }

   // Compute conviction
   ComputeConviction(r,n,gTierArr);

   MqlDateTime nt; TimeToStruct(r[n-1].time,nt);
   bool closedThisBar=killed;

   // End-of-period check (virtual; no force-close of live runners)
   // A2: no quarterly withdrawal. Period clock is not used.

   // Rollover flat at server 23:55 (UTC 20:55)
   if(gPos && nt.hour==23 && nt.min==55){
      double px=r[n-1].open-gSide*(SpreadPrice()/2.0+InpAdverseSlippagePrice);
      SendExit(px,"ROLLOVER_FLAT");
      closedThisBar=true;
   } else if(gPos){
      ProcessBar(r[n-2]);
      if(!gPos) closedThisBar=true;
   }

   // If a period ended while we were in a position and we just closed, finalize


   // Compute signal
   double atr_val=0, ext_val=0;
   int sig=ComputeSignalAndAtr(r,n,atr_val,ext_val);

   if(nt.hour==23&&nt.min==55&&sig!=0){ Log("SIG_BLOCKED_ROLLOVER"); sig=0; }
   if(gDayLocked && sig!=0){
      Log("SIG_BLOCKED_DAY_LOCK day=$"+DoubleToString(gDayPnl,2)+
          " peak=$"+DoubleToString(gDayPeak,2)+
          " give=$"+DoubleToString(gDayPeak-gDayPnl,2));
      sig=0;
   }
   if(gPos && sig!=0){ Log("SIG_REJECT_ACTIVE"); sig=0; }
   if(InpBlockSameBarReentry && closedThisBar && sig!=0){ Log("SIG_REJECT_EXIT_SAME_BAR"); sig=0; }
   if(!InpAllowTrading && sig!=0){
      // Shadow mode: log the signal and tier but don't send
      int tier=TierOf(n-1,sig);
      double lots=LotsFor(tier);
      Log("SHADOW_SIGNAL side="+(sig==1?"LONG":"SHORT")+" tier="+IntegerToString(tier)+
          " would_lots="+DoubleToString(lots,2)+" atr=$"+DoubleToString(atr_val,2)+" ext="+DoubleToString(ext_val,3));
      gSide=sig; gTier=tier; gEntry=0; gStop=0;
      if(InpWriteLedger) A2Book("SHADOW","SHADOW_SIGNAL",0.0,lots,0.0);
      gLastBar=r[n-1].time; return;
   }
   if(sig==0){ gLastBar=r[n-1].time; return; }
   if(gCircuitBroken){ Log("SIG_REJECT_CIRCUIT_BROKEN"); gLastBar=r[n-1].time; return; }

   // Tier
   int tier=TierOf(n-1,sig);
   if(tier==2){
      Log("SIG_V123_TIER_B_BLOCKED side="+(sig==1?"LONG":"SHORT")+" (ravand opposes)");
      gLastBar=r[n-1].time; return;
   }
   double mult=(tier==1?InpTierAMult:(tier==2?InpTierBMult:InpTierCMult));
   if(mult<=0){ Log("SIG_V123_TIER_ZERO tier="+IntegerToString(tier)); gLastBar=r[n-1].time; return; }

   double sp=SpreadPrice();
   if(sp>InpMaxSpreadPoints*gPoint){
      Log("SIG_REJECT_SPREAD sp="+DoubleToString(sp,gDigits)+" max="+DoubleToString(InpMaxSpreadPoints*gPoint,gDigits));
      gLastBar=r[n-1].time; return;
   }
   double askpx=SymbolInfoDouble(gSym,SYMBOL_ASK), bidpx=SymbolInfoDouble(gSym,SYMBOL_BID);
   double entry=(sig==1?askpx:bidpx);
   double stop=entry-sig*InpStopDistance;
   double lots=LotsFor(tier);
   if(lots<=0){ Log("SIG_REJECT_ZERO_LOTS tier="+IntegerToString(tier)); gLastBar=r[n-1].time; return; }
   if(HasOurPosition()){ Log("SIG_REJECT_POSITION_EXISTS"); gLastBar=r[n-1].time; return; }
   Log("SIGNAL_V123 side="+(sig==1?"LONG":"SHORT")+" tier="+IntegerToString(tier)+" entry=$"+DoubleToString(entry,gDigits)+
       " stop=$"+DoubleToString(stop,gDigits)+" lots="+DoubleToString(lots,2)+" spread="+DoubleToString(sp,gDigits)+
       " atr=$"+DoubleToString(atr_val,2)+" ext="+DoubleToString(ext_val,3));
   SendEntry(sig,entry,stop,lots,tier,atr_val,sp,ext_val);
   gLastBar=r[n-1].time;
}

// --- Comment / UI --------------------------------------------------------
void UpdateComment(){
   double pf=(gLossPnl>0?gWinPnl/gLossPnl:(gWinPnl>0?99.0:0.0));
   double wr=(gTrades>0?100.0*gWins/gTrades:0.0);
   string sd="FLAT"; if(gSide==1)sd="LONG"; else if(gSide==-1)sd="SHORT";
   string mode=(InpAllowTrading?"TRADES_ENABLED":"TRADES_DISABLED (shadow)");
   string acc=(AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_DEMO?"DEMO":(AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_REAL?"REAL":"CONTEST"));
   string cb=(gCircuitBroken?"CIRCUIT_BROKEN":"active");
   double broker_eq=AccountInfoDouble(ACCOUNT_EQUITY);
   string s="QF V1.2.3 FULL STACK LEVEL "+LEVEL+" "+MODE+" "+acc+"\n"+
            mode+" magic="+IntegerToString((int)InpMagicNumber)+" "+cb+"\n"+
            "BrokerEq=$"+DoubleToString(broker_eq,2)+" Tracked=$"+DoubleToString(gTrackedCash,2)+
            " VirtualWD=$"+DoubleToString(gTotalVirtualWD,2)+"\n";
   if(InpKillSwitch)
      s+="Kill 10/20  ceil=$"+DoubleToString(gKillCeiling,0)+
         " floor=$"+DoubleToString(gKillFloor,0)+
         " steps="+IntegerToString(gKillSteps)+
         " tripEq=$"+DoubleToString(gKillTripEq,2)+"\n";
   if(InpDayLock)
      s+="DayLock "+DoubleToString(InpDayLockArm,0)+"/"+DoubleToString(InpDayLockGive,0)+
         "  day=$"+DoubleToString(gDayPnl,2)+
         " peak=$"+DoubleToString(gDayPeak,2)+
         " "+(gDayLocked?"LOCKED (no new entries)":(gDayPeak>=InpDayLockArm-1e-9?"armed":"idle"))+"\n";
   s+="Period="+IntegerToString(gPeriodIdx)+" (started=$"+DoubleToString(gPeriodStartCash,2)+")\n"+
            "Closed="+IntegerToString(gTrades)+" WR="+DoubleToString(wr,1)+"% PF="+DoubleToString(pf,2)+" DD=$"+DoubleToString(gClosedDD,2)+"\n"+
            "Spread="+DoubleToString(SpreadPrice()/gPoint,0)+"pt max="+IntegerToString(InpMaxSpreadPoints)+"pt Now="+TimeToString(TimeCurrent(),TIME_DATE|TIME_MINUTES)+" Side="+sd;
   if(gPos)s+="\nEntry=$"+DoubleToString(gEntry,gDigits)+" Stop=$"+DoubleToString(gStop,gDigits)+" Tier="+IntegerToString(gTier)+
              " Lots="+DoubleToString(gEntryLots,2)+" Bars="+IntegerToString(gBars)+" Runner="+(gRunner?"on":"off")+
              " MFE=$"+DoubleToString(gMfe,2);
   Comment(s);
}

// --- Lifecycle -----------------------------------------------------------
void A2KillApplyTrip(){
   double hole=InpKillPct/100.0;
   if(hole<0.0) hole=0.0;
   if(hole>0.99) hole=0.99;
   if(gKillCeiling<=0.0) gKillCeiling=gKillInit;
   gKillFloor=gKillCeiling*(1.0-hole);
   gKillTripEq=gKillFloor;
}

void A2KillPersist(){
   GlobalVariableSet(GV_KILL_INIT, gKillInit);
   GlobalVariableSet(GV_KILL_EQ, gKillEqLatch);
   GlobalVariableSet(GV_KILL_CEIL, gKillCeiling);
   GlobalVariableSet(GV_KILL_STEP, (double)gKillSteps);
}

void A2KillLatch(){
   if(!InpKillSwitch){
      gKillInit=0; gKillFloor=0; gKillEqLatch=0; gKillTripEq=0; gKillCeiling=0; gKillSteps=0;
      return;
   }
   gKillInit=(InpKillInitial>0.0?InpKillInitial:551.0);
   if(GlobalVariableCheck(GV_KILL_EQ) && GlobalVariableGet(GV_KILL_EQ)>0.0)
      gKillEqLatch=GlobalVariableGet(GV_KILL_EQ);
   else {
      gKillEqLatch=AccountInfoDouble(ACCOUNT_EQUITY);
      if(gKillEqLatch<1.0) gKillEqLatch=AccountInfoDouble(ACCOUNT_BALANCE);
   }
   if(GlobalVariableCheck(GV_KILL_CEIL) && GlobalVariableGet(GV_KILL_CEIL)>=gKillInit)
      gKillCeiling=GlobalVariableGet(GV_KILL_CEIL);
   else if(GlobalVariableCheck(GV_KILL_CEIL_OLD) && GlobalVariableGet(GV_KILL_CEIL_OLD)>=gKillInit)
      gKillCeiling=GlobalVariableGet(GV_KILL_CEIL_OLD);
   else
      gKillCeiling=gKillInit;
   if(GlobalVariableCheck(GV_KILL_STEP) && GlobalVariableGet(GV_KILL_STEP)>=0.0)
      gKillSteps=(int)MathRound(GlobalVariableGet(GV_KILL_STEP));
   else if(GlobalVariableCheck(GV_KILL_STEP_OLD) && GlobalVariableGet(GV_KILL_STEP_OLD)>=0.0)
      gKillSteps=(int)MathRound(GlobalVariableGet(GV_KILL_STEP_OLD));
   else
      gKillSteps=0;
   A2KillApplyTrip();
   A2KillPersist();
}

void A2KillRatchet(const double broker_eq){
   if(!InpKillSwitch) return;
   if(gKillCeiling<=0.0) A2KillLatch();
   if(InpKillGrowthPct<=0.0){ A2KillApplyTrip(); return; }
   double g=InpKillGrowthPct/100.0;
   int guard=0;
   bool stepped=false;
   while(gKillCeiling*(1.0+g)<=broker_eq+1e-9 && guard<200){
      gKillCeiling*=(1.0+g);
      gKillSteps++;
      guard++;
      stepped=true;
   }
   A2KillApplyTrip();
   if(stepped){
      A2KillPersist();
      Log("KILL_RATCHET steps="+IntegerToString(gKillSteps)+
          " ceiling $"+DoubleToString(gKillCeiling,2)+
          " floor $"+DoubleToString(gKillFloor,2)+
          " equity $"+DoubleToString(broker_eq,2)+
          " tripEq $"+DoubleToString(gKillTripEq,2));
      A2Event("KILL_RATCHET", DoubleToString(gKillCeiling,2));
   }
}

void A2KillFlattenAll(){
   for(int pass=0; pass<8; pass++){
      int n=PositionsTotal();
      if(n<=0) break;
      for(int i=n-1; i>=0; i--){
         ulong tk=PositionGetTicket(i);
         if(tk==0) continue;
         if(!PositionSelectByTicket(tk)) continue;
         string sym=PositionGetString(POSITION_SYMBOL);
         long type=PositionGetInteger(POSITION_TYPE);
         double vol=PositionGetDouble(POSITION_VOLUME);
         double px=(type==POSITION_TYPE_BUY?SymbolInfoDouble(sym,SYMBOL_BID):SymbolInfoDouble(sym,SYMBOL_ASK));
         MqlTradeRequest req; MqlTradeResult res; ZeroMemory(req); ZeroMemory(res);
         req.action=TRADE_ACTION_DEAL;
         req.symbol=sym;
         req.position=tk;
         req.volume=vol;
         req.type=(type==POSITION_TYPE_BUY?ORDER_TYPE_SELL:ORDER_TYPE_BUY);
         req.price=px;
         req.deviation=30;
         req.magic=(ulong)PositionGetInteger(POSITION_MAGIC);
         req.comment="QF_DD_KILL";
         if(!OrderSend(req,res))
            Log("KILL_CLOSE_FAIL tk="+IntegerToString((int)tk)+" rc="+IntegerToString(res.retcode));
      }
   }
   gPos=false; gRunner=false; gTicket=0; gSide=0;
}

bool A2KillCheck(){
   if(!InpKillSwitch) return false;
   if(gKillTripEq<=0.0) A2KillLatch();
   bool tripped=(GlobalVariableCheck(GV_KILL_TRIP) && GlobalVariableGet(GV_KILL_TRIP)>=0.5);
   double eq=AccountInfoDouble(ACCOUNT_EQUITY);
   A2KillRatchet(eq);
   if(!tripped && eq<=gKillTripEq){
      tripped=true;
      GlobalVariableSet(GV_KILL_TRIP, 1.0);
      Log("DD_KILL 10/20 ceiling $"+DoubleToString(gKillCeiling,2)+" floor $"+DoubleToString(gKillFloor,2)+
          " steps="+IntegerToString(gKillSteps)+
          " brokerEq="+DoubleToString(eq,2)+" tripAt="+DoubleToString(gKillTripEq,2)+
          " flatten ALL + ExpertRemove");
      A2Event("DD_KILL", DoubleToString(eq,2));
   }
   if(!tripped) return false;
   A2KillFlattenAll();
   Comment("A2 KILLED  10/20  equity $"+DoubleToString(eq,2)+
           "  ceiling $"+DoubleToString(gKillCeiling,2)+
           "  floor $"+DoubleToString(gKillFloor,2)+
           "\nDelete GlobalVariable QF_KILL_TRIPPED to re-arm.");
   ExpertRemove();
   return true;
}

int OnInit(){
   A2KillLatch();
   A2KillRatchet(AccountInfoDouble(ACCOUNT_EQUITY));
   gSym=(InpSymbol==""?_Symbol:InpSymbol);
   if(!SymbolSelect(gSym,true)){ Print("QF_L1_V123 INIT_ERROR symbol"); return INIT_FAILED; }
   if(InpTimeframe!=PERIOD_M5){ Print("QF_L1_V123 INIT_ERROR M5 only"); return INIT_PARAMETERS_INCORRECT; }
   gDigits=(int)SymbolInfoInteger(gSym,SYMBOL_DIGITS);
   gPoint=SymbolInfoDouble(gSym,SYMBOL_POINT);
   gTrackedInitial=InpStartingEquityOverride;
   gTrackedCash=gTrackedInitial; gTrackedPeak=gTrackedInitial;
   gTotalVirtualWD=0; gClosedDD=0;
   gTrades=0;gWins=0;gLosses=0;gWinPnl=0;gLossPnl=0;
   gPos=false;gRunner=false;gTicket=0;gCircuitBroken=false;
   if(InpDrawObjects) ObjectsDeleteAll(0);
   gCsv=INVALID_HANDLE; gLog=INVALID_HANDLE; gPer=INVALID_HANDLE;
   FolderCreate("QF_A2");
   if(InpWriteLedger) A2Event("INIT","append-ledger 24/7");
   string acc=(AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_DEMO?"DEMO":(AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_REAL?"REAL":"CONTEST"));
   string mode=(InpAllowTrading?"TRADES_ENABLED":"TRADES_DISABLED");
   Print("============================================================");
   Print("QF_LEVEL1_V123_INIT symbol="+gSym+" tf=M5 mode="+MODE+" account="+acc+" orders="+mode+" v="+V1_2_3_PARITY_VERSION);
   Print("  *** SAFETY CHECK ***  If account=REAL and orders=TRADES_ENABLED you are on real money — HALT.");
   Print("  Hard safety: MaxLots="+DoubleToString(InpMaxLotSize,2)+" MaxSpread="+IntegerToString(InpMaxSpreadPoints)+"pt Slip="+DoubleToString(InpAdverseSlippagePrice,gDigits)+" Magic="+IntegerToString((int)InpMagicNumber));
   Print("  KILL 10/20 ratchet  sleeve $"+DoubleToString(gKillInit,0)+
         "  growth +"+DoubleToString(InpKillGrowthPct,0)+"%  hole "+DoubleToString(InpKillPct,0)+"%"+
         "  now ceiling $"+DoubleToString(gKillCeiling,0)+" floor $"+DoubleToString(gKillFloor,0)+
         "  steps="+IntegerToString(gKillSteps)+
         "  trip if broker equity <= $"+DoubleToString(gKillTripEq,2)+
         "  (ladder from origin 1000 up to ACCOUNT equity — 20% of last step, shared with D13)");
   Print("  V1.2.2 parity: SL=$16 Act=$16 Lock=$1 Trail: delay=5 trig=$3 step=$4 MB=72 Rollover=23:55srv");
   Print("  DAY LOCK "+(InpDayLock?"ON":"OFF")+
         " arm=$"+DoubleToString(InpDayLockArm,0)+
         " giveback=$"+DoubleToString(InpDayLockGive,0)+
         " (skip NEW A2 entries only; open seat trails; server-day reset; this magic only)");
   Print("  V1.2.3 MM: tiers A="+DoubleToString(InpTierAMult,1)+"x B="+DoubleToString(InpTierBMult,1)+"x(BLOCKED) C="+DoubleToString(InpTierCMult,1)+"x"
         +" baseRisk="+DoubleToString(InpBaseRiskPct*100,1)+"% init=$"+DoubleToString(gTrackedInitial,0)
         +" period="+IntegerToString(InpPeriodDays)+"d WD="+DoubleToString(InpWdFraction*100,0)+"%/"+DoubleToString(InpRetainFraction*100,0)+"% CB="+DoubleToString(InpCircuitBrakePct*100,0)+"%");
   Print("  reports: MQL5/Files/QF_A2/Ledger.csv + Events.csv (append, survives restart)");
   Print("============================================================");
   Log("INIT symbol="+gSym+" account="+acc+" orders="+mode+" digits="+IntegerToString(gDigits)+" point="+DoubleToString(gPoint,gDigits));
   // Re-attach to existing position
   HasOurPosition();
   if(gPos){ Log("REATTACHED to existing ticket="+IntegerToString((int)gTicket)+" side="+(gSide==1?"LONG":"SHORT")); A2Event("REATTACH",IntegerToString((int)gTicket)); }
   A2DayLockRebuild();
   datetime first_bar_time=0;
   MqlRates r0[]; ArraySetAsSeries(r0,false);
   int nn=CopyRates(gSym,InpTimeframe,0,InpLookbackBars,r0);
   if(nn>=2){ first_bar_time=r0[0].time; StartNewPeriod(first_bar_time,gTrackedInitial); }
   return INIT_SUCCEEDED;
}

void OnTick(){
   if(A2KillCheck()) return;
   datetime now=iTime(gSym,InpTimeframe,0);
   if(now!=0&&now!=gLastBar){ gLastBar=now; OnNewBar(); }
   IntraBarTrail();
   UpdateComment();
}

void OnDeinit(const int reason){
   Comment("");
   if(InpDrawObjects) ObjectsDeleteAll(0);
   A2Event("DEINIT","reason="+IntegerToString(reason)+" trades="+IntegerToString(gTrades));
   if(gCsv!=INVALID_HANDLE) FileClose(gCsv);
   if(gLog!=INVALID_HANDLE) FileClose(gLog);
   if(gPer!=INVALID_HANDLE) FileClose(gPer);
   Print("QF_L1_V123 DEINIT reason="+IntegerToString(reason));
}
