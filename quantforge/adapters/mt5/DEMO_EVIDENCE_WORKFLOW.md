# V8 and Triple — shared demo-evidence workflow

This is a paper/demo evidence harness. It does not connect to MT5 and cannot place trades.

## 1. Freeze one candidate

Use **one** candidate only—V8 or Triple chart-timeframe-only—on the XAUUSD demo observation. Record the Pine adapter configuration hash from the gate output. Do not run both as independent systems on the same XAUUSD risk budget.

## 2. Capture the broker symbol facts

Copy `litefinance_symbol_metadata_template.json`, fill it from the **actual MT5 symbol specification**, and save it outside the template name, for example `litefinance_xauusd_metadata_captured.json`.

Never enter account credentials or personal details.

## 3. Capture alert parity

Use the candidate-specific alert template:

- `V8_alert_parity_template.csv`
- `TRIPLE_alert_parity_template.csv`

Record at least 20 real TradingView alert decisions, normalized to UTC. Set `match_status` to `MATCH` only after checking the direction and canonical signal timestamp. Do not mark unknown rows as matches.

## 4. Capture demo trades for four calendar weeks

Append actual demo outcomes to the matching candidate reconciliation template. Preserve raw MT5 export separately; the reconciliation CSV is the normalized review ledger.

## 5. Run the evidence gate

```bash
python adapters/mt5/evaluate_demo_gate.py V8 \
  adapters/mt5/V8_alert_parity_filled.csv \
  adapters/mt5/V8_demo_reconciliation_filled.csv \
  adapters/mt5/litefinance_xauusd_metadata_captured.json
```

Use `TRIPLE` and the Triple files for Triple. The output is written to `reports/demo_gate/`.

## Gate meanings

- `PENDING_EXTERNAL_EVIDENCE`: expected until real external data is supplied. It is not a failure.
- `PAPER_DEMO_EVIDENCE_READY`: the required files and minimum records exist; it authorizes a human review of the paper-demo evidence only.

Neither state grants permission for live trading or makes a return forecast.
