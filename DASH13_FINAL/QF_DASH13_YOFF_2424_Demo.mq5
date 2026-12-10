//+------------------------------------------------------------------+
//| QF_DASH13_YOFF_2424_Demo.mq5  v1.630                             |
//|                                                                  |
//| LIVE SHADOW on 89107596. YIELD OFF  SL24/TP24  M1 0.01.          |
//| AllowTrading MUST stay false — no D13 orders. A2 other chart.    |
//| Kill OFF on shadow. 10/20 rule is in the EA (shared with A2).    |
//| Type origin 1000 only. Own chart. Magic 260914. NOT A2 260816.   |
//+------------------------------------------------------------------+
#property strict
#property version   "1.630"
#property description "DASH-13 YOFF 24/24 SHADOW v1.630. Dead 2h/20 entry+exit. Shared 10/20. Kill OFF until live. Origin 1000."

#include <Trade/Trade.mqh>

#define GV_KILL_INIT "QF_KILL_INIT_BAL"
#define GV_KILL_EQ   "QF_KILL_EQ_LATCH"
#define GV_KILL_TRIP "QF_KILL_TRIPPED"
#define GV_KILL_CEIL "QF_KILL_CEILING"
#define GV_KILL_STEP "QF_KILL_STEPS"

input group "SAFETY"
input bool     InpAllowTrading    = false;  // Allow trading  LIVE SHADOW — leave FALSE
input bool     InpFlattenOnDisable= false;  // Flatten on disable
input bool     InpKillSwitch      = false;  // Kill switch  OFF on shadow. ON when you go live (shared 10/20 with A2)
input double   InpKillPct         = 20.0;   // 20% of last ACCOUNT step. Do not type the steps.
input double   InpKillGrowthPct   = 10.0;   // +10% of account. Automatic. Do not type the steps.
input double   InpKillInitial     = 1000.0; // Ladder origin ONLY (same 1000 on both). Walks up to current equity.
input double   InpCatastrophePts  = 0.0;    // Catastrophe TP pts (0 = none)
input ulong    InpMagicNumber    = 260914;  // Magic
input double   InpMaxLotSize     = 0.02;    // Max lot
input int      InpMaxSpreadPoints= 80;      // Max spread points
input int      InpSlippagePoints = 30;      // Slippage points
input int      InpLookbackBars   = 8000;    // Lookback bars

input group "STRATEGY PARAMS"
input int      amplitude    = 2;
input int      minADX       = 15;
input double   chopTh       = 58.0;
input int      movLB        = 15;
input double   movMin       = 9.0;
input int      cooldown     = 5;

input group "MODE"
enum ENUM_D13_MODE
  {
   D13_SINGLE  = 0, // Mode 1: 0.01, +24 → original BE+$1, then LEGAL intra-bar trail on tick
   D13_DOUBLE  = 1  // Mode 2 Press-Add: KEEP 0.01 (M1 trail), ADD 0.01 legal SL$1 delay 0
  };
input ENUM_D13_MODE InpMode     = D13_SINGLE;
input double   InpPressLots     = 0.02;
input double   InpPressSL       = 1.0;   // Mode 2 0.02 SL from NEW fill. 1 = $2. NOT 24.
input int      InpPressDelay    = 0;     // trail delay on the 0.02. 0 = same bar as reopen.

input group "EXECUTION"
input double   slDist       = 24.0;         // SL points
input double   tpDist       = 24.0;         // TP1 points
input double   beDist       = 1.0;          // BE lock points
input double   trailAdv     = 3.0;          // Trail advance
input double   trailSize    = 4.0;          // Trail step
input double   minDist      = 1.0;          // Trail min distance
input int      delayBars    = 7;            // Old freeze bars (ignored if Intra-bar trail = true)
input bool     InpIntraBarTrail = true;     // Intra-bar trail

input group "FINAL RULES"
input bool     useBleedUsd  = false;        // Yield / -$18 reverse. FALSE = sit to SL24/trail/DEAD
input double   bleedUsd     = 18.0;         // unused while useBleedUsd=false
input bool     noReverse    = true;
input bool     useDeadExit  = true;
input double   deadHours    = 2.0;          // v1.630: 2h/20 both entry+exit (was 4h/14)
input double   deadRange    = 20.0;

input group "SIZING  leave these OFF"
input bool     InpUseBoth         = false;  // UseBoth
input bool     InpCompound        = false;  // Compound
input bool     InpQuarter         = false;  // Quarter (stub, does nothing)
input double   InpQtyOz           = 1.0;    // Qty oz (0.01 lot)
input double   InpRiskPct         = 2.4;    // Risk pct (compound only)
input int      InpContractSizeOz  = 100;    // Contract oz per 1.00 lot
input double   InpMinLot          = 0.01;   // Min lot
input double   InpLotStep         = 0.01;   // Lot step

string   gSym; int gDigits; double gPoint;
CTrade   gTrade;
double   LegalStop(const int side, const double px, const double dist);
double   BrokerStopGap();
bool     SlThroughMarket(const double sl);
bool     ModifySL(const double sl, const bool flattenIfThrough=true);
void     IntraBarTrail();
void     ApplyTrailLegal();
void     WalkB();
void     ClearB();
void     KillLatch();
bool     KillCheck();
void     KillFlattenAll();
bool     ShadowOpen();
bool     CloseVirtual(const string why, const double px);
void     ShadowManage(const MqlRates &bar);
datetime gLastBar=0;
bool     gWarmed=false;

int      gTdir=0, gNextTrend=0, gPrevTdir=0, gBarIndex=-1, gLastEntry=0, gTp1Bar=0;
double   gMaxLow=0, gMinHigh=0;
bool     gMaxLowOn=false, gMinHighOn=false, gHadBuy=false, gHadSell=false, gTp1Hit=false;
double   gSmTR=0, gSmP=0, gSmM=0, gAdx=0, gPrevAdx=EMPTY_VALUE, gDxWin[14];
int      gDxN=0; bool gAdxOn=false;
double   gPrevChop=EMPTY_VALUE;
double   gPrevClose=0, gPrevHigh=0, gPrevLow=0;
bool     gHavePrev=false;
double   gHiW[64], gLoW[64], gTrW[64]; int gWinN=0;

int      gSide=0;
double   gEntryP=0, gTrailSL=0, gRunnerPeak=0, gRunnerValley=0, gLots=0;
double   gRunHH=0, gRunLL=0;
datetime gEntryTime=0;
ulong    gTicket=0;
int      gTrades=0, gShadowN=0, gYldN=0, gDeadN=0;
double   gCashTrack=1000.0;
double   gKillInit=0.0, gKillFloor=0.0, gKillEqLatch=0.0, gKillTripEq=0.0, gKillCeiling=0.0;
int      gKillSteps=0;
bool     gHadLivePos=false;
int      gBrokerFlatN=0;
bool     gPressRunner=false;
ulong    gTicketB=0;
double   gEntryB=0, gTrailB=0, gLotsB=0, gPeakB=0, gValleyB=0;
int      gSideB=0, gTp1BarB=0;
bool     gHasB=false;
bool     gHadA=false, gHadB=false;

struct HtfHt {
   int tdir, nextTrend, n, lastDir;
   double maxLow, minHigh, h0, l0, h1, l1, o, h, l, c;
   bool mlOn, mhOn, started;
   long bucket;
};
HtfHt gM30, gH1;
void HtfInit(HtfHt &st){ st.tdir=0; st.nextTrend=0; st.n=0; st.lastDir=0; st.maxLow=0; st.minHigh=0; st.h0=0; st.l0=0; st.h1=0; st.l1=0; st.o=0; st.h=0; st.l=0; st.c=0; st.mlOn=false; st.mhOn=false; st.started=false; st.bucket=-1; }
void HtfCloseBar(HtfHt &st){
   st.h0=st.h1; st.l0=st.l1; st.h1=st.h; st.l1=st.l; st.n++;
   if(st.n<2){ st.lastDir=st.tdir; return; }
   double hma=(st.h0+st.h1)*0.5, lma=(st.l0+st.l1)*0.5;
   double hiW=MathMax(st.h0,st.h1), loW=MathMin(st.l0,st.l1);
   if(st.nextTrend==1){ double base=(st.mlOn?st.maxLow:st.l1); st.maxLow=MathMax(loW,base); st.mlOn=true;
      if(hma<st.maxLow && st.c<st.l0){ st.tdir=1; st.nextTrend=0; st.minHigh=st.h1; st.mhOn=true; } }
   else { double base=(st.mhOn?st.minHigh:st.h1); st.minHigh=MathMin(hiW,base); st.mhOn=true;
      if(lma>st.minHigh && st.c>st.h0){ st.tdir=0; st.nextTrend=1; st.maxLow=st.l1; st.mlOn=true; } }
   st.lastDir=st.tdir; }
void HtfFeed(HtfHt &st, datetime t, double o, double hi, double lo, double cl, int minutes){
   long per=(long)minutes*60; long bucket=(((long)t)-1)/per;
   if(!st.started){ st.o=o; st.h=hi; st.l=lo; st.c=cl; st.bucket=bucket; st.started=true; return; }
   if(bucket==st.bucket){ if(hi>st.h) st.h=hi; if(lo<st.l) st.l=lo; st.c=cl; return; }
   HtfCloseBar(st); st.o=o; st.h=hi; st.l=lo; st.c=cl; st.bucket=bucket; }
int SizeMult(int side){
   if(!InpUseBoth) return 1;
   bool m30ok=((side==1 && gM30.lastDir==0) || (side==-1 && gM30.lastDir==1));
   bool h1ok =((side==1 && gH1.lastDir==0)  || (side==-1 && gH1.lastDir==1));
   return (m30ok && h1ok)?2:1; }

void Log(const string s){ Print("DASH13F ",s); }


void D13Book(const string ev, const string why, const double px, const double lots, const double pnl)
{
   FolderCreate("QF_DASH13_F");
   string path="QF_DASH13_F/Ledger.csv";
   bool exists=FileIsExist(path);
   int h=FileOpen(path,FILE_READ|FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_SHARE_READ,',');
   if(h==INVALID_HANDLE){ h=FileOpen(path,FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_SHARE_READ,','); exists=false; }
   if(h==INVALID_HANDLE) return;
   if(!exists || FileSize(h)==0)
      FileWrite(h,"event","time","magic","ticket","symbol","side","lots","price","entry","sl","reason","pnl","equity","spread","tp1","bars","cash_track");
   else FileSeek(h,0,SEEK_END);
   double sp=SymbolInfoDouble(gSym,SYMBOL_ASK)-SymbolInfoDouble(gSym,SYMBOL_BID);
   int bars=0;
   if(gEntryTime>0)
     {
      int ps=(int)PeriodSeconds(); if(ps<1) ps=300;
      bars=(int)((TimeCurrent()-gEntryTime)/ps)+1;
      if(bars<1) bars=1;
     }
   FileWrite(h, ev,
             TimeToString(TimeCurrent(),TIME_DATE|TIME_MINUTES|TIME_SECONDS),
             IntegerToString((int)InpMagicNumber),
             IntegerToString((int)gTicket),
             gSym,
             (gSide==1?"LONG":(gSide==-1?"SHORT":"")),
             DoubleToString(lots,2),
             DoubleToString(px,gDigits),
             DoubleToString(gEntryP,gDigits),
             DoubleToString(gTrailSL,gDigits),
             why,
             DoubleToString(pnl,2),
             DoubleToString(AccountInfoDouble(ACCOUNT_EQUITY),2),
             DoubleToString(sp,gDigits),
             (gTp1Hit?"1":"0"),
             IntegerToString(bars),
             DoubleToString(gCashTrack,2));
   FileFlush(h); FileClose(h);
}

void D13Event(const string ev, const string detail)
{
   FolderCreate("QF_DASH13_F");
   string path="QF_DASH13_F/Events.csv";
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


void WinPush(const double h,const double l,const double tr)
{
   if(gWinN<64){ gHiW[gWinN]=h; gLoW[gWinN]=l; gTrW[gWinN]=tr; gWinN++; return; }
   for(int k=0;k<63;k++){ gHiW[k]=gHiW[k+1]; gLoW[k]=gLoW[k+1]; gTrW[k]=gTrW[k+1]; }
   gHiW[63]=h; gLoW[63]=l; gTrW[63]=tr;
}
double WinHH(const int len){ int n=MathMin(len,gWinN); if(n<1) return 0; int a=gWinN-n; double x=gHiW[a]; for(int k=a+1;k<gWinN;k++) if(gHiW[k]>x) x=gHiW[k]; return x; }
double WinLL(const int len){ int n=MathMin(len,gWinN); if(n<1) return 0; int a=gWinN-n; double x=gLoW[a]; for(int k=a+1;k<gWinN;k++) if(gLoW[k]<x) x=gLoW[k]; return x; }
double WinSmaH(const int len){ if(gWinN<len) return EMPTY_VALUE; double s=0; for(int k=gWinN-len;k<gWinN;k++) s+=gHiW[k]; return s/len; }
double WinSmaL(const int len){ if(gWinN<len) return EMPTY_VALUE; double s=0; for(int k=gWinN-len;k<gWinN;k++) s+=gLoW[k]; return s/len; }
double WinSumTR(const int len){ int n=MathMin(len,gWinN); double s=0; for(int k=gWinN-n;k<gWinN;k++) s+=gTrW[k]; return s; }

void PushAdx(const int li,const double hi,const double lo,const double cl,
             const double pHi,const double pLo,const double pCl,double &adxNow)
{
   adxNow=EMPTY_VALUE;
   if(li==0){ gSmTR=hi-lo; gSmP=0; gSmM=0; gDxN=0; gAdxOn=false; return; }
   double up=hi-pHi, dn=pLo-lo, plusDm=0, minusDm=0;
   if(up>dn && up>0) plusDm=up;
   if(dn>up && dn>0) minusDm=dn;
   double tr=MathMax(hi-lo, MathMax(MathAbs(hi-pCl), MathAbs(lo-pCl)));
   const int n=14;
   if(li<n-1){ gSmTR+=tr; gSmP+=plusDm; gSmM+=minusDm; return; }
   if(li==n-1){ gSmTR+=tr; gSmP+=plusDm; gSmM+=minusDm; }
   else { gSmTR=gSmTR-gSmTR/n+tr; gSmP=gSmP-gSmP/n+plusDm; gSmM=gSmM-gSmM/n+minusDm; }
   double dx=EMPTY_VALUE;
   if(gSmTR>0){ double pdi=100*gSmP/gSmTR, mdi=100*gSmM/gSmTR, s=pdi+mdi; if(s>0) dx=100*MathAbs(pdi-mdi)/s; }
   if(dx!=EMPTY_VALUE){ if(gDxN<n){ gDxWin[gDxN]=dx; gDxN++; } else { for(int k=0;k<n-1;k++) gDxWin[k]=gDxWin[k+1]; gDxWin[n-1]=dx; } }
   if(!gAdxOn){ if(li>=27 && gDxN==n){ double acc=0; for(int k=0;k<n;k++) acc+=gDxWin[k]; gAdx=acc/n; gAdxOn=true; adxNow=gAdx; } }
   else if(dx!=EMPTY_VALUE){ gAdx=(gAdx*(n-1)+dx)/n; adxNow=gAdx; }
}

int DeadBars()
{
   int sec=(int)PeriodSeconds();
   int mins=sec/60; if(mins<1) mins=5;
   return MathMax(1,(int)MathRound(deadHours*60.0/mins));
}

bool SignalAlive()
{
   // NEW: do not enter if the signal itself sits inside the dead box.
   if(!useDeadExit) return true;
   int n=DeadBars();
   if(gWinN<n) return false;
   return ((WinHH(n)-WinLL(n))>deadRange);
}

int HoldBars(const datetime barTime)
{
   datetime et=gEntryTime;
   if(SelectOurs())
      et=(datetime)PositionGetInteger(POSITION_TIME);
   if(et==0) return 0;
   int ps=(int)PeriodSeconds(); if(ps<1) ps=300;
   int n=(int)((barTime-et)/ps)+1;
   return (n<1?1:n);
}

double LotsWanted(const int side)
{
   int m=SizeMult(side);
   if(!InpUseBoth && m!=1)
     { Log("SIZE_LOCK UseBoth=OFF forcing 1oz (was "+IntegerToString(m)+")"); m=1; }
   double oz;
   if(!InpCompound) oz=InpQtyOz*(double)m;
   else {
      double rd=gCashTrack*(InpRiskPct/100.0)*(double)m;
      double lots=rd/(24.0*(double)InpContractSizeOz);
      lots=MathMax(InpMinLot, MathFloor(lots/InpLotStep+0.5)*InpLotStep);
      lots=MathMin(lots, InpMaxLotSize);
      return NormalizeDouble(lots,2);
   }
   double raw=oz/InpContractSizeOz;
   double q=MathFloor(raw/InpLotStep+0.5)*InpLotStep;
   double lots=MathMax(InpMinLot, MathMin(InpMaxLotSize,q));
   return NormalizeDouble(lots,2);
}

ENUM_ORDER_TYPE_FILLING FillMode()
{
   uint fm=(uint)SymbolInfoInteger(gSym,SYMBOL_FILLING_MODE);
   if((fm & SYMBOL_FILLING_IOC)!=0) return ORDER_FILLING_IOC;
   if((fm & SYMBOL_FILLING_FOK)!=0) return ORDER_FILLING_FOK;
   return ORDER_FILLING_RETURN;
}

bool SelectOurs()
{
   if(gTicket>0 && PositionSelectByTicket(gTicket))
     {
      if(PositionGetString(POSITION_SYMBOL)==gSym &&
         (ulong)PositionGetInteger(POSITION_MAGIC)==InpMagicNumber)
        {
         gSide=(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY?1:-1);
         gEntryP=PositionGetDouble(POSITION_PRICE_OPEN);
         gLots=PositionGetDouble(POSITION_VOLUME);
         return true;
        }
     }
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong tk=PositionGetTicket(i); if(tk==0) continue;
      if(!PositionSelectByTicket(tk)) continue;
      if(PositionGetString(POSITION_SYMBOL)!=gSym) continue;
      if((ulong)PositionGetInteger(POSITION_MAGIC)!=InpMagicNumber) continue;
      if(tk==gTicketB) continue; // don't steal B into A
      gTicket=tk;
      gSide=(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY?1:-1);
      gEntryP=PositionGetDouble(POSITION_PRICE_OPEN);
      gLots=PositionGetDouble(POSITION_VOLUME);
      return true;
   }
   return false;
}

string StatePath(){ return "QF_DASH13_F/state.csv"; }

void ClearState()
{
   FolderCreate("QF_DASH13_F");
   int h=FileOpen(StatePath(),FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(h!=INVALID_HANDLE) FileClose(h);
   GlobalVariableDel("D13F_TK");
   GlobalVariableDel("D13F_TP1");
   GlobalVariableDel("D13F_PEAK");
   GlobalVariableDel("D13F_VAL");
   GlobalVariableDel("D13F_TSL");
   GlobalVariableDel("D13F_HH");
   GlobalVariableDel("D13F_LL");
}

void SaveState()
{
   if(gTicket==0){ ClearState(); return; }
   FolderCreate("QF_DASH13_F");
   int h=FileOpen(StatePath(),FILE_WRITE|FILE_CSV|FILE_ANSI,',');
   if(h!=INVALID_HANDLE)
   {
      FileWrite(h,"ticket","side","tp1","tp1bar","peak","valley","trail","runHH","runLL","entryTime","lastEntry");
      FileWrite(h,(long)gTicket,gSide,(gTp1Hit?1:0),gTp1Bar,
                gRunnerPeak,gRunnerValley,gTrailSL,gRunHH,gRunLL,
                (long)gEntryTime,gLastEntry);
      FileClose(h);
   }
   GlobalVariableSet("D13F_TK",(double)gTicket);
   GlobalVariableSet("D13F_TP1",gTp1Hit?1.0:0.0);
   GlobalVariableSet("D13F_PEAK",gRunnerPeak);
   GlobalVariableSet("D13F_VAL",gRunnerValley);
   GlobalVariableSet("D13F_TSL",gTrailSL);
   GlobalVariableSet("D13F_HH",gRunHH);
   GlobalVariableSet("D13F_LL",gRunLL);
}

bool LoadStateFor(const ulong tk)
{
   if(GlobalVariableCheck("D13F_TK") && (ulong)GlobalVariableGet("D13F_TK")==tk)
   {
      gTp1Hit=(GlobalVariableGet("D13F_TP1")>0.5);
      gRunnerPeak=GlobalVariableGet("D13F_PEAK");
      gRunnerValley=GlobalVariableGet("D13F_VAL");
      gTrailSL=GlobalVariableGet("D13F_TSL");
      gRunHH=GlobalVariableGet("D13F_HH");
      gRunLL=GlobalVariableGet("D13F_LL");
      return true;
   }
   int h=FileOpen(StatePath(),FILE_READ|FILE_CSV|FILE_ANSI,',');
   if(h==INVALID_HANDLE) return false;
   FileReadString(h); // header skip roughly
   FileClose(h);
   h=FileOpen(StatePath(),FILE_READ|FILE_CSV|FILE_ANSI,',');
   if(h==INVALID_HANDLE) return false;
   string hdr=FileReadString(h);
   if(FileIsEnding(h)){ FileClose(h); return false; }
   long tkv=(long)FileReadNumber(h);
   if((ulong)tkv!=tk){ FileClose(h); return false; }
   gSide=(int)FileReadNumber(h);
   gTp1Hit=((int)FileReadNumber(h)==1);
   gTp1Bar=(int)FileReadNumber(h);
   gRunnerPeak=FileReadNumber(h);
   gRunnerValley=FileReadNumber(h);
   gTrailSL=FileReadNumber(h);
   gRunHH=FileReadNumber(h);
   gRunLL=FileReadNumber(h);
   gEntryTime=(datetime)FileReadNumber(h);
   gLastEntry=(int)FileReadNumber(h);
   FileClose(h);
   return true;
}

void ReconstructRunner()
{
   if(!SelectOurs()) return;
   gEntryTime=(datetime)PositionGetInteger(POSITION_TIME);
   double slnow=PositionGetDouble(POSITION_SL);
   gTrailSL=slnow;
   if(gLots>InpMinLot+1e-9) { gTp1Hit=true; gPressRunner=true; }
   else if(gSide==1) gTp1Hit=(slnow>=gEntryP-0.01);
   else              gTp1Hit=(slnow>0.0 && slnow<=gEntryP+0.01);
   gRunnerPeak=gEntryP; gRunnerValley=gEntryP;
   gRunHH=gEntryP; gRunLL=gEntryP;
   int sh=iBarShift(gSym,PERIOD_CURRENT,gEntryTime,false);
   if(sh<0) sh=1;
   for(int k=sh;k>=1;k--)
   {
      double hi=iHigh(gSym,PERIOD_CURRENT,k);
      double lo=iLow(gSym,PERIOD_CURRENT,k);
      if(hi>gRunHH) gRunHH=hi;
      if(lo<gRunLL) gRunLL=lo;
      if(gSide==1 && hi>gRunnerPeak) gRunnerPeak=hi;
      if(gSide==-1 && lo<gRunnerValley) gRunnerValley=lo;
   }
   if(gTp1Hit) gTp1Bar=MathMax(0,gBarIndex-delayBars);
   else        gTp1Bar=gBarIndex;
   if(!gPressRunner)
      gLastEntry=MathMax(0,gBarIndex-HoldBars(TimeCurrent())+1);
}

void AdoptLiveTicket()
{
   if(!SelectOurs()){ ClearState(); gHadLivePos=false; return; }
   bool fromFile=LoadStateFor(gTicket);
   ReconstructRunner();
   D13Event("REATTACH", fromFile?"file+chart":"chart-only");
   if(fromFile)
      Log("EMERGENCY REATTACH file+chart ticket="+IntegerToString((int)gTicket)+
          " tp1="+(gTp1Hit?"yes":"no")+" sl="+DoubleToString(PositionGetDouble(POSITION_SL),gDigits)+
          " peak="+DoubleToString(gSide==1?gRunnerPeak:gRunnerValley,gDigits));
   else
      Log("EMERGENCY REATTACH chart-only ticket="+IntegerToString((int)gTicket)+
          " tp1="+(gTp1Hit?"yes":"no")+" sl="+DoubleToString(PositionGetDouble(POSITION_SL),gDigits)+
          " (state file miss — trail peak rebuilt from bars)");
   if(gSide==1) gHadBuy=true; else gHadSell=true;
   gHadLivePos=true;
   SaveState();
}

void WatchBrokerFlat()
{
   bool aOpen=(gTicket>0 && PositionSelectByTicket(gTicket) &&
               (ulong)PositionGetInteger(POSITION_MAGIC)==InpMagicNumber);
   bool bOpen=(gTicketB>0 && PositionSelectByTicket(gTicketB) &&
               (ulong)PositionGetInteger(POSITION_MAGIC)==InpMagicNumber);
   if(gHadA && !aOpen)
     {
      gBrokerFlatN++;
      Log("A_FLAT ticket="+IntegerToString((int)gTicket));
      D13Book("EXIT","A_BROKER_FLAT",0,gLots,0);
      gTicket=0; gTp1Hit=false; gLots=0;
     }
   if(gHadB && !bOpen)
     {
      Log("B_FLAT ticket="+IntegerToString((int)gTicketB));
      D13Book("EXIT","B_BROKER_FLAT",0,gLotsB,0);
      ClearB();
     }
   gHadA=aOpen; gHadB=bOpen;
   gHadLivePos=(aOpen || bOpen);
   // Do not wipe gSide when shadow has a virtual seat (no broker ticket).
   if(!aOpen && !bOpen && InpAllowTrading){ gSide=0; gPressRunner=false; }
}

bool SendEntry(const int side, const double hi, const double lo, const double lotsOverride=0.0, const bool asPress=false)
{
   double lots=(lotsOverride>0.0?lotsOverride:LotsWanted(side));
   if(!asPress && !InpUseBoth && lots>InpMinLot+1e-9)
     { Log("ENTRY_SIZE_LOCK non-press UseBoth=OFF "+DoubleToString(lots,2)+" -> "+DoubleToString(InpMinLot,2)); lots=InpMinLot; }
   if(lots<=0){ Log("ENTRY_REJECT zero lots"); return false; }
   if(InpKillSwitch && GlobalVariableCheck(GV_KILL_TRIP) && GlobalVariableGet(GV_KILL_TRIP)>=0.5)
     { Log("ENTRY_BLOCKED DD_KILL"); return false; }
   double ask=SymbolInfoDouble(gSym,SYMBOL_ASK);
   double bid=SymbolInfoDouble(gSym,SYMBOL_BID);
   double sp=ask-bid;
   if(sp>InpMaxSpreadPoints*gPoint)
   { Log("ENTRY_REJECT_SPREAD "+DoubleToString(sp,gDigits)); D13Event("ENTRY_REJECT_SPREAD",DoubleToString(sp,gDigits)); return false; }
   double px=(side==1?ask:bid);
   double sl=(asPress?LegalStop(side,px,InpPressSL):NormalizeDouble(px-side*slDist,gDigits));
   double tp=0.0;
   if(InpCatastrophePts>slDist+1.0)
      tp=NormalizeDouble(px+side*InpCatastrophePts,gDigits);
   if(!InpAllowTrading)
   {
      gShadowN++;
      Log("SHADOW_SIGNAL "+(side==1?"LONG":"SHORT")+" px="+DoubleToString(px,gDigits)+
          " sl="+DoubleToString(sl,gDigits)+" lots="+DoubleToString(lots,2)+
          "  (virtual seat — no broker order)");
      gSide=side; gEntryP=px; gLots=lots; gTrailSL=sl;
      gEntryTime=TimeCurrent(); gTicket=0; gTp1Hit=false; gPressRunner=false;
      gRunHH=hi; gRunLL=lo;
      if(side==1) gRunnerPeak=hi; else gRunnerValley=lo;
      D13Book("SHADOW", "SHADOW_SIGNAL", px, lots, 0.0);
      D13Event("SHADOW_SIGNAL",(side==1?"LONG ":"SHORT ")+DoubleToString(px,gDigits));
      if(!asPress) gLastEntry=gBarIndex;
      if(side==1) gHadBuy=true; else gHadSell=true;
      return true; // seat is open in memory; caller must not open another
   }
   gTrade.SetExpertMagicNumber(InpMagicNumber);
   gTrade.SetDeviationInPoints(InpSlippagePoints);
   gTrade.SetTypeFilling(FillMode());
   bool ok=(side==1?gTrade.Buy(lots,gSym,px,sl,tp,"QF_D13F"):gTrade.Sell(lots,gSym,px,sl,tp,"QF_D13F"));
   if(!ok){ Log("ORDER_SEND_FAIL "+gTrade.ResultRetcodeDescription()); D13Event("ORDER_SEND_FAIL",gTrade.ResultRetcodeDescription()); return false; }
   gTicket=gTrade.ResultOrder();
   gSide=side; gEntryP=px; gEntryTime=TimeCurrent(); gLots=lots;
   if(!asPress) gLastEntry=gBarIndex;
   gRunHH=hi; gRunLL=lo;
   gPressRunner=asPress;
   gTp1Hit=asPress; gTp1Bar=gBarIndex;
   if(side==1){ gHadBuy=true;  gRunnerPeak=hi; gTrailSL=sl; }
   else       { gHadSell=true; gRunnerValley=lo; gTrailSL=sl; }
   gHadLivePos=true;
   SaveState();
   Log("ENTRY_FILL "+(side==1?"LONG":"SHORT")+" ticket="+IntegerToString((int)gTicket)+
       " px="+DoubleToString(px,gDigits)+" sl="+DoubleToString(sl,gDigits)+
       " brokerTP="+(tp>0.0?DoubleToString(tp,gDigits):"OFF")+
       " lots="+DoubleToString(lots,2)+(asPress?" PRESS_RUNNER":"")+
       "  EMERGENCY sl is ON the ticket");
   D13Book("ENTRY", (asPress?"PRESS":"FILL"), px, lots, 0.0);
   return true;
}

bool SendExit(const string why)
{
   if(!SelectOurs()){ gSide=0; ClearState(); return false; }
   double px=(gSide==1?SymbolInfoDouble(gSym,SYMBOL_BID):SymbolInfoDouble(gSym,SYMBOL_ASK));
   gTrade.SetExpertMagicNumber(InpMagicNumber);
   gTrade.SetDeviationInPoints(InpSlippagePoints);
   gTrade.SetTypeFilling(FillMode());
   if(!gTrade.PositionClose(gTicket))
   { Log("EXIT_FAIL "+why+" "+gTrade.ResultRetcodeDescription()); D13Event("EXIT_FAIL",why+" "+gTrade.ResultRetcodeDescription()); return false; }
   double pnl=(px-gEntryP)*gSide*(gLots*(double)InpContractSizeOz);
   gCashTrack+=pnl;
   Log("EXIT_FILL "+why+" px="+DoubleToString(px,gDigits)+" pnl="+DoubleToString(pnl,2));
   D13Book("EXIT", why, px, gLots, pnl);
   gTrades++; gTicket=0; gLots=0; gTp1Hit=false; gPressRunner=false;
   if(!gHasB){ gSide=0; gHadLivePos=false; ClearState(); }
   return true;
}

double BrokerStopGap()
{
   long stops=(long)SymbolInfoInteger(gSym,SYMBOL_TRADE_STOPS_LEVEL);
   long freeze=(long)SymbolInfoInteger(gSym,SYMBOL_TRADE_FREEZE_LEVEL);
   double gap=MathMax((double)MathMax(stops,freeze), 1.0)*gPoint;
   return gap;
}

double LegalStop(const int side, const double px, const double dist)
{
   // BUY SL < Bid-gap. SELL SL > Ask+gap. Never park SL on the quote.
   double bid=SymbolInfoDouble(gSym,SYMBOL_BID);
   double ask=SymbolInfoDouble(gSym,SYMBOL_ASK);
   double gap=BrokerStopGap();
   double want=NormalizeDouble(px-side*dist,gDigits);
   if(side==1)
     {
      double maxsl=bid-gap;
      if(want>maxsl) want=maxsl;
     }
   else
     {
      double minsl=ask+gap;
      if(want<minsl) want=minsl;
     }
   return NormalizeDouble(want,gDigits);
}

bool SlThroughMarket(const double sl)
{
   // BUY SL must sit below Bid; SELL SL must sit above Ask.
   // If the FILE trail line is already through the quote (VPS hole / retrace),
   // backtest would have closed TRAIL. Live must flatten, not PositionModify.
   double bid=SymbolInfoDouble(gSym,SYMBOL_BID);
   double ask=SymbolInfoDouble(gSym,SYMBOL_ASK);
   double gap=BrokerStopGap();
   if(gSide==1) return (sl >= bid - gap);
   return (sl <= ask + gap);
}

bool ModifySL(const double sl, const bool flattenIfThrough=true)
{
   if(!SelectOurs()) return false;
   double want=NormalizeDouble(sl,gDigits);
   double cur=PositionGetDouble(POSITION_SL);
   double tp=PositionGetDouble(POSITION_TP);
   if(SlThroughMarket(want))
   {
      if(!flattenIfThrough)
        {
         Log("TRAIL_SKIP_THROUGH press keep parked sl="+DoubleToString(cur,gDigits)+
             " want="+DoubleToString(want,gDigits));
         return false;
        }
      Log("TRAIL_THROUGH_MARKET sl="+DoubleToString(want,gDigits)+
          " bid="+DoubleToString(SymbolInfoDouble(gSym,SYMBOL_BID),gDigits)+
          " ask="+DoubleToString(SymbolInfoDouble(gSym,SYMBOL_ASK),gDigits)+
          "  — flatten (live-legal, not FILE ghost)");
      D13Event("TRAIL_THROUGH_MARKET", DoubleToString(want,gDigits));
      return SendExit("TRAIL");
   }
   if(MathAbs(cur-want)<gPoint) return true;
   if(!gTrade.PositionModify(gTicket, want, tp))
   {
      Log("MODIFY_FAIL "+gTrade.ResultRetcodeDescription()+
          " sl="+DoubleToString(want,gDigits));
      D13Event("MODIFY_FAIL", gTrade.ResultRetcodeDescription());
      if(SlThroughMarket(want) || gTrade.ResultRetcode()==TRADE_RETCODE_INVALID_STOPS)
         return SendExit("TRAIL");
      return false;
   }
   Log("STOP_MOVED "+DoubleToString(want,gDigits)+"  (on broker — survives VPS hole)");
   gTrailSL=want;
   D13Event("STOP_MOVED", DoubleToString(want,gDigits));
   SaveState();
   return true;
}

void ClearB()
{
   gTicketB=0; gEntryB=0; gTrailB=0; gLotsB=0; gPeakB=0; gValleyB=0;
   gSideB=0; gTp1BarB=0; gHasB=false; gHadB=false;
}

bool PressAdd(const MqlRates &bar)
{
   // KEEP ticket A. Lock original BE+$1 (M1). ADD ticket B 0.01 legal SL. No close+reopen 0.02.
   if(!SelectOurs()) return false;
   gTp1Hit=true; gTp1Bar=gBarIndex; gPressRunner=false;
   double be=gEntryP+gSide*beDist;
   ModifySL(be, false);
   gTrailSL=be;
   if(gSide==1) gRunnerPeak=bar.high; else gRunnerValley=bar.low;
   if(gHasB) { SaveState(); return true; }
   int side=gSide;
   ulong saveTk=gTicket;
   double saveEp=gEntryP, saveLots=gLots, saveTsl=gTrailSL, savePeak=gRunnerPeak, saveVal=gRunnerValley;
   datetime saveEt=gEntryTime;
   if(!InpAllowTrading)
     {
      Log("SHADOW PRESS-ADD B 0.01  A kept BE+1");
      D13Event("SHADOW_ADD","B 0.01");
      SaveState();
      return true;
     }
   double ask=SymbolInfoDouble(gSym,SYMBOL_ASK);
   double bid=SymbolInfoDouble(gSym,SYMBOL_BID);
   double px=(side==1?ask:bid);
   double slB=LegalStop(side,px,InpPressSL);
   gTrade.SetExpertMagicNumber(InpMagicNumber);
   gTrade.SetDeviationInPoints(InpSlippagePoints);
   gTrade.SetTypeFilling(FillMode());
   bool ok=(side==1?gTrade.Buy(InpMinLot,gSym,px,slB,0.0,"QF_D13B"):gTrade.Sell(InpMinLot,gSym,px,slB,0.0,"QF_D13B"));
   if(!ok)
     {
      Log("ADD_B_FAIL "+gTrade.ResultRetcodeDescription());
      D13Event("ADD_B_FAIL", gTrade.ResultRetcodeDescription());
      gTicket=saveTk; gEntryP=saveEp; gLots=saveLots; gTrailSL=saveTsl;
      gRunnerPeak=savePeak; gRunnerValley=saveVal; gEntryTime=saveEt; gSide=side;
      SaveState();
      return true; // A still running M1
     }
   gTicketB=gTrade.ResultOrder();
   if(gTicketB==0) gTicketB=gTrade.ResultDeal();
   gEntryB=px; gTrailB=slB; gLotsB=InpMinLot; gSideB=side;
   gPeakB=(side==1?bar.high:px); gValleyB=(side==-1?bar.low:px);
   gTp1BarB=gBarIndex; gHasB=true; gHadB=true;
   gTicket=saveTk; gEntryP=saveEp; gLots=saveLots; gTrailSL=saveTsl;
   gRunnerPeak=savePeak; gRunnerValley=saveVal; gEntryTime=saveEt; gSide=side;
   gTp1Hit=true; gPressRunner=false;
   Log("ADD_B ticket="+IntegerToString((int)gTicketB)+" px="+DoubleToString(px,gDigits)+
       " sl="+DoubleToString(slB,gDigits)+" A kept ticket="+IntegerToString((int)gTicket)+
       " A_sl="+DoubleToString(gTrailSL,gDigits));
   D13Book("ENTRY","ADD_B",px,InpMinLot,0.0);
   SaveState();
   return true;
}

bool HitTp1(const MqlRates &bar)
{
   if(!SelectOurs()) return false;
   if(InpMode==D13_DOUBLE)
      return PressAdd(bar);
   Log("TP1_BE  +"+DoubleToString(tpDist,0)+"  no 20% clip. SL to BE, full lot trails");
   D13Event("TP1_BE", DoubleToString(gLots,2));
   gTp1Hit=true; gTp1Bar=gBarIndex;
   double be=gEntryP+gSide*beDist;
   ModifySL(be);
   gTrailSL=be;
   if(gSide==1) gRunnerPeak=bar.high; else gRunnerValley=bar.low;
   SaveState();
   return true;
}

struct BarSig
{
   bool ht2prev, ht2bear, htNowBull, htNowBear, fok, canEnter, adxOK, chopOK, movOK;
   double adxPrev, chopPrev, moveRange;
};

BarSig PushBar(const MqlRates &bar)
{
   gBarIndex++;
   HtfFeed(gM30,bar.time,bar.open,bar.high,bar.low,bar.close,30);
   HtfFeed(gH1, bar.time,bar.open,bar.high,bar.low,bar.close,60);
   double tr=(!gHavePrev?bar.high-bar.low
                        :MathMax(bar.high-bar.low, MathMax(MathAbs(bar.high-gPrevClose), MathAbs(bar.low-gPrevClose))));
   WinPush(bar.high,bar.low,tr);
   double hma=WinSmaH(amplitude), lma=WinSmaL(amplitude);
   double hiW=WinHH(amplitude), loW=WinLL(amplitude);
   int tdirNow=0;
   if(gBarIndex>=amplitude)
   {
      if(gNextTrend==1)
      {
         double base=(gMaxLowOn?gMaxLow:bar.low);
         gMaxLow=MathMax(loW,base); gMaxLowOn=true;
         if(hma!=EMPTY_VALUE && hma<gMaxLow && gHavePrev && bar.close<gPrevLow)
         { tdirNow=1; gNextTrend=0; gMinHigh=bar.high; gMinHighOn=true; }
         else tdirNow=gTdir;
      }
      else
      {
         double base=(gMinHighOn?gMinHigh:bar.high);
         gMinHigh=MathMin(hiW,base); gMinHighOn=true;
         if(lma!=EMPTY_VALUE && lma>gMinHigh && gHavePrev && bar.close>gPrevHigh)
         { tdirNow=0; gNextTrend=1; gMaxLow=bar.low; gMaxLowOn=true; }
         else tdirNow=gTdir;
      }
   }
   BarSig s;
   s.ht2prev=(gBarIndex==0?false:(gTdir==0));
   s.ht2bear=(gBarIndex==0?false:(gTdir==1));
   s.htNowBull=(tdirNow==0);
   s.htNowBear=(tdirNow==1);
   gPrevTdir=gTdir; gTdir=tdirNow;

   double adxNow=EMPTY_VALUE;
   PushAdx(gBarIndex,bar.high,bar.low,bar.close,gPrevHigh,gPrevLow,gPrevClose,adxNow);
   s.adxPrev=gPrevAdx; gPrevAdx=adxNow;
   double atrSum=WinSumTR(14), hh=WinHH(14), ll=WinLL(14);
   double chopNow=EMPTY_VALUE;
   if(hh!=ll && atrSum>0) chopNow=100.0*MathLog(atrSum/(hh-ll))/MathLog(14.0);
   s.chopPrev=gPrevChop; gPrevChop=chopNow;
   s.moveRange=WinHH(movLB)-WinLL(movLB);
   s.adxOK =(s.adxPrev==EMPTY_VALUE || !MathIsValidNumber(s.adxPrev)) ? true  : (s.adxPrev>=minADX);
   s.chopOK=(s.chopPrev==EMPTY_VALUE || !MathIsValidNumber(s.chopPrev)) ? false : (s.chopPrev<chopTh);
   s.movOK =(s.moveRange>=movMin);
   s.fok=s.adxOK && s.chopOK && s.movOK;
   s.canEnter=(gBarIndex>=200) && ((gBarIndex-gLastEntry)>=cooldown);

   gPrevClose=bar.close; gPrevHigh=bar.high; gPrevLow=bar.low; gHavePrev=true;
   return s;
}

void Latch(const BarSig &s)
{
   if(s.ht2bear) gHadBuy=false;
   if(s.ht2prev) gHadSell=false;
}

bool ShadowOpen()
{
   return (!InpAllowTrading && gTicket==0 && gSide!=0);
}

bool CloseVirtual(const string why, const double px)
{
   if(gSide==0) return false;
   double pnl=(px-gEntryP)*gSide*(gLots*(double)InpContractSizeOz);
   gCashTrack+=pnl;
   if(pnl>0) gTrades++;
   Log("SHADOW_EXIT "+why+" px="+DoubleToString(px,gDigits)+
       " pnl="+DoubleToString(pnl,2)+"  tracked=$"+DoubleToString(gCashTrack,2)+
       "  "+(gSide==1?"LONG":"SHORT")+" from "+DoubleToString(gEntryP,gDigits));
   D13Book("SHADOW_EXIT", why, px, gLots, pnl);
   D13Event("SHADOW_EXIT", why+" "+DoubleToString(pnl,2));
   gTicket=0; gLots=0; gTp1Hit=false; gPressRunner=false;
   gSide=0; gHadLivePos=false;
   return true;
}

void ShadowManage(const MqlRates &bar)
{
   if(!ShadowOpen()) return;
   if(!gTp1Hit)
     {
      bool hitSL=(gSide==1? bar.low<=gEntryP-slDist : bar.high>=gEntryP+slDist);
      bool hitTP=(gSide==1? bar.high>=gEntryP+tpDist : bar.low<=gEntryP-tpDist);
      if(hitSL)
        {
         CloseVirtual("SL", gEntryP-gSide*slDist);
         return;
        }
      if(hitTP)
        {
         gTp1Hit=true; gTp1Bar=gBarIndex;
         gTrailSL=gEntryP+gSide*beDist;
         if(gSide==1) gRunnerPeak=bar.high; else gRunnerValley=bar.low;
         Log("SHADOW_TP1  SL to BE+$"+DoubleToString(beDist,0)+"  tsl="+DoubleToString(gTrailSL,gDigits));
         D13Event("SHADOW_TP1", DoubleToString(gTrailSL,gDigits));
         return;
        }
      return;
     }
   if(gSide==1) gRunnerPeak=MathMax(gRunnerPeak, bar.high);
   else         gRunnerValley=MathMin(gRunnerValley, bar.low);
   double bid=bar.close;
   double ask=bar.close+MathMax(SymbolInfoDouble(gSym,SYMBOL_ASK)-SymbolInfoDouble(gSym,SYMBOL_BID), 0.42);
   double gap=0.01;
   double want=gTrailSL;
   if(gSide==1)
     {
      double adv=gRunnerPeak-gEntryP;
      int steps=(adv>=trailAdv?(int)MathFloor((adv-trailAdv)/trailAdv)+1:0);
      want=MathMax(gTrailSL, gEntryP+beDist+steps*trailSize);
      want=MathMin(want, gRunnerPeak-minDist);
      double maxsl=bid-gap;
      if(want>maxsl) want=maxsl;
      if(want<gTrailSL) want=gTrailSL;
     }
   else
     {
      double dec=gEntryP-gRunnerValley;
      int steps=(dec>=trailAdv?(int)MathFloor((dec-trailAdv)/trailAdv)+1:0);
      want=MathMin(gTrailSL, gEntryP-beDist-steps*trailSize);
      want=MathMax(want, gRunnerValley+minDist);
      double minsl=ask+gap;
      if(want<minsl) want=minsl;
      if(gTrailSL>0.0 && want>gTrailSL) want=gTrailSL;
     }
   want=NormalizeDouble(want,gDigits);
   if(want!=gTrailSL)
     {
      gTrailSL=want;
      Log("SHADOW_TRAIL sl="+DoubleToString(gTrailSL,gDigits));
     }
   if(gSide==1 && bar.low<=gTrailSL) CloseVirtual("TRAIL", gTrailSL);
   else if(gSide==-1 && bar.high>=gTrailSL) CloseVirtual("TRAIL", gTrailSL);
}

void ManageTrail(const MqlRates &bar)
{
   if(!SelectOurs()){ gSide=0; return; }
   if(!gTp1Hit)
   {
      bool hitSL=(gSide==1? bar.low<=gEntryP-slDist : bar.high>=gEntryP+slDist);
      bool hitTP=(gSide==1? bar.high>=gEntryP+tpDist : bar.low<=gEntryP-tpDist);
      if(hitSL){ if(!SelectOurs()){
         double px=(gSide==1?SymbolInfoDouble(gSym,SYMBOL_BID):SymbolInfoDouble(gSym,SYMBOL_ASK));
         double pnl=(px-gEntryP)*gSide*(gLots*(double)InpContractSizeOz);
         gCashTrack+=pnl; D13Book("EXIT","SL_BROKER",px,gLots,pnl);
         gSide=0; gTp1Hit=false; ClearState(); gHadLivePos=false; Log("EMERGENCY SL_BROKER"); } return; }
      if(hitTP) HitTp1(bar);
      return;
   }
   int needDelay=(gPressRunner?InpPressDelay:delayBars);
   int bs=gBarIndex-gTp1Bar;
   if(gSide==1) gRunnerPeak=MathMax(gRunnerPeak,bar.high);
   else         gRunnerValley=MathMin(gRunnerValley,bar.low);
   // v1.621: M1 intra-walk is legal from TP1 (those 7 bars included). Not shadow.
   // Old freeze only if IntraBarTrail=false. Press runner still uses InpPressDelay.
   if(gPressRunner)
     {
      if(bs>=needDelay) ApplyTrailLegal();
     }
   else if(InpIntraBarTrail || bs>=delayBars)
      ApplyTrailLegal();
   WalkB();
   if(gSide==1)
     {
      if(bar.low<=gTrailSL){ if(!SelectOurs()){
         double px=SymbolInfoDouble(gSym,SYMBOL_BID);
         double pnl=(px-gEntryP)*gSide*(gLots*(double)InpContractSizeOz);
         gCashTrack+=pnl; D13Book("EXIT","TRAIL_BROKER",px,gLots,pnl);
         gSide=0; gTp1Hit=false; ClearState(); gHadLivePos=false; Log("EMERGENCY TRAIL_BROKER"); } }
     }
   else
     {
      if(bar.high>=gTrailSL){ if(!SelectOurs()){
         double px=SymbolInfoDouble(gSym,SYMBOL_ASK);
         double pnl=(px-gEntryP)*gSide*(gLots*(double)InpContractSizeOz);
         gCashTrack+=pnl; D13Book("EXIT","TRAIL_BROKER",px,gLots,pnl);
         gSide=0; gTp1Hit=false; ClearState(); gHadLivePos=false; Log("EMERGENCY TRAIL_BROKER"); } }
     }
}

void ApplyTrailLegal()
{
   // After delay: move broker SL in accord with shadow trail, clamped to Bid/Ask.
   // Never jump through the quote (that was FILE flatten / invalid stops).
   if(!SelectOurs()) return;
   double bid=SymbolInfoDouble(gSym,SYMBOL_BID);
   double ask=SymbolInfoDouble(gSym,SYMBOL_ASK);
   double gap=BrokerStopGap();
   double want;
   if(gSide==1)
     {
      double adv=gRunnerPeak-gEntryP;
      int steps=(adv>=trailAdv?(int)MathFloor((adv-trailAdv)/trailAdv)+1:0);
      want=MathMax(gTrailSL, gEntryP+beDist+steps*trailSize);
      want=MathMin(want, gRunnerPeak-minDist);
      double maxsl=bid-gap;
      if(want>maxsl) want=maxsl;           // in accord: as far as Bid allows
      if(want<gTrailSL) want=gTrailSL;     // ratchet only
     }
   else
     {
      double dec=gEntryP-gRunnerValley;
      int steps=(dec>=trailAdv?(int)MathFloor((dec-trailAdv)/trailAdv)+1:0);
      want=MathMin(gTrailSL, gEntryP-beDist-steps*trailSize);
      want=MathMax(want, gRunnerValley+minDist);
      double minsl=ask+gap;
      if(want<minsl) want=minsl;
      if(gTrailSL>0.0 && want>gTrailSL) want=gTrailSL;
     }
   want=NormalizeDouble(want,gDigits);
   if(MathAbs(want-gTrailSL)<gPoint) return;
   ModifySL(want, false);
}

void OnNewBar()
{
   MqlRates r[]; ArraySetAsSeries(r,false);
   int n=CopyRates(gSym,PERIOD_CURRENT,0,InpLookbackBars,r);
   if(n<3) return;

   if(!gWarmed)
   {
      for(int i=0;i<n-1;i++)
      {
         BarSig w=PushBar(r[i]);
         bool wantL=w.ht2prev && !gHadBuy  && (!noReverse || w.htNowBull);
         bool wantS=w.ht2bear && !gHadSell && (!noReverse || w.htNowBear);
         if(w.canEnter && w.fok && SignalAlive())
         {
            if(wantL) gHadBuy=true;
            else if(wantS) gHadSell=true;
            Latch(w);
         }
      }
      gWarmed=true;
      Log("warm bars="+IntegerToString(n-1)+
          " first="+TimeToString(r[0].time,TIME_DATE|TIME_MINUTES)+
          " lastClosed="+TimeToString(r[n-2].time,TIME_DATE|TIME_MINUTES));
      if(SelectOurs())
      {
         AdoptLiveTicket();
         ManageTrail(r[n-2]);
      }
      return;
   }

   MqlRates bar=r[n-2];
   BarSig s=PushBar(bar);
   WatchBrokerFlat();

   if(SelectOurs() && !InpAllowTrading && InpFlattenOnDisable)
   { Log("EMERGENCY flatten-on-disable"); SendExit("KILL_SWITCH"); return; }

   bool wantLong =s.ht2prev && !gHadBuy  && (!noReverse || s.htNowBull);
   bool wantShort=s.ht2bear && !gHadSell && (!noReverse || s.htNowBear);

   bool inSeat=(SelectOurs() || ShadowOpen());
   if(inSeat)
   {
      if(!gTp1Hit)
      {
         if(bar.high>gRunHH) gRunHH=bar.high;
         if(bar.low<gRunLL)  gRunLL=bar.low;
         double uPts=(bar.close-gEntryP)*gSide;
         bool usdOk=useBleedUsd && (uPts<=-bleedUsd);
         bool yldReady=(gBarIndex>=200) && s.fok && ((gSide==1 && wantShort) || (gSide==-1 && wantLong));
         bool yld=usdOk && yldReady;
         bool dead=useDeadExit && ((gBarIndex-gLastEntry+1)>=DeadBars()) && ((gRunHH-gRunLL)<deadRange);
         if(yld)
         {
            gYldN++;
            bool ok=(ShadowOpen()?CloseVirtual("YLD", bar.close):SendExit("YLD"));
            if(ok)
            {
               Latch(s);
               if(wantLong && SignalAlive()) SendEntry(1, bar.high, bar.low);
               else if(wantShort && SignalAlive()) SendEntry(-1, bar.high, bar.low);
               Latch(s);
            }
            return;
         }
         if(dead)
         {
            gDeadN++;
            bool ok=(ShadowOpen()?CloseVirtual("DEAD", bar.close):SendExit("DEAD"));
            if(ok)
            {
               Latch(s);
               if(s.canEnter && s.fok && SignalAlive())
               {
                  if(wantLong) SendEntry(1, bar.high, bar.low);
                  else if(wantShort) SendEntry(-1, bar.high, bar.low);
               }
               Latch(s);
            }
            return;
         }
      }
      if(ShadowOpen()) ShadowManage(bar);
      else ManageTrail(bar);
      if(SelectOurs() || ShadowOpen()){ if(SelectOurs()) SaveState(); return; }
      ClearState(); gHadLivePos=false;
      return;
   }

   gSide=0; gTp1Hit=false;
   if(s.canEnter && s.fok && SignalAlive())
   {
      if(wantLong) SendEntry(1, bar.high, bar.low);
      else if(wantShort) SendEntry(-1, bar.high, bar.low);
      Latch(s);
   }
   else
      Latch(s);
}

void KillApplyTrip()
{
   double hole=InpKillPct/100.0;
   if(hole<0.0) hole=0.0;
   if(hole>0.99) hole=0.99;
   if(gKillCeiling<=0.0) gKillCeiling=gKillInit;
   gKillFloor=gKillCeiling*(1.0-hole);
   gKillTripEq=gKillFloor;
}

void KillPersist()
{
   GlobalVariableSet(GV_KILL_INIT, gKillInit);
   GlobalVariableSet(GV_KILL_EQ, gKillEqLatch);
   GlobalVariableSet(GV_KILL_CEIL, gKillCeiling);
   GlobalVariableSet(GV_KILL_STEP, (double)gKillSteps);
}

void KillLatch()
{
   if(!InpKillSwitch)
     {
      gKillInit=0; gKillFloor=0; gKillEqLatch=0; gKillTripEq=0; gKillCeiling=0; gKillSteps=0;
      return;
     }
   gKillInit=(InpKillInitial>0.0?InpKillInitial:1000.0);
   if(GlobalVariableCheck(GV_KILL_EQ) && GlobalVariableGet(GV_KILL_EQ)>0.0)
      gKillEqLatch=GlobalVariableGet(GV_KILL_EQ);
   else
     {
      gKillEqLatch=AccountInfoDouble(ACCOUNT_EQUITY);
      if(gKillEqLatch<1.0) gKillEqLatch=AccountInfoDouble(ACCOUNT_BALANCE);
     }
   if(GlobalVariableCheck(GV_KILL_CEIL) && GlobalVariableGet(GV_KILL_CEIL)>=gKillInit)
      gKillCeiling=GlobalVariableGet(GV_KILL_CEIL);
   else
      gKillCeiling=gKillInit;
   if(GlobalVariableCheck(GV_KILL_STEP) && GlobalVariableGet(GV_KILL_STEP)>=0.0)
      gKillSteps=(int)MathRound(GlobalVariableGet(GV_KILL_STEP));
   else
      gKillSteps=0;
   KillApplyTrip();
   KillPersist();
}

void KillRatchet(const double broker_eq)
{
   if(!InpKillSwitch) return;
   if(gKillCeiling<=0.0) KillLatch();
   if(InpKillGrowthPct<=0.0){ KillApplyTrip(); return; }
   double g=InpKillGrowthPct/100.0;
   int guard=0;
   bool stepped=false;
   while(gKillCeiling*(1.0+g)<=broker_eq+1e-9 && guard<200)
     {
      gKillCeiling*=(1.0+g);
      gKillSteps++;
      guard++;
      stepped=true;
     }
   KillApplyTrip();
   if(stepped)
     {
      KillPersist();
      Log("KILL_RATCHET steps="+IntegerToString(gKillSteps)+
          " ceiling $"+DoubleToString(gKillCeiling,2)+
          " floor $"+DoubleToString(gKillFloor,2)+
          " equity $"+DoubleToString(broker_eq,2)+
          " tripEq $"+DoubleToString(gKillTripEq,2));
      D13Event("KILL_RATCHET", DoubleToString(gKillCeiling,2));
     }
}

void KillFlattenAll()
{
   gTrade.SetDeviationInPoints(InpSlippagePoints);
   gTrade.SetTypeFilling(FillMode());
   for(int pass=0; pass<8; pass++)
     {
      int n=PositionsTotal();
      if(n<=0) break;
      for(int i=n-1; i>=0; i--)
        {
         ulong tk=PositionGetTicket(i);
         if(tk==0) continue;
         if(!PositionSelectByTicket(tk)) continue;
         gTrade.SetExpertMagicNumber((ulong)PositionGetInteger(POSITION_MAGIC));
         if(!gTrade.PositionClose(tk))
            Log("KILL_CLOSE_FAIL tk="+IntegerToString((int)tk)+" "+gTrade.ResultRetcodeDescription());
        }
     }
   gTicket=0; gLots=0; gSide=0; gTp1Hit=false; gHadLivePos=false;
   ClearB();
   ClearState();
}

bool KillCheck()
{
   if(!InpKillSwitch) return false;
   if(gKillTripEq<=0.0) KillLatch();
   bool tripped=(GlobalVariableCheck(GV_KILL_TRIP) && GlobalVariableGet(GV_KILL_TRIP)>=0.5);
   double eq=AccountInfoDouble(ACCOUNT_EQUITY);
   KillRatchet(eq);
   if(!tripped && eq<=gKillTripEq)
     {
      tripped=true;
      GlobalVariableSet(GV_KILL_TRIP, 1.0);
      Log("DD_KILL 10/20 ceiling $"+DoubleToString(gKillCeiling,2)+
          " floor $"+DoubleToString(gKillFloor,2)+
          " steps="+IntegerToString(gKillSteps)+
          "  brokerEq="+DoubleToString(eq,2)+
          "  tripAt="+DoubleToString(gKillTripEq,2)+
          "  flatten ALL + ExpertRemove");
      D13Event("DD_KILL", DoubleToString(eq,2));
     }
   if(!tripped) return false;
   KillFlattenAll();
   Comment("DASH-13 KILLED  10/20  equity $"+DoubleToString(eq,2)+
           "  ceiling $"+DoubleToString(gKillCeiling,2)+
           "  floor $"+DoubleToString(gKillFloor,2)+
           "\nDelete GlobalVariable QF_KILL_TRIPPED to re-arm. Advisors off.");
   ExpertRemove();
   return true;
}

void UpdateComment()
{
   string acc=(AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_DEMO?"DEMO":
              (AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_REAL?"REAL":"CONTEST"));
   string mode=(InpAllowTrading?"TRADES_ENABLED":"TRADES_DISABLED (shadow)");
   string sd=(SelectOurs()?(gSide==1?"LONG":"SHORT"):"FLAT");
   double eq=AccountInfoDouble(ACCOUNT_EQUITY);
   string s=StringFormat(
      "DASH-13 YOFF 24/24  v1.630  %s  mode=%s\n"
      "%s  magic=%d  (not A2 260816)\n"
      "SL=%.0f TP1=%.0f  no-clip  $18=%s  DEAD %s %.0fh/%.0f\n"
      "oz=%.2f lots=%.2f  BrokerEq=$%.2f\n"
      "KILL 10/20  origin $%.0f  ceil $%.0f floor $%.0f  steps=%d  trip $%.2f\n"
      "closed=%d  shadow=%d  YLD=%d  DEAD=%d\n"
      "Side=%s",
      acc, (InpMode==D13_DOUBLE?"2 DOUBLE":"1 SINGLE"),
      mode, (int)InpMagicNumber,
      slDist,tpDist,(useBleedUsd?"ON":"OFF"),
      (useDeadExit?"ON":"OFF"),deadHours,deadRange,
      InpQtyOz,LotsWanted(gSide==0?1:gSide),eq,
      gKillInit,gKillCeiling,gKillFloor,gKillSteps,gKillTripEq,
      gTrades,gShadowN,gYldN,gDeadN,sd);
   if(SelectOurs())
      s+=StringFormat("  entry=%.2f  sl=%.2f  tp1=%s  ticket=%d\nEMERGENCY last SL is on broker",
                      gEntryP, PositionGetDouble(POSITION_SL),
                      (gTp1Hit?"yes":"no"), (int)gTicket);
   else if(ShadowOpen())
     {
      double u=(SymbolInfoDouble(gSym,SYMBOL_BID)-gEntryP)*gSide;
      s+=StringFormat("\nSHADOW OPEN %s  entry=%.2f sl=%.2f tp1=%s  float~$%.2f  tracked=$%.2f",
                      (gSide==1?"LONG":"SHORT"), gEntryP, gTrailSL,
                      (gTp1Hit?"yes":"no"), u*(gLots*(double)InpContractSizeOz), gCashTrack);
     }
   else
      s+="\nSHADOW flat  signals="+IntegerToString(gShadowN)+"  closed="+IntegerToString(gTrades)+
         "  tracked=$"+DoubleToString(gCashTrack,2);
   Comment(s);
}

int OnInit()
{
   gSym=_Symbol;
   gDigits=(int)SymbolInfoInteger(gSym,SYMBOL_DIGITS);
   gPoint=SymbolInfoDouble(gSym,SYMBOL_POINT);
   gTrade.SetExpertMagicNumber(InpMagicNumber);
   gTrade.SetDeviationInPoints(InpSlippagePoints);
   gWarmed=false; gBarIndex=-1; gHadBuy=false; gHadSell=false;
   HtfInit(gM30); HtfInit(gH1); gCashTrack=1000.0;
   gTdir=0; gNextTrend=0; gMaxLowOn=false; gMinHighOn=false;
   gAdxOn=false; gDxN=0; gPrevAdx=EMPTY_VALUE; gPrevChop=EMPTY_VALUE;
   gHavePrev=false; gWinN=0; gLastBar=0; gSide=0; gTp1Hit=false;
   gYldN=0; gDeadN=0; gShadowN=0; gTrades=0; gBrokerFlatN=0; gHadLivePos=false;
   string acc=(AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_DEMO?"DEMO":
              (AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_REAL?"REAL":"CONTEST"));
   string mode=(InpAllowTrading?"TRADES_ENABLED":"TRADES_DISABLED");
   Print("=========================================================");
   KillLatch();
   if(InpKillSwitch) KillRatchet(AccountInfoDouble(ACCOUNT_EQUITY));
   Print("QF_DASH13_YOFF_2424 v1.630  yield OFF  SL24/TP24  dead 2h/20  LIVE SHADOW — no D13 orders");
   Print("  M1: TP1 → BE+$1 then LEGAL intra-bar trail ON TICK (walks the 7 bars, clamp to Bid-gap)");
   Print("  M2: Press-Add KEEP A 0.01 + ADD B 0.01 legal SL",DoubleToString(InpPressSL,1)," delay",InpPressDelay);
   Print("  intraBarTrail=",(InpIntraBarTrail?"ON":"OFF"),"  UseBoth=",(InpUseBoth?"ON":"OFF"));
   Print("  NOT close+reopen 0.02. B comment=QF_D13B  A comment=QF_D13F");
   Print("  account=",acc,"  orders=",mode,"  magic=",IntegerToString((int)InpMagicNumber));
   Print("  *** If account=REAL and orders=TRADES_ENABLED you are on real money — HALT. ***");
   Print("  SL=",DoubleToString(slDist,0)," TP1=",DoubleToString(tpDist,0)," delay=",delayBars,
         " oz=",DoubleToString(InpQtyOz,2)," maxLot=",DoubleToString(InpMaxLotSize,2),
         " pressLots=",DoubleToString(InpPressLots,2),
         " pressSL=",DoubleToString(InpPressSL,1)," pressDelay=",InpPressDelay);
   Print("  NEW: yld-cd=OFF  dead+entry filter  HT=OFF");
   Print("  yield=$",DoubleToString(bleedUsd,0),"  dead=",(useDeadExit?"ON":"OFF")," ",
         DoubleToString(deadHours,1),"h/",DoubleToString(deadRange,1),
         "  noRev=",(noReverse?"ON":"OFF"));
   Print("  UseBoth=",(InpUseBoth?"ON":"OFF")," compound=",(InpCompound?"ON":"OFF")," quarter=",(InpQuarter?"ON":"OFF"));
   Print("  news=OFF  (not A2, magic != 260816)");
   Print("  EMERGENCY flattenOnDisable=",(InpFlattenOnDisable?"YES":"NO"),
         "  catastrophePts=",DoubleToString(InpCatastrophePts,0),
         "  (0=no broker TP, do not set 36)");
   Print("  KILL 10/20  origin $",DoubleToString(gKillInit,0),
         "  +",DoubleToString(InpKillGrowthPct,0),"% / hole ",DoubleToString(InpKillPct,0),"%",
         "  ceiling $",DoubleToString(gKillCeiling,0),"  floor $",DoubleToString(gKillFloor,0),
         "  steps=",IntegerToString(gKillSteps),
         "  latch $",DoubleToString(gKillEqLatch,2),
         "  trip if broker equity <= $",DoubleToString(gKillTripEq,2),
         "  (ladder from origin 1000 up to ACCOUNT equity — 20% of last step, shared with A2)");
   if(InpKillSwitch && GlobalVariableCheck(GV_KILL_TRIP) && GlobalVariableGet(GV_KILL_TRIP)>=0.5)
      Print("  *** KILL ALREADY TRIPPED. Delete GlobalVariable QF_KILL_TRIPPED to re-arm. ***");
   if(!InpKillSwitch)
      Print("  Kill switch OFF — trip flag ignored, EA will not ExpertRemove");
   Print("  reports: MQL5/Files/QF_DASH13_F/Ledger.csv + Events.csv (append, survives restart)");
   Print("=========================================================");
   D13Event("INIT", acc+" "+mode);
   AdoptLiveTicket();
   if(InpKillSwitch && GlobalVariableCheck(GV_KILL_TRIP) && GlobalVariableGet(GV_KILL_TRIP)>=0.5)
     {
      Print("QF_DASH13_DEMO INIT abort — kill already tripped");
      ExpertRemove();
     }
   return INIT_SUCCEEDED;
}

void WalkB()
{
   if(!gHasB || gTicketB==0) return;
   if(!PositionSelectByTicket(gTicketB)) { ClearB(); return; }
   MqlRates r0[1];
   if(CopyRates(gSym,PERIOD_CURRENT,0,1,r0)!=1) return;
   if(gSideB==1) gPeakB=MathMax(gPeakB, r0[0].high);
   else          gValleyB=MathMin(gValleyB, r0[0].low);
   int bs=gBarIndex-gTp1BarB;
   if(bs<InpPressDelay) return;
   ulong save=gTicket;
   int saveSide=gSide;
   double saveEp=gEntryP, saveTsl=gTrailSL, savePeak=gRunnerPeak, saveVal=gRunnerValley;
   gTicket=gTicketB; gSide=gSideB; gEntryP=gEntryB; gTrailSL=gTrailB;
   gRunnerPeak=gPeakB; gRunnerValley=gValleyB;
   ApplyTrailLegal();
   gTrailB=gTrailSL; gPeakB=gRunnerPeak; gValleyB=gRunnerValley;
   gTicket=save; gSide=saveSide; gEntryP=saveEp; gTrailSL=saveTsl;
   gRunnerPeak=savePeak; gRunnerValley=saveVal;
}

void IntraBarTrail()
{
   if(!InpIntraBarTrail) return;
   MqlRates r0[1];
   if(CopyRates(gSym,PERIOD_CURRENT,0,1,r0)!=1) return;
   if(gTp1Hit && gTicket>0 && PositionSelectByTicket(gTicket))
     {
      if(gSide==1) gRunnerPeak=MathMax(gRunnerPeak, r0[0].high);
      else         gRunnerValley=MathMin(gRunnerValley, r0[0].low);
      ApplyTrailLegal(); // v1.621: walk during the 7 bars. Legal clamp, ratchet only.
     }
   WalkB();
}

void OnTick()
{
   if(KillCheck()) return;
   WatchBrokerFlat();
   datetime cur=iTime(gSym,PERIOD_CURRENT,0);
   if(cur!=0 && cur!=gLastBar)
   {
      gLastBar=cur;
      OnNewBar();
   }
   IntraBarTrail();
   UpdateComment();
}

void OnDeinit(const int reason)
{
   if(SelectOurs()) SaveState();
   Comment("");
   D13Event("DEINIT", "reason="+IntegerToString(reason));
   Print("QF_DASH13_DEMO DEINIT reason=",reason,"  state saved=",(gTicket>0?"yes":"flat"));
}
