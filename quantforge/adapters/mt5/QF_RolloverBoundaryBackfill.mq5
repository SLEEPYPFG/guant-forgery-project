// QuantForge read-only historical rollover-boundary audit.
// Finds existing XAUUSD_o M5 bars that opened at server 23:55 and prints
// their UTC conversion. No orders, positions or chart modifications.
#property strict
#property version "1.000"
#property script_show_inputs

input string InpSymbol="XAUUSD_o";
input ENUM_TIMEFRAMES InpTimeframe=PERIOD_M5;
input int InpBarsToScan=3000;
input int InpServerUtcOffsetHours=3;

void OnStart()
{
   string symbol=(InpSymbol=="" ? _Symbol : InpSymbol);
   if(!SymbolSelect(symbol,true)){Print("QF_ROLLOVER_BACKFILL ERROR SymbolSelect");return;}
   MqlRates rates[];ArraySetAsSeries(rates,false);
   int n=CopyRates(symbol,InpTimeframe,0,InpBarsToScan,rates);
   if(n<=0){Print("QF_ROLLOVER_BACKFILL ERROR CopyRates="+IntegerToString(GetLastError()));return;}
   int count=0;
   PrintFormat("QF_ROLLOVER_BACKFILL BEGIN symbol=%s bars=%d server_offset=UTC+%d",symbol,n,InpServerUtcOffsetHours);
   for(int i=0;i<n;i++)
   {
      MqlDateTime t;TimeToStruct(rates[i].time,t);
      if(t.hour==23 && t.min==55)
      {
         datetime utc=rates[i].time-InpServerUtcOffsetHours*3600;
         string next=(i+1<n ? TimeToString(rates[i+1].time,TIME_DATE|TIME_MINUTES) : "not_loaded");
         PrintFormat("QF_ROLLOVER_BACKFILL boundary server=%s utc=%s next_server_bar=%s O=%.2f H=%.2f L=%.2f C=%.2f",TimeToString(rates[i].time,TIME_DATE|TIME_MINUTES),TimeToString(utc,TIME_DATE|TIME_MINUTES),next,rates[i].open,rates[i].high,rates[i].low,rates[i].close);
         count++;
      }
   }
   PrintFormat("QF_ROLLOVER_BACKFILL END boundaries_found=%d (read-only; no orders sent)",count);
}
