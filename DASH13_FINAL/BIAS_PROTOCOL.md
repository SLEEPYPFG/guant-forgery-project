# POL-11 — Window-fit is bias (mandatory)

_Added 2026-10-30 after live 89107596 Oct crash and HTF-gate research._

## Rule

**Any action that erases the bad trades in a specific time window is biased.**

A filter, gate, SL, halt, or “no-buy if X” is **not acknowledged** because it turns
October 2026 (or any named two weeks) green.

It is only acknowledged if it still filters **noise / bad trades on books that
were not used to invent the rule**:

| must still hold | example |
|---|---|
| 18m live-legal stitch | 2025.01–2026.10 flatten + LiteFinance costs |
| Quiet / other-regime tape | Dukascopy 2015–2024 (Swiss bid) |
| The pain window | Sep–Oct 2026 / 16–30 Oct — reported, **not** the only score |
| Out-of-sample later | next month after the rule is frozen |

If it only works where you already **saw** the losers, it is hindsight.
Conditions that were obvious **after** the dump (H1 was sell, M30 was sell,
“don’t buy in a crash”) are not an edge.

## Failed example (do not revive)

- **M30/H1 no-buy** (one way): Oct 16–30 went green by deleting dump-longs.
  That is a two-week filter. **Rejected.**
- **M5+M30 both-ways / shorts also gated:** fair test. 18m +$5,170 → +$1,101.
  Oct 16–30 still red. Duka cut in half. **Rejected.** Gates either cheat
  the window or kill D13.

## Pass test (run all three, same code)

```
BASE vs RULE
  stitch 18m:  net, DD, floor, WR   (must not gut identity)
  duka 2015-24: net, DD, floor      (quiet years)
  crash window: net                 (report only)
```

A rule that **only** improves the crash window **fails POL-11**.
A rule that improves the crash window **and** holds 18m + Duka may be proposed.
FILE/ghost numbers are not a book (POL-10).

## Engines

Python: `quantforge/core/bias.py` → `window_fit_fail(...)`.
CROSSCHECK sims must print POL-11 fail when a pack is crash-green and 18m/Duka-red.
Do not put rejected gates in `QF_DASH13_FINAL_Demo.mq5`.
