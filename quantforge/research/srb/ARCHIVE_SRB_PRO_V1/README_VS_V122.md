# SRB Pro vs QuantForge V1.2.2 — Direct Comparison

**Archived:** 2026-08-16
**Status:** Paper-only, NOT ingested into QuantForge engine. Held as research archive pending user decision.

---

## Head-to-head (0.01 lots, net of commission, full available history)

| Metric | **V1.2.2 (Triple SR, frozen)** | **SRB Pro best cell** (M5 HA, London→NY, all 4 filters) | Edge |
|---|---:|---:|---|
| History span | 16.8 months (Mar 2025 → Aug 2026) | 17.2 months (Jan 2025 → Jun 2026) | — |
| Total trades | **1,143** | 336 | V1.2.2 = 3.4× more data |
| Trades/month | ~68 | 20 | V1.2.2 trades 24h, SRB only London→NY window |
| **Win rate** | 50.2% | **53.0%** | SRB +2.8pp |
| **Profit factor** | 1.48 | **1.53** | SRB +0.05 |
| Net PnL (0.01 lots) | **$4,122** | $1,691 | V1.2.2 makes 2.4× more dollars |
| Net/month (0.01 lots) | **$249** | $98 | V1.2.2 2.5× higher $/month |
| Max drawdown (0.01 lots) | **$177** | $216 | V1.2.2 tighter DD |
| **Expectancy / trade** | $3.61 | **$5.03** | SRB +$1.42/trade (+39%) |
| Avg win | $22.16 | **$27.43** | SRB +24% |
| Avg loss | −$15.11 | −$20.20 | V1.2.2 loses less when wrong |
| Payoff ratio (avgW/avgL) | **1.47** | 1.36 | V1.2.2 better R-multiple |
| **Risk-normalized expectancy** | 0.239 | **0.249** per $1 risked | Roughly equal (SRB +4%) |
| Return / MaxDD | **~23×** | 7.8× | V1.2.2 crushes SRB |
| Parity-verified | **YES** (Python↔MQ5 1143/1143 match) | NO (pure offline backtest, no broker replay) | V1.2.2 only |
| Session coverage | 24h with rollover flat | London→NY only (14h/day) | V1.2.2 broader |
| Risk management | ATR-calibrated $16 fixed stop, runner lock, 5-bar delay trail, 72-bar max hold | Fixed box-opposite SL, 2R TP, EOD flat only | V1.2.2 materially better |
| Stress-tested | **PASS** — +$0.35 spread/3× slip/thin-ATR all PF 1.48–1.52 | NOT stress tested | V1.2.2 only |
| News filter | Robust clock blackout (rollover, 20:55 UTC flat, pre-H1-close guard) | None (lib has is_news() but not wired) | V1.2.2 |
| Spread filter | InpMaxSpreadPoints=50 gate | None (uses live spread at entry) | V1.2.2 |
| Slippage model | $0.03 adverse in mock; FoK | $0.03 adverse in backtest | Tie |

---

## Verdict

### Where SRB Pro wins
1. **Higher win rate (53% vs 50%)** — primarily due to Heikin-Ashi smoothing + trend_ali macro filter that blocks counter-trend breakouts.
2. **Higher gross expectancy per trade ($5.03 vs $3.61)** — its trades average +39% more profit per signal, partly because it only trades during high-volume London→NY hours when breakouts are "cleaner."
3. **Slightly higher PF (1.53 vs 1.48)** in its best configuration — but the gap is small and within noise for 336 trades.
4. **trend_ali L=360 (30h HMA slope) is a genuinely good macro filter** — behaves like a slower cousin of our TIA and is the primary source of SRB's edge.

### Where V1.2.2 wins — and it's not close
1. **Total money made: $4,122 vs $1,691** — V1.2.2 produces 2.4× more net profit over a similar period because it trades all sessions with a robust entry pipeline.
2. **Return/DD ratio: ~23× vs 7.8×** — V1.2.2 has been engineered for tight drawdown control (trail, runner lock, max-hold, rollover-flat). SRB lets positions ride EOD with no trail; almost half its trades (178/336 = 53%) are closed at session-end rather than at TP/SL, which creates unnecessary PnL drag and larger per-trade losses.
3. **Payoff ratio: 1.47 vs 1.36** — V1.2.2's runner/trail architecture lets winners run while keeping stops tight; SRB uses a fixed 2R hard TP that caps every winner at exactly 2× the box range (which is often small).
4. **Verification level:** V1.2.2 has Python↔MQ5 parity (1143/1143), stress-tested across spread/slippage/ATR shock, with both demo + real longrun CSVs triple-locked. SRB is a pure offline backtest of a third-party strategy that has not been executed through any bid/ask book.
5. **Robustness guards:** V1.2.2 has a kill switch, rollover blackout, max spread gate, max hold bar limit, spread/slippage shock validation, 5-regime profit check, 15/18 positive months, 7-trade/$113 worst streak. SRB has none of these.

### Could SRB become better than V1.2.2?

**Short answer:** Not in its current form. **With significant work — possibly, in a hybrid role.**

**What SRB needs to close the gap:**
1. **A real exit architecture.** Fixed 2R TP + EOD flat destroys its win-rate advantage. Adding a TIA-like trail, runner lock, and max-hold bar (borrow from V1.2.2) would alone push PF toward 1.7+.
2. **ATR-calibrated stop.** The box-opposite SL is crude; during FOMC boxes can be $30 deep, during quiet days $2 tight. Normalizing SL to a fraction of daily ATR would fix the worst losses (avg loss −$20.20 vs V1.2.2's −$15.11).
3. **Multi-session expansion.** SRB is currently 20 TPM confined to 14 hours. If the edge holds in the Asian/London transition and after-NY, trade count could double — but early results (London standalone +$67/mo, Overlap +$43/mo, NY +$59/mo) suggest the edge is concentrated in the continuous L→NY window.
4. **News + spread filters.** Without these, live PnL will degrade 15-25% per our V1.2.2 stress tests.
5. **Tick-level execution replay.** SRB's live entry is at the moment of box break on 5-second ticks; our backtest enters at bar close, which may overstate (wick breaks get entered) or understate (delayed entry) fills.
6. **Parity check against MT5.** Before trusting any numbers, an MQL5 harness needs to run the same logic and match trades.

**Best-case ceiling:** If SRB's trend_ali+RAVAND+HA signal is ported AS A FILTER onto V1.2.2's exit architecture, we could plausibly lift V1.2.2's PF from 1.5 → 1.6-1.7 and WR from 50% → 53% while preserving its drawdown control. That would be a genuine upgrade, and it's the cleanest path to extracting value from SRB.

Think of SRB not as a competitor to replace V1.2.2, but as a **signal-quality research input** — its `trend_ali` and `ravand` filters are proven useful in its own context and may be worth investigating as V1.2.3 filter candidates (through the proper PROPOSED→OFFLINE_TESTED→HOLDOUT→PARITY pipeline, per governance).

---

## Archive contents

```
ARCHIVE_SRB_PRO_V1/
├── README_VS_V122.md                       ← this file
├── SRB_PRO_BACKTEST_REPORT.md             ← standalone backtest report
├── srb_pro_backtest.py                    ← shared-range (M1+M5) harness
├── srb_pro_backtest_full.py               ← full M5 17-month harness
├── srb_pro_results.json                   ← 3.5-month M3+M5 results
├── srb_pro_full_results.json              ← 17-month M5 results
├── indicators.txt                         ← original SRB indicators lib (trend_ali, ravand, SSL, etc.)
├── lib.txt                                ← original SRB core trading lib
├── mt5.txt                                ← duplicate older lib version (Persian comments)
├── srbPro.txt                             ← original SRB Pro bot
├── srbFree.txt                            ← original SRB Free bot
└── modifyPosition.txt                     ← TP management utilities (tp1_risk_free, smartTP, etc.)
```

## Status
- **Not ingested into QuantForge core.**
- **Not compiled for MT5.**
- **Not promoted past research stage.**
- Held in `research/srb/ARCHIVE_SRB_PRO_V1/` pending further library files from user and/or decision to port trend_ali/ravand into V1.2.3 candidate filters.
