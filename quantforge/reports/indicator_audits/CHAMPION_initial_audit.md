# CHAMPION — initial audit

**Status:** `QUARANTINED_PENDING_MTF_REBUILD`  
**Reason:** Current higher-timeframe data use cannot be accepted as a causal/parity-safe source for performance testing.

## Critical issues
1. **H1 MSI is not explicitly lagged to a completed H1 bar.** `request.security(..., lookahead_off)` is used for ATR, multiplier and HL2, then chart-level MSI bands are updated using current chart close. This is not the prior-completed-H1 mapping requirement established after the MSI incident.
2. **H1 macro SMA filters are also not explicitly prior-H1-bar values.** A historical/non-realtime value can appear stable while the live intrabar state differs. The canonical implementation must map the latest fully closed H1 observation to each lower-timeframe bar.
3. **TIA MTF has the same issue.** Its non-repaint flag changes lookahead policy, but it does not specify a strict prior-confirmed HTF signal contract. `non_repaint=false` explicitly enables lookahead-on behavior and must be research-only/blocked.
4. **This is an indicator, not a strategy.** It draws A/B boxes at current close and has no complete order, quantity, partial-exit, commission, balance, margin or equity ledger.
5. **No one-position invariant:** hybrid/barbell signals have separate cooldown tracking, but `inLong/inShort` only controls MSI exit annotation. The script can issue new entry alerts without a unified open-position state.

## High-impact implementation issues
- `beLock` is displayed but not applied to an execution state.
- `dev1` and `dev2` inputs are unused.
- `slDist`/`tpDist` are visual box distances, not actual fills.
- Current-bar body/cloud, movement and MSI state are used for confirmed arrow conditions; canonical execution must shift these signals.
- Toxic-hour parsing uses string substring matching, not exact hour parsing.
- TIA trend divides by cloud range without a zero-range guard.
- Persistent state inside two calls to `f_halftrend` needs an explicit parity fixture to prove the two instances are independent.

## Required rebuild before performance test
1. Create a canonical config for one signal mode only (Hybrid or Barbell Breakout); do not optimise both simultaneously.
2. Rebuild MTF macro, TIA and MSI as prior-completed-H1 features in Python.
3. Use a one-position event ledger; define whether opposite signal exits, reverses, or is ignored.
4. Implement actual Unit A/Unit B quantities and exits, with broker costs and stop-first intrabar ordering.
5. Compare MSI OFF, corrected MSI gate, corrected macro gate, corrected TIA gate and their ablations.

## Decision
Historic results and the label `Default (Certified)` are invalid as proof. The indicator's components remain research hypotheses only.
