// QuantForge Level 1 — V1.2.3 FULL STACK DEMO TRADING EA
// =====================================================================
// PLACES REAL ORDERS ON THE ACCOUNT IT IS ATTACHED TO.
// SAFETY DEFAULT: AllowTrading=false. YOU MUST EXPLICITLY SET IT TO true
// IN THE EA INPUTS FOR THE EA TO TRADE. Default is read-only shadow.
//
// Hard safety gates (non-negotiable, do NOT remove):
//   1. InpAllowTrading defaults to false. EA comments only until enabled.
//   2. MaxSpreadPoints=50 (= $0.50); refuses entry above this.
//   3. MaxLotSize=1.0 hard cap (0.01 default — raise deliberately for demo).
//   4. Exactly one position per symbol/EA (magic 260815) at a time.
//   5. Startup banner prints orders state + account type — CHECK IT.
//   6. All logs + fill ledger to MQL5/Files/QF_L1_V123_*.
//   7. Kill switch: setting InpAllowTrading=false while in a position
//      closes the position at market on the next tick.
//   8. Adverse slippage guard (default $0.03); rejects on over-slippage.
//   9. ACCOUNT CHECK: Logs DEMO/REAL/CONTEST on init. If it prints
//      account=REAL and orders=TRADES_ENABLED you are on real — HALT.
//
// V1.2.3 additions vs V1.2.2 L1:
//   - Tiered sizing (A=2.0×/B=0.0× BLOCKED/C=1.0×) via Conviction.mqh
//   - Per-trade COMPOUNDING: lots = (equity * baseRiskPct * tierMult) / (SL * oz)
//     sizing anchored to *account equity* (live, not virtual).
//   - VIRTUAL quarterly 75/25 WD tracked in comment + Periods CSV.
//     (Broker cannot programmatically withdraw; YOU move funds manually
//     per the rule after each period close. Cash accounting only.)
//   - Circuit breaker: HALTS new entries if equity drops below 80% of
//     tracked starting equity (not broker balance — uses EA-tracked book).
//   - Magic number 260815 (distinct from V1.2.2's 260814).
//
// Parity target: frozen V1.2.2 signal engine + V1.2.3 Full Stack MM.
// =====================================================================
#property strict
#property version   "1.235"
#property description "QF Level 1 — V1.2.3 Full Stack Demo Trading. Default ALLOWTRADING=OFF."

#define LEVEL "1"
#define MODE  "TRADING_DEMO_V123"

#include <QF_V1_2_3_Conviction.mqh>

// --- Inputs --------------------------------------------------------------
input string   InpSymbol="";
input ENUM_TIMEFRAMES InpTimeframe=PERIOD_M5;
input int      InpLookbackBars=5000;
input int      InpServerUtcOffsetHours=3;

// --- Safety gates --------------------------------------------------------
input bool     InpAllowTrading=false;            // MUST be true to trade
input int      InpMaxSpreadPoints=50;            // refuse entry above 50pt=$0.50
input double   InpMaxLotSize=0.01;               // hard cap (raise deliberately)
input double   InpAdverseSlippagePrice=0.03;     // max adverse slip, price units
input ulong    InpMagicNumber=260815;            // NEW magic for V1.2.3

// --- V1.2.2 parity-locked parameters -------------------------------------
input int      InpTiaLength=52;
input int      InpFastHalfTrend=2;
input int      InpSlowHalfTrend=4;
input int      InpMovementLength=10;
input double   InpMovementMinimum=20.0;
input int      InpAtrLength=14;
input double   InpMaxTiaExtensionAtr=1.5;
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
input int      InpPeriodDays=90;
input double   InpWdFraction=0.75;
input double   InpRetainFraction=0.25;
input double   InpCircuitBrakePct=0.80;
input int      InpContractSizeOz=100;
input double   InpMinLot=0.01;
input double   InpLotStep=0.01;
input double   InpStartingEquityOverride=1000.0; // EA-tracked book; set to initial demo deposit

// --- Cost model (for virtual ledger / comment only) ----------------------
input double   InpRoundTurnCommissionPerLot=10.0;
input double   InpSwapLongPointsPerLot=-89.136;
input double   InpSwapShortPointsPerLot=3.45;

// --- Reporting -----------------------------------------------------------
input bool     InpDrawObjects=true;
input bool     InpWriteLedger=true;
input string   InpLedgerFile="QF_L1_V123_Ledger.csv";
input string   InpEventLog="QF_L1_V123_Events.log";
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
int            gTrades=0; int gWins=0; int gLosses=0;
double         gWinPnl=0; double gLossPnl=0; double gClosedDD=0;

int            gCsv=INVALID_HANDLE; int gLog=INVALID_HANDLE; int gPer=INVALID_HANDLE;
int            gTierArr[];

// --- Utilities -----------------------------------------------------------
void Log(string line){
   string ts=TimeToString(TimeCurrent(),TIME_DATE|TIME_MINUTES|TIME_SECONDS);
   Print("QF_L1_V123 "+line);
   if(gLog!=INVALID_HANDLE){ FileWrite(gLog,ts,line); FileFlush(gLog); }
}
double NormPx(double p){ return NormalizeDouble(p,gDigits); }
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
   // Use TRACKED working capital (broker equity - virtual WDs) so sizing
   // matches the Python 75/25 WD run exactly.
   double eq_for_sizing = MathMax(gTrackedCash, AccountInfoDouble(ACCOUNT_EQUITY)-gTotalVirtualWD);
   double risk_dollars = eq_for_sizing*InpBaseRiskPct*mult;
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

// --- Trade execution -----------------------------------------------------
bool SendEntry(int side,double px,double sl,double lots,int tier,double atr,double sp,double ext){
   if(!InpAllowTrading){ Log("ENTRY_BLOCKED AllowTrading=false (shadow mode)"); return false; }
   if(gCircuitBroken){ Log("ENTRY_BLOCKED circuit breaker: "+gCircuitReason); return false; }
   double bid=SymbolInfoDouble(gSym,SYMBOL_BID),ask=SymbolInfoDouble(gSym,SYMBOL_ASK);
   // Re-check spread at fill time
   double sp2=ask-bid;
   if(sp2>InpMaxSpreadPoints*gPoint){
      Log("ENTRY_REJECT_SPREAD sp="+DoubleToString(sp2,gDigits)+" max="+DoubleToString(InpMaxSpreadPoints*gPoint,gDigits));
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
   req.type_filling=ORDER_FILLING_FOK;
   req.comment="QF_L1_V123_T"+IntegerToString(tier);
   if(!OrderSend(req,res)){ Log("ORDER_SEND_FAIL rc="+IntegerToString(res.retcode)+" side="+(side==1?"BUY":"SELL")+" px="+DoubleToString(px,gDigits)); return false; }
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
   if(InpWriteLedger&&gCsv!=INVALID_HANDLE){
      FileWrite(gCsv,"ENTRY_FILL",TimeToString(TimeCurrent(),TIME_DATE|TIME_MINUTES),IntegerToString((int)gTicket),
                (side==1?"LONG":"SHORT"),IntegerToString(tier),DoubleToString(px,gDigits),DoubleToString(sl,gDigits),
                DoubleToString(lots,2),DoubleToString(atr,2),DoubleToString(sp2,gDigits),gEntrySession,DoubleToString(ext,4));
      FileFlush(gCsv);
   }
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
   req.type_filling=ORDER_FILLING_FOK;
   req.comment="QF_L1_V123_X_"+reason;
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
   Log("EXIT_FILL ticket="+IntegerToString((int)gTicket)+" reason="+reason+" px=$"+DoubleToString(px,gDigits)+
       " real_pnl=$"+DoubleToString(real_pnl,2)+" bars="+IntegerToString(gBars)+
       " tracked=$"+DoubleToString(gTrackedCash,2)+" mfe=$"+DoubleToString(gMfe,2));
   if(InpWriteLedger&&gCsv!=INVALID_HANDLE){
      FileWrite(gCsv,"EXIT_FILL",TimeToString(TimeCurrent(),TIME_DATE|TIME_MINUTES),IntegerToString((int)gTicket),
                reason,DoubleToString(px,gDigits),DoubleToString(real_pnl,2),IntegerToString(gBars),
                IntegerToString(gTier),(gRunner?"true":"false"),DoubleToString(gMfe,2));
      FileFlush(gCsv);
   }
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
   if(MathAbs(new_sl-gStop)<gPoint) return true;
   MqlTradeRequest req; MqlTradeResult res; ZeroMemory(req); ZeroMemory(res);
   req.action=TRADE_ACTION_SLTP;
   req.symbol=gSym;
   req.position=gTicket;
   req.sl=NormPx(new_sl); req.tp=0.0;
   if(!OrderSend(req,res)){ Log("MODIFY_FAIL rc="+IntegerToString(res.retcode)); return false; }
   gStop=new_sl;
   Log("STOP_MOVED ticket="+IntegerToString((int)gTicket)+" new_sl=$"+DoubleToString(new_sl,gDigits));
   if(InpDrawObjects) DrawStopLine(iTime(gSym,InpTimeframe,0),new_sl);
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
   if(!gPos||!gRunner||!InpAllowTrading) return;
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
      }
      gPos=false; gRunner=false; gTicket=0; gSide=0; gBars=0; gActBars=0; gEntryLots=0; gTier=0;
      killed=true;
   }

   // Compute conviction
   ComputeConviction(r,n,gTierArr);

   MqlDateTime nt; TimeToStruct(r[n-1].time,nt);
   bool closedThisBar=killed;

   // End-of-period check (virtual; no force-close of live runners)
   if(gPeriodStart!=0 && !gPos){
      double dp=(double)(r[n-1].time-gPeriodStart)/86400.0;
      if(dp>=InpPeriodDays) EndPeriod(r[n-1].time,"90d_FLAT");
   } else if(gPeriodStart!=0 && gPos){
      // Note period boundary but don't force-close; finalize at next flat.
      double dp=(double)(r[n-1].time-gPeriodStart)/86400.0;
      if(dp>=InpPeriodDays+7){
         // If a runner stretches >7 days past period end, force an accounting
         // cutoff on the next bar after exit (handled at exit time).
      }
   }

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
   if(gPeriodStart!=0 && !gPos){
      double dp=(double)(r[n-1].time-gPeriodStart)/86400.0;
      if(dp>=InpPeriodDays) EndPeriod(r[n-1].time,"90d_POST_EXIT");
   }

   // Compute signal
   double atr_val=0, ext_val=0;
   int sig=ComputeSignalAndAtr(r,n,atr_val,ext_val);

   if(nt.hour==23&&nt.min==55&&sig!=0){ Log("SIG_BLOCKED_ROLLOVER"); sig=0; }
   if(gPos && sig!=0){ Log("SIG_REJECT_ACTIVE"); sig=0; }
   if(InpBlockSameBarReentry && closedThisBar && sig!=0){ Log("SIG_REJECT_EXIT_SAME_BAR"); sig=0; }
   if(!InpAllowTrading && sig!=0){
      // Shadow mode: log the signal and tier but don't send
      int tier=TierOf(n-1,sig);
      double lots=LotsFor(tier);
      Log("SHADOW_SIGNAL side="+(sig==1?"LONG":"SHORT")+" tier="+IntegerToString(tier)+
          " would_lots="+DoubleToString(lots,2)+" atr=$"+DoubleToString(atr_val,2)+" ext="+DoubleToString(ext_val,3));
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
            " VirtualWD=$"+DoubleToString(gTotalVirtualWD,2)+"\n"+
            "Period="+IntegerToString(gPeriodIdx)+" (started=$"+DoubleToString(gPeriodStartCash,2)+")\n"+
            "Closed="+IntegerToString(gTrades)+" WR="+DoubleToString(wr,1)+"% PF="+DoubleToString(pf,2)+" DD=$"+DoubleToString(gClosedDD,2)+"\n"+
            "Spread="+DoubleToString(SpreadPrice()/gPoint,0)+"pt max="+IntegerToString(InpMaxSpreadPoints)+"pt Now="+TimeToString(TimeCurrent(),TIME_DATE|TIME_MINUTES)+" Side="+sd;
   if(gPos)s+="\nEntry=$"+DoubleToString(gEntry,gDigits)+" Stop=$"+DoubleToString(gStop,gDigits)+" Tier="+IntegerToString(gTier)+
              " Lots="+DoubleToString(gEntryLots,2)+" Bars="+IntegerToString(gBars)+" Runner="+(gRunner?"on":"off")+
              " MFE=$"+DoubleToString(gMfe,2);
   Comment(s);
}

// --- Lifecycle -----------------------------------------------------------
int OnInit(){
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
   if(InpWriteLedger){
      gCsv=FileOpen(InpLedgerFile,FILE_WRITE|FILE_CSV|FILE_ANSI,',');
      if(gCsv!=INVALID_HANDLE) FileWrite(gCsv,"event","server_time","ticket","side","tier","price","sl","lots","atr","spread","session","ext");
      gLog=FileOpen(InpEventLog,FILE_WRITE|FILE_CSV|FILE_ANSI,',');
      if(gLog!=INVALID_HANDLE) FileWrite(gLog,"time","event");
      gPer=FileOpen(InpPeriodFile,FILE_WRITE|FILE_CSV|FILE_ANSI,',');
      if(gPer!=INVALID_HANDLE) FileWrite(gPer,"period_idx","time","cash","reason","profit","wd","retain","next_cash","broker_equity");
   }
   string acc=(AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_DEMO?"DEMO":(AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_REAL?"REAL":"CONTEST"));
   string mode=(InpAllowTrading?"TRADES_ENABLED":"TRADES_DISABLED");
   Print("============================================================");
   Print("QF_LEVEL1_V123_INIT symbol="+gSym+" tf=M5 mode="+MODE+" account="+acc+" orders="+mode+" v="+V1_2_3_PARITY_VERSION);
   Print("  *** SAFETY CHECK ***  If account=REAL and orders=TRADES_ENABLED you are on real money — HALT.");
   Print("  Hard safety: MaxLots="+DoubleToString(InpMaxLotSize,2)+" MaxSpread="+IntegerToString(InpMaxSpreadPoints)+"pt Slip="+DoubleToString(InpAdverseSlippagePrice,gDigits)+" Magic="+IntegerToString((int)InpMagicNumber));
   Print("  V1.2.2 parity: SL=$16 Act=$16 Lock=$1 Trail: delay=5 trig=$3 step=$4 MB=72 Rollover=23:55srv");
   Print("  V1.2.3 MM: tiers A="+DoubleToString(InpTierAMult,1)+"x B="+DoubleToString(InpTierBMult,1)+"x(BLOCKED) C="+DoubleToString(InpTierCMult,1)+"x"
         +" baseRisk="+DoubleToString(InpBaseRiskPct*100,1)+"% init=$"+DoubleToString(gTrackedInitial,0)
         +" period="+IntegerToString(InpPeriodDays)+"d WD="+DoubleToString(InpWdFraction*100,0)+"%/"+DoubleToString(InpRetainFraction*100,0)+"% CB="+DoubleToString(InpCircuitBrakePct*100,0)+"%");
   Print("============================================================");
   Log("INIT symbol="+gSym+" account="+acc+" orders="+mode+" digits="+IntegerToString(gDigits)+" point="+DoubleToString(gPoint,gDigits));
   // Re-attach to existing position
   HasOurPosition();
   if(gPos) Log("REATTACHED to existing ticket="+IntegerToString((int)gTicket)+" side="+(gSide==1?"LONG":"SHORT"));
   datetime first_bar_time=0;
   MqlRates r0[]; ArraySetAsSeries(r0,false);
   int nn=CopyRates(gSym,InpTimeframe,0,InpLookbackBars,r0);
   if(nn>=2){ first_bar_time=r0[0].time; StartNewPeriod(first_bar_time,gTrackedInitial); }
   return INIT_SUCCEEDED;
}

void OnTick(){
   datetime now=iTime(gSym,InpTimeframe,0);
   if(now!=0&&now!=gLastBar){ gLastBar=now; OnNewBar(); }
   IntraBarTrail();
   UpdateComment();
}

void OnDeinit(const int reason){
   Comment("");
   if(InpDrawObjects) ObjectsDeleteAll(0);
   if(gCsv!=INVALID_HANDLE){
      FileWrite(gCsv,"SUMMARY","",IntegerToString(gTrades),
               "WR="+DoubleToString((gTrades>0?100.0*gWins/gTrades:0),1)+
               " PF="+DoubleToString((gLossPnl>0?gWinPnl/gLossPnl:0),2)+
               " PnL=$"+DoubleToString(gTrackedCash-gTrackedInitial+gTotalVirtualWD,2)+
               " VirtualWD=$"+DoubleToString(gTotalVirtualWD,2)+
               " DD=$"+DoubleToString(gClosedDD,2));
      FileClose(gCsv);
   }
   if(gLog!=INVALID_HANDLE){ Log("DEINIT reason="+IntegerToString(reason)); FileClose(gLog); }
   if(gPer!=INVALID_HANDLE) FileClose(gPer);
   Print("QF_L1_V123 DEINIT reason="+IntegerToString(reason));
}
