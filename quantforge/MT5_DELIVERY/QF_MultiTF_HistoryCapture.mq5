// QuantForge multi-timeframe historical bar capture (ONE-SHOT SCRIPT).
// READ-ONLY: no order, deal, position, balance, credential or network operation.
// Dumps every available bar on M1/M5/M15/M30/H1/H4/D1/W1/MN1 to separate CSVs
// so Python engine has all broker timeframes for offline research/WF/regime work.
#property strict
#property version "1.000"
#property script_show_inputs

input string InpSymbol="XAUUSD_o";
input int    InpServerUtcOffsetHours=3;
input int    InpMinBarsPerTF=2000;     // skip timeframe if broker has fewer
input string InpPrefix="QF_History";

string gs="";

void CaptureTF(const ENUM_TIMEFRAMES tf,const string tfLabel)
{
   MqlRates r[]; ArraySetAsSeries(r,false);
   // CopyRates(symbol,tf,start_pos=0,count=iBars) -> loads full history.
   int available=iBars(gs,tf);
   if(available<InpMinBarsPerTF)
   {
      Print("QF_HISTORY skip tf="+tfLabel+" bars="+IntegerToString(available)+" (below min "+IntegerToString(InpMinBarsPerTF)+")");
      return;
   }
   int n=CopyRates(gs,tf,0,available,r);
   if(n<=0)
   {
      Print("QF_HISTORY ERROR tf="+tfLabel+" CopyRates="+IntegerToString(GetLastError()));
      return;
   }
   string name=InpPrefix+"_"+tfLabel+"_Rates.csv";
   FileDelete(name);
   int h=FileOpen(name,FILE_WRITE|FILE_CSV|FILE_ANSI,',');
   if(h==INVALID_HANDLE){Print("QF_HISTORY CSV_ERROR tf="+tfLabel+" err="+IntegerToString(GetLastError()));return;}
   FileWrite(h,"server_bar_open","utc_bar_open","symbol","timeframe","open","high","low","close","tick_volume","spread_points","real_volume");
   for(int i=0;i<n;i++)
   {
      datetime ut=r[i].time-InpServerUtcOffsetHours*3600;
      FileWrite(h,TimeToString(r[i].time,TIME_DATE|TIME_MINUTES),
                TimeToString(ut,TIME_DATE|TIME_MINUTES),
                gs,tfLabel,
                r[i].open,r[i].high,r[i].low,r[i].close,
                r[i].tick_volume,r[i].spread,r[i].real_volume);
   }
   FileClose(h);
   PrintFormat("QF_HISTORY wrote tf=%s bars=%d file=%s",tfLabel,n,name);
}

void OnStart()
{
   gs=(InpSymbol==""?_Symbol:InpSymbol);
   if(!SymbolSelect(gs,true)){Print("QF_HISTORY FATAL SymbolSelect err="+IntegerToString(GetLastError()));return;}
   Print("QF_HISTORY BEGIN symbol="+gs+" server="+TimeToString(TimeTradeServer(),TIME_DATE|TIME_SECONDS));
   CaptureTF(PERIOD_M1, "M1");
   CaptureTF(PERIOD_M5, "M5");
   CaptureTF(PERIOD_M15,"M15");
   CaptureTF(PERIOD_M30,"M30");
   CaptureTF(PERIOD_H1, "H1");
   CaptureTF(PERIOD_H4, "H4");
   CaptureTF(PERIOD_D1, "D1");
   CaptureTF(PERIOD_W1, "W1");
   CaptureTF(PERIOD_MN1,"MN1");
   Print("QF_HISTORY END (read-only; no orders sent)");
}
