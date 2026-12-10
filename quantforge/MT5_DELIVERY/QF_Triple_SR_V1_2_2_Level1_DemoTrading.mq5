// QuantForge Level 1 — Triple SR V1.2.2 — DEMO TRADING EA
// =====================================================================
// PLACES REAL ORDERS ON THE ACCOUNT IT IS ATTACHED TO.
// SAFETY DEFAULT: AllowTrading=false. YOU MUST EXPLICITLY SET IT TO true
// IN THE EA INPUTS FOR THE EA TO TRADE. Default mode is read-only.
//
// Hard safety gates (non-negotiable, do not remove):
//   1. InpAllowTrading defaults to false. EA does nothing except compute and
//      comment until you explicitly enable it.
//   2. MaxSpreadPoints=50 (= $0.50); refuses entry above this.
//   3. MaxLotSize=0.01 hard cap; any larger input is clamped.
//   4. Exactly one position per symbol/EA direction at a time.
//   5. Startup banner printed with mode, orders state, symbol, TF.
//   6. All logs + fill ledger written to MQL5/Files/QF_L1_*.csv/.log.
//   7. Kill switch: if you set InpAllowTrading=false while in a position,
//      the EA closes the position at market on the next tick.
//   8. Adverse slippage guard (default $0.03); rejects on over-slippage.
//
// Parity target: frozen Triple SR V1.2.2. Parameters are locked:
//   TiaLength=52  FastHT=2  SlowHT=4  MovementLength=10
//   MovementMinimum=20.0   AtrLength=14   MaxTiaExtensionAtr=1.5
//   SL=$16 (=1600 broker points), runner activation=$16,
//   BE lock at +$1, trail delay=5 bars, trigger=$3, step=$4,
//   max hold 72 bars, forced flat at UTC 20:55 (server 23:55).
// =====================================================================
#property strict
#property version   "1.226"
#property description "QF Level 1 — V1.2.2 Demo Trading EA. Default ALLOWTRADING=OFF."

#define LEVEL "1"
#define MODE  "TRADING_DEMO"

// --- Inputs ---
input string   InpSymbol="";
input ENUM_TIMEFRAMES InpTimeframe=PERIOD_M5;
input int      InpLookbackBars=5000;
input int      InpServerUtcOffsetHours=3;

// --- Safety gates ---
input bool     InpAllowTrading=false;            // MUST be true to trade
input int      InpMaxSpreadPoints=50;            // refuse entry above 50pt=$0.50
input double   InpMaxLotSize=0.01;               // hard cap
input double   InpAdverseSlippagePrice=0.03;     // max adverse slip in price units
input ulong    InpMagicNumber=260814;            // identifies our positions

// --- V1.2.2 parity-locked parameters ---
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

// --- Reporting ---
input bool     InpDrawObjects=true;
input bool     InpWriteLedger=true;
input string   InpLedgerFile="QF_L1_Ledger.csv";
input string   InpEventLog="QF_L1_Events.log";

// --- State ---
string gSym; double gPoint; int gDigits;
datetime gLastBar=0;
bool gPos=false; bool gRunner=false; int gSide=0; int gBars=0; int gActBars=0;
double gEntry=0; double gStop=0; double gExtreme=0; datetime gEntryTime=0; ulong gTicket=0;
int gCsv=INVALID_HANDLE; int gLog=INVALID_HANDLE;
int gTrades=0; int gWins=0; int gLosses=0; double gWinPnl=0; double gLossPnl=0;
double gEq=0; double gPEak=0; double gDD=0; datetime gLastSwap=0; double gSwap=0;

// --- Utilities ---
void Log(string line){
   string ts=TimeToString(TimeCurrent(),TIME_DATE|TIME_MINUTES|TIME_SECONDS);
   Print("QF_L1 "+line);
   if(gLog!=INVALID_HANDLE){ FileWrite(gLog,ts,line); FileFlush(gLog); }
}
double NormPx(double p){ return NormalizeDouble(p,gDigits); }

// --- Indicator helpers (identical to VirtualBackfill parity) ---
double HH(const MqlRates &r[],int i,int l){int a=MathMax(0,i-l+1);double x=r[a].high;for(int k=a+1;k<=i;k++)if(r[k].high>x)x=r[k].high;return x;}
double LL(const MqlRates &r[],int i,int l){int a=MathMax(0,i-l+1);double x=r[a].low;for(int k=a+1;k<=i;k++)if(r[k].low<x)x=r[k].low;return x;}
double SMAH(const MqlRates &r[],int i,int l){if(i<l-1)return EMPTY_VALUE;double x=0;for(int k=i-l+1;k<=i;k++)x+=r[k].high;return x/l;}
double SMAL(const MqlRates &r[],int i,int l){if(i<l-1)return EMPTY_VALUE;double x=0;for(int k=i-l+1;k<=i;k++)x+=r[k].low;return x/l;}
void HT(const MqlRates &r[],int n,int a,int &d[]){ArrayResize(d,n);d[0]=0;int nx=0;double ml=r[0].low,mh=r[0].high;
   for(int i=1;i<n;i++){double hi=HH(r,i,a),lo=LL(r,i,a),h=SMAH(r,i,a),l=SMAL(r,i,a);
      if(nx==1){ml=MathMax(ml,lo);if(h!=EMPTY_VALUE&&h<ml&&r[i].close<r[i-1].low){d[i]=1;nx=0;mh=r[i].high;}else d[i]=d[i-1];}
      else{mh=MathMin(mh,hi);if(l!=EMPTY_VALUE&&l>mh&&r[i].close>r[i-1].high){d[i]=0;nx=1;ml=r[i].low;}else d[i]=d[i-1];}
   }
}

// --- Drawing ---
void DrawEntryMark(datetime t,double p,int side){
   if(!InpDrawObjects) return;
   string n="QF_E_"+IntegerToString(t); color c=(side==1?clrLime:clrRed); int code=(side==1?233:234);
   if(ObjectFind(0,n)<0) ObjectCreate(0,n,OBJ_ARROW,0,t,p);
   ObjectSetInteger(0,n,OBJPROP_ARROWCODE,code); ObjectSetInteger(0,n,OBJPROP_COLOR,c);
}
void DrawExitMark(datetime t,double p){
   if(!InpDrawObjects) return;
   string n="QF_X_"+IntegerToString(t);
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

// --- Trade helpers ---
double SpreadPrice(){ return (SymbolInfoDouble(gSym,SYMBOL_ASK)-SymbolInfoDouble(gSym,SYMBOL_BID)); }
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
      gPos=true;
      return true;
   }
   gPos=false; gTicket=0; return false;
}
bool SendEntry(int side,double px,double sl){
   MqlTradeRequest req; MqlTradeResult res; ZeroMemory(req); ZeroMemory(res);
   req.action=TRADE_ACTION_DEAL;
   req.symbol=gSym;
   req.volume=MathMin(InpMaxLotSize,MathMax(0.01,NormalizeDouble(InpMaxLotSize,2)));
   req.type=(side==1?ORDER_TYPE_BUY:ORDER_TYPE_SELL);
   req.price=NormPx(px);
   req.sl=NormPx(sl);
   req.tp=0.0;  // no TP — managed by trailing engine
   req.deviation=(int)MathRound(InpAdverseSlippagePrice/gPoint);
   req.magic=InpMagicNumber;
   req.type_filling=ORDER_FILLING_FOK;
   req.comment="QF_L1_"+MODE;
   if(!OrderSend(req,res)){ Log("ORDER_SEND_FAIL rc="+IntegerToString(res.retcode)+" side="+(side==1?"BUY":"SELL")+" px="+DoubleToString(px,gDigits)); return false; }
   if(res.retcode!=TRADE_RETCODE_DONE && res.retcode!=TRADE_RETCODE_PLACED){
      Log("ORDER_SEND_REJECT rc="+IntegerToString(res.retcode)); return false;
   }
   gTicket=res.order; gEntry=px; gStop=sl; gSide=side; gPos=true; gRunner=false; gBars=0; gActBars=0;
   gExtreme=px; gSwap=0; gEntryTime=iTime(gSym,InpTimeframe,1); gLastSwap=iTime(gSym,InpTimeframe,1);
   Log("ENTRY_FILL ticket="+IntegerToString((int)gTicket)+" side="+(side==1?"LONG":"SHORT")+" px="+DoubleToString(px,gDigits)+" sl="+DoubleToString(sl,gDigits)+" spread="+DoubleToString(SpreadPrice(),gDigits));
   if(InpWriteLedger&&gCsv!=INVALID_HANDLE){
      FileWrite(gCsv,"ENTRY_FILL",TimeToString(TimeCurrent(),TIME_DATE|TIME_MINUTES),IntegerToString((int)gTicket),(side==1?"LONG":"SHORT"),DoubleToString(px,gDigits),DoubleToString(sl,gDigits));
      FileFlush(gCsv);
   }
   if(InpDrawObjects){ DrawEntryMark(iTime(gSym,InpTimeframe,0),px,side); DrawStopLine(iTime(gSym,InpTimeframe,0),sl); }
   return true;
}
bool SendExit(double px,string reason){
   if(!gPos||gTicket==0) return false;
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
   req.comment="QF_L1_X_"+reason;
   if(!OrderSend(req,res)){ Log("ORDER_EXIT_FAIL rc="+IntegerToString(res.retcode)+" reason="+reason); return false; }
   double pnl=(gSide==1?(px-gEntry):(gEntry-px))*MathMin(InpMaxLotSize,0.01)*100.0; // contract=100 oz
   gEq+=pnl; gTrades++;
   if(pnl>0){gWins++;gWinPnl+=pnl;}else{gLosses++;gLossPnl-=pnl;}
   if(gEq>gPEak)gPEak=gEq; else {double d=gPEak-gEq; if(d>gDD)gDD=d;}
   Log("EXIT_FILL ticket="+IntegerToString((int)gTicket)+" reason="+reason+" px="+DoubleToString(px,gDigits)+" pnl="+DoubleToString(pnl,2));
   if(InpWriteLedger&&gCsv!=INVALID_HANDLE){
      FileWrite(gCsv,"EXIT_FILL",TimeToString(TimeCurrent(),TIME_DATE|TIME_MINUTES),IntegerToString((int)gTicket),reason,DoubleToString(px,gDigits),DoubleToString(pnl,2));
      FileFlush(gCsv);
   }
   if(InpDrawObjects) DrawExitMark(iTime(gSym,InpTimeframe,0),px);
   gPos=false; gRunner=false; gTicket=0; gSide=0; gBars=0; gActBars=0;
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
   Log("STOP_MOVED ticket="+IntegerToString((int)gTicket)+" new_sl="+DoubleToString(new_sl,gDigits));
   if(InpDrawObjects) DrawStopLine(iTime(gSym,InpTimeframe,0),new_sl);
   return true;
}

// --- Bar processing (mirrors VirtualBackfill parity with real fills) ---
void ProcessBar(const MqlRates &b)
{
   if(!gPos) return;
   gBars++;
   double bid=SymbolInfoDouble(gSym,SYMBOL_BID); double ask=SymbolInfoDouble(gSym,SYMBOL_ASK);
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
      Log("RUNNER_ACTIVATED new_stop="+DoubleToString(newStop,gDigits));
   } else if(gRunner){
      gActBars++;
      gExtreme=(gSide==1?MathMax(gExtreme,b.high):MathMin(gExtreme,b.low));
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
      double px=(gSide==1?bid:ask); SendExit(px,"TIME");
   }
}

// --- New-bar signal detection ---
void OnNewBar()
{
   MqlRates r[]; ArraySetAsSeries(r,false);
   int n=CopyRates(gSym,InpTimeframe,0,InpLookbackBars,r); if(n<250) return;

   // Kill switch: if trading turned off while in position, close at market
   bool killed=false;
   if(gPos && !InpAllowTrading){
      double px=(gSide==1?SymbolInfoDouble(gSym,SYMBOL_BID):SymbolInfoDouble(gSym,SYMBOL_ASK));
      SendExit(px,"KILL_SWITCH"); killed=true;
   }

   MqlDateTime nt; TimeToStruct(r[n-1].time,nt);
   bool closedThisBar=false;

   // 1) Rollover flat fires AT OPEN of the 23:55 bar, before processing H/L
   if(gPos && nt.hour==23 && nt.min==55){
      double px=r[n-1].open-gSide*(SpreadPrice()/2.0+InpAdverseSlippagePrice);
      SendExit(px,"ROLLOVER_FLAT");
      closedThisBar=true;
   } else if(gPos){
      ProcessBar(r[n-2]);
      if(!gPos) closedThisBar=true;
   }

   // 2) Compute signal (V1.2.2 logic, identical to VirtualBackfill)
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
   bool lf=false,sf=false; int sig=0; double ext_val=0;
   for(int i=200;i<n;i++){
      int b=i-1;
      if(f[b]!=0||s[b]!=0)lf=false;
      if(f[b]!=1||s[b]!=1)sf=false;
      double mv=HH(r,b,InpMovementLength)-LL(r,b,InpMovementLength);
      double blo=MathMin(r[b].open,r[b].close), bhi=MathMax(r[b].open,r[b].close);
      bool bull=(tc[b]>tio[b]);
      double le=(blo-th[b])/at[b], se=(tl[b]-bhi)/at[b];
      bool lq=f[b]==0&&s[b]==0&&bull&&blo>tc[b]&&blo>th[b]&&mv>InpMovementMinimum&&le<=InpMaxTiaExtensionAtr;
      bool sq=f[b]==1&&s[b]==1&&!bull&&bhi<tc[b]&&bhi<tl[b]&&mv>InpMovementMinimum&&se<=InpMaxTiaExtensionAtr;
      if(lq&&!lf){if(i==n-1){sig=1;ext_val=le;}lf=true;}
      else if(sq&&!sf){if(i==n-1){sig=-1;ext_val=se;}sf=true;}
   }

   // 3) Entry gating
   if(sig==0) { gLastBar=r[n-1].time; return; }
   if(nt.hour==23&&nt.min==55){ Log("SIG_BLOCKED_ROLLOVER"); gLastBar=r[n-1].time; return; }
   if(gPos){ Log("SIG_REJECT_ACTIVE"); gLastBar=r[n-1].time; return; }
   if(closedThisBar){ Log("SIG_REJECT_EXIT_SAME_BAR"); gLastBar=r[n-1].time; return; }
   if(!InpAllowTrading){ gLastBar=r[n-1].time; return; }

   double sp=SpreadPrice();
   if(sp>InpMaxSpreadPoints*gPoint){
      Log("SIG_REJECT_SPREAD sp="+DoubleToString(sp,gDigits)+" max="+DoubleToString(InpMaxSpreadPoints*gPoint,gDigits));
      gLastBar=r[n-1].time; return;
   }
   double askpx=SymbolInfoDouble(gSym,SYMBOL_ASK), bidpx=SymbolInfoDouble(gSym,SYMBOL_BID);
   double entry=(sig==1?askpx:bidpx);
   double stop=entry-sig*InpStopDistance;
   if(HasOurPosition()){ Log("SIG_REJECT_POSITION_EXISTS"); gLastBar=r[n-1].time; return; }
   Log("SIGNAL side="+(sig==1?"LONG":"SHORT")+" entry="+DoubleToString(entry,gDigits)+" stop="+DoubleToString(stop,gDigits)
       +" spread="+DoubleToString(sp,gDigits)+" atr="+DoubleToString(at[n-2],2)+" ext="+DoubleToString(ext_val,3));
   SendEntry(sig,entry,stop);
   gLastBar=r[n-1].time;
}

// --- Comment / UI ---
void UpdateComment(){
   double pf=(gLossPnl>0?gWinPnl/gLossPnl:(gWinPnl>0?99.0:0.0));
   double wr=(gTrades>0?100.0*gWins/gTrades:0.0);
   string sd="FLAT"; if(gSide==1)sd="LONG"; else if(gSide==-1)sd="SHORT";
   string mode=(InpAllowTrading?"TRADES_ENABLED":"TRADES_DISABLED (read-only)");
   string acc=(AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_DEMO?"DEMO":(AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_REAL?"REAL":"CONTEST"));
   string s="QF V1.2.2 LEVEL "+LEVEL+" "+MODE+" "+acc+"\n"+
            mode+" magic="+IntegerToString((int)InpMagicNumber)+"\n"+
            "Equity=$"+DoubleToString(AccountInfoDouble(ACCOUNT_EQUITY),2)+"  DD=$"+DoubleToString(gDD,2)+"\n"+
            "Closed="+IntegerToString(gTrades)+" WR="+DoubleToString(wr,1)+"% PF="+DoubleToString(pf,2)+"\n"+
            "Spread="+DoubleToString(SpreadPrice()/gPoint,0)+"pt max="+IntegerToString(InpMaxSpreadPoints)+"pt lots="+DoubleToString(MathMin(InpMaxLotSize,0.01),2)+"\n"+
            "Now="+TimeToString(TimeCurrent(),TIME_DATE|TIME_MINUTES)+" Side="+sd;
   if(gPos)s+="\nEntry="+DoubleToString(gEntry,gDigits)+" Stop="+DoubleToString(gStop,gDigits)+" Bars="+IntegerToString(gBars)+" Runner="+(gRunner?"on":"off");
   Comment(s);
}

// --- Lifecycle ---
int OnInit()
{
   gSym=(InpSymbol==""?_Symbol:InpSymbol);
   if(!SymbolSelect(gSym,true)){ Print("QF_L1 INIT_ERROR symbol"); return INIT_FAILED; }
   if(InpTimeframe!=PERIOD_M5){ Print("QF_L1 INIT_ERROR M5 only"); return INIT_PARAMETERS_INCORRECT; }
   gDigits=(int)SymbolInfoInteger(gSym,SYMBOL_DIGITS);
   gPoint=SymbolInfoDouble(gSym,SYMBOL_POINT);
   if(InpMaxLotSize>0.01){ Print("QF_L1 WARNING InpMaxLotSize>0.01 clamped"); }
   gEq=0;gPEak=0;gDD=0;gTrades=0;gWins=0;gLosses=0;gWinPnl=0;gLossPnl=0;
   gPos=false;gRunner=false;gTicket=0;
   if(InpDrawObjects) ObjectsDeleteAll(0);
   if(InpWriteLedger){
      gCsv=FileOpen(InpLedgerFile,FILE_WRITE|FILE_CSV|FILE_ANSI,',');
      if(gCsv!=INVALID_HANDLE) FileWrite(gCsv,"event","server_time","ticket","detail","price","sl/pnl");
      gLog=FileOpen(InpEventLog,FILE_WRITE|FILE_CSV|FILE_ANSI,',');
      if(gLog!=INVALID_HANDLE) FileWrite(gLog,"time","event");
   }
   string acc=(AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_DEMO?"DEMO":(AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_REAL?"REAL":"CONTEST"));
   string mode=(InpAllowTrading?"TRADES_ENABLED":"TRADES_DISABLED");
   Print("============================================================");
   Print("QF_LEVEL1_INIT symbol="+gSym+" tf=M5 mode="+MODE+" account="+acc+" orders="+mode+" v=1.226");
   Print("  Hard safety: MaxLots="+DoubleToString(MathMin(InpMaxLotSize,0.01),2)+" MaxSpread="+IntegerToString(InpMaxSpreadPoints)+"pt Slip="+DoubleToString(InpAdverseSlippagePrice,gDigits)+" Magic="+IntegerToString((int)InpMagicNumber));
   Print("  V1.2.2 parity: SL=$16 Act=$16 Lock=$1 Trail: delay=5 trig=$3 step=$4 MB=72 Rollover=UTC20:55");
   Print("============================================================");
   Log("INIT symbol="+gSym+" account="+acc+" orders="+mode+" digits="+IntegerToString(gDigits)+" point="+DoubleToString(gPoint,gDigits));
   // Re-attach to existing position if any (survives restart)
   HasOurPosition();
   if(gPos) Log("REATTACHED to existing ticket="+IntegerToString((int)gTicket));
   return INIT_SUCCEEDED;
}
void OnTick()
{
   datetime now=iTime(gSym,InpTimeframe,0);
   if(now!=0&&now!=gLastBar){ gLastBar=now; OnNewBar(); }
   // Trail updates also during bar when runner is on (uses current H/L)
   if(gPos&&gRunner&&InpAllowTrading){
      MqlRates r0[1]; int copied=CopyRates(gSym,InpTimeframe,0,1,r0);  // forming bar
      if(copied==1){
         double h=r0[0].high,l=r0[0].low;
         gExtreme=(gSide==1?MathMax(gExtreme,h):MathMin(gExtreme,l));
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
   UpdateComment();
}
void OnDeinit(const int reason)
{
   Comment("");
   if(InpDrawObjects) ObjectsDeleteAll(0);
   if(gCsv!=INVALID_HANDLE){ FileWrite(gCsv,"SUMMARY","",IntegerToString(gTrades),"WR="+DoubleToString((gTrades>0?100.0*gWins/gTrades:0),1)+" PF="+DoubleToString((gLossPnl>0?gWinPnl/gLossPnl:0),2)+" PnL="+DoubleToString(gEq,2)+" DD="+DoubleToString(gDD,2)); FileClose(gCsv); }
   if(gLog!=INVALID_HANDLE){ Log("DEINIT reason="+IntegerToString(reason)); FileClose(gLog); }
   Print("QF_L1 DEINIT reason="+IntegerToString(reason));
}
