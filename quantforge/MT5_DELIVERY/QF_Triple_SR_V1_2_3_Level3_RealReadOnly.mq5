// QuantForge Level 3 (read-only real-account shadow) — V1.2.3 FULL STACK
// =====================================================================
// THIS EA NEVER PLACES, MODIFIES, OR CLOSES ANY ORDER. It is safe to attach
// to a REAL account. It VIRTUALLY tracks the Full Stack V1.2.3 strategy:
//
//   * V1.2.2 core signal engine (identical parity with V1.2.2 L3):
//     - HA + TIA(52) EMAs, HalfTrend Fast(2)/Slow(4),
//       movement filter 10>$20, extension cap 1.5×ATR,
//       had-long/short one-shot, fixed $16 SL, $16 runner activation,
//       BE lock +$1, step trail delay=5/trig=3/step=4, maxhold=72,
//       rollover flat at 23:55 server (20:55 UTC), SL wins ties.
//
//   * V1.2.3 Full Stack additions:
//     - trend_ali HMA(360) slope filter + ravand M18+H1 MTF HA confirm
//     - Tier classification (from Conviction.mqh):
//         A=full agree   (2.0× size)
//         B=TA+trend_ali agree, ravand OPPOSES → PERMANENTLY BLOCKED (0.0×)
//         C=other        (1.0× size)
//     - Per-trade COMPOUNDING: lots recomputed from current virtual cash
//       after closed trades (anti-martingale on virtual equity)
//     - QUARTERLY 75/25 profit withdrawal every 90 days (period-relative)
//     - Circuit breaker: halt virtual trading if cash < 80% of initial
//
// Safety audit (grep-verified before delivery):
//   ZERO calls to OrderSend / OrderSendAsync / CTrade / PositionOpen /
//   PositionClose / OrderModify / OrderDelete / OrderClose.
// Only File*, Comment*, Print*, Object*, CopyRates, SymbolInfo* are used.
//
// Output files (MQL5/Files/):
//   QF_L3_V123_Ledger.csv  - one row per virtual trade
//   QF_L3_V123_Events.log  - verbose event log
//   QF_L3_V123_Periods.csv - one row per 90-day period with WD tracking
//   QF_L3_V123_Equity.csv  - one row per bar with virtual cash / tier / MTM
// =====================================================================
#property strict
#property version   "1.235"
#property description "QF Level 3 — V1.2.3 Full Stack Real-Account Read-Only. ZERO orders."

#define LEVEL "3"
#define MODE  "FULLSTACK_V123_READONLY"

#include <QF_V1_2_3_Conviction.mqh>

// --- Inputs --------------------------------------------------------------
input string   InpSymbol="";
input ENUM_TIMEFRAMES InpTimeframe=PERIOD_M5;
input int      InpLookbackBars=5000;

// V1.2.2 frozen parameters (parity-locked, do NOT change)
input int      InpTiaLength=52;
input int      InpFastHalfTrend=2;
input int      InpSlowHalfTrend=4;
input int      InpMovementLength=10;
input double   InpMovementMinimum=20.0;
input int      InpAtrLength=14;
input double   InpMaxTiaExtensionAtr=1.5;
input double   InpVirtualBaseLots=0.01;
input double   InpStopDistance=16.0;
input double   InpActivationDistance=16.0;
input double   InpRunnerLock=1.0;
input int      InpTrailDelayBars=5;
input double   InpTrailTrigger=3.0;
input double   InpTrailStep=4.0;
input int      InpMaxHoldBars=72;

// V1.2.3 money management (frozen)
input double   InpInitialEquity=1000.0;
input double   InpBaseRiskPct=0.016;        // 1.6% base (1/7 half-Kelly)
input double   InpTierAMult=2.0;
input double   InpTierBMult=0.0;            // 0 => Tier-B blocked (PERMANENT)
input double   InpTierCMult=1.0;
input int      InpPeriodDays=90;
input double   InpWdFraction=0.75;
input double   InpRetainFraction=0.25;
input double   InpCircuitBrakePct=0.80;
input int      InpContractSizeOz=100;       // XAU standard lot = 100 oz
input double   InpMinLot=0.01;
input double   InpLotStep=0.01;
input double   InpMaxLot=1.0;               // safety cap for compounding demo

// Cost model (LiteFinance parity)
input double   InpMockSpreadPrice=0.0;      // 0 = use live spread
input double   InpAdverseSlippagePrice=0.03;
input double   InpRoundTurnCommissionPerLot=10.0;
input double   InpSwapLongPointsPerLot=-89.136;
input double   InpSwapShortPointsPerLot=3.45;
input int      InpServerUtcOffsetHours=3;

// Reporting
input bool     InpDrawObjects=true;
input bool     InpWriteLedger=true;
input string   InpLedgerFile="QF_L3_V123_Ledger.csv";
input string   InpEventLog="QF_L3_V123_Events.log";
input string   InpPeriodFile="QF_L3_V123_Periods.csv";
input string   InpEquityFile="QF_L3_V123_Equity.csv";

// --- State ---------------------------------------------------------------
string gSym; double gPoint; int gDigits;
datetime gLastBar=0;
bool     gPos=false; bool gRunner=false;
int      gSide=0; int gBars=0; int gActBars=0; int gTier=0;
double   gEntry=0; double gStop=0; double gExtreme=0; datetime gEntryTime=0;
double   gLots=0; double gSwap=0; datetime gLastSwap=0;
double   gEntryAtr=0; double gEntrySpread=0; string gEntrySession="";
double   gEntryExtension=0; double gMfe=0;

// MM state
double   gCash=0; double gPeak=0; double gInitial=0;
datetime gPeriodStart=0; double   gPeriodStartCash=0; int   gPeriodIdx=0;
double   gTotalWithdrawn=0; bool   gCircuitBroken=false; string gCircuitReason="";
int      gTrades=0,gWins=0,gLosses=0; double gWinPnl=0,gLossPnl=0,gDD=0;

int gCsv=INVALID_HANDLE, gLog=INVALID_HANDLE, gPer=INVALID_HANDLE, gEq=INVALID_HANDLE;
int gTierArr[];  // tier array per bar (filled by ComputeConviction; unused directly but needed by TierOf)

// --- Utilities -----------------------------------------------------------
void Log(string line){
   string ts=TimeToString(TimeCurrent(),TIME_DATE|TIME_MINUTES|TIME_SECONDS);
   Print("QF_L3_V123 "+line);
   if(gLog!=INVALID_HANDLE){ FileWrite(gLog,ts,line); FileFlush(gLog); }
}
double NormPx(double p){ return NormalizeDouble(p,gDigits); }
input bool   InpRoundLotsHalfUp     = true;  // CP-C-021: round-half-up to lot step (Python parity). false = legacy floor.
input bool   InpBlockSameBarReentry = false; // CP-C-021: legacy LP-004 rule. Python has no equivalent; false = parity.
double RoundLot(double l){
   double q = InpRoundLotsHalfUp ? MathFloor(l/InpLotStep + 0.5) : MathFloor(l/InpLotStep);
   double lots=MathMax(InpMinLot,MathMin(InpMaxLot,q*InpLotStep));
   return NormalizeDouble(lots,2);
}
string SessionForTime(datetime t){
   MqlDateTime s; TimeToStruct(t,s);
   int h=s.hour;
   // Server is UTC+3, so sessions shifted accordingly:
   // London 07-12 UTC ~ 10-15 srv; NY 13-17 UTC ~ 16-20 srv; Asia ~22-06 srv
   if(h>=16&&h<20) return "NY";
   if(h>=10&&h<15)  return "LONDON";
   if(h>=0&&h<6)    return "ASIA";
   if(h>=22)        return "ASIA";
   return "OVERLAP";
}
double LiveSpread(){
   if(InpMockSpreadPrice>0) return InpMockSpreadPrice;
   return (SymbolInfoDouble(gSym,SYMBOL_ASK)-SymbolInfoDouble(gSym,SYMBOL_BID));
}

// --- Indicator helpers (identical parity to V1.2.2 L1) -------------------
double HH(const MqlRates &r[],int i,int l){int a=MathMax(0,i-l+1);double x=r[a].high;for(int k=a+1;k<=i;k++)if(r[k].high>x)x=r[k].high;return x;}
double LL(const MqlRates &r[],int i,int l){int a=MathMax(0,i-l+1);double x=r[a].low;for(int k=a+1;k<=i;k++)if(r[k].low<x)x=r[k].low;return x;}
double SMAH(const MqlRates &r[],int i,int l){if(i<l-1)return EMPTY_VALUE;double x=0;for(int k=i-l+1;k<=i;k++)x+=r[k].high;return x/l;}
double SMAL(const MqlRates &r[],int i,int l){if(i<l-1)return EMPTY_VALUE;double x=0;for(int k=i-l+1;k<=i;k++)x+=r[k].low;return x/l;}
void HT(const MqlRates &r[],int n,int a,int &d[]){
   ArrayResize(d,n);d[0]=0;int nx=0;double ml=r[0].low,mh=r[0].high;
   for(int i=1;i<n;i++){
      double hi=HH(r,i,a),lo=LL(r,i,a),h=SMAH(r,i,a),l=SMAL(r,i,a);
      if(nx==1){ml=MathMax(ml,lo);
         if(h!=EMPTY_VALUE&&h<ml&&r[i].close<r[i-1].low){d[i]=1;nx=0;mh=r[i].high;}
         else d[i]=d[i-1];
      } else {mh=MathMin(mh,hi);
         if(l!=EMPTY_VALUE&&l>mh&&r[i].close>r[i-1].high){d[i]=0;nx=1;ml=r[i].low;}
         else d[i]=d[i-1];
      }
   }
}

// Swap accrual (same logic as Python _swap_between, O(nights))
double AccrueSwap(datetime from,datetime to,int side,double lots){
   if(to<=from||lots<=0) return 0.0;
   double pts=(side==1?InpSwapLongPointsPerLot:InpSwapShortPointsPerLot);
   double per_pt = gPoint*InpContractSizeOz*lots;
   double total=0.0;
   datetime d=StringToTime(TimeToString(from,TIME_DATE));
   for(d+=86400; d<=to; d+=86400){
      MqlDateTime s; TimeToStruct(d,s);
      // Triple swap on Wednesday server weekday (day_of_week=3: Wed)
      int mult=(s.day_of_week==3?3:1);
      total += pts*per_pt*mult;
   }
   return total;
}

// --- Period management (quarterly 75/25 WD) ------------------------------
void StartNewPeriod(datetime t, double cash){
   gPeriodStart=t; gPeriodStartCash=cash; gPeak=cash;
   if(gPer!=INVALID_HANDLE){
      FileWrite(gPer,IntegerToString(gPeriodIdx),TimeToString(t,TIME_DATE|TIME_MINUTES),
                DoubleToString(cash,2),"START","0.00","0.00","0.00",DoubleToString(cash,2));
      FileFlush(gPer);
   }
   Log("PERIOD_START idx="+IntegerToString(gPeriodIdx)+" cash=$"+DoubleToString(cash,2)+" time="+TimeToString(t,TIME_DATE|TIME_MINUTES));
}
void EndPeriod(datetime t, bool force_close, string reason){
   if(gPos && force_close){
      double bid=SymbolInfoDouble(gSym,SYMBOL_BID), ask=SymbolInfoDouble(gSym,SYMBOL_ASK);
      double px=(gSide==1?bid:ask);
      ExitV(t,px-gSide*InpAdverseSlippagePrice,"PERIOD_CLOSE_"+reason);
   }
   double profit=gCash-gPeriodStartCash;
   double wd=0.0, ret=0.0, next_cash=gCash;
   if(profit>0){
      wd=InpWdFraction*profit;
      ret=InpRetainFraction*profit;
      next_cash=gPeriodStartCash+ret;
   }
   // Losses carry over: next_cash stays at gCash when profit<=0
   gTotalWithdrawn+=wd;
   if(gPer!=INVALID_HANDLE){
      FileWrite(gPer,IntegerToString(gPeriodIdx),TimeToString(t,TIME_DATE|TIME_MINUTES),
                DoubleToString(gPeriodStartCash,2),reason,
                DoubleToString(profit,2),DoubleToString(wd,2),DoubleToString(ret,2),
                DoubleToString(next_cash,2));
      FileFlush(gPer);
   }
   Log("PERIOD_END idx="+IntegerToString(gPeriodIdx)+" start=$"+DoubleToString(gPeriodStartCash,2)+
       " end=$"+DoubleToString(gCash,2)+" profit=$"+DoubleToString(profit,2)+" wd=$"+DoubleToString(wd,2)+
       " next=$"+DoubleToString(next_cash,2));
   gCash=next_cash;
   gPeriodIdx++;
   StartNewPeriod(t,next_cash);
   // Circuit breaker
   if(gCash < InpCircuitBrakePct*gInitial){
      gCircuitBroken=true;
      gCircuitReason="EndPeriod cash $"+DoubleToString(gCash,2)+" < "+DoubleToString(InpCircuitBrakePct*100,0)+"% of initial $"+DoubleToString(gInitial,2);
      Log("CIRCUIT_BREAKER_TRIPPED "+gCircuitReason);
   }
}

// --- Position sizing (V1.2.3 compounded tiered) --------------------------
double LotsFor(int tier){
   double mult=1.0;
   if(tier==1) mult=InpTierAMult;
   else if(tier==2) mult=InpTierBMult;
   else mult=InpTierCMult;
   if(mult<=0) return 0.0; // blocked
   double risk_dollars = gCash*InpBaseRiskPct*mult;
   double lots = risk_dollars/(InpStopDistance*InpContractSizeOz);
   return RoundLot(lots);
}

// --- V1.2.2 signal + ATR returned together -------------------------------
// Returns sign 0/1/-1. Sets out_atr to ATR value at the decision bar (n-2).
// Sets out_ext to extension ratio.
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

// --- Virtual entry/exit --------------------------------------------------
void EnterV(datetime t, int side, double entry, double stop, double atr, double sp, int tier, double ext){
   double lots = LotsFor(tier);
   if(lots<=0){ Log("SIG_BLOCKED tier="+IntegerToString(tier)+" (B-block or zero)"); return; }
   gPos=true; gSide=side; gEntry=entry; gStop=stop; gExtreme=entry;
   gBars=0; gRunner=false; gActBars=0; gSwap=0; gEntryTime=t; gLastSwap=t;
   gLots=lots; gTier=tier; gEntryAtr=atr; gEntrySpread=sp;
   gEntrySession=SessionForTime(t); gEntryExtension=ext; gMfe=0;
   Log("VIRTUAL_ENTRY_V123 side="+(side==1?"LONG":"SHORT")+" tier="+IntegerToString(tier)+" entry=$"+DoubleToString(entry,gDigits)+
       " stop=$"+DoubleToString(stop,gDigits)+" lots="+DoubleToString(lots,2)+" atr=$"+DoubleToString(atr,2)+
       " ext="+DoubleToString(ext,3)+" cash=$"+DoubleToString(gCash,2));
   if(gCsv!=INVALID_HANDLE){
      FileWrite(gCsv,"VIRTUAL_ENTRY",TimeToString(t,TIME_DATE|TIME_MINUTES),(side==1?"LONG":"SHORT"),
                IntegerToString(tier),DoubleToString(entry,gDigits),DoubleToString(stop,gDigits),
                DoubleToString(lots,2),DoubleToString(atr,2),DoubleToString(sp,gDigits),gEntrySession,DoubleToString(ext,4));
      FileFlush(gCsv);
   }
   if(InpDrawObjects){
      string n="QF_E_"+IntegerToString((int)t); color c=(side==1?clrLime:clrRed); int code=(side==1?233:234);
      if(ObjectFind(0,n)<0) ObjectCreate(0,n,OBJ_ARROW,0,t,entry);
      ObjectSetInteger(0,n,OBJPROP_ARROWCODE,code); ObjectSetInteger(0,n,OBJPROP_COLOR,c);
      string sln="QF_STOP"; datetime t2=t+PeriodSeconds(InpTimeframe)*InpMaxHoldBars;
      if(ObjectFind(0,sln)<0) ObjectCreate(0,sln,OBJ_TREND,0,t,stop,t2,stop);
      else { ObjectSetInteger(0,sln,OBJPROP_TIME,0,t); ObjectSetDouble(0,sln,OBJPROP_PRICE,0,stop);
             ObjectSetInteger(0,sln,OBJPROP_TIME,1,t2); ObjectSetDouble(0,sln,OBJPROP_PRICE,1,stop); }
      ObjectSetInteger(0,sln,OBJPROP_COLOR,clrOrange); ObjectSetInteger(0,sln,OBJPROP_STYLE,STYLE_DASH);
   }
}

void ExitV(datetime t, double px, string why){
   if(!gPos) return;
   double swap=AccrueSwap(gLastSwap,t,gSide,gLots);
   gSwap+=swap;
   double qty=gLots*InpContractSizeOz;
   double price_pnl=(px-gEntry)*gSide*qty;
   double commission = InpRoundTurnCommissionPerLot*gLots;
   double pnl=price_pnl - commission + gSwap;
   gCash+=pnl; gTrades++;
   if(pnl>0){gWins++;gWinPnl+=pnl;}else{gLosses++;gLossPnl-=pnl;}
   if(gCash>gPeak)gPeak=gCash; else {double d=gPeak-gCash; if(d>gDD)gDD=d;}
   int bars=gBars;
   Log("VIRTUAL_EXIT_V123 why="+why+" px=$"+DoubleToString(px,gDigits)+" pnl=$"+DoubleToString(pnl,2)+
       " tier="+IntegerToString(gTier)+" bars="+IntegerToString(bars)+" cash=$"+DoubleToString(gCash,2)+
       " swap=$"+DoubleToString(swap,2));
   if(gCsv!=INVALID_HANDLE){
      FileWrite(gCsv,"VIRTUAL_EXIT_"+why,TimeToString(t,TIME_DATE|TIME_MINUTES),TimeToString(gEntryTime,TIME_DATE|TIME_MINUTES),
                (gSide==1?"LONG":"SHORT"),IntegerToString(gTier),DoubleToString(px,gDigits),DoubleToString(gEntry,gDigits),
                DoubleToString(gStop,gDigits),DoubleToString(gLots,2),IntegerToString(bars),(gRunner?"true":"false"),
                DoubleToString(pnl,2),DoubleToString(gEntryAtr,2),DoubleToString(gEntrySpread,gDigits),
                gEntrySession,DoubleToString(gEntryExtension,4),DoubleToString(gMfe,2),DoubleToString(swap,2));
      FileFlush(gCsv);
   }
   if(InpDrawObjects){
      string n="QF_X_"+IntegerToString((int)t);
      if(ObjectFind(0,n)<0) ObjectCreate(0,n,OBJ_ARROW,0,t,px);
      ObjectSetInteger(0,n,OBJPROP_ARROWCODE,251); ObjectSetInteger(0,n,OBJPROP_COLOR,clrYellow);
   }
   // Circuit-breaker check after every close
   if(gCash < InpCircuitBrakePct*gInitial){
      gCircuitBroken=true;
      gCircuitReason="Post-exit cash $"+DoubleToString(gCash,2)+" < "+DoubleToString(InpCircuitBrakePct*100,0)+"% of initial $"+DoubleToString(gInitial,2);
      Log("CIRCUIT_BREAKER_TRIPPED "+gCircuitReason);
   }
   gPos=false; gRunner=false; gSide=0; gBars=0; gActBars=0; gLots=0; gTier=0; gSwap=0;
}

// --- Per-bar virtual position management ---------------------------------
void ProcessBar(const MqlRates &b){
   if(!gPos) return;
   gSwap+=AccrueSwap(gLastSwap,b.time,gSide,gLots); gLastSwap=b.time;
   gBars++;
   double spd=LiveSpread();
   bool stopHit=(gSide==1?b.low<=gStop:b.high>=gStop);
   bool actHit=(!gRunner&&(gSide==1?b.high>=gEntry+InpActivationDistance:b.low<=gEntry-InpActivationDistance));

   if(stopHit){ ExitV(b.time,gStop-gSide*InpAdverseSlippagePrice,(actHit?"STOP_TIE":"STOP")); return; }
   if(!gRunner&&actHit){
      gRunner=true; gActBars=0; gExtreme=(gSide==1?b.high:b.low);
      gStop=gEntry+gSide*InpRunnerLock;
      double mfe=(gExtreme-gEntry)*gSide*gLots*InpContractSizeOz; gMfe=MathMax(gMfe,mfe);
      Log("RUNNER_ACTIVATED_V123 new_stop=$"+DoubleToString(gStop,gDigits));
   } else if(gRunner){
      gActBars++;
      gExtreme=(gSide==1?MathMax(gExtreme,b.high):MathMin(gExtreme,b.low));
      double mfe=(gExtreme-gEntry)*gSide*gLots*InpContractSizeOz; gMfe=MathMax(gMfe,mfe);
      if(gActBars>=InpTrailDelayBars){
         double prog=(gExtreme-gEntry)*gSide;
         int steps=(prog>=InpTrailTrigger?(int)MathFloor(prog/InpTrailTrigger):0);
         double cand=gEntry+gSide*(InpRunnerLock+steps*InpTrailStep);
         double clamped=(gSide==1?MathMin(cand,gExtreme-gPoint):MathMax(cand,gExtreme+gPoint));
         double newStop=(gSide==1?MathMax(gStop,clamped):MathMin(gStop,clamped));
         if(newStop!=gStop){
            gStop=newStop;
            if(InpDrawObjects){
               string sln="QF_STOP"; datetime t2=b.time+PeriodSeconds(InpTimeframe)*InpMaxHoldBars;
               if(ObjectFind(0,sln)>=0){
                  ObjectSetInteger(0,sln,OBJPROP_TIME,0,b.time); ObjectSetDouble(0,sln,OBJPROP_PRICE,0,newStop);
                  ObjectSetInteger(0,sln,OBJPROP_TIME,1,t2); ObjectSetDouble(0,sln,OBJPROP_PRICE,1,newStop);
               }
            }
         }
      }
   }
   if(gPos && gBars>=InpMaxHoldBars) ExitV(b.time,b.close-gSide*InpAdverseSlippagePrice,"TIME");
}

// --- Equity row writer ---------------------------------------------------
void WriteEquityRow(datetime bar_t){
   if(gEq==INVALID_HANDLE) return;
   double mtm=gCash;
   if(gPos){
      double bid=SymbolInfoDouble(gSym,SYMBOL_BID), ask=SymbolInfoDouble(gSym,SYMBOL_ASK);
      double px=(gSide==1?bid:ask);
      mtm += (px-gEntry)*gSide*gLots*InpContractSizeOz + gSwap;
   }
   FileWrite(gEq,TimeToString(bar_t,TIME_DATE|TIME_MINUTES),
             DoubleToString(gCash,2),DoubleToString(mtm,2),
             IntegerToString(gPeriodIdx),(gPos?IntegerToString(gTier):"0"));
   FileFlush(gEq);
}

// --- New bar processing (master loop) ------------------------------------
void OnNewBar(){
   MqlRates r[]; ArraySetAsSeries(r,false);
   int n=CopyRates(gSym,InpTimeframe,0,InpLookbackBars,r); if(n<400) return;
   datetime cur_bar=r[n-1].time;
   gLastBar=cur_bar;

   if(gCircuitBroken){
      Log("CIRCUIT_BREAKER_ACTIVE "+gCircuitReason);
      WriteEquityRow(r[n-2].time);
      return;
   }

   // Compute conviction tiers across the window
   ComputeConviction(r,n,gTierArr);

   MqlDateTime nt; TimeToStruct(r[n-1].time,nt);
   bool closedThisBar=false;

   // End-of-period check
   if(gPeriodStart!=0){
      double dp=(double)(r[n-1].time-gPeriodStart)/86400.0;
      if(dp>=InpPeriodDays) EndPeriod(r[n-1].time,true,"90d");
   }

   // Rollover at server 23:55 (UTC 20:55)
   if(gPos && nt.hour==23 && nt.min==55){
      double px=r[n-1].open-gSide*(LiveSpread()/2.0+InpAdverseSlippagePrice);
      ExitV(r[n-1].time,px,"ROLLOVER_FLAT");
      closedThisBar=true;
   } else if(gPos){
      ProcessBar(r[n-2]);  // last COMPLETED bar
      if(!gPos) closedThisBar=true;
   }

   // Compute TA signal (V1.2.2 core) + ATR in one pass
   double atr_val=0, ext_val=0;
   int sig=ComputeSignalAndAtr(r,n,atr_val,ext_val);

   // Rollover signal block
   if(nt.hour==23 && nt.min==55 && sig!=0){ Log("SIG_BLOCKED_ROLLOVER"); sig=0; }
   if(gPos && sig!=0){ Log("SIG_REJECT_ACTIVE"); sig=0; }
   if(InpBlockSameBarReentry && closedThisBar && sig!=0){ Log("SIG_REJECT_EXIT_SAME_BAR"); sig=0; }
   if(sig==0){ WriteEquityRow(r[n-2].time); return; }

   // Determine tier (uses causal shift-1)
   int entry_bar_idx=n-1;
   int tier=TierOf(entry_bar_idx,sig);
   if(tier==2){
      Log("SIG_V123_TIER_B_BLOCKED side="+(sig==1?"LONG":"SHORT")+" (ravand opposes)");
      WriteEquityRow(r[n-2].time);
      return;
   }
   // Tier gating (redundant with TierOf but defense-in-depth)
   double mult = (tier==1?InpTierAMult:(tier==2?InpTierBMult:InpTierCMult));
   if(mult<=0){
      Log("SIG_V123_TIER_ZERO tier="+IntegerToString(tier));
      WriteEquityRow(r[n-2].time);
      return;
   }

   // Build entry with live spread+slip
   double sp=LiveSpread();
   double askpx=SymbolInfoDouble(gSym,SYMBOL_ASK), bidpx=SymbolInfoDouble(gSym,SYMBOL_BID);
   double entry=(sig==1?askpx:bidpx)+sig*(sp/2.0+InpAdverseSlippagePrice);
   double stop=entry-sig*InpStopDistance;
   EnterV(r[n-1].time,sig,entry,stop,atr_val,sp,tier,ext_val);
   WriteEquityRow(r[n-2].time);
}

// --- Comment / UI --------------------------------------------------------
void UpdateComment(){
   double pf=(gLossPnl>0?gWinPnl/gLossPnl:(gWinPnl>0?99.0:0.0));
   double wr=(gTrades>0?100.0*gWins/gTrades:0.0);
   string sd="FLAT"; if(gSide==1)sd="LONG"; else if(gSide==-1)sd="SHORT";
   string acc=(AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_DEMO?"DEMO":"REAL");
   string cb=(gCircuitBroken?"CIRCUIT_BROKEN":"active");
   string s="QF V1.2.3 FULL STACK LEVEL "+LEVEL+" "+MODE+"\n"+
            "READ-ONLY — ZERO ORDERS — "+acc+"\n"+
            "Cash=$"+DoubleToString(gCash,2)+"  Peak=$"+DoubleToString(gPeak,2)+"  DD=$"+DoubleToString(gDD,2)+"\n"+
            "Withdrawn=$"+DoubleToString(gTotalWithdrawn,2)+"  Period="+IntegerToString(gPeriodIdx)+"  "+cb+"\n"+
            "Closed="+IntegerToString(gTrades)+" WR="+DoubleToString(wr,1)+"% PF="+DoubleToString(pf,2)+"\n"+
            "Spread="+DoubleToString(LiveSpread()/gPoint,0)+"pt Now="+TimeToString(TimeCurrent(),TIME_DATE|TIME_MINUTES)+"  Side="+sd;
   if(gPos)s+="\nEntry=$"+DoubleToString(gEntry,gDigits)+" Stop=$"+DoubleToString(gStop,gDigits)+" Tier="+IntegerToString(gTier)+
              " Lots="+DoubleToString(gLots,2)+" Bars="+IntegerToString(gBars)+" Runner="+(gRunner?"on":"off")+
              " MFE=$"+DoubleToString(gMfe,2);
   Comment(s);
}

// --- Lifecycle -----------------------------------------------------------
int OnInit(){
   gSym=(InpSymbol==""?_Symbol:InpSymbol);
   if(!SymbolSelect(gSym,true)){ Print("QF_L3_V123 INIT_ERROR symbol"); return INIT_FAILED; }
   if(InpTimeframe!=PERIOD_M5){ Print("QF_L3_V123 INIT_ERROR M5 only"); return INIT_PARAMETERS_INCORRECT; }
   gDigits=(int)SymbolInfoInteger(gSym,SYMBOL_DIGITS);
   gPoint=SymbolInfoDouble(gSym,SYMBOL_POINT);
   gInitial=InpInitialEquity; gCash=gInitial; gPeak=gInitial; gDD=0;
   gTrades=0;gWins=0;gLosses=0;gWinPnl=0;gLossPnl=0;gTotalWithdrawn=0;
   gPos=false;gRunner=false;gCircuitBroken=false;
   if(InpDrawObjects) ObjectsDeleteAll(0);
   if(InpWriteLedger){
      gCsv=FileOpen(InpLedgerFile,FILE_WRITE|FILE_CSV|FILE_ANSI,',');
      if(gCsv!=INVALID_HANDLE) FileWrite(gCsv,"event","server_time","entry_time","side","tier","price","entry","stop","lots","bars","runner","pnl","atr_entry","spread_entry","session","extension","mfe_usd","swap_usd");
      gLog=FileOpen(InpEventLog,FILE_WRITE|FILE_CSV|FILE_ANSI,',');
      if(gLog!=INVALID_HANDLE) FileWrite(gLog,"time","event");
      gPer=FileOpen(InpPeriodFile,FILE_WRITE|FILE_CSV|FILE_ANSI,',');
      if(gPer!=INVALID_HANDLE) FileWrite(gPer,"period_idx","time","cash","reason","profit","wd","retain","next_cash");
      gEq=FileOpen(InpEquityFile,FILE_WRITE|FILE_CSV|FILE_ANSI,',');
      if(gEq!=INVALID_HANDLE) FileWrite(gEq,"server_time","cash","mtm","period","tier");
   }
   string acc=(AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_DEMO?"DEMO":"REAL");
   Print("============================================================");
   Print("QF_LEVEL3_V123_INIT symbol="+gSym+" tf=M5 mode="+MODE+" account="+acc+" orders=NONE v="+V1_2_3_PARITY_VERSION);
   Print("  V1.2.2 parity: SL=$16 Act=$16 Lock=$1 Trail delay=5 trig=$3 step=$4 MB=72 Rollover=23:55srv");
   Print("  V1.2.3 MM: tiers A="+DoubleToString(InpTierAMult,1)+"x B="+DoubleToString(InpTierBMult,1)+"x(BLOCKED) C="+DoubleToString(InpTierCMult,1)+"x"
         +" baseRisk="+DoubleToString(InpBaseRiskPct*100,1)+"% init=$"+DoubleToString(InpInitialEquity,0)
         +" period="+IntegerToString(InpPeriodDays)+"d WD="+DoubleToString(InpWdFraction*100,0)+"%/"+DoubleToString(InpRetainFraction*100,0)+"% CB="+DoubleToString(InpCircuitBrakePct*100,0)+"%");
   Print("  ZERO OrderSend/PositionOpen/PositionClose/OrderModify calls. Safe on real.");
   Print("============================================================");
   Log("INIT symbol="+gSym+" account="+acc);
   datetime first_bar_time=0;
   MqlRates r0[]; ArraySetAsSeries(r0,false);
   int nn=CopyRates(gSym,InpTimeframe,0,InpLookbackBars,r0);
   if(nn>=2){ first_bar_time=r0[0].time; StartNewPeriod(first_bar_time,gInitial); }
   return INIT_SUCCEEDED;
}

void OnTick(){
   datetime now=iTime(gSym,InpTimeframe,0);
   if(now!=0&&now!=gLastBar){ OnNewBar(); }
   UpdateComment();
}

void OnDeinit(const int reason){
   Comment("");
   if(InpDrawObjects) ObjectsDeleteAll(0);
   if(gCsv!=INVALID_HANDLE){
      FileWrite(gCsv,"SUMMARY","","","",DoubleToString(gCash,2),"","",IntegerToString(gTrades),
               "WR="+DoubleToString((gTrades>0?100.0*gWins/gTrades:0),1)+
               " PF="+DoubleToString((gLossPnl>0?gWinPnl/gLossPnl:0),2)+
               " PnL=$"+DoubleToString(gCash-gInitial+gTotalWithdrawn,2)+
               " WD=$"+DoubleToString(gTotalWithdrawn,2)+
               " DD=$"+DoubleToString(gDD,2));
      FileClose(gCsv);
   }
   if(gLog!=INVALID_HANDLE){ Log("DEINIT reason="+IntegerToString(reason)); FileClose(gLog); }
   if(gPer!=INVALID_HANDLE) FileClose(gPer);
   if(gEq!=INVALID_HANDLE) FileClose(gEq);
   Print("QF_L3_V123 DEINIT reason="+IntegerToString(reason));
}
