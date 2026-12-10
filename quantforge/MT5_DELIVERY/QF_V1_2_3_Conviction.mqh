// QF_V1_2_3_Conviction.mqh
// =====================================================================
// QuantForge V1.2.3 Full Stack — conviction tier classification (shared include)
//
// Implements (causal, shift-1):
//   trend_ali: Hull MA length=360 slope; compares hma[i] vs hma[i-2].
//              Returns +1 (slope up), -1 (slope down), 0 (warmup).
//   ravand:     MTF Heikin-Ashi confirmation on 18-minute and 60-minute
//              resamples of M5 (bucket alignment to per_sec wall-clock
//              modulo, matching pandas label=right,closed=right resample
//              on UTC+3 server time). Returns +1 if BOTH bullish,
//              -1 if BOTH bearish, else 0. Causal: reads only last
//              COMPLETED HTF bar strictly before the decision bar.
//   ClassifyTier(i_entry,side): returns 1 (Tier A), 2 (Tier B BLOCKED),
//              3 (Tier C) using decision bar = i_entry-1.
//
// Performance: HMA precomputed in O(n*p) not O(n*p^2) — safe for 5000 bars
// per tick on a 1 GHz MT5 terminal.
//
// IMPORTANT: bit-exact with core/conviction_filters.py. If you change any
// parameter, bump V1_2_3_PARITY_VERSION and rerun scripts/run_project_audit.py
// to re-verify Python parity.
// =====================================================================
#ifndef QF_V123_CONVICTION_MQH
#define QF_V123_CONVICTION_MQH

#define V1_2_3_PARITY_VERSION "1.230"

// --- Frozen parameters ---------------------------------------------------
input int    InpTrendAliHmaLength   = 360;  // = 60*6 M5 bars ~ 30 hours
input int    InpTrendAliCompareShift= 2;
input int    InpRavandH1Minutes     = 60;
input int    InpRavandM18Minutes    = 18;

// --- Cached state (filled once per ComputeConviction call) --------------
double g_ta[];     // trend_ali per M5 bar (+1/-1/0)
int    g_rv[];     // ravand (M18 == H1) per M5 bar (+1/-1/0)
int    g_conv_n;   // number of bars the cache is valid for

// ---------- WMA on an array, precomputed into out[] ----------------------
// out[i] = WMA(x, i, p) for i >= p-1, else EMPTY_VALUE.
// Straight O(n*p). For p=360, n=5000 this is ~1.8M ops — instant in MQL5.
void WMA_array(const double &x[], int n, int p, double &out[]){
   ArrayResize(out,n); ArrayInitialize(out,EMPTY_VALUE);
   if(p<1||n<p) return;
   double denom=p*(p+1.0)/2.0;
   for(int i=p-1;i<n;i++){
      double num=0.0;
      for(int k=0;k<p;k++) num += (k+1)*x[i-p+1+k];
      out[i]=num/denom;
   }
}

// ---------- HMA on an array, precomputed into out[] ----------------------
// HMA(p) = WMA( 2*WMA(p/2) - WMA(p), sqrt(p) )
void HMA_array(const double &x[], int n, int p, double &out[]){
   ArrayResize(out,n); ArrayInitialize(out,EMPTY_VALUE);
   if(p<1) return;
   int h=MathMax(1,p/2);
   int sq=(int)MathSqrt(p);
   double wf[], wh[];
   WMA_array(x,n,p,wf);
   WMA_array(x,n,h,wh);
   double diff[]; ArrayResize(diff,n); ArrayInitialize(diff,EMPTY_VALUE);
   int start=MathMax(p-1,h-1);
   for(int i=start;i<n;i++){
      if(wf[i]==EMPTY_VALUE||wh[i]==EMPTY_VALUE){ diff[i]=EMPTY_VALUE; continue; }
      diff[i]=2*wh[i]-wf[i];
   }
   // Final WMA over diff with period sq.
   WMA_array(diff,n,sq,out);
}

// ---------- trend_ali: +1 if hma[i] > hma[i-shift], else -1 -------------
void ComputeTrendAli(const double &cl[], int n, int len, int shift, double &ta[]){
   ArrayResize(ta,n); ArrayInitialize(ta,0);
   double hma[]; HMA_array(cl,n,len,hma);
   for(int i=len+shift;i<n;i++){
      if(hma[i]==EMPTY_VALUE||hma[i-shift]==EMPTY_VALUE){ ta[i]=0; continue; }
      ta[i]=(hma[i]>hma[i-shift]?1.0:-1.0);
   }
}

// ---------- Ravand: HTF HA resample aligned to per_sec wall-clock buckets.
// We bucket M5 bars by t mod per_sec (server time), exactly matching
// pandas resample(label='right',closed='right'). At the CLOSE of each HTF
// bucket (i.e. the first M5 bar whose time falls in a new bucket) we
// finalize the prior HTF bar's HA candle and propagate its +1/-1 to all
// subsequent M5 bars until the next HTF close. The in-progress bucket
// is NEVER exposed (causal).
void ComputeRavand(const MqlRates &r[], int n, int htf_minutes, int &out[]){
   ArrayResize(out,n); ArrayInitialize(out,0);
   if(n<50) return;
   int per_sec=htf_minutes*60;

   double htf_o=0,htf_h=0,htf_l=0,htf_c=0;
   bool   htf_open=false;
   long   htf_bucket=-1;
   double hao=0,hac=0;
   bool   ha_init=false;
   int    last_completed=0;   // +1/-1/0 of the most recently COMPLETED HTF bar

   for(int i=0;i<n;i++){
      datetime t=r[i].time;
      long sec=(long)t;
      long bucket = (sec - 1) / per_sec;   // CP-C-022: closed='right' bucketing.
      // A bar stamped exactly on the HTF boundary belongs to the CLOSING bucket,
      // matching pandas resample(label='right', closed='right') in
      // core/conviction_filters.py. Plain sec/per_sec is closed='left' and put
      // boundary bars one bucket too late.

      if(!htf_open){
         htf_o=r[i].open; htf_h=r[i].high; htf_l=r[i].low; htf_c=r[i].close;
         htf_bucket=bucket; htf_open=true;
      } else if(bucket==htf_bucket){
         if(r[i].high>htf_h) htf_h=r[i].high;
         if(r[i].low<htf_l)  htf_l=r[i].low;
         htf_c=r[i].close;
      } else {
         // Finalize the HTF bar that just ended
         double hac_new=(htf_o+htf_h+htf_l+htf_c)/4.0;
         double hao_new = ha_init ? (hao+hac)/2.0 : (htf_o+htf_c)/2.0;
         last_completed = (hac_new>hao_new?1:-1);
         hao=hao_new; hac=hac_new; ha_init=true;
         // Start new bucket with current bar
         htf_o=r[i].open; htf_h=r[i].high; htf_l=r[i].low; htf_c=r[i].close;
         htf_bucket=bucket;
      }
      out[i]=last_completed;
   }
}

// ---------- Master: compute g_ta[] and g_rv[] for the whole window -----
// Must be called once per OnNewBar after CopyRates. After this, TierOf()
// is valid for any entry_bar_idx.
void ComputeConviction(const MqlRates &r[], int n, int &tier[]){
   ArrayResize(tier,n); ArrayInitialize(tier,0);
   if(n<400) return;
   double cl[]; ArrayResize(cl,n);
   for(int i=0;i<n;i++) cl[i]=r[i].close;
   double ta[]; ComputeTrendAli(cl,n,InpTrendAliHmaLength,InpTrendAliCompareShift,ta);
   int rv18[]; ComputeRavand(r,n,InpRavandM18Minutes,rv18);
   int rv60[]; ComputeRavand(r,n,InpRavandH1Minutes,rv60);
   g_conv_n=n;
   ArrayResize(g_ta,n); ArrayResize(g_rv,n);
   for(int i=0;i<n;i++){
      g_ta[i]=ta[i];
      g_rv[i]=(rv18[i]==rv60[i]?rv18[i]:0);
   }
}

// ---------- Tier classification at entry bar i_entry (side = +1/-1) ----
// Decision bar = i_entry - 1 (causal shift: signal fires at bar open,
// indicators must only read bars that are CLOSED before that open).
int TierOf(int i_entry, int side){
   int j=i_entry-1;
   if(j<1) return 3;
   double ta=(j<g_conv_n?g_ta[j]:0);
   int    rv=(j<g_conv_n?g_rv[j]:0);
   int want=side;
   bool ta_match=(ta==want);
   bool rv_match=(rv==want);
   bool rv_oppose=(rv==-want);
   if(ta_match && rv_match) return 1;
   if(ta_match && rv_oppose) return 2;   // PERMANENT BLOCK (Tier-B, M1)
   return 3;
}

#endif // QF_V123_CONVICTION_MQH
