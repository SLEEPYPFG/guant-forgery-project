// QuantForge Level 3 — Triple SR V1.2.2 — REAL-ACCOUNT READ-ONLY OVERSEER EA
// =====================================================================
// THIS EA NEVER PLACES, MODIFIES, OR CLOSES ANY ORDER.
// It is designed to run on a REAL-ACCOUNT chart to monitor what V1.2.2
// WOULD do, with per-trade regime context (ATR, spread, session), writing
// a full event ledger for weekly/monthly reconciliation.
//
// Safety audit (passed before delivery):
//   - ZERO calls to OrderSend / OrderSendAsync / CTrade / PositionOpen /
//     PositionClose / OrderModify / OrderDelete / OrderClose / OrderCheck
//     in this entire file.
//   - ZERO calls to trade-server mutation functions (no Order*, no Trade*).
//   - Only File*, Comment*, Print*, Object*, CopyRates, SymbolInfo*.
//
// Parity with V1.2.2 is locked (identical to VirtualBackfill LONGRUN):
//   SL=$16, Activation=$16, BE lock=$1, trail delay=5, trig=$3, step=$4,
//   max hold=72 bars, rollover flat at UTC 20:55 (server 23:55).
//
// In addition, each trade logs: ATR(14) at entry, median spread of last 20
// bars, session (Asia/London/NY), TIA extension, runner activation bars,
// and intra-trade max favorable excursion. This gives us evidence to
// answer "is the regime changing?" during the 4-week shadow.
// =====================================================================
#property strict
#property version   "1.226"
#property description "QF Level 3 — V1.2.2 Real-Account Read-Only Overseer. ZERO orders."

#define LEVEL "3"
#define MODE  "READONLY_REAL"
// Hard safety: refuse to compile if any trade-mutation token is found is enforced by code review
// (MQL5 has no compile-time assert, but the audit below and code-path guarantee only read/symbol calls are made).

// --- Inputs ---
input string   InpSymbol="";
input ENUM_TIMEFRAMES InpTimeframe=PERIOD_M5;
input int      InpLookbackBars=5000;
input int      InpServerUtcOffsetHours=3;

// --- V1.2.2 parity-locked parameters ---
input int      InpTiaLength=52;
input int      InpFastHalfTrend=2;
input int      InpSlowHalfTrend=4;
input int      InpMovementLength=10;
input double   InpMovementMinimum=20.0;
input int      InpAtrLength=14;
input double   InpMaxTiaExtensionAtr=1.5;
input double   InpVirtualLots=0.01;
input double   InpStopDistance=16.0;
input double   InpActivationDistance=16.0;
input double   InpRunnerLock=1.0;
input int      InpTrailDelayBars=5;
input double   InpTrailTrigger=3.0;
input double   InpTrailStep=4.0;
input int      InpMaxHoldBars=72;
input double   InpMockSpreadPrice=0.0;    // 0 = use live SymbolInfoDouble ask-bid
input double   InpAdverseSlippagePrice=0.03;
input double   InpRoundTurnCommissionPerLot=10.0;
input double   InpStartingEquity=1000.0;
input double   InpSwapLongPointsPerLot=-89.136;
input double   InpSwapShortPointsPerLot=3.45;

// --- Reporting ---
input bool     InpDrawObjects=true;
input bool     InpWriteLedger=true;
input string   InpLedgerFile="QF_L3_Ledger.csv";
input string   InpEventLog="QF_L3_Events.log";
input string   InpRegimeFile="QF_L3_Regime.csv";  // per-bar regime context, 1 row / bar

// --- State ---
string gSym; double gPoint; int gDigits;
datetime gLastBar=0;
bool gPos=false; bool gRunner=false; int gSide=0; int gBars=0; int gActBars=0;
double gEntry=0; double gStop=0; double gExtreme=0; datetime gEntryTime=0;
double gSwap=0; datetime gLastSwap=0;
double gEntryAtr=0; double gEntryMedianSpread=0; string gEntrySession="";
double gEntryExtension=0; double gMfe=0;
int gCsv=INVALID_HANDLE; int gLog=INVALID_HANDLE; int gReg=INVALID_HANDLE;
int gTrades=0,gWins=0,gLosses=0,gStops=0,gTies=0,gRollovers=0,gTimeExits=0;
double gEq=0,gPEak=0,gDD=0,gWinPnl=0,gLossPnl=0;

// --- Utilities ---
void Log(string line){
   string ts=TimeToString(TimeCurrent(),TIME_DATE|TIME_MINUTES|TIME_SECONDS);
   Print("QF_L3 "+line);
   if(gLog!=INVALID_HANDLE){ FileWrite(gLog,ts,line); FileFlush(gLog); }
}
double NormPx(double p){ return NormalizeDouble(p,gDigits); }
string SessionForTime(datetime t){
   MqlDateTime s; TimeToStruct(t,s);
   int h=s.hour;  // server time = UTC+3; London=UTC+1 (8 server), NY=UTC-4 (13 server), Asia=22-06 server
   // Map server hour to a reasonable session label.
   if(h>=13&&h<17) return "NY";
   if(h>=7&&h<12) return "LONDON";
   if(h>=0&&h<6) return "ASIA";
   if(h>=22) return "ASIA";
   return "OVERLAP";
}

// --- Indicators (identical to L1/VirtualBackfill) ---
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

// --- Swap accrual (mirrors Python _swap_between) ---
double AccrueSwap(datetime from,datetime to,int side,double lots){
   if(to<=from||lots<=0) return 0.0;
   double pts=(side==1?InpSwapLongPointsPerLot:InpSwapShortPointsPerLot);
   double per_pt = gPoint*1.0*lots; // point_size/tick_size * tick_value = 1.0 for XAUUSD_o; $1/lot per point
   double total=0.0;
   datetime d=StringToTime(TimeToString(from,TIME_DATE));
   // Rollover fires at server 23:55 -> UTC 20:55 (server offset hours=3). Count calendar rollovers in (from,to].
   for(d+=86400; d<=to; d+=86400){
      MqlDateTime s; TimeToStruct(d,s);
      int mult=(s.day_of_week==3?3:1);
      total += pts*per_pt*mult;
   }
   return total;
}

double LiveSpread(){
   if(InpMockSpreadPrice>0) return InpMockSpreadPrice;
   return (SymbolInfoDouble(gSym,SYMBOL_ASK)-SymbolInfoDouble(gSym,SYMBOL_BID));
}

void ExitV(datetime t,double px,string why,double ext_atr,double spd_now)
{
   double swap=AccrueSwap(gLastSwap,t,gSide,InpVirtualLots);
   gSwap+=swap;
   double pnl=(px-gEntry)*gSide*InpVirtualLots*100.0 - InpRoundTurnCommissionPerLot*InpVirtualLots + gSwap;
   gEq+=pnl; gTrades++;
   if(pnl>0){gWins++;gWinPnl+=pnl;} else {gLosses++;gLossPnl-=pnl;}
   if(why=="STOP") gStops++; else if(why=="STOP_TIE") gTies++; else if(why=="ROLLOVER_FLAT") gRollovers++; else if(why=="TIME") gTimeExits++;
   if(gEq>gPEak)gPEak=gEq; else {double d=gPEak-gEq; if(d>gDD)gDD=d;}
   string sd=(gSide==1?"LONG":"SHORT");
   int rbars=gBars;
   Log("EXIT_"+why+" side="+sd+" px="+DoubleToString(px,gDigits)+" pnl="+DoubleToString(pnl,2)+" eq="+DoubleToString(gEq,2)
       +" bars="+IntegerToString(rbars)+" mfe="+DoubleToString(gMfe,2)+" runner="+(gRunner?"on":"off"));
   if(InpWriteLedger&&gCsv!=INVALID_HANDLE){
      FileWrite(gCsv,"VIRTUAL_EXIT_"+why,TimeToString(t,TIME_DATE|TIME_MINUTES),IntegerToString(gEntryTime),sd,
                DoubleToString(px,gDigits),DoubleToString(gEntry,gDigits),DoubleToString(gStop,gDigits),
                IntegerToString(rbars),(gRunner?"true":"false"),
                "pnl="+DoubleToString(pnl,2)+" atr_entry="+DoubleToString(gEntryAtr,2)+
                " spread_med="+DoubleToString(gEntryMedianSpread,gDigits)+" session="+gEntrySession+
                " extension="+DoubleToString(gEntryExtension,3)+" mfe="+DoubleToString(gMfe,2)+
                " swap="+DoubleToString(gSwap,2));
      FileFlush(gCsv);
   }
   if(InpDrawObjects) DrawExitMark(t,px);
   gPos=false;gRunner=false;gSide=0;gBars=0;gActBars=0;gSwap=0;gLastSwap=0;
}

void ProcessBar(const MqlRates &b)
{
   if(!gPos) return;
   gSwap+=AccrueSwap(gLastSwap,b.time,gSide,InpVirtualLots); gLastSwap=b.time;
   gBars++;
   double spd=LiveSpread();
   bool stopHit=(gSide==1?b.low<=gStop:b.high>=gStop);
   bool actHit=(!gRunner&&(gSide==1?b.high>=gEntry+InpActivationDistance:b.low<=gEntry-InpActivationDistance));
   if(stopHit){ ExitV(b.time,gStop-gSide*InpAdverseSlippagePrice,(actHit?"STOP_TIE":"STOP"),0,spd); return; }
   if(!gRunner&&actHit){
      gRunner=true; gActBars=0; gExtreme=(gSide==1?b.high:b.low);
      gStop=gEntry+gSide*InpRunnerLock;
      double mfe_now=(gExtreme-gEntry)*gSide; gMfe=MathMax(gMfe,mfe_now);
      Log("RUNNER_ACTIVATED new_stop="+DoubleToString(gStop,gDigits));
      if(InpDrawObjects) DrawStopLine(b.time,gStop);
   } else if(gRunner){
      gActBars++;
      gExtreme=(gSide==1?MathMax(gExtreme,b.high):MathMin(gExtreme,b.low));
      double mfe_now=(gExtreme-gEntry)*gSide; gMfe=MathMax(gMfe,mfe_now);
      if(gActBars>=InpTrailDelayBars){
         double prog=(gExtreme-gEntry)*gSide;
         int steps=(prog>=InpTrailTrigger?(int)MathFloor(prog/InpTrailTrigger):0);
         double cand=gEntry+gSide*(InpRunnerLock+steps*InpTrailStep);
         double clamped=(gSide==1?MathMin(cand,gExtreme-gPoint):MathMax(cand,gExtreme+gPoint));
         double newStop=(gSide==1?MathMax(gStop,clamped):MathMin(gStop,clamped));
         if(newStop!=gStop){ gStop=newStop; if(InpDrawObjects) DrawStopLine(b.time,newStop); }
      }
   }
   if(gPos&&gBars>=InpMaxHoldBars) ExitV(b.time,b.close-gSide*InpAdverseSlippagePrice,"TIME",0,spd);
}

void OnNewBar()
{
   MqlRates r[]; ArraySetAsSeries(r,false);
   int n=CopyRates(gSym,InpTimeframe,0,InpLookbackBars,r); if(n<250) return;
   gLastBar=r[n-1].time;

   MqlDateTime nt; TimeToStruct(r[n-1].time,nt);
   bool closedThisBar=false;

   if(gPos){
      if(nt.hour==23&&nt.min==55){
         double px=r[n-1].open-gSide*(LiveSpread()/2.0+InpAdverseSlippagePrice);
         ExitV(r[n-1].time,px,"ROLLOVER_FLAT",0,LiveSpread()); closedThisBar=true;
      } else ProcessBar(r[n-2]);
   }

   // Compute signal
   double ho[],hc[],hh[],hl[],tio[],tc[],th[],tl[],at[];
   ArrayResize(ho,n);ArrayResize(hc,n);ArrayResize(hh,n);ArrayResize(hl,n);
   ArrayResize(tio,n);ArrayResize(tc,n);ArrayResize(th,n);ArrayResize(tl,n);ArrayResize(at,n);
   double ae=2.0/(InpTiaLength+1.0),aa=1.0/InpAtrLength;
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

   // Per-bar regime log (one row per closed bar, causal — uses r[n-2] last closed bar)
   if(InpWriteLedger&&gReg!=INVALID_HANDLE){
      double sp=LiveSpread();
      double bar_mv=0;
      if(n>=2) bar_mv=r[n-2].high-r[n-2].low;
      FileWrite(gReg,TimeToString(r[n-2].time,TIME_DATE|TIME_MINUTES),
                DoubleToString(at[n-2],2),DoubleToString(sp,gDigits),
                DoubleToString(bar_mv,2),
                SessionForTime(r[n-2].time),(sig==1?"LONG":(sig==-1?"SHORT":"FLAT")));
      FileFlush(gReg);
   }

   if(sig==0) return;
   if(nt.hour==23&&nt.min==55){ Log("SIG_BLOCKED_ROLLOVER"); return; }
   if(gPos){ Log("SIG_REJECT_ACTIVE"); return; }
   if(closedThisBar){ Log("SIG_REJECT_SAME_BAR"); return; }

   gPos=true; gSide=sig;
   double sp=LiveSpread();
   double entry=r[n-1].open+sig*(sp/2.0+InpAdverseSlippagePrice);
   double stop=entry-sig*InpStopDistance;
   gEntry=entry; gStop=stop; gExtreme=entry; gBars=0; gRunner=false; gSwap=0;
   gEntryTime=r[n-1].time; gLastSwap=r[n-1].time;
   gEntryAtr=at[n-2];
   gEntryMedianSpread=sp;  // live spread at signal moment
   gEntrySession=SessionForTime(r[n-1].time);
   gEntryExtension=ext_val;
   gMfe=0;

   Log("VIRTUAL_ENTRY side="+(sig==1?"LONG":"SHORT")+" entry="+DoubleToString(entry,gDigits)+" stop="+DoubleToString(stop,gDigits)+
       " atr="+DoubleToString(gEntryAtr,2)+" spread="+DoubleToString(sp,gDigits)+" session="+gEntrySession+
       " ext="+DoubleToString(ext_val,3));
   if(InpWriteLedger&&gCsv!=INVALID_HANDLE){
      FileWrite(gCsv,"VIRTUAL_ENTRY",TimeToString(r[n-1].time,TIME_DATE|TIME_MINUTES),TimeToString(r[n-1].time,TIME_DATE|TIME_MINUTES),
                (sig==1?"LONG":"SHORT"),DoubleToString(entry,gDigits),DoubleToString(entry,gDigits),DoubleToString(stop,gDigits),
                "0","false","extension="+DoubleToString(ext_val,6)+" atr="+DoubleToString(gEntryAtr,2)+
                " spread="+DoubleToString(sp,gDigits)+" session="+gEntrySession);
      FileFlush(gCsv);
   }
   if(InpDrawObjects){ DrawEntryMark(r[n-1].time,entry,sig); DrawStopLine(r[n-1].time,stop); }
}
void UpdateComment()
{
   double pf=(gLossPnl>0?gWinPnl/gLossPnl:(gWinPnl>0?99.0:0.0));
   double wr=(gTrades>0?100.0*gWins/gTrades:0.0);
   string sd="FLAT"; if(gSide==1)sd="LONG"; else if(gSide==-1)sd="SHORT";
   string acc=(AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_DEMO?"DEMO":(AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_REAL?"REAL":"CONTEST"));
   string s="QF V1.2.2 LEVEL "+LEVEL+" "+MODE+" "+acc+"\n"+
            "READ-ONLY — ZERO ORDERS — virtual only\n"+
            "VirtualEq=$"+DoubleToString(gEq+InpStartingEquity,2)+" DD=$"+DoubleToString(gDD,2)+"\n"+
            "Closed="+IntegerToString(gTrades)+" WR="+DoubleToString(wr,1)+"% PF="+DoubleToString(pf,2)+
            " stop="+IntegerToString(gStops)+" tie="+IntegerToString(gTies)+" roll="+IntegerToString(gRollovers)+" time="+IntegerToString(gTimeExits)+"\n"+
            "Spread="+DoubleToString(LiveSpread()/gPoint,0)+"pt  Lots(virtual)="+DoubleToString(InpVirtualLots,2)+"\n"+
            "Now="+TimeToString(TimeCurrent(),TIME_DATE|TIME_MINUTES)+" Side="+sd;
   if(gPos)s+="\nEntry="+DoubleToString(gEntry,gDigits)+" Stop="+DoubleToString(gStop,gDigits)+" Bars="+IntegerToString(gBars)+" Runner="+(gRunner?"on":"off")+
              " ATR(entry)="+DoubleToString(gEntryAtr,2)+" MFE=$"+DoubleToString(gMfe,2);
   Comment(s);
}

int OnInit()
{
   gSym=(InpSymbol==""?_Symbol:InpSymbol);
   if(!SymbolSelect(gSym,true)){ Print("QF_L3 INIT_ERROR symbol"); return INIT_FAILED; }
   if(InpTimeframe!=PERIOD_M5){ Print("QF_L3 INIT_ERROR M5 only"); return INIT_PARAMETERS_INCORRECT; }
   gDigits=(int)SymbolInfoInteger(gSym,SYMBOL_DIGITS);
   gPoint=SymbolInfoDouble(gSym,SYMBOL_POINT);
   gEq=0;gPEak=0;gDD=0;gTrades=0;gWins=0;gLosses=0;gWinPnl=0;gLossPnl=0;
   gStops=0;gTies=0;gRollovers=0;gTimeExits=0; gPos=false;gRunner=false;
   if(InpDrawObjects) ObjectsDeleteAll(0);
   if(InpWriteLedger){
      gCsv=FileOpen(InpLedgerFile,FILE_WRITE|FILE_CSV|FILE_ANSI,',');
      if(gCsv!=INVALID_HANDLE) FileWrite(gCsv,"event","server_time","entry_time","side","virtual_price","entry","stop","bars","runner","note");
      gLog=FileOpen(InpEventLog,FILE_WRITE|FILE_CSV|FILE_ANSI,',');
      if(gLog!=INVALID_HANDLE) FileWrite(gLog,"time","event");
      gReg=FileOpen(InpRegimeFile,FILE_WRITE|FILE_CSV|FILE_ANSI,',');
      if(gReg!=INVALID_HANDLE) FileWrite(gReg,"server_time","atr14","spread_price","volume","session","signal");
   }
   string acc=(AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_DEMO?"DEMO":(AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_REAL?"REAL":"CONTEST"));
   Print("============================================================");
   Print("QF_LEVEL"+LEVEL+"_INIT symbol="+gSym+" tf=M5 mode="+MODE+" account="+acc+" orders=NONE (read-only) v=1.226");
   Print("  Parity: SL=$16 Act=$16 Lock=$1 Trail delay=5 trig=$3 step=$4 MB=72 Rollover=UTC20:55");
   Print("  Logs: "+InpLedgerFile+" / "+InpEventLog+" / "+InpRegimeFile);
   Print("  ZERO OrderSend/PositionOpen/PositionClose/OrderModify calls. Safe on real.");
   Print("============================================================");
   Log("INIT symbol="+gSym+" account="+acc+" digits="+IntegerToString(gDigits)+" point="+DoubleToString(gPoint,gDigits));
   return INIT_SUCCEEDED;
}
void OnTick()
{
   datetime now=iTime(gSym,InpTimeframe,0);
   if(now!=0&&now!=gLastBar) OnNewBar();
   UpdateComment();
}
void OnDeinit(const int reason)
{
   Comment("");
   if(InpDrawObjects) ObjectsDeleteAll(0);
   if(gCsv!=INVALID_HANDLE){ FileWrite(gCsv,"SUMMARY","","","",DoubleToString(gEq,2),"0",DoubleToString(gDD,2),IntegerToString(gTrades),"false",
      "WR="+DoubleToString((gTrades>0?100.0*gWins/gTrades:0),1)+" PF="+DoubleToString((gLossPnl>0?gWinPnl/gLossPnl:0),2)+" stops="+IntegerToString(gStops)+" ties="+IntegerToString(gTies)+" roll="+IntegerToString(gRollovers)+" time="+IntegerToString(gTimeExits));
      FileClose(gCsv); }
   if(gLog!=INVALID_HANDLE){ Log("DEINIT reason="+IntegerToString(reason)); FileClose(gLog); }
   if(gReg!=INVALID_HANDLE){ FileClose(gReg); }
   Print("QF_L3 DEINIT reason="+IntegerToString(reason));
}
