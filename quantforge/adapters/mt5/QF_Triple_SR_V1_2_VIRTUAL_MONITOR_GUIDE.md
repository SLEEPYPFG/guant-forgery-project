# Triple SR V1.2 read-only virtual execution monitor

## Safety

`QF_Triple_SR_V1_2_VirtualExecutionMonitor.mq5` contains no order-send/open/close/modify API. It only creates a **virtual** state and CSV lifecycle log. AutoTrading can remain off.

## What it monitors after attachment

At each new broker M5 bar it:

1. processes the prior closed M5 bar against any active virtual position;
2. applies stop-first ambiguity; 
3. activates/updates the virtual runner;
4. applies maximum-hold and pre-rollover virtual exits;
5. computes the next candidate from the prior completed bar;
6. enters a new virtual position only if its virtual state is flat;
7. logs all lifecycle events to `MQL5/Files/QF_Triple_SR_V1_2_VirtualMonitor.csv`.

## Important limitation

This monitor starts flat when attached. It does not reconstruct a virtual position already in progress before attachment. Historical execution reproduction therefore requires a separate virtual **backfill** script, which is the next artifact. This live monitor is for fresh out-of-sample broker bars after it is attached.

## Attach later

Attach it to `XAUUSD_o` M5 only after compiling. Keep every default. The first Experts line must be:

`QF_TRIPLE_VIRTUAL INIT read-only; no orders can be sent; symbol=XAUUSD_o`

Do not use this file to replace the existing signal-only audit EA yet; both can coexist, although the signal-only EA is sufficient until the virtual-backfill artifact is ready.
