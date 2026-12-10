# QF V8 SR V1.2 signal-only MT5 audit EA

`QF_V8_SR_V1_2_SignalAuditEA.mq5` is the V8 counterpart to the existing Triple signal audit. It is read-only: no order API or trade-management function is present.

Attach it only to `XAUUSD_o` M5, with the defaults unchanged. It logs V8 completed-bar candidate events, quality score, EMA20 extension, UTC/server timestamps, and the V1.2 rollover boundary to the Experts tab and `MQL5/Files/QF_V8_SR_V1_2_SignalAudit.csv`.

It is intentionally not yet necessary to attach this weekend. Triple is the first audit track. This exists so V8 receives equivalent broker-feed parity infrastructure before any candidate comparison or execution decision.
