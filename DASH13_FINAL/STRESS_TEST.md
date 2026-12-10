# DASH-13 stress — ST file + how far back

File: `QF_DASH13_STRESS_ST.mq5` (same engine as `DASH13_FINAL/QF_DASH13_FINAL_ST.mq5` v1.612).
Virtual tester. **Zero live orders.** Do not attach to the VPS charts.
A2 260816 not touched. Live D13 260914 not replaced.

Engine = live v1.610 NEW: Mode 1 SINGLE 0.01 24/24 · Mode 2 DOUBLE 0.02 reopen · yield $18 (cd does not block yield) · dead 4h/14 + entry filter · HT exit OFF · no clip · no broker TP.

---

## How far back

**One full run from 2020.01.01 → today.** That is the stress. 2025-only is the book you already ran, not a stress test.

If LiteFinance XAUUSD_o M5 starts later than 2020, use the first bar the tester will load. Check: Market Watch → Symbols → XAUUSD_o → Bars.

| Priority | From | To | Why |
|---|---|---|---|
| **1. FULL** | **2020.01.01** (or first bar) | today | COVID, 2022 Ukraine, 2022 dump to $1614, 2023 SVB, 2024 melt, 2025-26 live window |
| 2. COVID crash | 2020.01.30 | 2020.04.15 | liquidity dump then rip |
| 3. 2022 dump | 2022.08.11 | 2022.11.15 | gold → $1614 |
| 4. Ukraine spike | 2022.01.31 | 2022.03.31 | $2070 spike then fade |
| 5. SVB | 2023.02.15 | 2023.03.31 | banking shock |
| 6. Range 2021 | 2021.05.11 | 2021.09.30 | summer grind |
| 7. Range 2023 | 2023.04.10 | 2023.09.30 | post-SVB fade |
| 8. This tape crash | 2026.01.10 | 2026.02.10 | $5400 → $4659 in 6 sessions |
| 9. This tape range | 2025.06.10 | 2025.08.31 | Jul-Aug calmest block on GOLD |
| 10. Apr 2025 spike | 2025.03.11 | 2025.04.30 | tariff / $768-range cousin |

From date is **3 weeks before the event** so 4000 M5 bars can warm. First ~2 weeks of each window print no trades. That is correct.

Do not start a 2-week crash window on the crash day — you will only warm.

Optional if history exists: 2013.04–2013.06 (taper, −25%). Not required.

---

## Tester settings (or it takes 5 hours)

- Symbol **XAUUSD_o** · Period **M5**
- Visual **OFF**
- Modelling **Open prices only** (this EA reads closed M5 OHLC via CopyRates; Every tick does not change the book)
- Deposit **1000** · optimization off
- `InpMode = 0` (SINGLE) first, then a second run `InpMode = 1` (DOUBLE)
- UseBoth OFF · Compound OFF · Quarter OFF
- slDist 24 · tpDist 24 · bleedUsd 18 · deadHours 4 · deadRange 14
- InpStartEquity 1000 · InpLookbackBars 4000

Mode 2 Experts `C/2oz/3oz` counter is still wrong (counts 0.01 before the 0.02 reopen). Trust net / DD / TRAIL count, not C/2oz.

---

## What Python already shows on this tape (you do not need to wait for 2025 windows)

Tape: GOLD M5 2025.01.22–2026.06.23 frozen $1000 fill ±0.40. Live-legal NEW pack.
This period is **not calm**: 367 days, mean daily range **$87**, 102 days ≥$100, 7 days <$20.

Full book (locked, same as before):

| | n | WR | net | DD | floor |
|---|---:|---:|---:|---:|---:|
| SINGLE | 1421 | 55.0% | **+$12,077** | $234 | $929 |
| DOUBLE | 2159 | 63.7% | **+$19,319** | $405 | $929 |

### Crash vs range — tickets by **entry-day** gold range (SINGLE)

| bucket | n | WR | sum | mean | SL | YLD | DEAD | TRAIL |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| CRASH ≥$100 | 688 | 57.3% | **+$8,099** | $11.77 | 122 | 169 | 3 | 394 |
| DISRUPT $50-100 | 562 | 54.4% | +$3,738 | $6.65 | 45 | 197 | 30 | 289 |
| NORMAL $20-50 | 171 | 47.4% | +$240 | $1.40 | 3 | 62 | 51 | 55 |
| CALM <$20 | 0 | — | — | — | — | — | — | — |

Dead+entry filter **does not enter** on the 7 true-calm days. On $20-50 days it almost treads water (yield/dead dominate). **The $24 engine eats wide days.**

DOUBLE, same buckets: crash +$13,665 mean $12.59 · disrupt +$5,065 · normal +$589.

### Isolated $1000 windows (what ST From/To will look like on this tape)

SINGLE:

| window | n | net | DD | floor | note |
|---|---:|---:|---:|---:|---|
| 2025-02 chop | 37 | +$91 | $70 | $979 | lots of DEAD |
| 2025-04 spike | 86 | **+$819** | $78 | $942 | 8 SL, 49 trail |
| **2025-06 pullback** | 49 | **−$45** | **$163** | **$922** | only red month, 27 yield |
| 2025-07/08 range | 64 | +$442 | $89 | $999 | calmest 2-month block |
| 2025-10 melt | 124 | +$1,681 | $101 | $995 | |
| 2026-01 ($768 day) | 114 | +$1,037 | $212 | $939 | 18 SL, still green |
| 2026-03 | 190 | +$1,928 | $167 | $962 | |
| worst 5d dump 03-19→03-23 (−$600 gold) | 33 | +$729 | $85 | $978 | SL=10 TRAIL=21 |

DOUBLE same windows stay green except June which is **+$36 / DD $109 / floor $991**.

QF LiteFinance holdout (2025.03.18–2026.08.14) isolated **2026-01 SINGLE floor $895** — that is **under $900** if you start a fresh $1000 on 1 Jan 2026. Full-tape floor $957 because the book was already at $6k. Floor is path-dependent.

Worst GOLD day on tape: **2026.01.30 range $768.8, 5400 → 4892 (−$508)**. Engine was net positive that month.

### Monthly PATH SINGLE (position carried, not reset)

Red: 2025-01 −$55 · 2025-06 −$54. Every other month green. Max intra-month DD: 2026-02 $234 (the book DD).

---

## Read the ST result honestly

- Live broker SL is on the ticket at ±$24. Python/ST check yield on **close** before SL on the same bar, so a spike bar can book a yield close worse than −$24. Live fills the stop. Do not treat a −$100 python yield on 2026.01.30 as a live loss.
- 2020–2024 is the real unknown. Run it.
- Do not put this ST on the DEMO charts. Compile, tester only.

Journal: `quantforge/journal/2026-09-20_D13_STRESS.md`
Numbers: `DASH13_FINAL/STRESS_NUMBERS.csv`
