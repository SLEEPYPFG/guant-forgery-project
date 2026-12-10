# QuantForge Smart Journal — governance policy

## Purpose
The Smart Journal is a persistent research second brain. It records strategy provenance, broker conditions, signals, virtual/demo trades, decisions, anomalies, rejected ideas and hypotheses so work survives limited chat memory.

## It may
- calculate trade, regime, cost, spread, swap and execution attribution;
- flag signal/implementation drift;
- group losses by time, direction, feature values, session and exit reason;
- identify data gaps and broker-condition anomalies;
- propose **quarantined hypotheses** for offline testing;
- scan source for unsafe/static/look-ahead/toxic patterns;
- rank evidence quality and list missing validation gates.

## It may not
- alter a frozen strategy during a demo/virtual observation;
- place broker orders;
- claim a discovered filter is valid before predeclared holdout testing;
- turn a four-week result into a live-launch guarantee;
- silently replace historical evidence or delete archived candidates.

## Hypothesis lifecycle
`OBSERVED → PROPOSED → PREDECLARED → OFFLINE_TESTED → HOLDOUT_TESTED → PARITY_TESTED → ACCEPTED/REJECTED`

Every hypothesis records data range, source/config hashes, cost model, result, and reason for decision. A live/demo journal entry can generate a hypothesis, but it cannot be traded until a later controlled cycle.

## Four-week rule
During a frozen demo interval, journal findings are logged but strategy parameters remain unchanged. At interval end, the journal produces a review package; it does not auto-optimize.
