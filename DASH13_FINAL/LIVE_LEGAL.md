# DASH-13 live-legal rules (MT5, LiteFinance)

Do not use FILE/tester trail P&amp;L as a live number. FILE closes at a stop
price **inside the bar**. The broker fills **Bid/Ask** only.

## What MT5 can actually do

| Allowed | Not allowed |
|---|---|
| SL below Bid (buy) / above Ask (sell) by stops_level | SL on the quote or through it |
| Close at Bid/Ask when SL is through | Credit `trailSL` mid-bar (FILE ghost) |
| First ticket 0.01 SL24, TP1 → SL to original BE+$1 | 20% clip, broker TP 36 |
| Mode 2: close 0.01 at +24, reopen 0.02 with **legal** SL (~$1) | Mode 2 0.02 with SL24 (−$48) |
| UseBoth OFF → every **non-press** ticket 0.01 | UseBoth leaking 0.02 onto first tickets |

## Books

- **LIVE / flatten (default):** if the wanted SL is through Bid/Ask, exit at close/Bid. This is what 89107596 pays.
- **FILE / ghost:** exit at `trailSL` even inside the bar. Demo 14 Sep–15 Oct FILE +$543 vs live +$210. **Not a target.**

## Mode 2 v1.611

Old bug: press 0.02 opened with **SL24**, trail **delay 7**. Gold retraced $24 in &lt;7 bars → **−$48.20** (16 Oct). Trail never ran.

Fix:

- `InpPressSL=1` (legal stop from the **new** fill, ~$2 on 0.02)
- `InpPressDelay=0`
- If the BE+$1 line of the **new** fill is through the quote, **keep** the $1 SL (do not flatten)
- Non-press entries: **0.01** unless `InpUseBoth=true` (size lock in `SendEntry`)

## Python / ST

Canonical sim: `CROSSCHECK/live_legal.py` (`flatten=True`).
Tester: `QF_DASH13_LIVELEGAL_ST.mq5` (through-market at bar close).
Demo/live EA: `QF_DASH13_FINAL_Demo.mq5` v1.611.

Do not attach Mode 2 to 89107596 until demo 91193150 flatten matches this book.

## POL-11 (2026-10-30)

HTF gates (M15/M30/H1/H4 no-buy, M5+M30 agree) are **not** D13.
One-way no-buy = erased Oct 16–30 dump-longs (bias). Both-ways = 18m
+$5,170 → +$1,101 and 16–30 still red. Yield ON, SL24, no 6h, no
rollover, no halt. Identity stays M1 0.01.
