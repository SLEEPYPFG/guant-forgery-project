# LIVE-REALISM FRAME  (POL-10)

**Additive.** POL-10 does **not** replace the other bias gates. A candidate
still has to pass all of them:

| still on | what it blocks |
|---|---|
| POL-02 / rabbit-hole | brute sweep, >1 feature, no causal test, <4 WF |
| POL-04 | lookahead / forming bar / HTF leak |
| POL-05 | unhashed “+%” claims |
| POL-06 / stability | concentration (>50% net from ≤5 trades or one month) |
| POL-07 | missing lab-journal row |
| POL-09 | skip L0→L4 |
| acceptance.py | WR/PF/DD/holdout/2×-cost |
| demo_gate.py | no demo fill evidence |
| XRF | adopted-from-YouTube without dissent |
| **POL-10 (new)** | illegal lot/partial/fill/SL — not a launch number |
| **POL-11** | window-fit: rule that only erases a known bad fortnight |

POL-10 is one more inspection, not a new religion.

What we simulate must be what LiteFinance MT5 can **send**: legal lots,
legal partials, Bid/Ask fills, spread+commission, one seat, SL that the
broker will accept. Costs were already in the culture. Tickets were not.
Now both are.

## Kernel (simulations MUST use this)

`core/mt5_fill.py` — legal lots, Bid/Ask fill, legal SL, through-market flatten or skip.

`CROSSCHECK/live_legal.py` — D13 canonical sim (`flatten` only).

`QF_DASH13_LIVELEGAL_ST.mq5` — tester through-market at bar close.

`QF_DASH13_FINAL_Demo.mq5` v1.611 — Mode 2 press SL=1 delay=0; non-press 0.01 unless UseBoth.

FILE/ghost trail (exit at SL inside the bar) is **NOT LIVE**. Do not quote it as a forecast.

Default for every new sim: **live-legal**. Pass `flatten=False` only if labelled FILE/GHOST.

## Gate

`core/live_realism.py` → `evaluate_spec(BrokerLimits.litefinance_xauusd_o(), …)`

| verdict | meaning |
|---|---|
| APPROVED | quote as post-launch expectation |
| CAUTION | quote only with the extra-cost / extra-ticket line |
| REJECTED | research label `NOT LIVE` — not a forecast |

## Hard rejects (do not forecast)

1. **Illegal volume** — 20% of 0.01 = 0.002. Min lot 0.01, step 0.01.
2. **Fill at bar extreme** — low/high of the signal bar is not known as a
   live Deal price (SP2L author path).
3. **Forming bar in the signal.**
4. **SL through the quote** left as retry (`invalid stops`). Flatten TRAIL.
5. **Zero cost** with no 2×-cost line.
6. **Silent extra ticket** on a one-seat SKU.

## Every result block

```
LIVE_REALISM  lots=0.01 min=0.01 step=0.01  partial=NO
fill=next_open  spread=20pt  comm=$0.10/0.01RT  extra_tickets=0
live_equivalent: TP1_NO_PARTIAL, full 0.01 trails from BE+$1
verdict=APPROVED
```

## DASH-13 0.01 — what live actually does

At +$36: **no cash taken off**. SL of the **whole** 0.01 → entry+$1.
Then trail. That is legal. Python MATCH that booked $7.20 (0.2 oz × $36)
was **NOT LIVE**.

Same GOLD tape, frozen $1000:

| arm | live? | net |
|---|---|---:|
| MATCH clip 20% | NO | +$9,336 |
| **no clip (VPS)** | YES | **+$10,590** |
| close+reopen 1 oz | YES but +1 RT | +$10,387 (−$203 vs legal) |

Close+reopen is how you *could* change runner size. It is a new product,
extra spread, not an upgrade to FINAL.

## A2 0.01

No partial. SL16, act16, trail. Already live-legal. Do not import D13
clip language onto A2.

## Do not

- Quote a REJECTED arm as “what we will make after launch.”
- Mix illegal Python and legal Demo in one MATCH sentence without the tag.
- Put TP36 on the D13 live ticket to “make Python easier.”
- Raise lot to 0.05 just to make 20% clip legal unless that size is the
  product (it is not; frozen $1000 = 0.01).
