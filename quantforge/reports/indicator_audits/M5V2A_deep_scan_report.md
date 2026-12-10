# M5 V2 A deep scan

## Execution result
The 20/80 8/8 profile generated high return but 177 TPM. A 30/70 20/40 delayed runner reduced frequency but had 43.1% WR.

## Quality profile

| Quality / extension | Monthly net | DD | WR | PF | TPM |
|---|---:|---:|---:|---:|---:|
| No quality/extension limit | 12.15% | 14.36% | 43.1% | 1.43 | 80.3 |
| Score>=4 | 13.90% | 10.97% | 44.0% | 1.53 | 77.0 |
| Score>=4, extension<=1 ATR | 6.65% | 11.67% | 41.8% | 1.32 | 58.0 |
| Score>=4, extension<=1.5 ATR | 10.88% | 7.59% | 44.6% | 1.47 | 66.9 |

## Locked forward windows
3/5 windows passed the preliminary PF>=1.2, monthly>=5%, DD<=15% gate (60%). The two strongest windows exceed normal TPM, and the early 2025 windows are below 5% net/month.

## Decision
`ARCHIVE_COMPONENT; V8_SUPERIOR`

M5 V2 A improves after quality filtering but does not reach the 45% WR floor and has weaker forward consistency than V8 no-churn (60% versus 80% preliminary pass rate). Retain its extension-quality insight, but do not promote its signal stream over V8.
