// QuantForge Triple SR V1.2.2 -- STRATEGY TESTER / VISUAL read-only EA.
// NO ORDER, DEAL, POSITION, OR BALANCE API CALLS EXISTS IN THIS FILE.
#property strict
#property version   "1.225"
#property description "QuantForge V1.2.2 read-only Strategy-Tester parity EA. No orders sent."

input string InpSymbol="";
input ENUM_TIMEFRAMES InpTimeframe=PERIOD_M5;
input int    InpLookbackBars=5000;
input int    InpServerUtcOffsetHours=3;
input double InpVirtualLots=0.01;
input double InpStopDistance=16.0;
input double InpActivationDistance=16.0;
input double InpRunnerLock=1.0;
input int    InpTrailDelayBars=5;
input double InpTrailTrigger=3.0;
input double InpTrailStep=4.0;
input int    InpMaxHoldBars=72;
input double InpAdverseSlippagePrice=0.03;
input double InpMockSpreadPrice=0.35;
input double InpRoundTurnCommissionPerLot=10.0;
input double InpStartingEquity=1000.0;
input bool   InpDrawObjects=true;
input bool   InpWriteLedger=true;
input string InpCsvFile="QF_Triple_SR_V1_2_2_TesterLedger.csv";
input string InpSummaryFile="QF_Triple_SR_V1_2_2_TesterSummary.txt";

input int    InpTiaLength=52;
input int    InpFastHalfTrend=2;
input int    InpSlowHalfTrend=4;
input int    InpMovementLength=10;
input double InpMovementMinimum=20.0;
input int    InpAtrLength=14;
input double InpMaxTiaExtensionAtr=1.5;

string gSym; datetime gLastBar=0;
bool gPos=false,gRunner=false,gClosedThisBar=false;
int gSide=0,gBars=0,gActBars=0;
double gEntry=0,gStop=0,gExtreme=0,gSwap=0,gPEak=0,gDD=0,gEq=0,gWinPnl=0,gLossPnl=0;
datetime gEntryTime=0,gLastSwap=0;
int gTrades=0,gWins=0,gLosses=0,gRollovers=0,gTies=0,gTimeExits=0,gStops=0;
int gCsv=INVALID_HANDLE;

void VLog(string name,datetime t,string side,double price,string note)
{
   datetime utc=t-InpServerUtcOffsetHours*3600;
   PrintFormat("QF_TESTER event=%s srv=%s utc=%s side=%s px=%.2f %s",name,TimeToString(t,TIME_DATE|TIME_MINUTES),TimeToString(utc,TIME_DATE|TIME_MINUTES),side,price,note);
}
void WriteCsvLine(string ev,datetime st,string sd,double px,string note)
{
   if(!InpWriteLedger||gCsv==INVALID_HANDLE) return;
   datetime ut=st-InpServerUtcOffsetHours*3600;
   FileWrite(gCsv,ev,TimeToString(st,TIME_DATE|TIME_MINUTES),TimeToString(ut,TIME_DATE|TIME_MINUTES),sd,px,gEntry,gStop,gBars,(gRunner?"true":"false"),note);
   FileFlush(gCsv);
}
double HH(const MqlRates &r[],int i,int l){int a=MathMax(0,i-l+1);double x=r[a].high;for(int k=a+1;k<=i;k++)if(r[k].high>x)x=r[k].high;return x;}
double LL(const MqlRates &r[],int i,int l){int a=MathMax(0,i-l+1);double x=r[a].low;for(int k=a+1;k<=i;k++)if(r[k].low<x)x=r[k].low;return x;}
double SMAH(const MqlRates &r[],int i,int l){if(i<l-1)return EMPTY_VALUE;double x=0;for(int k=i-l+1;k<=i;k++)x+=r[k].high;return x/l;}
double SMAL(const MqlRates &r[],int i,int l){if(i<l-1)return EMPTY_VALUE;double x=0;for(int k=i-l+1;k<=i;k++)x+=r[k].low;return x/l;}
void HT(const MqlRates &r[],int n,int a,int &d[]){ArrayResize(d,n);d[0]=0;int nx=0;double ml=r[0].low,mh=r[0].high;for(int i=1;i<n;i++){double hi=HH(r,i,a),lo=LL(r,i,a),h=SMAH(r,i,a),l=SMAL(r,i,a);if(nx==1){ml=MathMax(ml,lo);if(h!=EMPTY_VALUE&&h<ml&&r[i].close<r[i-1].low){d[i]=1;nx=0;mh=r[i].high;}else d[i]=d[i-1];}else{mh=MathMin(mh,hi);if(l!=EMPTY_VALUE&&l>mh&&r[i].close>r[i-1].high){d[i]=0;nx=1;ml=r[i].low;}else d[i]=d[i-1];}}}
void SwapAccrue(datetime from,datetime to){if(!gPos||to<=from)return;datetime d=StringToTime(TimeToString(from,TIME_DATE));for(d+=86400;d<=to;d+=86400){MqlDateTime s;TimeToStruct(d,s);int m=(s.day_of_week==3?3:1);double pts=(gSide==1?-89.136:3.45);gSwap+=pts*InpVirtualLots*m;}}

void DrawEntryMark(datetime t,double p,int side)
{
   if(!InpDrawObjects) return;
   string n="QF_E_"+IntegerToString(t);
   color c=(side==1?clrLime:clrRed);
   int code=(side==1?233:234);
   if(ObjectFind(0,n)<0) ObjectCreate(0,n,OBJ_ARROW,0,t,p);
   ObjectSetInteger(0,n,OBJPROP_ARROWCODE,code);
   ObjectSetInteger(0,n,OBJPROP_COLOR,c);
}
void DrawExitMark(datetime t,double p,string why)
{
   if(!InpDrawObjects) return;
   string n="QF_X_"+IntegerToString(t);
   if(ObjectFind(0,n)<0) ObjectCreate(0,n,OBJ_ARROW,0,t,p);
   ObjectSetInteger(0,n,OBJPROP_ARROWCODE,251);
   ObjectSetInteger(0,n,OBJPROP_COLOR,clrYellow);
}
void DrawStopLine(datetime t,double p)
{
   if(!InpDrawObjects) return;
   string n="QF_STOP";
   datetime t2=t+PeriodSeconds(InpTimeframe)*72;
   if(ObjectFind(0,n)<0) ObjectCreate(0,n,OBJ_TREND,0,t,p,t2,p);
   else {ObjectSetInteger(0,n,OBJPROP_TIME,0,t);ObjectSetDouble(0,n,OBJPROP_PRICE,0,p);ObjectSetInteger(0,n,OBJPROP_TIME,1,t2);ObjectSetDouble(0,n,OBJPROP_PRICE,1,p);}
   ObjectSetInteger(0,n,OBJPROP_COLOR,clrOrange);
   ObjectSetInteger(0,n,OBJPROP_STYLE,STYLE_DASH);
   ObjectSetInteger(0,n,OBJPROP_RAY_RIGHT,false);
   ObjectSetInteger(0,n,OBJPROP_WIDTH,1);
}

void ExitV(datetime t,double px,string why)
{
   double pnl=(px-gEntry)*gSide*InpVirtualLots*100.0 - InpRoundTurnCommissionPerLot*InpVirtualLots + gSwap;
   gEq+=pnl; gTrades++;
   if(pnl>0){gWins++;gWinPnl+=pnl;} else {gLosses++;gLossPnl-=pnl;}
   if(why=="ROLLOVER_FLAT") gRollovers++;
   else if(why=="STOP_TIE") gTies++;
   else if(why=="TIME") gTimeExits++;
   else gStops++;
   if(gEq>gPEak)gPEak=gEq; else {double dd=gPEak-gEq; if(dd>gDD)gDD=dd;}
   string sd=(gSide==1?"LONG":"SHORT");
   VLog("EXIT_"+why,t,sd,px,"pnl="+DoubleToString(pnl,2)+" eq="+DoubleToString(gEq,2));
   WriteCsvLine("VIRTUAL_EXIT_"+why,t,sd,px,"pnl="+DoubleToString(pnl,2));
   if(InpDrawObjects) DrawExitMark(t,px,why);
   gPos=false;gRunner=false;gSide=0;gBars=0;gActBars=0;gSwap=0;gLastSwap=0;gClosedThisBar=true;
}
void ProcessBar(const MqlRates &b)
{
   if(!gPos)return;gBars++;
   bool stopHit=(gSide==1?b.low<=gStop:b.high>=gStop);
   bool actHit=(!gRunner&&(gSide==1?b.high>=gEntry+InpActivationDistance:b.low<=gEntry-InpActivationDistance));
   if(stopHit){ExitV(b.time,gStop-gSide*InpAdverseSlippagePrice,(actHit?"STOP_TIE":"STOP"));return;}
   if(!gRunner&&actHit){gRunner=true;gActBars=0;gExtreme=(gSide==1?b.high:b.low);gStop=gEntry+gSide*InpRunnerLock;VLog("RUNNER_ACTIVATED",b.time,(gSide==1?"LONG":"SHORT"),gStop,"");WriteCsvLine("RUNNER_ACTIVATED",b.time,(gSide==1?"LONG":"SHORT"),gStop,"");if(InpDrawObjects)DrawStopLine(b.time,gStop);}
   else if(gRunner){gActBars++;gExtreme=(gSide==1?MathMax(gExtreme,b.high):MathMin(gExtreme,b.low));if(gActBars>=InpTrailDelayBars){double prog=(gExtreme-gEntry)*gSide;int steps=(prog>=InpTrailTrigger?(int)MathFloor(prog/InpTrailTrigger):0);double cand=gEntry+gSide*(InpRunnerLock+steps*InpTrailStep);double oldStop=gStop;gStop=(gSide==1?MathMax(gStop,MathMin(cand,gExtreme-_Point)):MathMin(gStop,MathMax(cand,gExtreme+_Point)));if(gStop!=oldStop){WriteCsvLine("TRAIL_UPDATE",b.time,(gSide==1?"LONG":"SHORT"),gStop,"");if(InpDrawObjects)DrawStopLine(b.time,gStop);}}}
   if(gPos&&gBars>=InpMaxHoldBars)ExitV(b.time,b.close-gSide*InpAdverseSlippagePrice,"TIME");
}
void OnNewBar()
{
   MqlRates r[];ArraySetAsSeries(r,false);
   int n=CopyRates(gSym,InpTimeframe,0,InpLookbackBars,r);if(n<250)return;
   gClosedThisBar=false;
   if(gPos){SwapAccrue(gLastSwap,r[n-1].time);gLastSwap=r[n-1].time;}
   MqlDateTime nt;TimeToStruct(r[n-1].time,nt);
   if(gPos&&nt.hour==23&&nt.min==55){double px=r[n-1].open-gSide*(InpMockSpreadPrice/2.0+InpAdverseSlippagePrice);ExitV(r[n-1].time,px,"ROLLOVER_FLAT");}
   else ProcessBar(r[n-2]);
   double ho[],hc[],hh[],hl[],tio[],tc[],th[],tl[],at[];
   ArrayResize(ho,n);ArrayResize(hc,n);ArrayResize(hh,n);ArrayResize(hl,n);ArrayResize(tio,n);ArrayResize(tc,n);ArrayResize(th,n);ArrayResize(tl,n);ArrayResize(at,n);
   double ae=2.0/(InpTiaLength+1.0),aa=1.0/InpAtrLength;
   for(int i=0;i<n;i++){hc[i]=(r[i].open+r[i].high+r[i].low+r[i].close)/4.0;ho[i]=(i==0?(r[i].open+r[i].close)/2.0:(ho[i-1]+hc[i-1])/2.0);hh[i]=MathMax(r[i].high,MathMax(ho[i],hc[i]));hl[i]=MathMin(r[i].low,MathMin(ho[i],hc[i]));tio[i]=(i==0?ho[i]:tio[i-1]+ae*(ho[i]-tio[i-1]));tc[i]=(i==0?hc[i]:tc[i-1]+ae*(hc[i]-tc[i-1]));th[i]=(i==0?hh[i]:th[i-1]+ae*(hh[i]-th[i-1]));tl[i]=(i==0?hl[i]:tl[i-1]+ae*(hl[i]-tl[i-1]));double tr=(i==0?r[i].high-r[i].low:MathMax(r[i].high-r[i].low,MathMax(MathAbs(r[i].high-r[i-1].close),MathAbs(r[i].low-r[i-1].close))));at[i]=(i==0?tr:at[i-1]+aa*(tr-at[i-1]));}
   int f[],s[];HT(r,n,InpFastHalfTrend,f);HT(r,n,InpSlowHalfTrend,s);
   bool lf=false,sf=false;int sig=0;double ext=EMPTY_VALUE;
   for(int i=200;i<n;i++){int b=i-1;if(f[b]!=0||s[b]!=0)lf=false;if(f[b]!=1||s[b]!=1)sf=false;double mv=HH(r,b,InpMovementLength)-LL(r,b,InpMovementLength),blo=MathMin(r[b].open,r[b].close),bhi=MathMax(r[b].open,r[b].close),le=(blo-th[b])/at[b],se=(tl[b]-bhi)/at[b];bool lq=f[b]==0&&s[b]==0&&tc[b]>tio[b]&&blo>tc[b]&&blo>th[b]&&mv>InpMovementMinimum&&le<=InpMaxTiaExtensionAtr;bool sq=f[b]==1&&s[b]==1&&tc[b]<=tio[b]&&bhi<tc[b]&&bhi<tl[b]&&mv>InpMovementMinimum&&se<=InpMaxTiaExtensionAtr;if(lq&&!lf){if(i==n-1){sig=1;ext=le;}lf=true;}else if(sq&&!sf){if(i==n-1){sig=-1;ext=se;}sf=true;}}
   if(sig==0)return;
   if(nt.hour==23&&nt.min==55){VLog("SIG_BLOCKED_ROLLOVER",r[n-1].time,(sig==1?"LONG":"SHORT"),0,"");WriteCsvLine("SIGNAL_BLOCKED_ROLLOVER",r[n-1].time,(sig==1?"LONG":"SHORT"),0,"");return;}
   if(gPos){VLog("SIG_REJECT_ACTIVE",r[n-1].time,(sig==1?"LONG":"SHORT"),0,"");WriteCsvLine("SIGNAL_REJECT_ACTIVE",r[n-1].time,(sig==1?"LONG":"SHORT"),0,"");return;}
   if(gClosedThisBar){VLog("SIG_REJECT_SAME_BAR",r[n-1].time,(sig==1?"LONG":"SHORT"),0,"");WriteCsvLine("SIGNAL_REJECT_EXIT_SAME_BAR",r[n-1].time,(sig==1?"LONG":"SHORT"),0,"");return;}
   gPos=true;gSide=sig;
   gEntry=r[n-1].open+sig*(InpMockSpreadPrice/2.0+InpAdverseSlippagePrice);
   gStop=gEntry-sig*InpStopDistance;gExtreme=gEntry;gBars=0;gRunner=false;gSwap=0;gLastSwap=r[n-1].time;gEntryTime=r[n-1].time;
   VLog("VIRTUAL_ENTRY",r[n-1].time,(sig==1?"LONG":"SHORT"),gEntry,"ext="+DoubleToString(ext,6));
   WriteCsvLine("VIRTUAL_ENTRY",r[n-1].time,(sig==1?"LONG":"SHORT"),gEntry,"extension="+DoubleToString(ext,6));
   if(InpDrawObjects){DrawEntryMark(r[n-1].time,gEntry,sig);DrawStopLine(r[n-1].time,gStop);}
}
void UpdateComment()
{
   double pf=(gLossPnl>0?gWinPnl/gLossPnl:(gWinPnl>0?99.0:0.0));
   double wr=(gTrades>0?100.0*gWins/gTrades:0.0);
   string sd="FLAT"; if(gSide==1)sd="LONG"; else if(gSide==-1)sd="SHORT";
   string mode=(MQLInfoInteger(MQL_TESTER)?"TESTER":"LIVE");
   string s=StringFormat("QF V1.2.2 VIRTUAL %s (read-only, no orders)\nEquity=$%.2f (start=$%.0f)  DD=$%.2f\nTrades=%d  WR=%.1f%%  PF=%.2f\nstop=%d stop_tie=%d roll=%d time=%d\nNow=%s  Side=%s",mode,gEq+InpStartingEquity,InpStartingEquity,gDD,gTrades,wr,pf,gStops,gTies,gRollovers,gTimeExits,TimeToString(TimeCurrent(),TIME_DATE|TIME_MINUTES),sd);
   if(gPos)s+=StringFormat("\nEntry=%.2f Stop=%.2f Bars=%d Runner=%s",gEntry,gStop,gBars,(gRunner?"on":"off"));
   Comment(s);
}
int OnInit()
{
   gSym=(InpSymbol==""?_Symbol:InpSymbol);
   if(!SymbolSelect(gSym,true)){Print("QF_TESTER INIT_ERROR symbol");return INIT_FAILED;}
   if(InpTimeframe!=PERIOD_M5){Print("QF_TESTER INIT_ERROR M5 only");return INIT_PARAMETERS_INCORRECT;}
   gEq=0;gPEak=0;gDD=0;gTrades=0;gWins=0;gLosses=0;gWinPnl=0;gLossPnl=0;gRollovers=0;gTies=0;gTimeExits=0;gStops=0;gPos=false;gRunner=false;
   if(InpDrawObjects)ObjectsDeleteAll(0);
   if(InpWriteLedger){FileDelete(InpCsvFile);gCsv=FileOpen(InpCsvFile,FILE_WRITE|FILE_CSV|FILE_ANSI,',');if(gCsv!=INVALID_HANDLE)FileWrite(gCsv,"event","server_time","utc_time","side","virtual_price","entry","stop","bars","runner","note");}
   string mode=(MQLInfoInteger(MQL_TESTER)?"TESTER":"LIVE");
   Print("QF_TESTER INIT read-only; no orders; symbol="+gSym+" mode="+mode);
   return INIT_SUCCEEDED;
}
void OnTick()
{
   datetime now=iTime(gSym,InpTimeframe,0);
   if(now!=0&&now!=gLastBar){gLastBar=now;OnNewBar();}
   UpdateComment();
}
double OnTester()
{
   double pf=(gLossPnl>0?gWinPnl/gLossPnl:(gWinPnl>0?99.0:0.0));
   PrintFormat("QF_TESTER SUMMARY trades=%d wins=%d losses=%d WR=%.2f%% PF=%.3f PnL=%.2f DD=%.2f stops=%d stop_tie=%d rollover=%d time=%d",
      gTrades,gWins,gLosses,(gTrades>0?100.0*gWins/gTrades:0.0),pf,gEq,gDD,gStops,gTies,gRollovers,gTimeExits);
   if(gCsv!=INVALID_HANDLE){FileWrite(gCsv,"SUMMARY","","","",gEq,0,gDD,gTrades,"false","WR="+DoubleToString((gTrades>0?100.0*gWins/gTrades:0.0),2)+" PF="+DoubleToString(pf,3));FileClose(gCsv);gCsv=INVALID_HANDLE;}
   int sh=FileOpen(InpSummaryFile,FILE_WRITE|FILE_CSV|FILE_ANSI,'\n');
   if(sh!=INVALID_HANDLE)
   {
      FileWrite(sh,"QuantForge V1.2.2 Strategy Tester Read-Only Summary");
      FileWrite(sh,"mode="+(MQLInfoInteger(MQL_TESTER)?"TESTER":"LIVE"));
      FileWrite(sh,"symbol="+gSym);FileWrite(sh,"timeframe=M5");
      FileWrite(sh,"spread_mock="+DoubleToString(InpMockSpreadPrice,2));
      FileWrite(sh,"slippage="+DoubleToString(InpAdverseSlippagePrice,2));
      FileWrite(sh,"commission_RT_per_lot="+DoubleToString(InpRoundTurnCommissionPerLot,2));
      FileWrite(sh,"lots="+DoubleToString(InpVirtualLots,2));
      FileWrite(sh,"starting_equity="+DoubleToString(InpStartingEquity,2));
      FileWrite(sh,"trades="+IntegerToString(gTrades));
      FileWrite(sh,"wins="+IntegerToString(gWins));
      FileWrite(sh,"losses="+IntegerToString(gLosses));
      FileWrite(sh,"win_rate_pct="+DoubleToString((gTrades>0?100.0*gWins/gTrades:0.0),2));
      FileWrite(sh,"profit_factor="+DoubleToString(pf,3));
      FileWrite(sh,"net_pnl="+DoubleToString(gEq,2));
      FileWrite(sh,"max_dd="+DoubleToString(gDD,2));
      FileWrite(sh,"exit_stop="+IntegerToString(gStops));
      FileWrite(sh,"exit_stop_tie="+IntegerToString(gTies));
      FileWrite(sh,"exit_rollover="+IntegerToString(gRollovers));
      FileWrite(sh,"exit_time="+IntegerToString(gTimeExits));
      FileClose(sh);
      Print("QF_TESTER wrote summary file "+InpSummaryFile);
   }
   Comment("");
   if(InpDrawObjects)ObjectsDeleteAll(0);
   return gEq;
}
void OnDeinit(const int reason)
{
   if(gCsv!=INVALID_HANDLE){FileClose(gCsv);gCsv=INVALID_HANDLE;}
   Comment("");
   if(InpDrawObjects)ObjectsDeleteAll(0);
   Print("QF_TESTER DEINIT reason="+IntegerToString(reason));
}
