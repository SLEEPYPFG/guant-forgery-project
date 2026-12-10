//+------------------------------------------------------------------+
//| QF_DASH13_M2_UB_PSL15_FLAT_ST.mq5                                |
//| Virtual tester ONLY. FLATTEN book. ZERO live orders.             |
//| Not Demo. Not 89107596. Not the FILE ST.                         |
//|                                                                  |
//| Mode 2 + UseBoth ON + second SL = 1.5 from NEW fill.             |
//| First SL=24. At +24 close full, reopen 0.02, SL $1.5 ($3 on 0.02)|
//| Placeable: $1.5 under Ask is below Bid at live ~$0.40 spread.    |
//|                                                                  |
//| THIS FILE EXITS THROUGH-MARKET AT BAR CLOSE (flatten).           |
//| OnTester should match flatten, NOT FILE +$15k / +$28k.           |
//| GOLD flatten pSL1.5: +$8770 / DD $494 / floor $901.              |
//| QF   flatten pSL1.5: +$10074 / DD $495 / floor $920.             |
//| Visual OFF, Open prices only, M5, $1000.                         |
//+------------------------------------------------------------------+
#property strict
#property version   "1.622"
#property description "DASH-13 ST v1.622 M2+UB pressSL1.5 FLATTEN. NOT live. NOT FILE."


input group "═══ STRATEGY PARAMS ═══"
input int    amplitude    = 2;
input int    minADX       = 15;
input double chopTh       = 58.0;
input int    movLB        = 15;
input double movMin       = 9.0;
input int    cooldown     = 5;

input group "═══ EXECUTION ═══"
input double spreadE      = 0.30;
input double slippage     = 0.10;
input int    InpMode      = 1;     // 0=Mode1 SINGLE 0.01  1=Mode2 DOUBLE 0.02  (THIS FILE: 1)
input double slDist       = 24.0;  // FIRST ticket SL. Do not change for this sweep.
input double InpPressSL   = 1.5;   // SECOND SL from NEW fill. 1.5 = $3 on 0.02. Placeable. Flatten pick.
input double tpDist       = 24.0;
input double beDist       = 1.0;
input double trailAdv     = 3.0;
input double trailSize    = 4.0;
input double minDist      = 1.0;
input int    delayBars    = 7;

input group "═══ FINAL RULES ═══"
input bool   useBleedUsd  = true;
input double bleedUsd     = 18.0;
input bool   useBleedTime = false;
input int    bleedBars    = 18;
input bool   noReverse    = true;
input bool   useDeadExit  = true;
input double deadHours    = 4.0;
input double deadRange    = 14.0;

input group "═══ SIZE  (defaults ALL OFF = 0.01 lot) ═══"
input bool   InpUseBoth         = true;    // THIS FILE: ON  0.02 if M30+H1 else 0.01
input double InpQtyOz           = 1.0;     // 1 oz = 0.01 lot when compound OFF

input group "═══ % COMPOUND  (default OFF) ═══"
input bool   InpCompound        = false;
input double InpRiskPct         = 2.4;     // % of working cash
input int    InpContractSizeOz  = 100;
input double InpMinLot          = 0.01;
input double InpLotStep         = 0.01;
input double InpMaxLot          = 0.05;    // 0 = no cap

input group "═══ QUARTER 75/25  (default OFF) ═══"
input bool   InpQuarter         = false;
input int    InpPeriodDays      = 90;
input double InpWdFraction      = 0.75;

input group "Tester"
input double   InpStartEquity  = 1000.0;
input int      InpLookbackBars = 4000;
input datetime InpSeriesStart  = 0;
input bool     InpWriteCsv     = true;
input int      InpLogEveryN    = 0;

string gSym; int gDigits;

int    gTdir=0, gNextTrend=0, gPrevTdir=0;
double gMaxLow=0, gMinHigh=0;
bool   gMaxLowOn=false, gMinHighOn=false;
double gSmTR=0, gSmP=0, gSmM=0, gAdx=0;
bool   gAdxOn=false;
double gDxWin[14];
int    gDxN=0;
double gPrevAdx=EMPTY_VALUE;

int    gPos=0, gLastEntry=0, gBarIndex=-1, gTp1Bar=0, gSide=0, gMult=1;
bool   gHadBuy=false, gHadSell=false, gTp1Hit=false;
double gEntryP=0, gRunnerPeak=0, gRunnerValley=0, gTrailSL=0, gRemain=0, gTradePnl=0, gOz=1.0;
datetime gEntryTime=0;

double gPrevChop=EMPTY_VALUE;
double gPrevClose=0, gPrevHigh=0, gPrevLow=0;
bool   gHavePrev=false;
double gHiW[64], gLoW[64], gTrW[64];
int    gWinN=0;

double gCash, gPeak, gDD, gWorst, gGrossWin, gGrossLoss, gBanked;
int    gTrades, gWins, gLosses, gSlN, gTrailN, gHtN, gTieN, gEodN, gTp1N, gYldN, gDeadN, gPerN;
int    gRedFrom=-1;
double gRunHH=0, gRunLL=0;
int    gNA=0, gNC=0, gN3=0;
int    gCsv=INVALID_HANDLE;
datetime gLastBar=0, gLastClosed=0, gTestStart=0, gPeriodStart=0;
double gPeriodStartCash=0;
bool   gWarmed=false;

struct HtfHt
  {
   int    tdir, nextTrend, n, lastDir;
   double maxLow, minHigh, h0, l0, h1, l1, o, h, l, c;
   bool   mlOn, mhOn, started;
   long   bucket;
  };
HtfHt gM30, gH1;

void HtfInit(HtfHt &s)
  {
   s.tdir=0; s.nextTrend=0; s.n=0; s.lastDir=0;
   s.maxLow=0; s.minHigh=0; s.h0=0; s.l0=0; s.h1=0; s.l1=0;
   s.o=0; s.h=0; s.l=0; s.c=0;
   s.mlOn=false; s.mhOn=false; s.started=false; s.bucket=-1;
  }

void HtfCloseBar(HtfHt &s)
  {
   s.h0=s.h1; s.l0=s.l1; s.h1=s.h; s.l1=s.l; s.n++;
   if(s.n<2) { s.lastDir=s.tdir; return; }
   double hma=(s.h0+s.h1)*0.5, lma=(s.l0+s.l1)*0.5;
   double hiW=MathMax(s.h0,s.h1), loW=MathMin(s.l0,s.l1);
   if(s.nextTrend==1)
     {
      double base=(s.mlOn?s.maxLow:s.l1);
      s.maxLow=MathMax(loW,base); s.mlOn=true;
      if(hma<s.maxLow && s.c<s.l0)
        { s.tdir=1; s.nextTrend=0; s.minHigh=s.h1; s.mhOn=true; }
     }
   else
     {
      double base=(s.mhOn?s.minHigh:s.h1);
      s.minHigh=MathMin(hiW,base); s.mhOn=true;
      if(lma>s.minHigh && s.c>s.h0)
        { s.tdir=0; s.nextTrend=1; s.maxLow=s.l1; s.mlOn=true; }
     }
   s.lastDir=s.tdir;
  }

void HtfFeed(HtfHt &s, const datetime t, const double o, const double hi, const double lo, const double cl, const int minutes)
  {
   long per=(long)minutes*60;
   long bucket=(((long)t)-1)/per;
   if(!s.started)
     {
      s.o=o; s.h=hi; s.l=lo; s.c=cl; s.bucket=bucket; s.started=true;
      return;
     }
   if(bucket==s.bucket)
     {
      if(hi>s.h) s.h=hi; if(lo<s.l) s.l=lo; s.c=cl;
      return;
     }
   HtfCloseBar(s);
   s.o=o; s.h=hi; s.l=lo; s.c=cl; s.bucket=bucket;
  }

void WinPush(const double h, const double l, const double tr)
  {
   if(gWinN<64){ gHiW[gWinN]=h; gLoW[gWinN]=l; gTrW[gWinN]=tr; gWinN++; return; }
   for(int k=0;k<63;k++){ gHiW[k]=gHiW[k+1]; gLoW[k]=gLoW[k+1]; gTrW[k]=gTrW[k+1]; }
   gHiW[63]=h; gLoW[63]=l; gTrW[63]=tr;
  }
double WinHH(const int len)
  {
   int n=MathMin(len,gWinN); if(n<1) return 0.0;
   int a=gWinN-n; double x=gHiW[a];
   for(int k=a+1;k<gWinN;k++) if(gHiW[k]>x) x=gHiW[k];
   return x;
  }
double WinLL(const int len)
  {
   int n=MathMin(len,gWinN); if(n<1) return 0.0;
   int a=gWinN-n; double x=gLoW[a];
   for(int k=a+1;k<gWinN;k++) if(gLoW[k]<x) x=gLoW[k];
   return x;
  }
double WinSmaH(const int len)
  {
   if(gWinN<len) return EMPTY_VALUE;
   double s=0.0; for(int k=gWinN-len;k<gWinN;k++) s+=gHiW[k];
   return s/len;
  }
double WinSmaL(const int len)
  {
   if(gWinN<len) return EMPTY_VALUE;
   double s=0.0; for(int k=gWinN-len;k<gWinN;k++) s+=gLoW[k];
   return s/len;
  }
double WinSumTR(const int len)
  {
   int n=MathMin(len,gWinN); double s=0.0;
   for(int k=gWinN-n;k<gWinN;k++) s+=gTrW[k];
   return s;
  }

void PushAdx(const int li, const double hi, const double lo, const double cl,
             const double pHi, const double pLo, const double pCl, double &adxNow)
  {
   adxNow=EMPTY_VALUE;
   if(li==0){ gSmTR=hi-lo; gSmP=0; gSmM=0; gDxN=0; gAdxOn=false; return; }
   double up=hi-pHi, dn=pLo-lo, plusDm=0.0, minusDm=0.0;
   if(up>dn && up>0.0) plusDm=up;
   if(dn>up && dn>0.0) minusDm=dn;
   double tr=MathMax(hi-lo, MathMax(MathAbs(hi-pCl), MathAbs(lo-pCl)));
   const int n=14;
   if(li<n-1){ gSmTR+=tr; gSmP+=plusDm; gSmM+=minusDm; return; }
   if(li==n-1){ gSmTR+=tr; gSmP+=plusDm; gSmM+=minusDm; }
   else { gSmTR=gSmTR-gSmTR/n+tr; gSmP=gSmP-gSmP/n+plusDm; gSmM=gSmM-gSmM/n+minusDm; }
   double dx=EMPTY_VALUE;
   if(gSmTR>0.0)
     {
      double pdi=100.0*gSmP/gSmTR, mdi=100.0*gSmM/gSmTR, s=pdi+mdi;
      if(s>0.0) dx=100.0*MathAbs(pdi-mdi)/s;
     }
   if(dx!=EMPTY_VALUE)
     {
      if(gDxN<n){ gDxWin[gDxN]=dx; gDxN++; }
      else { for(int k=0;k<n-1;k++) gDxWin[k]=gDxWin[k+1]; gDxWin[n-1]=dx; }
     }
   if(!gAdxOn)
     {
      if(li>=27 && gDxN==n)
        { double acc=0.0; for(int k=0;k<n;k++) acc+=gDxWin[k]; gAdx=acc/n; gAdxOn=true; adxNow=gAdx; }
     }
   else if(dx!=EMPTY_VALUE) { gAdx=(gAdx*(n-1)+dx)/n; adxNow=gAdx; }
  }

int SizeMult(const int side)
  {
   if(!InpUseBoth) return 1;
   bool m30ok=((side==1 && gM30.lastDir==0) || (side==-1 && gM30.lastDir==1));
   bool h1ok =((side==1 && gH1.lastDir==0)  || (side==-1 && gH1.lastDir==1));
   return (m30ok && h1ok)?2:1;
  }

double SizeOz(const int side)
  {
   int m=SizeMult(side);
   if(!InpCompound) return InpQtyOz*(double)m;
   double rd=gCash*(InpRiskPct/100.0)*(double)m;
   double lots=rd/(slDist*(double)InpContractSizeOz);
   lots=MathMax(InpMinLot, MathFloor(lots/InpLotStep+0.5)*InpLotStep);
   if(InpMaxLot>0.0) lots=MathMin(lots, InpMaxLot);
   return lots*(double)InpContractSizeOz;
  }

bool SignalAlive()
  {
   if(!useDeadExit) return true;
   int n=MathMax(1,(int)MathRound(deadHours*12.0));
   if(gWinN<n) return false;
   return ((WinHH(n)-WinLL(n))>deadRange);
  }

void RecFill(const double px, const double oz, const string why, const datetime t)
  {
   if(oz<=0.0 || gPos==0) return;
   double pnl=(px-gEntryP)*gSide*oz;
   gCash+=pnl; gTradePnl+=pnl; gRemain-=oz;
   if(gCash>gPeak) gPeak=gCash;
   if(gPeak-gCash>gDD) gDD=gPeak-gCash;
   if(gCash<gWorst) gWorst=gCash;
   if(gRemain>1e-12) return;
   gTrades++;
   if(gTradePnl>0.0){ gWins++; gGrossWin+=gTradePnl; }
   else             { gLosses++; gGrossLoss+=-gTradePnl; }
   if(why=="SL") gSlN++;
   else if(why=="TIE_SL"){ gTieN++; gSlN++; }
   else if(why=="TRAIL" || why=="TRAIL_FLAT" || why=="PSL") gTrailN++;
   else if(why=="HT_FLIP") gHtN++;
   else if(why=="YLD") gYldN++;
   else if(why=="DEAD") gDeadN++;
   else if(why=="PERIOD") gPerN++;
   else if(why=="EOD") gEodN++;
   if(InpWriteCsv && gCsv!=INVALID_HANDLE)
      FileWrite(gCsv, IntegerToString(gTrades),
                TimeToString(gEntryTime,TIME_DATE|TIME_MINUTES),
                TimeToString(t,TIME_DATE|TIME_MINUTES),
                (gSide==1?"LONG":"SHORT"),
                IntegerToString(gMult),
                DoubleToString(gOz,2),
                DoubleToString(gEntryP,gDigits), DoubleToString(px,gDigits),
                why, DoubleToString(gTradePnl,2), DoubleToString(gCash,2),
                (gTp1Hit?"1":"0"));
   gPos=0; gRemain=0; gTradePnl=0; gSide=0; gOz=0; gMult=1;
  }

void CloseAll(const double px, const string why, const datetime t)
  {
   if(gPos==0) return;
   RecFill(px,gRemain,why,t);
  }

void OpenPos(const int side, const double fillPx, const datetime t,
             const double hi, const double lo)
  {
   int m=SizeMult(side);
   double oz=SizeOz(side);
   if(oz<=0.0) return;
   gPos=side; gSide=side; gEntryP=fillPx; gEntryTime=t;
   gLastEntry=gBarIndex; gTp1Hit=false; gTp1Bar=gBarIndex;
   gOz=oz; gRemain=oz; gMult=m; gTradePnl=0.0; gRedFrom=-1;
   gRunHH=hi; gRunLL=lo;
   if(m>=3) gN3++;
   else if(m==2) gNA++;
   else gNC++;
   if(side==1){ gHadBuy=true;  gRunnerPeak=hi;   gTrailSL=fillPx+beDist; }
   else       { gHadSell=true; gRunnerValley=lo; gTrailSL=fillPx-beDist; }
  }

void EndPeriod(const datetime t, const double px)
  {
   if(gPos!=0) CloseAll(px, "PERIOD", t);
   double profit=gCash-gPeriodStartCash;
   if(profit>0.0)
     {
      double wd=InpWdFraction*profit;
      gBanked+=wd;
      gCash=gPeriodStartCash+(1.0-InpWdFraction)*profit;
     }
   gPeriodStart=t;
   gPeriodStartCash=gCash;
  }

void ProcessBar(const MqlRates &bar, const bool tradeOn)
  {
   gBarIndex++;
   HtfFeed(gM30, bar.time, bar.open, bar.high, bar.low, bar.close, 30);
   HtfFeed(gH1,  bar.time, bar.open, bar.high, bar.low, bar.close, 60);

   if(tradeOn && InpQuarter)
     {
      if(gPeriodStart==0) { gPeriodStart=bar.time; gPeriodStartCash=gCash; }
      else if((bar.time-gPeriodStart)>=(datetime)InpPeriodDays*86400)
         EndPeriod(bar.time, bar.close);
     }

   double tr = (!gHavePrev ? bar.high-bar.low
                           : MathMax(bar.high-bar.low,
                             MathMax(MathAbs(bar.high-gPrevClose),
                                     MathAbs(bar.low -gPrevClose))));
   WinPush(bar.high, bar.low, tr);

   double hma=WinSmaH(amplitude);
   double lma=WinSmaL(amplitude);
   double hiW=WinHH(amplitude);
   double loW=WinLL(amplitude);
   int    tdirNow=0;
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
   else tdirNow=0;

   const bool ht2prev=(gBarIndex==0?false:(gTdir==0));
   const bool ht2bear=(gBarIndex==0?false:(gTdir==1));
   gPrevTdir=gTdir;
   gTdir=tdirNow;

   double adxNow=EMPTY_VALUE;
   PushAdx(gBarIndex, bar.high, bar.low, bar.close,
           gPrevHigh, gPrevLow, gPrevClose, adxNow);
   const double adxPrev=gPrevAdx;
   gPrevAdx=adxNow;

   double atrSum=WinSumTR(14);
   double hh=WinHH(14), ll=WinLL(14);
   double chopNow=EMPTY_VALUE;
   if(hh!=ll && atrSum>0.0)
      chopNow=100.0*MathLog(atrSum/(hh-ll))/MathLog(14.0);
   const double chopPrev=gPrevChop;
   gPrevChop=chopNow;
   double moveRange=WinHH(movLB)-WinLL(movLB);

   const bool adxOK =(adxPrev==EMPTY_VALUE || !MathIsValidNumber(adxPrev)) ? true  : (adxPrev>=minADX);
   const bool chopOK=(chopPrev==EMPTY_VALUE || !MathIsValidNumber(chopPrev)) ? false : (chopPrev<chopTh);
   const bool movOK =(moveRange>=movMin);
   const bool fok   =adxOK && chopOK && movOK;
   const bool canEnter=(gBarIndex>=200) && ((gBarIndex-gLastEntry)>=cooldown);
   const bool htNowBull=(tdirNow==0);
   const bool htNowBear=(tdirNow==1);
   const bool wantLong =ht2prev && !gHadBuy  && (!noReverse || htNowBull);
   const bool wantShort=ht2bear && !gHadSell && (!noReverse || htNowBear);

   double uPts=0.0;
   if(gPos!=0 && !gTp1Hit) uPts=(bar.close-gEntryP)*gPos;
   if(gPos!=0 && !gTp1Hit)
     {
      if(uPts<0.0){ if(gRedFrom<0) gRedFrom=gBarIndex; }
      else gRedFrom=-1;
     }
   else gRedFrom=-1;
   const int  redLen =(gRedFrom<0?0:gBarIndex-gRedFrom);
   const bool usdOk  =useBleedUsd  && (uPts<=-bleedUsd);
   const bool timeOk =useBleedTime && (redLen>=bleedBars);
   const bool yieldOn=useBleedUsd || useBleedTime;
   const bool yldReady=(gBarIndex>=200) && fok
                      && ((gPos==1 && wantShort) || (gPos==-1 && wantLong));
   const bool yieldFire=yieldOn && !gTp1Hit && gPos!=0 && yldReady
                      && (usdOk || timeOk);

   if(tradeOn && yieldFire)
     {
      CloseAll(bar.close,"YLD",bar.time);
      gRedFrom=-1;
      if(ht2bear) gHadBuy=false;
      if(ht2prev) gHadSell=false;
      if(wantLong && SignalAlive()) OpenPos(1, bar.open+spreadE+slippage, bar.time, bar.high, bar.low);
      else if(wantShort && SignalAlive()) OpenPos(-1, bar.open-spreadE-slippage, bar.time, bar.high, bar.low);
      if(ht2bear) gHadBuy=false;
      if(ht2prev) gHadSell=false;
     }

   if(gPos!=0 && !gTp1Hit)
     {
      if(bar.high>gRunHH) gRunHH=bar.high;
      if(bar.low<gRunLL)  gRunLL=bar.low;
     }
   const int deadBarsN = MathMax(1,(int)MathRound(deadHours*12.0));
   const bool deadFire = useDeadExit && tradeOn && gPos!=0 && !gTp1Hit && !yieldFire
                      && ((gBarIndex-gLastEntry+1)>=deadBarsN)
                      && ((gRunHH-gRunLL)<deadRange);
   if(deadFire)
     {
      CloseAll(bar.close,"DEAD",bar.time);
      gRedFrom=-1;
      if(ht2bear) gHadBuy=false;
      if(ht2prev) gHadSell=false;
     }

   if(gPos==0 && canEnter && fok && SignalAlive())
     {
      if(wantLong)
        {
         if(tradeOn) OpenPos(1, bar.open+spreadE+slippage, bar.time, bar.high, bar.low);
         else        gHadBuy=true;
        }
      else if(wantShort)
        {
         if(tradeOn) OpenPos(-1, bar.open-spreadE-slippage, bar.time, bar.high, bar.low);
         else        gHadSell=true;
        }
      if(ht2bear) gHadBuy=false;
      if(ht2prev) gHadSell=false;
     }

   if(tradeOn && gPos==1)
     {
      if(!gTp1Hit)
        {
         bool hitSL=(bar.low  <= gEntryP-slDist);
         bool hitTP=(bar.high >= gEntryP+tpDist);
         if(hitSL && hitTP) CloseAll(gEntryP-slDist,"TIE_SL",bar.time);
         else if(hitSL)     CloseAll(gEntryP-slDist,"SL",bar.time);
         else if(hitTP)
           {
            if(InpMode==1)
              {
               int sd=gPos;
               int savedLast=gLastEntry;
               CloseAll(gEntryP+tpDist,"TP1_FULL",bar.time);
               OpenPos(sd, gEntryP+tpDist+spreadE, bar.time, bar.high, bar.low);
               gLastEntry=savedLast;
               gOz=2.0; gRemain=2.0; gTp1Hit=true; gTp1Bar=gBarIndex; gTp1N++;
               gRunnerPeak=bar.high; gTrailSL=gEntryP-InpPressSL;
              }
            else
              {
               gTp1Hit=true; gTp1Bar=gBarIndex; gTp1N++;
               gRemain=gOz;
               gRunnerPeak=bar.high; gTrailSL=gEntryP+beDist;
              }
           }
        }
      else
        {
         int bs=gBarIndex-gTp1Bar;
         gRunnerPeak=MathMax(gRunnerPeak,bar.high);
         if(bs<delayBars)
           {
            if(bar.low<=gTrailSL) CloseAll(gTrailSL,"PSL",bar.time);
           }
         else
           {
            double adv=gRunnerPeak-gEntryP;
            int steps=(adv>=trailAdv?(int)MathFloor((adv-trailAdv)/trailAdv)+1:0);
            double want=MathMax(gTrailSL, gEntryP+beDist+steps*trailSize);
            want=MathMin(want, gRunnerPeak-minDist);
            if(want>=bar.close-0.01)
               CloseAll(bar.close,"TRAIL_FLAT",bar.time);
            else
              {
               gTrailSL=want;
               if(bar.low<=gTrailSL) CloseAll(gTrailSL,"TRAIL",bar.time);
              }
           }
        }
     }
   else if(tradeOn && gPos==-1)
     {
      if(!gTp1Hit)
        {
         bool hitSL=(bar.high >= gEntryP+slDist);
         bool hitTP=(bar.low  <= gEntryP-tpDist);
         if(hitSL && hitTP) CloseAll(gEntryP+slDist,"TIE_SL",bar.time);
         else if(hitSL)     CloseAll(gEntryP+slDist,"SL",bar.time);
         else if(hitTP)
           {
            if(InpMode==1)
              {
               int sd=gPos;
               int savedLast=gLastEntry;
               CloseAll(gEntryP-tpDist,"TP1_FULL",bar.time);
               OpenPos(sd, gEntryP-tpDist-spreadE, bar.time, bar.high, bar.low);
               gLastEntry=savedLast;
               gOz=2.0; gRemain=2.0; gTp1Hit=true; gTp1Bar=gBarIndex; gTp1N++;
               gRunnerValley=bar.low; gTrailSL=gEntryP+InpPressSL;
              }
            else
              {
               gTp1Hit=true; gTp1Bar=gBarIndex; gTp1N++;
               gRemain=gOz;
               gRunnerValley=bar.low; gTrailSL=gEntryP-beDist;
              }
           }
        }
      else
        {
         int bs=gBarIndex-gTp1Bar;
         gRunnerValley=MathMin(gRunnerValley,bar.low);
         if(bs<delayBars)
           {
            if(bar.high>=gTrailSL) CloseAll(gTrailSL,"PSL",bar.time);
           }
         else
           {
            double dec=gEntryP-gRunnerValley;
            int steps=(dec>=trailAdv?(int)MathFloor((dec-trailAdv)/trailAdv)+1:0);
            double want=MathMin(gTrailSL, gEntryP-beDist-steps*trailSize);
            want=MathMax(want, gRunnerValley+minDist);
            if(want<=bar.close+spreadE+0.01)
               CloseAll(bar.close,"TRAIL_FLAT",bar.time);
            else
              {
               gTrailSL=want;
               if(bar.high>=gTrailSL) CloseAll(gTrailSL,"TRAIL",bar.time);
              }
           }
        }
     }

   if(tradeOn)
     {
      double eq=gCash;
      if(gPos!=0)
        {
         double wp=(gPos==1?bar.low:bar.high);
         eq=gCash+(wp-gEntryP)*gPos*gRemain;
        }
      if(eq>gPeak) gPeak=eq;
      if(gPeak-eq>gDD) gDD=gPeak-eq;
      if(eq<gWorst) gWorst=eq;
     }
   gPrevClose=bar.close; gPrevHigh=bar.high; gPrevLow=bar.low; gHavePrev=true;
  }

bool InSeries(const datetime t) { return (InpSeriesStart==0 || t>=InpSeriesStart); }

void OnNewBar()
  {
   MqlRates r[];
   ArraySetAsSeries(r,false);
   int want=gWarmed ? 8 : InpLookbackBars;
   int n=CopyRates(gSym,PERIOD_CURRENT,0,want,r);
   if(n<3) return;
   if(!gWarmed)
     {
      gTestStart=r[n-1].time;
      int warm=0;
      for(int i=0;i<n-1;i++)
        {
         if(!InSeries(r[i].time)) continue;
         ProcessBar(r[i], false);
         warm++;
        }
      gWarmed=true;
      gLastClosed=r[n-2].time;
      Print("DASH13-FINAL warm bars=",warm,
            " first=",TimeToString(r[0].time,TIME_DATE|TIME_MINUTES),
            " lastClosed=",TimeToString(gLastClosed,TIME_DATE|TIME_MINUTES));
      return;
     }
   int lastClosedIdx=n-2;
   for(int i=0;i<=lastClosedIdx;i++)
     {
      if(r[i].time>gLastClosed && InSeries(r[i].time))
         ProcessBar(r[i], true);
     }
   gLastClosed=r[lastClosedIdx].time;
  }

string SizeName()
  {
   if(InpUseBoth) return "2-if-both (0.02 if M30+H1 else 0.01)";
   return "all 0.01 lot";
  }

void UpdateComment()
  {
   double pf=(gGrossLoss>0.0?gGrossWin/gGrossLoss:0.0);
   double wr=(gTrades>0?100.0*gWins/gTrades:0.0);
   string sd=(gPos==1?"LONG":(gPos==-1?"SHORT":"FLAT"));
   Comment(StringFormat(
      "DASH-13 FINAL ST  v1.500  VIRTUAL\n"
      "Size=%s  compound=%s  quarter=%s\n"
      "Cash=$%.2f  banked=$%.2f  DD=$%.2f  worst=$%.2f%s\n"
      "Trades=%d  C/2/3=%d/%d/%d  WR=%.1f%%  PF=%.2f\n"
      "SL=%d TRAIL=%d HT=%d YLD=%d DEAD=%d\n"
      "Side=%s  oz=%.2f  mult=%d",
      SizeName(), (InpCompound?"ON":"OFF"), (InpQuarter?"ON 75/25":"OFF"),
      gCash, gBanked, gDD, gWorst, (gWorst<900.0?"  <900":""),
      gTrades, gNC, gNA, gN3, wr, pf,
      gSlN, gTrailN, gHtN, gYldN, gDeadN,
      sd, gOz, gMult));
  }

int OnInit()
  {
   gSym=_Symbol;
   gDigits=(int)SymbolInfoInteger(gSym,SYMBOL_DIGITS);
   gCash=InpStartEquity; gPeak=gCash; gDD=0; gWorst=gCash; gBanked=0;
   gTrades=gWins=gLosses=0; gGrossWin=gGrossLoss=0;
   gSlN=gTrailN=gHtN=gTieN=gEodN=gTp1N=gYldN=gDeadN=gPerN=0;
   gNA=gNC=gN3=0; gRedFrom=-1;
   gPos=0; gSide=0; gRemain=0; gBarIndex=-1;
   gTdir=0; gNextTrend=0; gMaxLowOn=false; gMinHighOn=false;
   gHadBuy=false; gHadSell=false; gLastEntry=0;
   gWarmed=false; gLastBar=0; gLastClosed=0; gTestStart=0;
   gAdxOn=false; gDxN=0; gPrevAdx=EMPTY_VALUE; gPrevChop=EMPTY_VALUE;
   gHavePrev=false; gWinN=0; gPeriodStart=0; gPeriodStartCash=gCash;
   HtfInit(gM30); HtfInit(gH1);
   if(InpWriteCsv)
     {
      FolderCreate("QF_DASH13_ST");
      gCsv=FileOpen("QF_DASH13_ST/Ledger.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
      if(gCsv!=INVALID_HANDLE)
         FileWrite(gCsv,"trade","entry_time","exit_time","side","mult","oz","entry","exit","reason","pnl","cash","tp1");
     }
   Print("=========================================================");
   Print("QF_DASH13_FINAL_ST  size=",SizeName(),
         "  compound=",(InpCompound?"ON":"OFF"),
         "  quarter=",(InpQuarter?"ON":"OFF"));
      Print("  v1.610 NEW  Mode1 SINGLE / Mode2 DOUBLE  24/24  yld-cd OFF  dead+entry  HT OFF");
   Print("  risk%=",DoubleToString(InpRiskPct,1),"  maxLot=",DoubleToString(InpMaxLot,2),
         "  start $",DoubleToString(InpStartEquity,0));
   Print("  orders=NONE (virtual). Not A2 magic 260816.");
   Print("=========================================================");
   return INIT_SUCCEEDED;
  }

void OnTick()
  {
   datetime cur=iTime(gSym,PERIOD_CURRENT,0);
   if(cur==0 || cur==gLastBar) return;
   gLastBar=cur;
   OnNewBar();
  }

double OnTester()
  {
   if(gPos!=0)
      CloseAll(iClose(gSym,PERIOD_CURRENT,0),"EOD",TimeCurrent());
   double pf=(gGrossLoss>0.0?gGrossWin/gGrossLoss:0.0);
   double wr=(gTrades>0?100.0*gWins/gTrades:0.0);
   double net=gCash-InpStartEquity+gBanked;
   Print("=============== DASH-13 FINAL RESULT =======================");
   Print("  size=",SizeName()," compound=",(InpCompound?"ON":"OFF"),
         " quarter=",(InpQuarter?"ON":"OFF"));
   PrintFormat("  trades=%d  C/2oz/3oz=%d/%d/%d  WR=%.2f%%  PF=%.3f",gTrades,gNC,gNA,gN3,wr,pf);
   PrintFormat("  net=$%.2f  working=$%.2f  banked=$%.2f  DD=$%.2f  worst=$%.2f",
               net,gCash,gBanked,gDD,gWorst);
   PrintFormat("  exits SL=%d TRAIL=%d HT=%d YLD=%d DEAD=%d PERIOD=%d",
               gSlN,gTrailN,gHtN,gYldN,gDeadN,gPerN);
   Print("  BOOK=FLATTEN (through-market at bar close). Not FILE.");
   Print("  Target GOLD flatten pSL1.5 +$8770 / DD $494 / floor $901");
   Print("  Target QF    flatten pSL1.5 +$10074 / DD $495 / floor $920");
   Print("  If net looks like +$15k/+28k on 2020-2026 you compiled the FILE ST by mistake.");
   Print("  PressSL=",DoubleToString(InpPressSL,1)," from NEW fill. First SL still ",DoubleToString(slDist,0),".");
   Print("  NOT live. Do not attach to 89107596 or 91193150.");
   Print("=========================================================");
   return net;
  }

void OnDeinit(const int reason)
  {
   if(gCsv!=INVALID_HANDLE){ FileClose(gCsv); gCsv=INVALID_HANDLE; }
   Comment("");
   Print("QF_DASH13_FINAL_ST DEINIT reason=",reason);
  }
