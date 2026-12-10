# XAUUSD_o swap-rollover exposure — terminal-calibrated diagnostic

## New broker fact

The LiteFinance `XAUUSD_o` terminal API reports swap in **points**:

- Long: `-89.136` points / lot / rollover
- Short: `+3.45` points / lot / rollover
- Triple rollover: Wednesday
- Point: `.01`; tick value: `$1.00` per 1.00 lot per `.01` tick

For the current `.01` account-form unit this means:

| Position | Normal rollover | Wednesday triple rollover |
|---|---:|---:|
| Long `.01` | **-$0.89136** | **-$2.67408** |
| Short `.01` | +$0.03450 | +$0.10350 |

The server is UTC+3, so the assumed server-midnight financing boundary is **21:00 UTC**. This must be validated against the first actual demo swap debit/credit.

## Historical exposure count

Using the supplied GOLD M5 data and the account-form single-runner forms, with a maximum 72 M5-bar hold:

| Candidate | Closed trades | Trades crossing rollover | Rollover events | Wednesday triple events | Total modeled swap | Largest one-trade swap |
|---|---:|---:|---:|---:|---:|---:|
| V8 quality single runner | 1,113 | 182 | 215 | 38 | -$151.06 | -$2.67 |
| Triple extension single runner | 892 | 98 | 116 | 18 | -$58.64 | -$3.57 |

These figures are historical exposure diagnostics, not forecasts. The total spans the full supplied historical period and uses a fixed `.01` account-form quantity.

## Decision

Swap cannot be ignored in `XAUUSD_o` demo research. The long charge is material relative to the account’s $16 initial stop risk.

Before starting a four-week demo, QuantForge will add and test **the same rollover-aware execution policy for both V8 and Triple**:

1. accrue verified point-mode swaps in the execution ledger; and
2. compare an explicit `flat before 21:00 UTC rollover` policy against the existing 72-bar time cap.

No policy is being silently adopted here. It must earn its place through the same cost, holdout and drawdown tests as every other execution change.
