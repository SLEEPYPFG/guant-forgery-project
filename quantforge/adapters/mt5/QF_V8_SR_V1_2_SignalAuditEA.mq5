// QuantForge V8 SR V1.2 -- SIGNAL-ONLY / READ-ONLY audit EA.
// No trade API is used. It evaluates completed XAUUSD_o M5 bars only.
#property strict
#property version   "1.200"
#property description "QuantForge V8 signal-only audit. No orders are sent."

input string InpSymbol="XAUUSD_o";
input ENUM_TIMEFRAMES InpTimeframe=PERIOD_M5;
input int InpLookbackBars=1200;
input int InpServerUtcOffsetHours=3;
input bool InpWriteCsv=true;
input string InpCsvFile="QF_V8_SR_V1_2_SignalAudit.csv";
input int InpHalfTrendAmplitude=2;
input int InpLength=14;
input int InpMovementLength=15;
input double InpEmaExtensionAtr=1.0;
input bool InpUseClockBlackout=true;

string gSymbol="";
datetime gLastBarOpen=0;

void LogLine(const string event_name,const datetime server_time,const string side,const double score,const double extension,const string note)
{
   datetime utc_time=server_time-InpServerUtcOffsetHours*3600;
   PrintFormat("QF_V8_AUDIT event=%s server=%s utc=%s side=%s score=%.0f extension=%.8f %s",event_name,
      TimeToString(server_time,TIME_DATE|TIME_MINUTES),TimeToString(utc_time,TIME_DATE|TIME_MINUTES),side,score,extension,note);
   if(!InpWriteCsv) return;
   int h=FileOpen(InpCsvFile,FILE_READ|FILE_WRITE|FILE_CSV|FILE_ANSI,',');
   if(h==INVALID_HANDLE){ Print("QF_V8_AUDIT CSV_OPEN_ERROR="+IntegerToString(GetLastError())); return; }
   if(FileSize(h)==0) FileWrite(h,"event","symbol","server_bar_open","utc_bar_open","timeframe","side","quality_score","ema_extension_atr","note");
   FileSeek(h,0,SEEK_END);
   FileWrite(h,event_name,gSymbol,TimeToString(server_time,TIME_DATE|TIME_MINUTES),TimeToString(utc_time,TIME_DATE|TIME_MINUTES),"M5",side,score,extension,note);
   FileClose(h);
}
double HH(const MqlRates &r[],const int i,const int len){int a=MathMax(0,i-len+1);double x=r[a].high;for(int k=a+1;k<=i;k++)if(r[k].high>x)x=r[k].high;return x;}
double LL(const MqlRates &r[],const int i,const int len){int a=MathMax(0,i-len+1);double x=r[a].low;for(int k=a+1;k<=i;k++)if(r[k].low<x)x=r[k].low;return x;}
double SMAH(const MqlRates &r[],const int i,const int len){if(i<len-1)return EMPTY_VALUE;double s=0;for(int k=i-len+1;k<=i;k++)s+=r[k].high;return s/len;}
double SMAL(const MqlRates &r[],const int i,const int len){if(i<len-1)return EMPTY_VALUE;double s=0;for(int k=i-len+1;k<=i;k++)s+=r[k].low;return s/len;}
void BuildHalfTrend(const MqlRates &r[],const int n,const int amp,int &dir[])
{
   ArrayResize(dir,n);dir[0]=0;int nextTrend=0;double maxLow=r[0].low,minHigh=r[0].high;
   for(int i=1;i<n;i++)
   {
      double hi=HH(r,i,amp),lo=LL(r,i,amp),hma=SMAH(r,i,amp),lma=SMAL(r,i,amp);
      if(nextTrend==1){maxLow=MathMax(lo,maxLow);if(hma!=EMPTY_VALUE&&hma<maxLow&&r[i].close<r[i-1].low){dir[i]=1;nextTrend=0;minHigh=r[i].high;}else dir[i]=dir[i-1];}
      else{minHigh=MathMin(hi,minHigh);if(lma!=EMPTY_VALUE&&lma>minHigh&&r[i].close>r[i-1].high){dir[i]=0;nextTrend=1;maxLow=r[i].low;}else dir[i]=dir[i-1];}
   }
}
void EvaluateClosedBar()
{
   MqlRates r[];ArraySetAsSeries(r,false);int n=CopyRates(gSymbol,InpTimeframe,0,InpLookbackBars,r);
   if(n<250){Print("QF_V8_AUDIT WAITING_FOR_HISTORY bars="+IntegerToString(n));return;}
   int current=n-1;
   double atr[],plus[],minus[],adx[],ema[];ArrayResize(atr,n);ArrayResize(plus,n);ArrayResize(minus,n);ArrayResize(adx,n);ArrayResize(ema,n);
   double alpha=1.0/InpLength,alphaEma=2.0/21.0,dx[];ArrayResize(dx,n);
   for(int i=0;i<n;i++)
   {
      double tr=(i==0?r[i].high-r[i].low:MathMax(r[i].high-r[i].low,MathMax(MathAbs(r[i].high-r[i-1].close),MathAbs(r[i].low-r[i-1].close))));
      double up=(i==0?0:r[i].high-r[i-1].high),down=(i==0?0:r[i-1].low-r[i].low);
      double p=(up>down&&up>0?up:0),m=(down>up&&down>0?down:0);
      atr[i]=(i==0?tr:atr[i-1]+alpha*(tr-atr[i-1]));plus[i]=(i==0?p:plus[i-1]+alpha*(p-plus[i-1]));minus[i]=(i==0?m:minus[i-1]+alpha*(m-minus[i-1]));
      double dip=(atr[i]>0?100*plus[i]/atr[i]:0),dim=(atr[i]>0?100*minus[i]/atr[i]:0);double denom=dip+dim;dx[i]=(denom>0?100*MathAbs(dip-dim)/denom:0);
      adx[i]=(i==0?dx[i]:adx[i-1]+alpha*(dx[i]-adx[i-1]));ema[i]=(i==0?r[i].close:ema[i-1]+alphaEma*(r[i].close-ema[i-1]));
   }
   int dir[];BuildHalfTrend(r,n,InpHalfTrendAmplitude,dir);
   bool longFired=false,shortFired=false;int candidate=0;double candidateScore=0,candidateExt=EMPTY_VALUE;
   for(int i=200;i<=current;i++)
   {
      int b=i-1;if(dir[b]==1)longFired=false;if(dir[b]==0)shortFired=false;
      double trSum=0;for(int k=b-InpLength+1;k<=b;k++){double tr=MathMax(r[k].high-r[k].low,MathMax(MathAbs(r[k].high-r[k-1].close),MathAbs(r[k].low-r[k-1].close)));trSum+=tr;}
      double range=HH(r,b,InpLength)-LL(r,b,InpLength);double chop=(range>0?100*MathLog10(trSum/range)/MathLog10(InpLength):100);
      double move=(HH(r,b,InpMovementLength)-LL(r,b,InpMovementLength))/atr[b],body=MathAbs(r[b].close-r[b].open)/atr[b],ext=MathAbs(r[b].close-ema[b])/atr[b];
      double score=(adx[b]>=15?1:0)+(adx[b]>=25?1:0)+(chop<60?1:0)+(move>=1?1:0)+(body>=.25?1:0);
      MqlDateTime st;TimeToStruct(r[i].time-InpServerUtcOffsetHours*3600,st);
      bool blocked=InpUseClockBlackout&&(st.min<15||st.min>55||st.hour==21||st.hour==22);
      bool quality=score>=4&&ext<=InpEmaExtensionAtr&&!blocked;
      if(quality&&dir[b]==0&&!longFired){if(i==current){candidate=1;candidateScore=score;candidateExt=ext;}longFired=true;}
      else if(quality&&dir[b]==1&&!shortFired){if(i==current){candidate=-1;candidateScore=score;candidateExt=ext;}shortFired=true;}
   }
   MqlDateTime now;TimeToStruct(r[current].time,now);
   if(now.hour==23&&now.min==55)LogLine("ROLLOVER_FLAT_BOUNDARY",r[current].time,"FLAT",0,EMPTY_VALUE,"server_23:55 / utc_20:55; signal-only EA sends no close");
   if(candidate==1)LogLine("ENTRY_CANDIDATE",r[current].time,"LONG",candidateScore,candidateExt,"prior closed M5; one-entry-per-HT-state");
   if(candidate==-1)LogLine("ENTRY_CANDIDATE",r[current].time,"SHORT",candidateScore,candidateExt,"prior closed M5; one-entry-per-HT-state");
}
int OnInit(){gSymbol=(InpSymbol==""?_Symbol:InpSymbol);if(!SymbolSelect(gSymbol,true)||InpTimeframe!=PERIOD_M5)return INIT_FAILED;Print("QF_V8_AUDIT INIT signal-only; no orders can be sent; symbol="+gSymbol);return INIT_SUCCEEDED;}
void OnTick(){datetime now=iTime(gSymbol,InpTimeframe,0);if(now==0||now==gLastBarOpen)return;gLastBarOpen=now;EvaluateClosedBar();}
void OnDeinit(const int reason){Print("QF_V8_AUDIT DEINIT reason="+IntegerToString(reason));}
