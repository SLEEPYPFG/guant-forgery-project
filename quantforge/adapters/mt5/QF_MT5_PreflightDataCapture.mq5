// QuantForge comprehensive read-only MT5 broker-data preflight capture.
// No order, deal, position, account-balance or credential operation exists.
#property strict
#property version "1.000"
#property script_show_inputs

input string InpSymbol="XAUUSD_o";
input ENUM_TIMEFRAMES InpTimeframe=PERIOD_M5;
input datetime InpRatesFromServer=D'2026.06.01 04:00';
input datetime InpRatesToServer=0; // 0 = current server time
input int InpTickLookbackHours=6;
input int InpMaxTicksToWrite=100000;
input string InpPrefix="QF_Preflight";

string gs="";

void P(const string key,const string value){Print("QF_PREFLIGHT "+key+"="+value);}
void PD(const string key,const ENUM_SYMBOL_INFO_DOUBLE prop){double v=0;if(SymbolInfoDouble(gs,prop,v))P(key,DoubleToString(v,10));else P(key,"ERROR_"+IntegerToString(GetLastError()));}
void PI(const string key,const ENUM_SYMBOL_INFO_INTEGER prop){long v=0;if(SymbolInfoInteger(gs,prop,v))P(key,IntegerToString(v));else P(key,"ERROR_"+IntegerToString(GetLastError()));}
void PS(const string key,const ENUM_SYMBOL_INFO_STRING prop){string v="";if(SymbolInfoString(gs,prop,v))P(key,v);else P(key,"ERROR_"+IntegerToString(GetLastError()));}

void WriteSymbolFile()
{
 string name=InpPrefix+"_SymbolAudit.csv";FileDelete(name);int h=FileOpen(name,FILE_WRITE|FILE_CSV|FILE_ANSI,',');
 if(h==INVALID_HANDLE){P("SYMBOL_CSV_ERROR",IntegerToString(GetLastError()));return;}
 FileWrite(h,"captured_server_time","captured_gmt_time","symbol","property","value");
 datetime server=TimeTradeServer(),gmt=TimeGMT();
 string keys[]={"SYMBOL_DIGITS","SYMBOL_POINT","SYMBOL_TRADE_TICK_SIZE","SYMBOL_TRADE_TICK_VALUE","SYMBOL_TRADE_CONTRACT_SIZE","SYMBOL_VOLUME_MIN","SYMBOL_VOLUME_MAX","SYMBOL_VOLUME_STEP","SYMBOL_TRADE_STOPS_LEVEL","SYMBOL_TRADE_FREEZE_LEVEL","SYMBOL_SWAP_LONG","SYMBOL_SWAP_SHORT","SYMBOL_MARGIN_INITIAL","SYMBOL_MARGIN_MAINTENANCE"};
 double vals[]={0,0,0,0,0,0,0,0,0,0,0,0,0,0};
 long digits=0;SymbolInfoInteger(gs,SYMBOL_DIGITS,digits);vals[0]=digits;
 SymbolInfoDouble(gs,SYMBOL_POINT,vals[1]);SymbolInfoDouble(gs,SYMBOL_TRADE_TICK_SIZE,vals[2]);SymbolInfoDouble(gs,SYMBOL_TRADE_TICK_VALUE,vals[3]);SymbolInfoDouble(gs,SYMBOL_TRADE_CONTRACT_SIZE,vals[4]);SymbolInfoDouble(gs,SYMBOL_VOLUME_MIN,vals[5]);SymbolInfoDouble(gs,SYMBOL_VOLUME_MAX,vals[6]);SymbolInfoDouble(gs,SYMBOL_VOLUME_STEP,vals[7]);
 long iv=0;SymbolInfoInteger(gs,SYMBOL_TRADE_STOPS_LEVEL,iv);vals[8]=iv;SymbolInfoInteger(gs,SYMBOL_TRADE_FREEZE_LEVEL,iv);vals[9]=iv;SymbolInfoDouble(gs,SYMBOL_SWAP_LONG,vals[10]);SymbolInfoDouble(gs,SYMBOL_SWAP_SHORT,vals[11]);SymbolInfoDouble(gs,SYMBOL_MARGIN_INITIAL,vals[12]);SymbolInfoDouble(gs,SYMBOL_MARGIN_MAINTENANCE,vals[13]);
 for(int i=0;i<ArraySize(keys);i++)FileWrite(h,TimeToString(server,TIME_DATE|TIME_SECONDS),TimeToString(gmt,TIME_DATE|TIME_SECONDS),gs,keys[i],DoubleToString(vals[i],10));
 long x=0;SymbolInfoInteger(gs,SYMBOL_SWAP_MODE,x);FileWrite(h,TimeToString(server,TIME_DATE|TIME_SECONDS),TimeToString(gmt,TIME_DATE|TIME_SECONDS),gs,"SYMBOL_SWAP_MODE",x);SymbolInfoInteger(gs,SYMBOL_SWAP_ROLLOVER3DAYS,x);FileWrite(h,TimeToString(server,TIME_DATE|TIME_SECONDS),TimeToString(gmt,TIME_DATE|TIME_SECONDS),gs,"SYMBOL_SWAP_ROLLOVER3DAYS",x);SymbolInfoInteger(gs,SYMBOL_TRADE_EXEMODE,x);FileWrite(h,TimeToString(server,TIME_DATE|TIME_SECONDS),TimeToString(gmt,TIME_DATE|TIME_SECONDS),gs,"SYMBOL_TRADE_EXEMODE",x);SymbolInfoInteger(gs,SYMBOL_FILLING_MODE,x);FileWrite(h,TimeToString(server,TIME_DATE|TIME_SECONDS),TimeToString(gmt,TIME_DATE|TIME_SECONDS),gs,"SYMBOL_FILLING_MODE",x);
 string cur="";SymbolInfoString(gs,SYMBOL_CURRENCY_PROFIT,cur);FileWrite(h,TimeToString(server,TIME_DATE|TIME_SECONDS),TimeToString(gmt,TIME_DATE|TIME_SECONDS),gs,"SYMBOL_CURRENCY_PROFIT",cur);SymbolInfoString(gs,SYMBOL_CURRENCY_MARGIN,cur);FileWrite(h,TimeToString(server,TIME_DATE|TIME_SECONDS),TimeToString(gmt,TIME_DATE|TIME_SECONDS),gs,"SYMBOL_CURRENCY_MARGIN",cur);
 FileClose(h);P("SYMBOL_FILE",name);
}

void WriteRatesFile()
{
 datetime to=(InpRatesToServer==0?TimeCurrent():InpRatesToServer);MqlRates r[];ArraySetAsSeries(r,false);
 int n=CopyRates(gs,InpTimeframe,InpRatesFromServer,to,r);
 if(n<=0){P("RATES_ERROR",IntegerToString(GetLastError()));return;}
 string name=InpPrefix+"_"+EnumToString(InpTimeframe)+"_Rates.csv";FileDelete(name);int h=FileOpen(name,FILE_WRITE|FILE_CSV|FILE_ANSI,',');if(h==INVALID_HANDLE){P("RATES_CSV_ERROR",IntegerToString(GetLastError()));return;}
 FileWrite(h,"server_bar_open","symbol","timeframe","open","high","low","close","tick_volume","spread_points","real_volume");
 for(int i=0;i<n;i++)FileWrite(h,TimeToString(r[i].time,TIME_DATE|TIME_MINUTES),gs,EnumToString(InpTimeframe),r[i].open,r[i].high,r[i].low,r[i].close,r[i].tick_volume,r[i].spread,r[i].real_volume);
 FileClose(h);P("RATES_FILE",name+" rows="+IntegerToString(n));
}

void WriteTicksFile()
{
 datetime from=TimeCurrent()-InpTickLookbackHours*3600;MqlTick ticks[];ulong fromms=(ulong)from*1000;int n=CopyTicksRange(gs,ticks,COPY_TICKS_ALL,fromms,0);
 if(n<=0){P("TICKS_NOTE","none_or_not_available error="+IntegerToString(GetLastError()));return;}
 int start=(int)MathMax(0,n-InpMaxTicksToWrite);string name=InpPrefix+"_Ticks.csv";FileDelete(name);int h=FileOpen(name,FILE_WRITE|FILE_CSV|FILE_ANSI,',');if(h==INVALID_HANDLE){P("TICKS_CSV_ERROR",IntegerToString(GetLastError()));return;}
 FileWrite(h,"server_tick_time_msc","symbol","bid","ask","last","volume","flags","spread_price");
 for(int i=start;i<n;i++)FileWrite(h,ticks[i].time_msc,gs,ticks[i].bid,ticks[i].ask,ticks[i].last,ticks[i].volume,ticks[i].flags,ticks[i].ask-ticks[i].bid);
 FileClose(h);P("TICKS_FILE",name+" rows="+IntegerToString(n-start));
}

void OnStart()
{
 gs=(InpSymbol==""?_Symbol:InpSymbol);if(!SymbolSelect(gs,true)){P("FATAL","SymbolSelect error="+IntegerToString(GetLastError()));return;}
 P("BEGIN","symbol="+gs+" server="+TimeToString(TimeTradeServer(),TIME_DATE|TIME_SECONDS)+" gmt="+TimeToString(TimeGMT(),TIME_DATE|TIME_SECONDS));
 PI("SYMBOL_DIGITS",SYMBOL_DIGITS);PD("SYMBOL_POINT",SYMBOL_POINT);PD("SYMBOL_TRADE_TICK_SIZE",SYMBOL_TRADE_TICK_SIZE);PD("SYMBOL_TRADE_TICK_VALUE",SYMBOL_TRADE_TICK_VALUE);PD("SYMBOL_TRADE_CONTRACT_SIZE",SYMBOL_TRADE_CONTRACT_SIZE);PD("SYMBOL_VOLUME_MIN",SYMBOL_VOLUME_MIN);PD("SYMBOL_VOLUME_STEP",SYMBOL_VOLUME_STEP);PD("SYMBOL_SWAP_LONG",SYMBOL_SWAP_LONG);PD("SYMBOL_SWAP_SHORT",SYMBOL_SWAP_SHORT);
 WriteSymbolFile();WriteRatesFile();WriteTicksFile();P("END","read-only; no orders sent");
}
