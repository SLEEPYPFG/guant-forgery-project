# Triple SR V1.2 immediate historical virtual-execution backfill

## File

`QF_Triple_SR_V1_2_VirtualBackfill.mq5`

## What it does

This one-shot, read-only Script replays the fixed June–July 2026 LiteFinance broker server-time range and writes a virtual lifecycle ledger using the frozen V1.2 logic:

- candidate and active-position rejection;
- virtual entry at M5 open with declared synthetic spread/slippage;
- virtual stop / stop-tie;
- runner activation / trail updates;
- 72-bar time exit;
- virtual pre-rollover flat at server 23:55;
- virtual P&L with declared round-turn commission.

It does not contain any order API. It cannot trade.

## Run immediately

1. Open the source file in QuantForge and copy it.
2. In MetaEditor create a new **Script**, paste it, save and compile.
3. Drag it onto the `XAUUSD_o` M5 chart.
4. Leave all inputs unchanged.
5. In Experts, capture the `QF_VIRTUAL_BACKFILL BEGIN` and `END` lines.
6. Upload the CSV from `MQL5/Files/`:

`QF_Triple_SR_V1_2_VirtualBackfill.csv`

## Interpretation

This is the MT5-side virtual ledger that will be compared to the Python V1.2 virtual reference. It is a reconstruction test, not a profitability claim and not a demo order.
