# LiteFinance MT5 — recorded broker data (gold)

Source: user M5 exports, History reports 91193150 / 89107596, terminal/API audit 2026-08-08.
**Use this in every sim.** Do not invent spreads.

## Contract (XAUUSD_o / XAUUSD_l)

| | |
|---|---|
| Digits / point | 2 / **0.01** |
| Tick value | **$1 per 1.00 lot per 0.01** → **$0.01 per 0.01 lot per 1 point** |
| Contract | **100 oz per 1.00 lot** → **0.01 lot = 1 oz** |
| Volume | min **0.01**, step **0.01**, max 50 |
| Filling | IOC (typical) |
| Account | **Hedge** — two tickets same symbol allowed |
| Server | UTC+3, Wednesday **triple** swap |
| Leverage (demo spec) | 1:500 |

**1 spread point = $0.01 on 0.01 lot** (one way).  
**24 points SL on 0.01 = −$24. On 0.02 = −$48.**

## Spread (from user M5 `<SPREAD>` column)

| File | Bars | min | **median** | p90 | p99 | max | **$ / 0.01 one-way (median)** |
|---|---|---|---|---|---|---|---|
| **XAUUSD_l** 2026.06.01–2026.10.23 LIVE | 28822 | 26 | **42** | 42 | 64 | 66 | **$0.42** |
| **XAUUSD_o** 2026.06.01–2026.10.15 DEMO | 27113 | 12 | **22** | 22 | 50 | 52 | **$0.22** |
| **XAUUSD_o** 2025.05.16–2026.10.14 | 100271 | 4 | **9** | 22 | 49 | 301 | **$0.09** |
| Live chart comment 2026.10.15 | — | — | **42** | max 50 | — | — | $0.42 |
| Older POL-10 typical | — | — | 20 | — | — | — | $0.20 |
| litefinance_mock.py (TV mock) | — | — | 35 | — | — | — | $0.35 |

**Live 89107596 XAUUSD_l: plan on ~$0.42 one-way per 0.01.**  
Round-turn spread ≈ **$0.84 per 0.01**. Demo `_o` cheaper (~$0.22).

## Commission

| Source | Per 1.00 lot | Per **0.01** |
|---|---|---|
| Terminal 2026-08-08 | **$5 per deal** | **$0.05 per deal** |
| Round-turn | $10 / lot | **$0.10 RT** |
| Demo History (some D13 rows) | — | **−$0.05** per ticket |
| Live History 89107596 | often **$0.00** on gold | treat as **spread-only** unless a deal shows −0.05 |

POL-10 `commission_rt_per_lot=10.0` = $0.10 / 0.01 RT **if charged**. Live gold often **0**.

## Swap (API audit 2026-08-08, XAUUSD_o, point-mode)

| | Points / 1.00 lot / night | **$ / 0.01 / night** |
|---|---|---|
| **Long** | **−89.136** | **≈ −$0.89** |
| **Short** | **+3.45** | **≈ +$0.03** |
| Wednesday | ×3 | long **≈ −$2.67**, short **≈ +$0.10** |

Live tickets with overnight: swap **−0.89** on longs (matches). Shorts **+0.03 / +0.07**.

## Stops

| | |
|---|---|
| SYMBOL_TRADE_STOPS_LEVEL | **0** (recorded) |
| FREEZE_LEVEL | **0** |
| Practical gap | still **≥ 1 point** and **not through Bid/Ask** |
| BUY SL | **&lt; Bid** |
| SELL SL | **&gt; Ask** |

## Ticket B extra cost (Press-Add 0.01)

One extra 0.01 open+close vs M1-only.

| | XAUUSD_l LIVE (med 42pt) | XAUUSD_o DEMO (med 22pt) |
|---|---|---|
| Extra spread RT | **$0.84** | **$0.44** |
| Extra commission RT (if charged) | $0.00–$0.10 | $0.10 |
| **Extra cash to open+close B** | **~$0.84–0.94** | **~$0.54** |
| Extra swap if B held overnight | long **−$0.89**/night (−$2.67 Wed) | same spec |
| Extra swap short overnight | **+$0.03**/night | same |

Vs **old Mode 2 close+reopen 0.02**: you already paid close of A + spread on **0.02** (live **~$1.68** RT spread) + death **−$48**. Ticket B is **cheaper and smaller risk** than that.

## Do not

- Use FILE trail as cost.  
- Use 20% of 0.01.  
- Assume demo 9–22 pt spread on live `_l` (42 pt).
