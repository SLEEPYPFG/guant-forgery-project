// QuantForge read-only XAUUSD_o broker-symbol audit.
// Compile as an MQL5 Script and run once on the XAUUSD_o M5 chart.
// It sends NO orders and changes NO account/chart setting.
#property strict
#property script_show_inputs

input string SymbolToAudit = ""; // blank = current chart symbol
string AuditSymbol="";

void PrintDoubleProp(const string label, const ENUM_SYMBOL_INFO_DOUBLE prop)
{
   double value=0.0;
   if(SymbolInfoDouble(AuditSymbol,prop,value))
      PrintFormat("QF_AUDIT %s=%.10f",label,value);
   else
      PrintFormat("QF_AUDIT %s=<ERROR %d>",label,GetLastError());
}
void PrintIntegerProp(const string label, const ENUM_SYMBOL_INFO_INTEGER prop)
{
   long value=0;
   if(SymbolInfoInteger(AuditSymbol,prop,value))
      PrintFormat("QF_AUDIT %s=%I64d",label,value);
   else
      PrintFormat("QF_AUDIT %s=<ERROR %d>",label,GetLastError());
}
void PrintStringProp(const string label, const ENUM_SYMBOL_INFO_STRING prop)
{
   string value="";
   if(SymbolInfoString(AuditSymbol,prop,value))
      PrintFormat("QF_AUDIT %s=%s",label,value);
   else
      PrintFormat("QF_AUDIT %s=<ERROR %d>",label,GetLastError());
}

void OnStart()
{
   AuditSymbol=(SymbolToAudit=="" ? _Symbol : SymbolToAudit);
   ResetLastError();
   if(!SymbolSelect(AuditSymbol,true))
   {
      PrintFormat("QF_AUDIT FATAL SymbolSelect(%s) failed, error=%d",AuditSymbol,GetLastError());
      return;
   }
   Print("QF_AUDIT_BEGIN symbol="+AuditSymbol+" server_time="+TimeToString(TimeTradeServer(),TIME_DATE|TIME_SECONDS));
   PrintIntegerProp("SYMBOL_DIGITS",SYMBOL_DIGITS);
   PrintDoubleProp("SYMBOL_POINT",SYMBOL_POINT);
   PrintDoubleProp("SYMBOL_TRADE_TICK_SIZE",SYMBOL_TRADE_TICK_SIZE);
   PrintDoubleProp("SYMBOL_TRADE_TICK_VALUE",SYMBOL_TRADE_TICK_VALUE);
   PrintDoubleProp("SYMBOL_TRADE_CONTRACT_SIZE",SYMBOL_TRADE_CONTRACT_SIZE);
   PrintDoubleProp("SYMBOL_VOLUME_MIN",SYMBOL_VOLUME_MIN);
   PrintDoubleProp("SYMBOL_VOLUME_MAX",SYMBOL_VOLUME_MAX);
   PrintDoubleProp("SYMBOL_VOLUME_STEP",SYMBOL_VOLUME_STEP);
   PrintIntegerProp("SYMBOL_TRADE_STOPS_LEVEL",SYMBOL_TRADE_STOPS_LEVEL);
   PrintIntegerProp("SYMBOL_TRADE_FREEZE_LEVEL",SYMBOL_TRADE_FREEZE_LEVEL);
   PrintIntegerProp("SYMBOL_TRADE_EXEMODE",SYMBOL_TRADE_EXEMODE);
   PrintIntegerProp("SYMBOL_FILLING_MODE",SYMBOL_FILLING_MODE);
   PrintIntegerProp("SYMBOL_TRADE_CALC_MODE",SYMBOL_TRADE_CALC_MODE);
   PrintStringProp("SYMBOL_CURRENCY_PROFIT",SYMBOL_CURRENCY_PROFIT);
   PrintStringProp("SYMBOL_CURRENCY_MARGIN",SYMBOL_CURRENCY_MARGIN);
   PrintDoubleProp("SYMBOL_MARGIN_INITIAL",SYMBOL_MARGIN_INITIAL);
   PrintDoubleProp("SYMBOL_MARGIN_MAINTENANCE",SYMBOL_MARGIN_MAINTENANCE);
   PrintIntegerProp("SYMBOL_SWAP_MODE",SYMBOL_SWAP_MODE);
   PrintDoubleProp("SYMBOL_SWAP_LONG",SYMBOL_SWAP_LONG);
   PrintDoubleProp("SYMBOL_SWAP_SHORT",SYMBOL_SWAP_SHORT);
   PrintIntegerProp("SYMBOL_SWAP_ROLLOVER3DAYS",SYMBOL_SWAP_ROLLOVER3DAYS);
   MqlTick tick;
   if(SymbolInfoTick(AuditSymbol,tick))
   {
      PrintFormat("QF_AUDIT TICK bid=%.10f ask=%.10f spread=%.10f",tick.bid,tick.ask,tick.ask-tick.bid);
      double margin=0.0, loss=0.0;
      if(OrderCalcMargin(ORDER_TYPE_BUY,AuditSymbol,0.01,tick.ask,margin))
         PrintFormat("QF_AUDIT MARGIN_BUY_0.01=%.10f",margin);
      if(OrderCalcProfit(ORDER_TYPE_BUY,AuditSymbol,0.01,tick.ask,tick.ask-16.0,loss))
         PrintFormat("QF_AUDIT GROSS_PNL_BUY_0.01_AT_MINUS_16=%.10f",loss);
   }
   Print("QF_AUDIT_END (read-only; no orders sent)");
}
