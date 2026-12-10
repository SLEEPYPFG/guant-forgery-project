# LiteFinance MT5 terminal calibration update — 2026-08-08

## Evidence source

User supplied MT5 Demo/Hedge screenshots of the `XAUUSD_o` symbol specification and live order window. This terminal evidence supersedes earlier public-page assumptions where they conflict.

## Confirmed terminal facts

| Field | Terminal value |
|---|---|
| Symbol | `XAUUSD_o` |
| Account context | LiteFinance MT5 Demo, Hedge |
| Digits | 2 |
| Contract size | 100 |
| Calculation | CFD |
| Margin currency / profit currency | USD / USD |
| Spread | Floating |
| Stops level | 0 |
| Execution | Market |
| Filling | Fill or Kill |
| Minimum / maximum / step volume | 0.01 / 100 / 0.01 |
| Margin rate, initial / maintenance | 0.002 / 0.002 |
| Approx. displayed margin per 1.00 lot | buy $868.42; sell $868.39 |
| Commission schedule | `$5 USD per lot (min 0.01)`, instant by deal volume |
| Trading session, server clock | Mon–Fri 01:06–23:59 |
| Server offset | UTC+3 observed from Friday 23:55 MT5 = 20:55 TradingView UTC; Tehran was 00:25 UTC+3:30 |

## Still unresolved

The specification dialog displays tick size and tick value rounded as `0.00` / `0`. These cannot be safely inferred from display rounding. `QF_SymbolAudit.mq5` is supplied to print full API precision without placing orders.

Swap long/short and triple-swap day also remain pending the script output.

## Commission-model correction

Earlier LiteFinance paper profiles used a zero-commission Classic assumption. The terminal specification instead shows **$5 per lot per deal**. In the current execution laboratory, realized quantities are charged on close; the calibrated equivalent is therefore **$10 per lot round turn** for a full position.

This is documented in `core/litefinance_mock.py`. It is not a claim about any broker fee beyond the terminal evidence; a future demo-deal ledger will validate actual charged commission.

## Recalculated symmetric candidate figures

The common robustness suite and Triple full protocol were rerun under the terminal-derived commission schedule. Full output is retained in their JSON artifacts.

| Candidate form | Monthly net | DD | WR | PF | TPM |
|---|---:|---:|---:|---:|---:|
| V8 quality-gated no-churn | 12.44% | 8.65% | 50.2% | 1.56 | 65.6 |
| Triple native TIA-extension <=1.5 ATR | 14.66% | 5.35% | 51.6% | 1.80 | 52.6 |

The qualitative status does not change: both remain research candidates, neither is approved for live trading. The Triple account-form continues to be the first paper-demo candidate, pending exact tick/swap audit and external trace reconciliation.

## Account consequence at the observed contract size

At 100 oz/lot, a `.01` unit has approximately $1 per $1.00 gold-price movement. A 16-price-unit stop is therefore about $16 gross risk before spread, slippage and commissions—about 1.6% of $1,000. Two `.01` units remain above the 2% cap.
