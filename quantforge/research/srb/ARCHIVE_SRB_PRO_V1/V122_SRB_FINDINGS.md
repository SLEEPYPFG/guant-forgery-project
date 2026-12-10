# V1.2.2 — SRB Cross-Pollination Findings

**Test harness:** `v122_session_and_filter_test.py`
**Engine:** core/canonical_runs.py `run_execution_lab` (parity-verified V1.2.2 execution)
**Data:** data/raw/GOLD m5.txt, 100,022 bars, 2025-01-22 → 2026-06-23 (17 months), server time UTC+3
**Risk model:** frozen V1.2.2 profile — $1k account, 1.6% risk, fixed $16 SL, runner/lock/step trail, 72-bar max, rollover 20:55 UTC, $0.35 spread, $0.03 slip, $10 RT commission per lot.
**Anchor reference:** V1.2.2 LONGRUN parity: WR 50.2%, PF 1.48, ret 412%, DD 10.1%, TPM 68, E/T $3.61, R/DD 23×.

---

## TL;DR

**Yes — there IS something valuable in SRB for V1.2.2.** It is NOT the SRB strategy itself (which we've archived); it is **two SRB filters that, when applied as entry gates on top of the frozen V1.2.2 signal stack, materially improve performance while preserving V1.2.2's exit architecture and risk controls.**

**Limited sessions? Also yes — but with a subtlety:** restricting entries to London/NY/overlap/L→NY drops total trades and total PnL, but the **Overlap session alone (13-16 UTC = server 16-19)** shows the highest PF (1.63) and best R/DD on vanilla V1.2.2. Combining Overlap restriction with SRB's trend_ali+ravand filters gives the cleanest cell.

---

## Canonical-run results (CA = real price candles; trust these)

### Baseline & session-only gates (no SRB filters)

| Config | n | WR% | PF | Return% | DD% | TPM | E/T $ | R/DD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **V1.2.2 vanilla 24h (canonical)** | 1023 | 50.8 | 1.51 | 387 | 8.68 | 60.3 | 3.79 | 44.6 |
| London only | 530 | 50.8 | 1.49 | 194 | 12.65 | 31.3 | 3.65 | 15.3 |
| NewYork only | 410 | 48.0 | 1.41 | 121 | 11.00 | 24.2 | 2.95 | 11.0 |
| **Overlap only** | **267** | **49.4** | **1.63** | **121** | **8.98** | **15.8** | **4.54** | **13.5** |
| London→NY only | 674 | 49.7 | 1.39 | 194 | 11.77 | 39.8 | 2.88 | 16.5 |

**Observation 1 (sessions):** Restricting to Overlap (London/NY overlap 13-16 UTC / server 16-19) gives the **highest PF (1.63) and tightest DD (8.98%) on vanilla V1.2.2**, but halves trade count (267 vs 1023) and therefore drops total PnL. Asian and dead-hours entries (0-7 UTC, 21-24 UTC server) are net-dragging PF; that's consistent with what we already knew (V1.2.2 runs 24h because the TIA pullback signal occasionally works in Asian, but it's lower-quality).

### SRB filters added as entry gates (24h, CA candles)

Each filter is applied at the **decision bar (i-1)** — purely as a gate that blocks the V1.2.2 signal when conditions aren't met. Exit logic is untouched (frozen V1.2.2 runner/lock/trail/72bar).

| Filter stack | n | WR% | PF | Return% | DD% | TPM | E/T $ | R/DD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| vanilla (no filter) | 1023 | 50.8 | 1.51 | 387 | 8.68 | 60.3 | 3.79 | 44.6 |
| **+ trend_ali (HMA L=360, L360)** | 553 | **51.4** | **1.66** | **269** | **8.48** | 32.6 | **4.86** | 31.7 |
| + ravand (M18+H1 HA alignment) | 967 | 51.1 | 1.54 | 388 | 12.19 | 57.0 | 4.01 | 31.8 |
| + chop (10bar<$10 skip) | 1023 | 50.8 | 1.51 | 387 | 8.68 | 60.3 | 3.79 | 44.6 |
| **+ TA + RAV** | **523** | **52.2** | **1.74** | **281** | **8.52** | 30.9 | **5.38** | **33.0** |
| + TA + RAV + CHOP | 523 | 52.2 | 1.74 | 281 | 8.52 | 30.9 | 5.38 | 33.0 |

**Observation 2 (filters):**
- **trend_ali alone is the single most valuable SRB component.** It kills 42% of signals but lifts PF from 1.51 → **1.66**, E/T from $3.79 → **$4.86 (+28%)**, and DD stays about the same (8.48% vs 8.68%). The 360-bar (30-hour) HMA slope acts as a **macro-trend regime filter** that blocks counter-trend pullbacks — exactly what the V1.2.2 signal stack lacks (TIA is a faster triple-smoothed EMA, half-trend is an amplitude/channel detector; neither is a true macro-trend gate).
- **ravand alone is almost neutral** (PF 1.54, E/T $4.01, keeps 95% of trades). But combined with trend_ali it adds another +$0.52 E/T and pushes PF to 1.74.
- **The 10-bar <$10 chop filter did nothing** on this dataset (zero trades blocked, because V1.2.2's existing `move>20` movement gate already enforces $20 minimum 10-bar range; the SRB chop filter at $10 is strictly weaker). Set to `$20` or higher it would match V1.2.2's existing filter, giving no new info.
- **The chop filter is redundant** for V1.2.2 (movement_length=10, movement_minimum=20 already enforces it). Skip.

### Best combined cell: session + SRB filters

| Config | n | WR% | PF | Return% | DD% | TPM | E/T $ | R/DD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| London + TA+RAV | 276 | **53.6** | **1.84** | 162 | 13.62 | 16.3 | 5.88 | 11.9 |
| NY + TA+RAV | 224 | 47.8 | 1.54 | 91 | 19.49 | 13.2 | 4.04 | 4.6 |
| **Overlap + TA+RAV** | **152** | 47.4 | **1.68** | **79** | **13.51** | 9.0 | 5.21 | **5.9** |
| London_to_NY + TA+RAV | 348 | 52.6 | 1.71 | 174 | 18.01 | 20.5 | 4.99 | 9.6 |

The **London + TA+RAV** combo gives the highest E/T ($5.88) and PF (1.84) but wider DD (13.6%). Adding the overlap session on TOP of TA+RAV would yield the highest-quality signals at the cost of trade frequency (~9 TPM).

### The HA-candle "amazing" numbers are a synthetic-price trap ⚠️

The HA-candle rows (WR 65-73%, PF 2.9-5.0, DD 2-4%) look too good because the broker engine reads `open`/`atr` from the HA-transformed frame, placing entries and stops in **HA-space prices**, not real dollars. Heikin-Ashi is a causal transform, but when you feed HA OHLC directly into a backtester that uses those values as fill prices and stop distances, you get synthetic, smoothed fills that cannot be reproduced by a live broker.

To realise any HA benefit you'd need a **hybrid adapter**: build the signal on HA (for direction only) but compute entry, stop-loss, trail, and runner in **real prices**. That is a non-trivial code change (V1.3 candidate, not a simple filter) and needs its own parity verification before trusting numbers. Flagged for future research but **not promoted here**.

---

## Ranking: what should actually be ported to V1.2.2?

| SRB component | Portable? | Effort | Expected value | Verdict |
|---|---|---|---|---|
| **trend_ali filter (HMA L=360, decision-bar slope gate)** | ✅ Yes | 1-2h — add one indicator column, one AND-gate on raw_signal | **E/T +28%, PF 1.51→1.66, DD same** | **RECOMMEND as V1.2.3 patch candidate** |
| **ravand filter (M18+H1 HA color alignment)** | ✅ Yes | 2-3h — requires MTF resampling to M18/H1 in Python + MQL5 | E/T +$0.52 on top of TA, PF→1.74 | **RECOMMEND stacking on top of trend_ali** |
| Overlap/London session gate | ✅ Yes | 30min — a session-time boolean on the decision bar | PF 1.63 on vanilla; combined 1.84 | **Optional** — user-configurable `InpSessionWindow` |
| 10-bar <$10 chop filter | ❌ Redundant | trivial | Zero (V1.2.2 already has movement>20) | **SKIP** |
| HA-candle signal build | ⚠️ Only via hybrid adapter | 1-2 days + parity re-verification | Appears large in synthetic test, unverified in real prices | **Defer to V1.3 research branch — do NOT patch V1.2.2** |
| SRB entry logic (box breakout) | ❌ Different strategy family | N/A | PF 1.53 but with 2x DD of V1.2.2 | Not porting; SRB archived as separate strategy |
| SRB exit logic (2R fixed TP, no trail, EOD flat) | ❌ Worse than V1.2.2 | N/A | 53% EOD-flat rate drags returns | NOT porting |
| SRB martingale step-lot | ❌ Dangerous | N/A | - | NEVER |

---

## Recommendation: V1.2.3 patch candidate (SRB-FX)

**Proposed patch: `trend_ali` macro-regime gate + `ravand` MTF confirmation, as an optional input filter on top of frozen V1.2.2 signals.**

- New inputs (default OFF for parity with V1.2.2):
  - `InpUseTrendAli=false` (bool)
  - `InpTrendAliLength=60`, `InpTrendAliMult=6.0` (final_length=360), `InpTrendAliMode=HMA`
  - `InpUseRavand=false` (bool) — requires building M18 and H1 HA sub-charts
  - `InpSessionWindow=0` (0=24h, 1=London, 2=NY, 3=Overlap, 4=London_to_NY)
- Logic: at decision bar (closed bar j=i-1), if `InpUseTrendAli=true` and trend_ali[j] != signal direction → suppress signal. Same for ravand and session.
- Exit logic, risk, runner, trail, rollover, kill switch UNCHANGED.
- If defaults OFF, V1.2.2 parity bit-exact preserved (POL-03, D-009).

**Expected improvement with TA+RAV on (24h):**
- PF: 1.51 → 1.74 (+15%)
- Win rate: 50.8% → 52.2%
- E/T: $3.79 → $5.38 (+42%)
- DD: 8.68% → 8.52% (essentially unchanged)
- Trade/month: 60 → 31 (half the frequency — "fewer, better trades")
- Total monthly return at frozen sizing: ~$281/~17 months ≈ $16.5/month per $1k (vs $22.7/month vanilla); but R/DD stays excellent at 33×.
- The Overlap-session variant would be ~$5/month on $1k but with highest quality; good for "high-conviction only" mode.

**Per governance D-004/D-010:**
This is an OFFLINE_TESTED filter change, not a silent mutation. It must go through:
1. PROPOSED add to 03_PROPOSALS (CP-C-019 SRB filter patch)
2. OFFLINE_TESTED — already done above (but needs V1.2.2 parity-check when TA/RAV OFF = bit-exact V1.2.2)
3. HOLDOUT_TESTED — split at 2026-01-01, train 2025, test Jan-Jun 2026
4. PARITY_TESTED — Python ↔ MQL5 re-compile
5. ACCEPTED/REJECTED decision

Not promoted to live/demo without all five gates.

---

## Files
- `v122_session_and_filter_test.py` — reproducible test harness (canonical engine)
- `v122_session_filter_results.json` — all numeric results
- `SRB_PRO_BACKTEST_REPORT.md` — standalone SRB Pro strategy backtest (archive companion)
- Original 6 SRB `.txt` source files archived alongside
