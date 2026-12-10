# DASH-13 v1.600 backtest — live-legal (what 0.01 MT5 can send)

Python replica of `QF_DASH13_FINAL_Demo.mq5` v1.600.
Same engine that matched MT5 1106 vs Python 1108 on the old clip book.
Frozen **$1000**, **1 oz = 0.01**, UseBoth OFF, compound OFF, fill **open±0.40**.
SL24 / TP1 **24** / delay 7 / trail adv3 step4 minDist1 / yield **$18** / DEAD 4h/14 / no-rev ON.
**No 20% clip. No broker TP.**

GOLD M5 2025.01.22 → 2026.06.23 (100,022 bars).
QF holdout 2025.03.18 → 2026.08.14.

A2 not in this run. Magic 260914.

---

## Headline

| book | n | WR | net | DD | worst | PF |
|---|---:|---:|---:|---:|---:|---:|
| **v1.600 MODE 0 NORMAL 24/24** | **1468** | **54.6%** | **+$11,343** | **$234** | **$897** | 1.819 |
| old live 24/36 no-clip | 1108 | 45.9% | +$10,590 | $258 | $928 | 1.826 |
| **v1.600 MODE 1 PRESS 0.02** | **2007** | **50.6%** | **+$7,841** | **$926** | **$801** | 1.328 |

MODE 0 vs old 24/36: **+$753 net, −$25 DD, +360 tickets.**
MODE 1 vs MODE 0: **−$3,502 net, +$692 DD.** Size, not a better detector.

2025 / 2026 split MODE 0: **+$4,662 / +$6,681**.

---

## MODE 0 NORMAL (default — one 0.01, at +$24 SL→BE+$1, trail)

Tickets: YLD 444 (−$9,528, −$21.5 avg) · SL 172 (−$24 each) · TRAIL 691 (+$34.9) · DEAD 107 · HT 52 · TIE 1.

Hit TP1: **743 / 1468 (51%)**.
Of those: **74 died at BE+$1 (10%)** kept ~$1. **669 ran**, mean **+$37.2** (max +$357).
Max consec losses: **7**. Avg win +$31.42 / avg loss −$20.80.

### GOLD months (MTD vs cash at month open)

| ym | n | MTD peak | MTD end | gave back | +$100? |
|---|---:|---:|---:|---:|---|
| 2025-01 | 10 | +24 | **+8** | 16 | no (partial) |
| 2025-02 | 42 | +29 | **−23** | 52 | no |
| 2025-03 | 37 | +146 | +128 | 18 | YES |
| 2025-04 | 84 | +713 | +711 | 1 | YES |
| 2025-05 | 71 | +462 | +456 | 5 | YES |
| 2025-06 | 55 | +105 | **−75** | **180** | YES then died |
| 2025-07 | 45 | +155 | +155 | 0 | YES |
| 2025-08 | 28 | +7 | **−21** | 27 | no |
| 2025-09 | 57 | +354 | +341 | 13 | YES |
| 2025-10 | 122 | +1663 | +1657 | 6 | YES |
| 2025-11 | 78 | +840 | +829 | 11 | YES |
| 2025-12 | 76 | +557 | +515 | 42 | YES |
| 2026-01 | 116 | +1070 | +1070 | 0 | YES |
| 2026-02 | 149 | +1134 | +1133 | 1 | YES |
| 2026-03 | 189 | +2038 | +2038 | 0 | YES |
| 2026-04 | 123 | +1352 | +1341 | 11 | YES |
| 2026-05 | 99 | +757 | +757 | 0 | YES |
| 2026-06 | 87 | +323 | +323 | 0 | YES (to Jun 23) |

18 months: **15 ever hit +$100 MTD, 3 red month-ends** (Feb −$23, Jun −$75, Aug −$21).
Mean month-end **+$630**. Worst intra-month giveback: **Jun 2025 $180** (hit +$105 then finished −$75).

Old 24/36 live-legal had **1** red month-end (Aug −$14). 24/24 prints more tickets and **two extra red months**.

---

## MODE 1 PRESS 0.02 (close full at +$24, reopen 0.02, SL $24 from new fill, trail from that SL)

Does **not** jump to BE+$1 on the runner (that arm was the loser).

681 TP1_FULL banked **+$16,344** (+$24 each).
681 runners: net **+$3,810**, WR 41.1%, mean +$5.6, **min −$48**.
**163 runners ate the full $24 × 2 oz (−$48).**
HT on 2 oz: 45 tickets, **−$744**.
Trail on mixed 1oz+2oz: 636, mean only +$7.2 (the −$48s sit in TRAIL).

DD **$926**. Equity floor **$801**. Four red month-ends. Feb 2026 gave back **$451** inside the month.

This is **size**. Default stays MODE 0.

---

## QF holdout (2025.03.18 → 2026.08.14)

| book | n | WR | net | DD | worst |
|---|---:|---:|---:|---:|---:|
| MODE 0 24/24 | 1582 | 54.9% | **+$12,547** | $280 | $955 |
| old 24/36 | 1203 | 45.3% | +$11,282 | $271 | $955 |
| MODE 1 PRESS | 2180 | 50.5% | +$8,345 | $974 | $955 |

Same ranking. MODE 0 still in front. QF adds Jul–Aug 2026: MODE 0 +$641 then +$295.

---

## Files

- `CROSSCHECK/V1600_NORMAL_TRADES.csv`
- `CROSSCHECK/V1600_PRESS_TRADES.csv`
- `CROSSCHECK/V1600_NORMAL_MONTHLY.csv`
- `CROSSCHECK/V1600_PRESS_MONTHLY.csv`

MT5 Strategy Tester: compile `QF_DASH13_FINAL_ST.mq5` v1.600, MODE 0, XAUUSD_o M5, $1000, 0.01. Python here is the live-legal replica, not the broker tester.

Do not attach on the A2 chart (magic 260816).
