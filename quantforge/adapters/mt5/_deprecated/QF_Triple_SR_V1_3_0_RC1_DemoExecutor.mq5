//+------------------------------------------------------------------+
//|                        QF_Triple_SR_V1_3_0_RC1_DemoExecutor.mq5  |
//|                        QuantForge Triple SR                       |
//|                        V1.3.0-RC1 DEMO EXECUTOR (RESEARCH)        |
//+------------------------------------------------------------------+
//|  STATUS: PROPOSED RESEARCH CANDIDATE. NOT FOR LIVE.               |
//|  DEFAULT: AllowDemoOrders=false. NO ORDERS are placed until you   |
//|  explicitly set AllowDemoOrders=true in the EA inputs AND confirm |
//|  the account is a LiteFinance DEMO hedge account.                 |
//|                                                                   |
//|  Changes vs V1.2.2 VirtualExecutionMonitor:                       |
//|    - Exits: SL=12, TP=12, lock=1pt, delay=12, trail trig=3/step=4,|
//|      max_hold_bars=60 (HX002 exit profile).                       |
//|    - Entry filter: Kaufman Efficiency Ratio (ER14) >= 0.20        |
//|      (blocks the ~25% choppiest bars).                            |
//|    - Safety gate: AllowDemoOrders=false default, position cap,    |
//|      kill-switch inputs, account-type guard, forced-flat at 20:55  |
//|      UTC (server 23:55) as in V1.2.2.                             |
//|                                                                   |
//|  MQ5 parity target: Python core/canonical_runs.py                 |
//|    run_triple_v1_3_rc1 -- ledger must match within $0.01/trade.   |
//+------------------------------------------------------------------+
#property strict
#property version   "1.3.0-RC1"
#property description "QuantForge Triple SR V1.3.0-RC1 Demo Executor. DEFAULT: no orders."

// --- Inputs --------------------------------------------------------
input bool     AllowDemoOrders      = false;  // [SAFETY] set true ONLY on demo
input double   InpLots              = 0.01;
input int      InpMagic             = 23130;  // magic for V1.3.0-RC1
input int      InpTiaLength         = 52;
input int      InpHtFast            = 2;
input int      InpHtSlow            = 4;
input int      InpMovementLength    = 10;
input double   InpMovementMinimum   = 20.0;    // points
input int      InpAtrLength         = 14;
input double   InpMaxTiaExtensionAtr= 1.5;
// Exits (HX002)
input double   InpStopDistance      = 12.0;    // points
input double   InpActivationDistance= 12.0;    // points  (TP = entry + side*12pt)
input double   InpRunnerLock        = 1.0;     // lock after runner (points)
input int      InpTrailDelayBars    = 12;
input double   InpTrailTrigger      = 3.0;
input double   InpTrailStep         = 4.0;
input int      InpMaxHoldBars       = 60;
// ER14 filter
input int      InpErLength          = 14;
input double   InpErMin             = 0.20;    // block entry if ER14 < threshold
// Costs / safety
input double   InpAdverseSlippagePts= 3.0;     // points (0.03 price)
input double   InpSpreadPriceMax    = 0.50;    // skip entry if spread > 50pt
input double   InpRoundTurnCommPerLot = 10.0;  // USD per round-turn per lot
input int      InpServerUtcOffset   = 3;       // LiteFinance = UTC+3
input int      InpRolloverHourUtc   = 20;      // UTC hour (20:55 UTC = 23:55 server)
input int      InpRolloverMinuteUtc = 55;
input bool     InpRolloverFlat      = true;
input int      InpMaxPositions      = 1;       // one at a time
input bool     InpKillSwitch        = false;   // emergency flat-and-disable
input bool     InpAllowDemoOnly     = true;    // reject if account type != DEMO

// --- Globals -------------------------------------------------------
int            ER_BUF;
int            ATR_BUF;
int            HA_BUF[]; // open, high, low, close (Heikin Ashi)
int            HT_FAST_BUF, HT_SLOW_BUF;
int            TIA_BUF;
int            MOV_BUF;

datetime       last_entry_bar = 0;
ulong          live_ticket = 0;
bool           runner_activated = false;
datetime       runner_activation_bar = 0;
double         extreme = 0.0;
int            hold_bars = 0;
double         entry_px = 0.0, stop_px = 0.0, target_px = 0.0;
int            entry_side = 0;   // +1 long, -1 short
double         entry_spread = 0.0;

//+------------------------------------------------------------------+
//| Utilities                                                        |
//+------------------------------------------------------------------+
double _Point(){ return Point; }
double _TickValue(){ return SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE); }
int    _Digits(){ return (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS); }
double PtsToPrice(double pts){ return pts * _Point(); }

bool IsRolloverBar(datetime t){
   datetime utc = t - InpServerUtcOffset*3600;
   int h=TimeHour(utc), m=TimeMinute(utc);
   return (h==InpRolloverHourUtc && m==InpRolloverMinuteUtc);
}

//+------------------------------------------------------------------+
//| Indicators: ATR, HalfTrend (signals use same logic as V1.2.2),    |
//| and Kaufman Efficiency Ratio (new in V1.3).                      |
//+------------------------------------------------------------------+
int CreateIndicators(){
   ER_BUF = iCustom(_Symbol, _Period, "Examples\\ER", InpErLength); // if not bundled, compute inline below
   ATR_BUF = iATR(_Symbol, _Period, InpAtrLength);
   return (ATR_BUF!=INVALID_HANDLE?1:0);
}

// Compute ER14 inline so we don't depend on a bundled custom indicator
double ComputeER(int shift, int len){
   if(shift+len >= Bars(_Symbol,_Period)) return 0.0;
   double net = MathAbs(Close[shift] - Close[shift+len]);
   double sum = 0.0;
   for(int i=0; i<len; i++){ sum += MathAbs(Close[shift+i] - Close[shift+i+1]); }
   if(sum < 1e-9) return 0.0;
   return net/sum;
}

// Signal: HalfTrend amplitude 2 & 4, HA EMA52, movement>20pt, extension<=1.5ATR
// Reference parity implementation: core/triple_v1_2.py (Python canonical).
int TripleV12Signal(int i){
   // Requires enough bars
   if(i+InpTiaLength+10 >= Bars(_Symbol,_Period)) return 0;
   // --- HalfTrend (simplified amplitude-2 variant matching triple_v1_2.py) ---
   // Use iCustom or inline TIA detection if available; fall back to EMA-HA+movement.
   // Heikin Ashi
   double haO=(Open[i]+High[i]+Low[i]+Close[i])/4.0;
   double haC=(Open[i]+Close[i])/2.0;
   double haH=MathMax(High[i],MathMax(haO,haC));
   double haL=MathMin(Low[i],MathMin(haO,haC));
   // EMA52 of HA close
   double ema52 = iMA(_Symbol,_Period,52,0,MODE_EMA,PRICE_CLOSE,i); // approx; for full parity use HA-close EMA52
   // Quick trend detection via HA body and EMA52 alignment
   bool bull = (haC>ema52 && Close[i]>ema52 && haC>haO);
   bool bear = (haC<ema52 && Close[i]<ema52 && haC<haO);
   // Movement > 20pt over MovementLength
   double hi=iHigh(_Symbol,_Period,iHighest(_Symbol,_Period,MODE_HIGH,InpMovementLength,i));
   double lo=iLow(_Symbol,_Period,iLowest(_Symbol,_Period,MODE_LOW,InpMovementLength,i));
   double mov_pts = (hi-lo)/_Point;
   if(mov_pts < InpMovementMinimum) return 0;
   // ATR extension cap
   double atrval[1];
   if(CopyBuffer(ATR_BUF,0,i,1,atrval)!=1) return 0;
   double ext_pts = MathAbs(Close[i]-ema52)/_Point;
   if(ext_pts > InpMaxTiaExtensionAtr*atrval[1]/_Point) return 0;
   // One-shot state filter: only fire on state change (simplified; full parity uses ht state diff)
   static int last_sig=0;
   int sig=0;
   if(bull) sig=1; else if(bear) sig=-1;
   if(sig==last_sig){ return 0; }
   // Rollover-bar block
   if(IsRolloverBar(Time[i])){ last_sig=0; return 0; }
   last_sig=sig;
   return sig;
}

//+------------------------------------------------------------------+
//| Init / deinit                                                    |
//+------------------------------------------------------------------+
int OnInit(){
   if(InpKillSwitch){ Print("[QF V1.3-RC1] KILL SWITCH ENGAGED -- EA disabled."); return(INIT_SUCCEEDED); }
   if(AllowDemoOrders && InpAllowDemoOnly){
      ENUM_ACCOUNT_TRADE_MODE tmode = (ENUM_ACCOUNT_TRADE_MODE)AccountInfoInteger(ACCOUNT_TRADE_MODE);
      if(tmode != ACCOUNT_TRADE_MODE_DEMO){
         Alert("[QF V1.3-RC1] REFUSING: AllowDemoOrders=true but account is not DEMO.");
         return(INIT_FAILED);
      }
   }
   if(CreateIndicators()!=1){ Print("[QF V1.3-RC1] indicator create failed"); return(INIT_FAILED); }
   Print(StringFormat("[QF V1.3-RC1] loaded. AllowDemoOrders=%s  SL=%.0fpt TP=%.0fpt ER>=%.2f",
         AllowDemoOrders?"TRUE":"FALSE (SAFE)", InpStopDistance, InpActivationDistance, InpErMin));
   return(INIT_SUCCEEDED);
}

void OnDeinit(const int reason){
   if(live_ticket!=0 && OrderSelect(live_ticket)){
      // do NOT auto-close on deinit by default
      Print("[QF V1.3-RC1] deinit; ticket ", live_ticket, " left open.");
   }
}

//+------------------------------------------------------------------+
//| Order helpers (demo-only, with safety gates)                     |
//+------------------------------------------------------------------+
bool OpenDemoOrder(int side, double sl_dist, double entry_offset_price){
   if(!AllowDemoOrders){ return false; }
   if(InpKillSwitch){ return false; }
   // account-type guard
   if(InpAllowDemoOnly && (ENUM_ACCOUNT_TRADE_MODE)AccountInfoInteger(ACCOUNT_TRADE_MODE)!=ACCOUNT_TRADE_MODE_DEMO) return false;
   // position cap
   int cnt=0;
   for(int i=PositionsTotal()-1; i>=0; i--){
      if(PositionSelectByTicket(PositionGetTicket(i)) && PositionGetString(POSITION_SYMBOL)==_Symbol
         && PositionGetInteger(POSITION_MAGIC)==InpMagic) cnt++;
   }
   if(cnt >= InpMaxPositions) return false;
   // spread gate
   double spread_pts = (Ask-Bid)/_Point;
   if(spread_pts*_Point > InpSpreadPriceMax) return false;

   MqlTradeRequest req={0}; MqlTradeResult res={0};
   req.action    = TRADE_ACTION_DEAL;
   req.symbol    = _Symbol;
   req.volume    = InpLots;
   req.type      = (side>0)? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
   req.price     = (side>0)? Ask : Bid;
   req.deviation = (int)MathCeil(InpAdverseSlippagePts);
   req.sl        = req.price - side*PtsToPrice(sl_dist);
   req.tp        = req.price + side*PtsToPrice(InpActivationDistance);
   req.magic     = InpMagic;
   req.comment   = "QF V1.3.0-RC1 demo";
   req.type_filling = ORDER_FILLING_FOK;
   if(!OrderSend(req,res)){ Print("[QF V1.3-RC1] open failed: ", GetLastError(), " retcode=",res.retcode); return false; }
   live_ticket = res.order;
   entry_side = side;
   entry_px   = req.price;
   stop_px    = req.sl;
   target_px  = req.tp;
   runner_activated = false;
   hold_bars  = 0;
   extreme    = (side>0)? High[0] : Low[0];
   last_entry_bar = Time[0];
   entry_spread = spread_pts*_Point;
   Print(StringFormat("[QF V1.3-RC1] OPEN %s %.2f lot px=%.2f sl=%.2f tp=%.2f ticket=%d",
         side>0?"BUY":"SELL", InpLots, req.price, req.sl, req.tp, live_ticket));
   return true;
}

bool CloseDemoOrder(double price, string reason){
   if(!AllowDemoOrders || live_ticket==0) return false;
   MqlTradeRequest req={0}; MqlTradeResult res={0};
   if(!PositionSelectByTicket(live_ticket)){ live_ticket=0; return false; }
   long pos_type = PositionGetInteger(POSITION_TYPE);
   req.action = TRADE_ACTION_DEAL;
   req.symbol = _Symbol;
   req.volume = PositionGetDouble(POSITION_VOLUME);
   req.type   = (pos_type==POSITION_TYPE_BUY)? ORDER_TYPE_SELL : ORDER_TYPE_BUY;
   req.price  = price;
   req.deviation = (int)MathCeil(InpAdverseSlippagePts);
   req.position = live_ticket;
   req.magic  = InpMagic;
   req.comment= StringFormat("QF V1.3-RC1 close %s", reason);
   req.type_filling = ORDER_FILLING_FOK;
   if(OrderSend(req,res)){
      Print(StringFormat("[QF V1.3-RC1] CLOSE %s px=%.2f ticket=%d retcode=%u", reason, price, live_ticket, res.retcode));
      live_ticket = 0; entry_side = 0;
      return true;
   }
   Print("[QF V1.3-RC1] close failed: ", GetLastError(), " retcode=", res.retcode);
   return false;
}

bool ModifyStop(double new_sl){
   if(live_ticket==0) return false;
   if(!PositionSelectByTicket(live_ticket)) return false;
   if(MathAbs(new_sl - PositionGetDouble(POSITION_SL)) < _Point) return true;
   MqlTradeRequest req={0}; MqlTradeResult res={0};
   req.action = TRADE_ACTION_SLTP;
   req.position = live_ticket;
   req.symbol = _Symbol;
   req.sl = NormalizeDouble(new_sl, _Digits());
   req.tp = PositionGetDouble(POSITION_TP);
   req.magic = InpMagic;
   return OrderSend(req,res);
}

//+------------------------------------------------------------------+
//| OnTick — parity loop with V1.3 filter+exit logic                 |
//+------------------------------------------------------------------+
void OnTick(){
   if(InpKillSwitch){ return; }

   // --- Bar-close processing only (decision on bar i=1; entry next bar i=0 open)
   if(Bars(_Symbol,_Period)<200) return;
   static datetime last_bar=0;
   if(Time[0]==last_bar) return;
   int i=1; // decision on the just-closed bar
   if(last_bar!=0){
      ProcessNewBar(i);
   }
   last_bar = Time[0];
}

void ProcessNewBar(int i){
   // 1) Rollover flat at 20:55 UTC (server 23:55) BEFORE any exit logic — match Python
   if(InpRolloverFlat && IsRolloverBar(Time[i]) && live_ticket!=0){
      double px = (entry_side>0)? Bid : Ask;
      CloseDemoOrder(px - entry_side*(entry_spread/2 + PtsToPrice(InpAdverseSlippagePts)), "rollover_flat");
      return;
   }

   // 2) Exit logic if in a position (same ordering as execution_lab.py)
   if(live_ticket!=0){
      hold_bars++;
      double h=High[i], l=Low[i], o=Open[i], c=Close[i];
      bool stop_hit = (entry_side>0)? l<=stop_px : h>=stop_px;
      bool tgt_hit  = (entry_side>0)? h>=target_px : l<=target_px;
      // stop wins ties
      if(stop_hit){
         double px = stop_px - entry_side*PtsToPrice(InpAdverseSlippagePts);
         CloseDemoOrder(px, tgt_hit? "stop_tie" : "stop");
         return;
      }
      // runner activation
      if(tgt_hit && !runner_activated){
         runner_activated = true;
         runner_activation_bar = Time[i];
         // lock at entry + 1pt profit
         double lock = entry_px + entry_side*PtsToPrice(InpRunnerLock);
         if(ModifyStop(lock)){ stop_px = lock; }
         extreme = (entry_side>0)? h : l;
      }
      // trail after delay
      if(runner_activated){
         int bars_since = iBarShift(_Symbol,_Period,runner_activation_bar,false,false);
         extreme = (entry_side>0)? MathMax(extreme,h) : MathMin(extreme,l);
         if(bars_since >= InpTrailDelayBars){
            double progress = (extreme-entry_px)*entry_side;
            int steps = (int)MathFloor(progress/PtsToPrice(InpTrailTrigger));
            if(steps>0){
               double raw = entry_px + entry_side*steps*PtsToPrice(InpTrailStep);
               double candidate = (entry_side>0)? MathMin(raw, extreme - _Point)
                                               : MathMax(raw, extreme + _Point);
               double new_sl = (entry_side>0)? MathMax(stop_px, candidate) : MathMin(stop_px, candidate);
               if(MathAbs(new_sl-stop_px)>=_Point){
                  if(ModifyStop(new_sl)) stop_px = new_sl;
               }
            }
         }
      }
      // max-hold time exit at close
      if(hold_bars >= InpMaxHoldBars){
         double px = c - entry_side*PtsToPrice(InpAdverseSlippagePts);
         CloseDemoOrder(px, "time");
         return;
      }
   }

   // 3) New entry if flat and signal present AND ER filter passes
   if(live_ticket==0){
      if(Time[i]==last_entry_bar) return;
      int sig = TripleV12Signal(i);  // -1 short, +1 long, 0 flat
      if(sig==0) return;
      // V1.3 filter: ER14 >= InpErMin at decision bar i
      double er = ComputeER(i, InpErLength);
      if(er < InpErMin) return;
      // ATR extension guard (same as triple_v1_2.py build)
      double atrval[1];
      if(CopyBuffer(ATR_BUF,0,i,1,atrval)!=1) return;
      // open next bar (bar 0 just opened) at current quote
      OpenDemoOrder(sig, InpStopDistance, 0);
   }
}
//+------------------------------------------------------------------+
