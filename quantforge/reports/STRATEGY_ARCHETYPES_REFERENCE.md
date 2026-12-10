# Universal Strategy Archetypes Reference

**Purpose:** A designer's handbook for the classic quantitative/discretionary
strategy families — what their edge is, where they break, what market structure
they require, and how they behave under compounding. Use this when sketching new
QuantForge engines or deciding which archetype fits a new instrument/TF.

_This is not original research; it is the standard taxonomy used in systematic
trading. Each entry includes notes on how QuantForge V1.x maps to it._

---

## How to read an archetype

Every strategy is defined by four things:
1. **Edge source** — what specific, persistent market inefficiency it harvests.
2. **Temporal footprint** — typical holding period, trade frequency.
3. **Payoff shape** — WR × R:R profile (how it wins/loses).
4. **Failure mode** — the exact market condition where it bleeds.

A strategy that does not have a clear answer to (1) is not a strategy; it's a
lookup table of past patterns.

---

## Archetype 1 — Trend Following / Momentum

**Other names:** Time-series momentum, CTA, breakout, trend-continuation.

**Examples:** Turtle trading, Donchian channel breakout, MA-crossover, HalfTrend
(the V1.2/V1.2.3 core engine belongs here), ATR-channel breakout, MACD divergence.

**Edge source:**
- Behavioral: anchoring, herding, confirmation bias → price underreacts to
  new information initially then overshoots as participants pile in.
- Structural: fund mandates, CTAs and risk-parity rebalancing create
  self-reinforcing flows once a trend establishes.
- Volatility clustering: trending periods cluster (Hurst H > 0.5 over short horizons).

**How it makes money:**
- Cuts losses quickly (tight stops), lets winners run via trailing exits.
- Win rate typically 35–50%; R:R typically 1.5–3.0. The distribution is
  **right-skewed** (many small losses, a few very large wins).

**Suited for:**
- Liquid macro instruments with sustained narrative: commodities (gold, oil),
  index futures (NQ, ES, DAX), major pairs during trends, crypto in bull/bear cycles.
- M15–D1 timeframes; V1.2.3 operates M5 but holds 30 min – 6 hrs so it is an
  intraday-trend microcosm of the same archetype.
- Markets with low transaction cost relative to ATR.

**Fatal weaknesses:**
- **Chop / range-bound markets** — gets stopped out repeatedly ("death by a thousand cuts"). This is why V1.2.3 has movement filter + extension cap.
- **Whipsaws after news** — sharp reversals trigger entries then stop out.
- **Late-cycle exhaustion** — entry right as the trend ends is the cost of doing business; must be small relative to runner profits.

**Money management:**
- Compounding works **very well** here (right-skewed returns → anti-martingale is optimal).
- Half-Kelly is usually 0.3–0.5× edge fraction for realistic trend systems; we use ~1/7 Kelly for safety.
- Periodic profit-taking (V1.2.3's 75/25 quarterly WD) is recommended to reset size before a mean-reverting quarter.

**QuantForge map:** V1.2.2 vanilla, V1.2.3 Full Stack, V1.3-RC1 are all trend-continuation engines.

---

## Archetype 2 — Mean Reversion

**Other names:** Range trading, statistical arbitrage (single-instrument version), swing-reversion, Bollinger fade, RSI extreme, VWAP reversion.

**Edge source:**
- Overreaction to order flow: liquidity demand (large trades) pushes price past
  short-term fair value; market makers absorb inventory and mean-revert.
- Inventory effects around known levels (VWAP, previous close, opening range, option expiries).
- Stops clustered at round numbers get run and then price reverts.

**How it makes money:**
- Buys near support, sells near resistance; takes profit when price returns to mean.
- Win rate typically 55–70%; R:R typically 0.5–1.2. **Left-skewed** payoff
  (frequent small wins, occasional large loss when a trend begins).
- Many variations scale into losing positions (martingale) — **never** do this.

**Suited for:**
- Ranging / low-volatility regimes: FX majors in Asian session, equities around
  VWAP on non-news days, stable calendar-spread relationships.
- Higher frequencies (M1–M15) where microstructure inefficiencies dominate over macro narrative.
- Instruments with tight spreads and deep order books.

**Fatal weaknesses:**
- **Trend initiation** — the reversion bet is wrong; price doesn't come back.
  One trending day can erase a month of small wins.
- **News/event gaps** — the "mean" has moved, the old level is now the wrong side.
- **Transaction cost sensitivity** — high turnover means small edge per trade
  must overcome spread/commission; a 0.1 pip spread increase can flip PF < 1.

**Money management:**
- Compounding is **dangerous** here because the distribution has a fat left tail;
  a single unstopped trend day can wipe out the account.
- Use **fixed fractional risk** (no compounding), smaller per-trade risk (0.25–0.8%),
  hard time-based stop, and strictly capped loss per day.
- Never martingale (adding to losers). Ever.

**QuantForge status:** Not yet built. Candidate engine for low-ER (chop) regimes
as part of a regime-switching meta-layer.

---

## Archetype 3 — Carry / Yield

**Other names:** Rollover harvesting, FX carry trade, dividend capture, basis trade.

**Edge source:**
- Persistent interest-rate differential between two currencies (or funding/spot in futures).
- You are paid to hold a position; price movement is secondary.

**How it makes money:**
- Long high-yield currency, short low-yield; daily positive swap accumulates.
- Win rate ~60–80% during calm markets; R:R < 1 (small daily gains, occasional
  massive drawdown when risk-off hits and everyone unwinds — "up the stairs, down the elevator").

**Suited for:**
- FX pairs with large interest-rate differentials (historically AUD/JPY, EM pairs).
- Futures calendar spreads with positive roll.
- H1+ timeframes; requires holding through rollovers.

**Fatal weaknesses:**
- **Crash risk** — carry-unwind events (2007 JPY, 2015 CHF, 2020 COVID) cause 5–20σ moves.
- The edge is visible to everyone; crowded trades unwind violently.

**Money management:**
- Compounding dangerous due to crash risk; conservative fixed sizing.
- Must have a hard volatility-stop or correlation-filter to exit during crises.

**QuantForge map:** Not in scope. V1.2.3 explicitly flattens before rollover (X04),
which is the **opposite** of harvesting swap — we close long gold BECAUSE
gold has negative long swap. Carry is a different edge.

---

## Archetype 4 — Breakout / Expansion (Volatility)

**Other names:** Open-range breakout (ORB), news strangle/vol capture, range-expansion.

**Edge source:**
- After a period of compression (tight range, low vol), the next directional
  move is larger than expected — either from stops being triggered, delta-hedging
  by option market makers, or genuine information arrival.

**How it makes money:**
- Places buy-stop/sell-stop orders on both sides of a compression zone; whichever
  side triggers runs to a measured-move target.
- WR 40–55%, R:R 1.2–2.0; right-skewed.

**Suited for:**
- Opening ranges of equity/crypto sessions.
- Pre-news strangles (but requires careful slippage modeling).
- Bollinger Band squeeze patterns on M5–M15.

**Fatal weaknesses:**
- **False breakouts** ("stop runs") — price pierces the range, runs stops, then reverts.
- **Slippage on the breakout** — real fills are well outside the order price in fast markets.

**QuantForge map:** I07 (max extension cap) explicitly FIGHTS this archetype — it
blocks signals that are too far from the MA band, which is exactly the post-breakout
expansion zone. There is research room here for a separate ORB engine.

---

## Archetype 5 — Scalping / Market-Making

**Other names:** Liquidity provision, rebate trading, HFT (extreme end).

**Edge source:**
- Earning the bid-ask spread + exchange rebates for providing liquidity.
- Very short-term inventory imbalances mean-revert in seconds to minutes.

**How it makes money:**
- Posts bids/offers, captures spread + rebate; controls inventory with strict time/skew rules.
- WR > 70%; R:R << 1; huge volume.

**Suited for:**
- HFT-grade infrastructure (colocation, sub-ms).
- Retail scalping (manual or 1–5 min) is a watered-down version that mostly loses to fees.

**Fatal weaknesses:**
- **Adverse selection** — getting run over by an informed order.
- **Costs dominate** — any edge is < 1 tick; commission/slippage destroys it unless you're the fastest.

**QuantForge map:** Not suitable for M5 retail execution; no plan to implement.

---

## Archetype 6 — News / Event-Driven

**Other names:** Trading the number, post-NFP drift, earnings gaps.

**Edge source:**
- Systematic underreaction to macro news or earnings; drift in the direction of the surprise for hours to days.

**How it makes money:**
- Pre-positioned or entered immediately after news; holds for the drift period.
- WR variable (45–60%); R:R 1–3; fat-tailed both ways.

**Suited for:**
- Scheduled events (NFP, CPI, FOMC, earnings, OPEC).
- Requires real-time news feed and sophisticated slippage model — fills between
  the headline and you are terrible.

**Fatal weaknesses:**
- **Spread blowouts** at news time make theoretical P&L unachievable.
- Reporters' headlines and algos react faster than any retail platform.

**QuantForge map:** V1.2.3 does NOT trade news — we trade the trend that develops
after. Rollover flat (X04) is at 20:55 UTC, well away from major news windows.
Event-driven is a separate engine; would need a dedicated cost/spread model that
varies per-minute around news events.

---

## Archetype 7 — Pattern / Technical Discretionary

**Other names:** Chart patterns, S/R, Wyckoff, Elliott Wave, harmonic patterns, ICT/SMC.

**Edge source:**
- Self-fulfilling prophecy: enough traders see the same level and act on it.
- Some traders do have genuine tape-reading skill (rare; not mechanical).

**How it makes money:**
- Highly variable; depends on the practitioner. Systematic versions reduce to
  rule-based variants of Archetypes 1 or 2.

**Suited for:**
- Discretionary traders; not well-suited to full automation unless the pattern
  can be quantified (in which case it becomes 1 or 2).

**Fatal weaknesses:**
- Overfitting, confirmation bias, inconsistent execution.
- Cannot be backtested without precise, objective rule codification.

**QuantForge map:** We do not build these. The TIA band + body-breakout can be
viewed as a quantified S/R breakout (Pattern → Archetype 1).

---

## Archetype 8 — Relative Value / Statistical Arbitrage

**Other names:** Pairs trading, basket arb, index arbitrage.

**Edge source:**
- Two co-integrated instruments diverge from their historical relationship;
  long the underperformer, short the outperformer, wait for convergence.

**How it makes money:**
- Market-neutral (delta zero); profits from convergence regardless of direction.
- WR 55–70%, R:R 0.8–1.5; left-skewed when cointegration breaks.

**Suited for:**
- Equity pairs (e.g. V/MA, KO/PEP), ETF vs constituents, futures calendar spreads.
- Requires significant capital for shorting, stock loan, and multi-leg execution.

**Fatal weaknesses:**
- **Regime change breaks cointegration** — e.g. one company gets acquired, one
  commodity has a supply shock, the "relationship" never converges.
- Transaction costs on two legs.

**QuantForge map:** Not in scope. Requires multi-instrument correlation engine
and short-selling capability that is out of scope for a retail gold-M5 system.

---

## Archetype 9 — Seasonality / Calendar

**Other names:** Month-end flows, window-dressing, holiday effects, roll yields.

**Edge source:**
- Predictable institutional flows at calendar boundaries (quarter-end, futures
  roll, triple-witching, tax-loss selling, year-end).

**How it makes money:**
- Position ahead of known flow patterns; exit after the flow has passed.

**Suited for:**
- Equities (Santa rally, January effect, month-end rebalance), commodities
  (roll yield, planting/harvest cycles in ags), FX (fiscal year-end flows).

**Fatal weaknesses:**
- Effect sizes are small relative to volatility; crowded once discovered.
- Statistical significance requires decades of data.

**QuantForge map:** Not implemented. Could be added as a session/season filter on top of V1.2.3.

---

## Archetype 10 — Swing / Position Trading (Higher-TF Trend)

**Other names:** Position trading, multi-day trend following, D1/W1 systems.

**Edge source:** Same as Archetype 1 but on D1–W1; exploits multi-week macro narratives (central bank cycles, commodity supercycles).

**How it makes money:** Runners measured in weeks/months. WR 35–45%; R:R 3–10. Extremely right-skewed.

**Suited for:** Patient traders who don't need daily action; lower stress; lower transaction cost.

**Fatal weaknesses:** Requires wide stops (can be 5–10% of equity per trade if not sized correctly); large open drawdowns; psychological difficulty holding big winners.

**QuantForge map:** V1.3-RC1 is a first swing-leaning variant (slightly wider stops, ER14 filter). A true D1 swing engine is not yet built but is the logical
extension for instruments where M5 is too noisy (e.g. EURUSD).

---

## How to choose an archetype for a new market

Decision tree:

1. **What's the microstructure?**
   - Tight spread + high volume + no strong trend → Archetype 2 (mean reversion) or 5 (scalping if you have tech edge).
   - Persistent narrative + trending ATR structure → Archetype 1 (trend) or 10 (swing).
   - Rate differentials / roll yield → Archetype 3 (carry).
   - Co-integrated pairs → Archetype 8 (stat arb).
   - Known calendar flows → Archetype 9 (seasonality), often as a filter on top of 1.

2. **What is the natural frequency of the edge?**
   - Seconds-minutes → 5 (scalping)
   - Minutes-hours → 1 (intraday trend, V1.2.3), 4 (breakout)
   - Hours-days → 2 (swing reversion), 10 (swing trend)
   - Weeks-months → 3 (carry), 8 (stat arb), 10 (position)

3. **What payoff shape fits the instrument's return distribution?**
   - Right-skewed (fat upside, tight downside) → 1, 4, 10 → compounding works.
   - Left-skewed (frequent small wins, rare crashes) → 2, 3, 8 → fixed size only, no compounding.
   - Symmetric tight → 5 → only with cost edge.

4. **Can I survive the worst case?**
   - Run the universal framework Monte Carlo for the estimated WR/R:R.
   - If p95 DD under WORST friction > 20%, reduce risk, add filters, or switch archetype.

---

## Compounding compatibility matrix

| Archetype | Compounding recommended? | Kelly fraction typically | Max base risk | WD policy |
|---|---|---|---|---|
| 1. Trend following (intraday/swing) | **Yes** (excellent fit) | 0.15–0.30 | 1.0–2.0% | Periodic (30–90d) |
| 2. Mean reversion | **No (fixed size only)** | 0.10–0.20 (capped) | 0.3–0.8% | Monthly, hard reset on loss streak |
| 3. Carry | **No (crash risk)** | 0.05–0.10 | 0.25–0.5% | Never compound (use stable NAV) |
| 4. Breakout/vol expansion | **Yes, with slippage buffer** | 0.15–0.25 | 0.8–1.5% | Quarterly |
| 5. Scalping / market-making | **No (very left-skewed)** | N/A | <0.25% | N/A (HFT capital management is different) |
| 6. News / event-driven | **No (binary outcomes)** | N/A | 0.3–0.5% | N/A (discrete bets) |
| 7. Pattern / discretionary | **No** (inconsistent edge) | N/A | 0.5–1.0% fixed | N/A |
| 8. Relative value / stat arb | **Only with tight stop and neutralization** | 0.10–0.20 | 0.3–0.5% per pair, diversified | Monthly |
| 9. Seasonality / calendar | **Yes (small edge, long time horizon)** | 0.10–0.15 | 0.5–1.0% | Semi-annual |
| 10. Swing / position trend | **Yes (best fit)** | 0.20–0.35 | 0.5–1.5% (wider stops = smaller %) | Quarterly/annual |

_V1.2.3 Full Stack is Archetype 1, and our 1.6% base / 3.2% Tier-A / quarterly WD lands squarely in the recommended cell._
