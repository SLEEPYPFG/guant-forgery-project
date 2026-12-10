// QuantForge Triple SR V1.2 -- SIGNAL-ONLY / READ-ONLY audit EA.
// It never calls OrderSend, CTrade, PositionOpen, PositionClose or modifies orders.
// It evaluates only when a new XAUUSD_o M5 bar opens, using the prior closed bar.
// Purpose: produce broker-feed signal/rollover audit logs before any demo executor.
#property strict
#property version   "1.200"
#property description "QuantForge signal-only audit. No orders are sent."

input string InpSymbol="XAUUSD_o";
input ENUM_TIMEFRAMES InpTimeframe=PERIOD_M5;
input int InpLookbackBars=1200;
input int InpServerUtcOffsetHours=3;
input bool InpWriteCsv=true;
input string InpCsvFile="QF_Triple_SR_V1_2_SignalAudit.csv";

input int InpTiaLength=52;
input int InpFastHalfTrend=2;
input int InpSlowHalfTrend=4;
input int InpMovementLength=10;
input double InpMovementMinimum=20.0;
input int InpAtrLength=14;
input double InpMaxTiaExtensionAtr=1.5;

string gSymbol="";
datetime gLastBarOpen=0;

void LogLine(const string event_name,const datetime server_time,const string side,const double extension,const string note)
{
   datetime utc_time=server_time-InpServerUtcOffsetHours*3600;
   string msg=StringFormat("QF_TRIPLE_AUDIT event=%s server=%s utc=%s side=%s extension=%.8f %s",event_name,
      TimeToString(server_time,TIME_DATE|TIME_MINUTES),TimeToString(utc_time,TIME_DATE|TIME_MINUTES),side,extension,note);
   Print(msg);
   if(!InpWriteCsv) return;
   int h=FileOpen(InpCsvFile,FILE_READ|FILE_WRITE|FILE_CSV|FILE_ANSI,',');
   if(h==INVALID_HANDLE){ Print("QF_TRIPLE_AUDIT CSV_OPEN_ERROR="+IntegerToString(GetLastError())); return; }
   if(FileSize(h)==0)
      FileWrite(h,"event","symbol","server_bar_open","utc_bar_open","timeframe","side","extension_atr","note");
   FileSeek(h,0,SEEK_END);
   FileWrite(h,event_name,gSymbol,TimeToString(server_time,TIME_DATE|TIME_MINUTES),TimeToString(utc_time,TIME_DATE|TIME_MINUTES),"M5",side,extension,note);
   FileClose(h);
}

double HighestHigh(const MqlRates &r[],const int i,const int len)
{
   int from=MathMax(0,i-len+1); double value=r[from].high;
   for(int k=from+1;k<=i;k++) if(r[k].high>value) value=r[k].high;
   return value;
}
double LowestLow(const MqlRates &r[],const int i,const int len)
{
   int from=MathMax(0,i-len+1); double value=r[from].low;
   for(int k=from+1;k<=i;k++) if(r[k].low<value) value=r[k].low;
   return value;
}
double SMAHigh(const MqlRates &r[],const int i,const int len)
{
   if(i<len-1) return EMPTY_VALUE; double total=0.0;
   for(int k=i-len+1;k<=i;k++) total+=r[k].high;
   return total/len;
}
double SMALow(const MqlRates &r[],const int i,const int len)
{
   if(i<len-1) return EMPTY_VALUE; double total=0.0;
   for(int k=i-len+1;k<=i;k++) total+=r[k].low;
   return total/len;
}
void BuildHalfTrend(const MqlRates &r[],const int n,const int amp,int &dir[])
{
   ArrayResize(dir,n); dir[0]=0;
   int nextTrend=0; double maxLow=r[0].low,minHigh=r[0].high;
   for(int i=1;i<n;i++)
   {
      double hi=HighestHigh(r,i,amp),lo=LowestLow(r,i,amp),hma=SMAHigh(r,i,amp),lma=SMALow(r,i,amp);
      if(nextTrend==1)
      {
         maxLow=MathMax(lo,maxLow);
         if(hma!=EMPTY_VALUE && hma<maxLow && r[i].close<r[i-1].low)
         { dir[i]=1; nextTrend=0; minHigh=r[i].high; }
         else dir[i]=dir[i-1];
      }
      else
      {
         minHigh=MathMin(hi,minHigh);
         if(lma!=EMPTY_VALUE && lma>minHigh && r[i].close>r[i-1].high)
         { dir[i]=0; nextTrend=1; maxLow=r[i].low; }
         else dir[i]=dir[i-1];
      }
   }
}

void EvaluateClosedBar()
{
   MqlRates r[]; ArraySetAsSeries(r,false);
   int n=CopyRates(gSymbol,InpTimeframe,0,InpLookbackBars,r);
   if(n<250){ Print("QF_TRIPLE_AUDIT WAITING_FOR_HISTORY bars="+IntegerToString(n)); return; }
   // With ArraySetAsSeries(false), r[0] is oldest and r[n-1] is current/open bar.
   int current=n-1, j=n-2;
   double haO[],haC[],haH[],haL[],tiaO[],tiaC[],tiaH[],tiaL[],atr[];
   ArrayResize(haO,n);ArrayResize(haC,n);ArrayResize(haH,n);ArrayResize(haL,n);
   ArrayResize(tiaO,n);ArrayResize(tiaC,n);ArrayResize(tiaH,n);ArrayResize(tiaL,n);ArrayResize(atr,n);
   double alphaTia=2.0/(InpTiaLength+1.0),alphaAtr=1.0/InpAtrLength;
   for(int i=0;i<n;i++)
   {
      haC[i]=(r[i].open+r[i].high+r[i].low+r[i].close)/4.0;
      haO[i]=(i==0 ? (r[i].open+r[i].close)/2.0 : (haO[i-1]+haC[i-1])/2.0);
      haH[i]=MathMax(r[i].high,MathMax(haO[i],haC[i]));
      haL[i]=MathMin(r[i].low,MathMin(haO[i],haC[i]));
      tiaO[i]=(i==0 ? haO[i] : tiaO[i-1]+alphaTia*(haO[i]-tiaO[i-1]));
      tiaC[i]=(i==0 ? haC[i] : tiaC[i-1]+alphaTia*(haC[i]-tiaC[i-1]));
      tiaH[i]=(i==0 ? haH[i] : tiaH[i-1]+alphaTia*(haH[i]-tiaH[i-1]));
      tiaL[i]=(i==0 ? haL[i] : tiaL[i-1]+alphaTia*(haL[i]-tiaL[i-1]));
      double tr=(i==0 ? r[i].high-r[i].low : MathMax(r[i].high-r[i].low,MathMax(MathAbs(r[i].high-r[i-1].close),MathAbs(r[i].low-r[i-1].close))));
      atr[i]=(i==0 ? tr : atr[i-1]+alphaAtr*(tr-atr[i-1]));
   }
   int dFast[],dSlow[]; BuildHalfTrend(r,n,InpFastHalfTrend,dFast); BuildHalfTrend(r,n,InpSlowHalfTrend,dSlow);
   bool longFired=false,shortFired=false; int candidate=0; double candidateExt=EMPTY_VALUE;
   // Rebuild the exact Python state gate. i is entry-eligible bar; j=i-1 is decision bar.
   for(int i=200;i<=current;i++)
   {
      int b=i-1;
      if(dFast[b]!=0 || dSlow[b]!=0) longFired=false;
      if(dFast[b]!=1 || dSlow[b]!=1) shortFired=false;
      double movement=HighestHigh(r,b,InpMovementLength)-LowestLow(r,b,InpMovementLength);
      double bodyLo=MathMin(r[b].open,r[b].close),bodyHi=MathMax(r[b].open,r[b].close);
      bool bull=tiaC[b]>tiaO[b];
      double longExt=(bodyLo-tiaH[b])/atr[b],shortExt=(tiaL[b]-bodyHi)/atr[b];
      bool longQ=dFast[b]==0 && dSlow[b]==0 && bull && bodyLo>tiaC[b] && bodyLo>tiaH[b] && movement>InpMovementMinimum && longExt<=InpMaxTiaExtensionAtr;
      bool shortQ=dFast[b]==1 && dSlow[b]==1 && !bull && bodyHi<tiaC[b] && bodyHi<tiaL[b] && movement>InpMovementMinimum && shortExt<=InpMaxTiaExtensionAtr;
      if(longQ && !longFired){ if(i==current){candidate=1;candidateExt=longExt;} longFired=true; }
      else if(shortQ && !shortFired){ if(i==current){candidate=-1;candidateExt=shortExt;} shortFired=true; }
   }
   // Server 23:55 is 20:55 UTC. A future executor closes live positions at this bar open.
   MqlDateTime current_time_struct;
   TimeToStruct(r[current].time,current_time_struct);
   if(current_time_struct.hour==23 && current_time_struct.min==55)
      LogLine("ROLLOVER_FLAT_BOUNDARY",r[current].time,"FLAT",EMPTY_VALUE,"server_23:55 / utc_20:55; signal-only EA sends no close");
   if(candidate==1) LogLine("ENTRY_CANDIDATE",r[current].time,"LONG",candidateExt,"prior closed M5; one-entry-per-aligned-state");
   if(candidate==-1) LogLine("ENTRY_CANDIDATE",r[current].time,"SHORT",candidateExt,"prior closed M5; one-entry-per-aligned-state");
}

int OnInit()
{
   gSymbol=(InpSymbol=="" ? _Symbol : InpSymbol);
   if(!SymbolSelect(gSymbol,true)){ Print("QF_TRIPLE_AUDIT INIT_ERROR symbol="+gSymbol); return INIT_FAILED; }
   if(InpTimeframe!=PERIOD_M5){ Print("QF_TRIPLE_AUDIT INIT_ERROR M5 only"); return INIT_PARAMETERS_INCORRECT; }
   Print("QF_TRIPLE_AUDIT INIT signal-only; no orders can be sent; symbol="+gSymbol);
   return INIT_SUCCEEDED;
}
void OnTick()
{
   datetime now=iTime(gSymbol,InpTimeframe,0);
   if(now==0 || now==gLastBarOpen) return;
   gLastBarOpen=now;
   EvaluateClosedBar();
}
void OnDeinit(const int reason){ Print("QF_TRIPLE_AUDIT DEINIT reason="+IntegerToString(reason)); }
