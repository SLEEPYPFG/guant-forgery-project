# V8 constrained middle profile

## Version tested
**V8 LIVE entry logic**, with its clock-based news/session blackout enabled. This is a causal recreation of entry state only; it is not a broker-live test and does not use the V8 BT entry profile.

## Constrained execution specification
- fixed SL 16 points / Unit-A TP 16 points
- Unit A 20%, Unit B 80%; one total 0.5% risk budget
- Unit-B BE lock = +1 point after Unit-A fill
- 3-bar delayed step trail (+3 trigger / +4 step)
- maximum hold: 72 M5 bars
- one total open position; opposite signal exits only
- no retroactive same-bar trail fill

## Results

| Cost | Trades | Return | Max DD | WR | PF |
|---:|---:|---:|---:|---:|---:|
| 1x | 2,245 | +186.71% | 6.31% | 40.4% | 1.46 |
| 2x | 2,247 | +158.96% | 10.07% | 39.3% | 1.37 |
| 3x | 2,249 | +123.75% | 14.11% | 38.0% | 1.28 |

10- and 20-bar signal cooldowns produced identical results because the V8 state machine and one-position constraint already suppress the relevant duplicate entries.

## Decision
The profile has better friction tolerance than the earlier immediate 8/8 V8 profile, but is not accepted against the user target because its full-period win rate is only 40.4%, well below the requested 55% preference. The high raw return must not be trusted without source parity and independent holdout confirmation.
