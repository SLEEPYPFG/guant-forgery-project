// QuantForge Triple SR V1.2 date-range broker-feed backfill audit.
// READ-ONLY MQL5 SCRIPT. It does not send/modify/close any order or position.
// It rebuilds the Triple candidate stream from stored XAUUSD_o M5 broker rates.
#property strict
#property version "1.201"
#property script_show_inputs

input string InpSymbol="XAUUSD_o";
input ENUM_TIMEFRAMES InpTimeframe=PERIOD_M5;
input datetime InpFromServer=D'2026.06.01 04:00'; // UTC+3 server time
input datetime InpToServer=D'2026.07.21 17:00';   // UTC+3 server time
input int InpServerUtcOffsetHours=3;
input string InpCsvFile="QF_Triple_SR_V1_2_DateRangeBackfill.csv";
input int InpPrintLastCandidates=12;

input int InpTiaLength=52;
input int InpFastHalfTrend=2;
input int InpSlowHalfTrend=4;
input int InpMovementLength=10;
input double InpMovementMinimum=20.0;
input int InpAtrLength=14;
input double InpMaxTiaExtensionAtr=1.5;

struct CandidateRow
{
   datetime entry_server;
   datetime decision_server;
   int side;
   double extension;
   double body;
   double movement;
   string action;
};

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
   if(i<len-1) return EMPTY_VALUE; double sum=0.0;
   for(int k=i-len+1;k<=i;k++) sum+=r[k].high;
   return sum/len;
}
double SMALow(const MqlRates &r[],const int i,const int len)
{
   if(i<len-1) return EMPTY_VALUE; double sum=0.0;
   for(int k=i-len+1;k<=i;k++) sum+=r[k].low;
   return sum/len;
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

void OnStart()
{
   if(InpTimeframe!=PERIOD_M5){Print("QF_TRIPLE_BACKFILL ERROR: M5 only");return;}
   string symbol=(InpSymbol=="" ? _Symbol : InpSymbol);
   if(!SymbolSelect(symbol,true)){Print("QF_TRIPLE_BACKFILL ERROR: SymbolSelect");return;}
   MqlRates r[]; ArraySetAsSeries(r,false);
   int n=CopyRates(symbol,InpTimeframe,InpFromServer,InpToServer,r);
   if(n<250){Print("QF_TRIPLE_BACKFILL ERROR: insufficient date-range bars="+IntegerToString(n));return;}

   double haO[],haC[],haH[],haL[],tiaO[],tiaC[],tiaH[],tiaL[],atr[];
   ArrayResize(haO,n);ArrayResize(haC,n);ArrayResize(haH,n);ArrayResize(haL,n);
   ArrayResize(tiaO,n);ArrayResize(tiaC,n);ArrayResize(tiaH,n);ArrayResize(tiaL,n);ArrayResize(atr,n);
   double aTia=2.0/(InpTiaLength+1.0),aAtr=1.0/InpAtrLength;
   for(int i=0;i<n;i++)
   {
      haC[i]=(r[i].open+r[i].high+r[i].low+r[i].close)/4.0;
      haO[i]=(i==0 ? (r[i].open+r[i].close)/2.0 : (haO[i-1]+haC[i-1])/2.0);
      haH[i]=MathMax(r[i].high,MathMax(haO[i],haC[i]));
      haL[i]=MathMin(r[i].low,MathMin(haO[i],haC[i]));
      tiaO[i]=(i==0 ? haO[i] : tiaO[i-1]+aTia*(haO[i]-tiaO[i-1]));
      tiaC[i]=(i==0 ? haC[i] : tiaC[i-1]+aTia*(haC[i]-tiaC[i-1]));
      tiaH[i]=(i==0 ? haH[i] : tiaH[i-1]+aTia*(haH[i]-tiaH[i-1]));
      tiaL[i]=(i==0 ? haL[i] : tiaL[i-1]+aTia*(haL[i]-tiaL[i-1]));
      double tr=(i==0 ? r[i].high-r[i].low : MathMax(r[i].high-r[i].low,MathMax(MathAbs(r[i].high-r[i-1].close),MathAbs(r[i].low-r[i-1].close))));
      atr[i]=(i==0 ? tr : atr[i-1]+aAtr*(tr-atr[i-1]));
   }

   int dFast[],dSlow[]; BuildHalfTrend(r,n,InpFastHalfTrend,dFast); BuildHalfTrend(r,n,InpSlowHalfTrend,dSlow);
   CandidateRow rows[]; int count=0,blocked=0; bool longFired=false,shortFired=false;
   // i is the entry-eligible bar; b=i-1 is the fully closed decision bar.
   for(int i=200;i<n;i++)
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
      int side=0;double ext=EMPTY_VALUE;
      if(longQ && !longFired){side=1;ext=longExt;longFired=true;}
      else if(shortQ && !shortFired){side=-1;ext=shortExt;shortFired=true;}
      if(side!=0)
      {
         MqlDateTime entryTime;TimeToStruct(r[i].time,entryTime);
         CandidateRow row;row.entry_server=r[i].time;row.decision_server=r[b].time;row.side=side;row.extension=ext;row.body=MathAbs(r[b].close-r[b].open)/atr[b];row.movement=movement/atr[b];
         // V1.2 does not permit an entry eligible exactly at server 23:55.
         row.action=(entryTime.hour==23 && entryTime.min==55 ? "ROLLOVER_ENTRY_BLOCKED" : "ENTRY_CANDIDATE");
         if(row.action=="ROLLOVER_ENTRY_BLOCKED") blocked++;
         ArrayResize(rows,count+1);rows[count]=row;count++;
      }
   }

   FileDelete(InpCsvFile);
   int h=FileOpen(InpCsvFile,FILE_WRITE|FILE_CSV|FILE_ANSI,',');
   if(h==INVALID_HANDLE){Print("QF_TRIPLE_BACKFILL ERROR: CSV open="+IntegerToString(GetLastError()));return;}
   FileWrite(h,"candidate","signal_id","symbol","timeframe","action","direction","decision_server_open","decision_utc_open","entry_eligible_server_open","entry_eligible_utc_open","tia_extension_atr","body_atr","movement_atr","source");
   for(int q=0;q<count;q++)
   {
      datetime du=rows[q].decision_server-InpServerUtcOffsetHours*3600,eu=rows[q].entry_server-InpServerUtcOffsetHours*3600;
      FileWrite(h,"TRIPLE_SR_V1_2",q+1,symbol,"M5",rows[q].action,(rows[q].side==1?"LONG":"SHORT"),TimeToString(rows[q].decision_server,TIME_DATE|TIME_MINUTES),TimeToString(du,TIME_DATE|TIME_MINUTES),TimeToString(rows[q].entry_server,TIME_DATE|TIME_MINUTES),TimeToString(eu,TIME_DATE|TIME_MINUTES),rows[q].extension,rows[q].body,rows[q].movement,"LiteFinance MT5 stored history");
   }
   FileClose(h);
   PrintFormat("QF_TRIPLE_BACKFILL BEGIN symbol=%s bars=%d server_from=%s server_to=%s",symbol,n,TimeToString(InpFromServer,TIME_DATE|TIME_MINUTES),TimeToString(InpToServer,TIME_DATE|TIME_MINUTES));
   int from=MathMax(0,count-InpPrintLastCandidates);
   for(int q=from;q<count;q++)
   {
      datetime utc=rows[q].entry_server-InpServerUtcOffsetHours*3600;
      PrintFormat("QF_TRIPLE_BACKFILL event=%s server=%s utc=%s side=%s extension=%.8f",rows[q].action,TimeToString(rows[q].entry_server,TIME_DATE|TIME_MINUTES),TimeToString(utc,TIME_DATE|TIME_MINUTES),(rows[q].side==1?"LONG":"SHORT"),rows[q].extension);
   }
   PrintFormat("QF_TRIPLE_BACKFILL END candidates=%d rollover_blocked=%d csv=%s (read-only; no orders sent)",count,blocked,InpCsvFile);
}
