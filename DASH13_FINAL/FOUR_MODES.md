# D13 four modes — live-legal + LiteFinance costs

Frozen **$1000**. Compound OFF. **Not FILE.** Flatten / Bid-Ask legal trail.
Spread **$0.42 / 0.01** one-way (XAUUSD_l median 42 pt). Comm **$0.05 / 0.01 / deal**. Swap long **−$0.89 / 0.01 / night** (Wed ×3).

M1 = one seat, lock BE+$1 of original fill, freeze 7, then legal trail.
A/B = keep ticket A (same lock-7), **add** ticket B **0.01** SL **$1** delay **0**. Not close+reopen 0.02.
UseBoth = first ticket **0.02** iff last-closed M30 HT **and** H1 HT agree. Ticket B stays **0.01**.

## THE BOOK — stitch 2025.01.22 → 2026.10.23

GOLD until 2026-06-01 + XAUUSD_l. bars=124478.

| mode | n | A 0.01 | A 0.02 | B | net | DD | floor | WR | comm | swap paid | $/mo |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **M1 UseBoth OFF** | 1839 | 1839 | 0 | 0 | **+$5,293** | $603 | **$913** | 54.5% | $184 | $330 | +$241 |
| M1 UseBoth ON | 1839 | 1300 | 539 | 0 | +$8,115 | $758 | **$865 <900** | 54.5% | $238 | $450 | +$369 |
| **A/B UseBoth OFF** | 2793 | 1839 | 0 | 954 | **+$11,078** | $457 | **$927** | 64.7% | $279 | $330 | +$504 |
| A/B UseBoth ON | 2793 | 1300 | 539 | 954 | +$13,901 | $492 | **$886 <900** | 64.7% | $333 | $450 | +$632 |

Green months: **19 / 22** on all four. Red: **2025-01, 2025-06, 2026-10**.

UseBoth ON = **539 / 1839 = 29%** first tickets at 0.02. Same trade count as OFF (size only). Floor breaks $900.

A/B added **954** ticket-B (52% of A reached +24). Extra cost vs M1: comm +$95, same swap (B rarely overnight in this book — swap_paid identical $330). Extra B death is **~$2** not **−$48**.

## Monthly (booked on close)

| month | M1 OFF | M1 ON | A/B OFF | A/B ON |
|---|---:|---:|---:|---:|
| 2025-01 | −50 | −36 | −50 | −36 |
| 2025-02 | +91 | +108 | +117 | +134 |
| 2025-03 | +140 | +227 | +158 | +245 |
| 2025-04 | +360 | +573 | +558 | +772 |
| 2025-05 | +257 | +366 | +376 | +485 |
| 2025-06 | −50 | −76 | −13 | −40 |
| 2025-07 | +218 | +259 | +292 | +333 |
| 2025-08 | +29 | +53 | +57 | +82 |
| 2025-09 | +234 | +273 | +295 | +334 |
| 2025-10 | +803 | +1,245 | +1,349 | +1,790 |
| 2025-11 | +418 | +621 | +611 | +814 |
| 2025-12 | +344 | +369 | +571 | +596 |
| 2026-01 | +565 | +1,088 | +1,058 | +1,581 |
| 2026-02 | +38 | +320 | +981 | +1,263 |
| 2026-03 | +674 | +800 | +1,585 | +1,712 |
| 2026-04 | +646 | +675 | +1,015 | +1,045 |
| 2026-05 | +148 | +335 | +451 | +638 |
| 2026-06 | +238 | +408 | +639 | +809 |
| 2026-07 | +352 | +549 | +559 | +756 |
| 2026-08 | +43 | +124 | +267 | +348 |
| 2026-09 | +31 | +206 | +385 | +560 |
| **2026-10** | **−142** | **−253** | **−43** | **−154** |

## XAUUSD_l only 2026.06.01–10.23 (live feed, comm $0)

Start $1000 **inside** this window — no 2025 cushion, so floors look worse.

| mode | n | net | DD | floor | week 16–24 Oct |
|---|---:|---:|---:|---:|---|
| M1 OFF | 499 | +$558 | $517 | $821 | n=20 **−$25.44** |
| M1 ON | 499 | +$1,066 | $557 | $799 | n=20 +$61.01 (8×0.02) |
| A/B OFF | 757 | +$1,857 | $449 | $873 | n=31 **+$21.96** (B=11) |
| A/B ON | 757 | +$2,365 | $481 | $836 | n=31 +$108.41 |

Live tape **89107596** D13 that week: **n=28 −$145.97** — that was **old M2 close+reopen 0.02**, not these four.

## vs tape (do not confuse)

| book | tape | this sim |
|---|---|---|
| Demo 91193150 14Sep–15Oct M1 all 0.01 | n=90 **+$209.51** | stitch M1 OFF n=101 **+$39.30** (live _l spread $0.42 + comm + swap; demo was _o ~$0.22). Money-parity engine without extra costs was ~+$247. |
| Same window M1 UseBoth ON | — | **−$57.55** — UB would have lost the window demo actually won. |
| Same window A/B OFF | not run | n=149 **+$327** — **unproven**. |
| Live week old M2 | n=28 **−$145.97** | M1 OFF −$26 / A/B OFF +$22. Old 0.02 death is the hole. |

## What this is / is not

- **Collectable now on 89107596:** M1 UseBoth **OFF** only. Floor $913 on the $1000 stitch. ~+$240/mo average, Oct 2026 still red (−$142).
- **A/B UseBoth OFF:** best **sim** of the four that still holds floor ≥$900 (+$11,078 / DD $457 / floor $927). **Not proven** on 91193150. Do **not** attach to live until demo Journal shows `ADD_B` / comment `QF_D13B` 0.01.
- **Both UseBoth ON books:** floor **<$900**. 0.02 first ticket death is **−$48**. Demo window M1 ON went red. Leave OFF.
- FILE $12k / $16k / $28k = ghost. Not these numbers.
- A2 is a separate machine (magic 260816). Not in this table. Lots **add** when both long/short the same gold.

89107596 next fill is real money. Mode 2 / A/B / UseBoth stay **off** there.
