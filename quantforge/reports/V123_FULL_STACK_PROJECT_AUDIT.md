# QuantForge V1.2.3 Full Stack — Project Audit

**Generated:** 2026-08-16 22:16  
**Dataset:** GOLD M5, 100,022 bars, 2025-01-22 10:35:00 → 2026-06-23 01:10:00 (516.6 days / 16.97 months)  
**Costs:** LiteFinance realistic — spread $0.30, slippage $0.10, commission $10/RT lot, swap long −89 pts/lot, swap short +3 pts/lot  
**Initial equity:** $1,000  
**Circuit breaker:** halt if balance < $800  

---

## 1. Headline results

| Metric | V1.2.2 vanilla (anchor) | V1.2.3 Conservative | V1.2.3 Full Stack |
|---|---:|---:|---:|
| Trades | 1,023 | 997 | 997 |
| Win rate | 50.8% | 51.2% | 51.2% |
| Profit factor | 1.51 | 1.50 | 1.48 |
| Avg win / Avg loss | $22.00 / $-15.05 | $74.40 / $-52.10 | $139.84 / $-98.90 |
| Trades / month | 60.3 | 58.7 | 58.7 |
| **Total profit (bank + acct)** | **$3,872**¹ | **$12,567** | **$23,155** |
|   ↳ Withdrawn to bank | (n/a) | $8,336 | $15,168 |
|   ↳ Final account balance | $4,872¹ | $5,231 | $8,987 |
| Return on $1k | 387%¹ | 1257% | 2315% |
| **Worst realized DD (vs Q-start)** | 8.89%¹ | **10.48%** | **12.54%** |
| Worst intra-Q MTM pk-tr | — | 15.37% | 19.41% |
| Avg monthly net profit | $228¹ | $740 | $1,364 |
| Compounded monthly | 9.8%¹ | 16.6% | 20.6% |
| Circuit breaker hit? | no | no | no |
| ≥$100/mo (≥10%) gate | ✅ | ✅ | ✅ |
| ≤20% max DD gate | ✅ | ✅ | ✅ |

¹ *V1.2.2 vanilla shown here in its canonical fixed-0.01-lot/no-WD form (project default). When run through the same quarterly 75/25 money manager it nets $11,522 total; see earlier quarterly report.*

---

## 2. Quarterly breakdown — V1.2.3 Full Stack (A=2.0×, B blocked, C=1.0×)

| Q | Start $ | End pre-WD $ | Profit $ | WD 75% $ | Retain 25% $ | Next Q $ | DD vs Q-start | Intra-Q MTM | #Tr |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1,000.00 | 1,002.64 | +2.64 | 1.98 | 0.66 | 1,000.66 | 11.77% | 12.63% | 53 |
| 2 | 1,000.66 | 1,049.08 | +48.42 | 36.31 | 12.10 | 1,012.77 | 5.83% | 15.58% | 65 |
| 3 | 1,012.77 | 1,623.71 | +610.95 | 458.21 | 152.74 | 1,165.50 | 2.27% | 11.11% | 65 |
| 4 | 1,165.50 | 2,513.16 | +1,347.66 | 1,010.75 | 336.92 | 1,502.42 | 4.79% | 16.20% | 214 |
| 5 | 1,502.42 | 19,716.73 | +18,214.32 | 13,660.74 | 4,553.58 | 6,056.00 | 0.79% | 19.41% | 414 |
| 6 *(partial)* | 6,056.00 | 8,986.90 | +2,930.91 | 0.00 | 0.00 | 8,986.90 | 12.54% | — | 186 |

Chain check: ✅ every Q's next-start = start + 25%×profit (or = end balance if loss).

---

## 3. Quarterly breakdown — V1.2.3 Conservative (A=1.5×, B blocked, C=0.8×)

| Q | Start $ | End pre-WD $ | Profit $ | WD 75% $ | Retain 25% $ | Next Q $ | DD vs Q-start | Intra-Q MTM | #Tr |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1,000.00 | 1,035.04 | +35.04 | 26.28 | 8.76 | 1,008.76 | 10.48% | 11.35% | 53 |
| 2 | 1,008.76 | 1,070.86 | +62.09 | 46.57 | 15.52 | 1,024.28 | 3.49% | 12.23% | 65 |
| 3 | 1,024.28 | 1,491.59 | +467.31 | 350.48 | 116.83 | 1,141.11 | 2.93% | 9.03% | 65 |
| 4 | 1,141.11 | 2,172.32 | +1,031.21 | 773.40 | 257.80 | 1,398.91 | 3.83% | 12.28% | 214 |
| 5 | 1,398.91 | 10,917.80 | +9,518.89 | 7,139.16 | 2,379.72 | 3,778.64 | 0.49% | 15.37% | 414 |
| 6 *(partial)* | 3,778.64 | 5,230.75 | +1,452.12 | 0.00 | 0.00 | 5,230.75 | 9.28% | — | 186 |

---

## 4. Parity verification

Results are cross-checked against the research-harness totals in
`research/srb/v123_quarterly_7525_test.py` (the OFFLINE_TESTED verified simulator).

| Figure | Research reference | Project run | Match? |
|---|---:|---:|:---:|
| V1.2.3 Full total profit | 23,154.89 | 23,154.89 | ✅ |
| V1.2.3 Full total withdrawn | 15,167.99 | 15,167.99 | ✅ |
| V1.2.3 Full final balance | 8,986.90 | 8,986.90 | ✅ |
| V1.2.3 Full worst DD | 12.54 | 12.54 | ✅ |
| V1.2.3 Conserv total profit | 12,566.66 | 12,566.66 | ✅ |
| V1.2.3 Conserv final balance | 5,230.75 | 5,230.75 | ✅ |
| V1.2.2 anchor trades | 1,023.00 | 1,023.00 | ✅ |

---

## 5. What V1.2.3 actually changes vs V1.2.2

V1.2.3 does **not** change any indicator or entry rule. The entry-generation code
(`core/triple_v1_2.py`) and exit model (`core/execution_lab.py`) are the FROZEN V1.2.2
engine. V1.2.3 layers three things on top as a post-build money-management +
conviction overlay:

1. **Conviction tier filter** (`core/conviction_filters.py`)
   - Tier A: TA signal + trend_ali macro HMA + ravand M18/H1 HA all agree → high conviction
   - Tier B: TA signal + trend_ali agree, but ravand *opposes* → BLOCKED (empirically negative E/T)
   - Tier C: everything else (TA fires, one or both macro filters neutral/opposed) → base size
2. **Conviction-tiered dynamic sizing** (`core/money_management.py`)
   - Tier A: 2.0× base risk (3.2% of equity, Full) or 1.5× (2.4%, Conservative)
   - Tier B: 0× (no trade)
   - Tier C: 1.0× base (1.6%, Full) or 0.8× (1.3%, Conservative)
3. **Continuous compounding + 75/25 quarterly withdrawal**
   - Lots are recomputed every trade from *current* equity (not starting equity)
   - At the end of each 90-day period: if profit > 0, 75% goes to bank, 25% stays as working capital; if loss, no WD, loss stays; next Q resets at the new balance.

---

## 6. Run time

| Preset | Wall time |
|---|---:|
| V1.2.2 anchor (fixed-lot, no MM) | 8.8s |
| V1.2.3 Conservative (compound+WD) | 11.2s |
| V1.2.3 Full Stack (compound+WD) | 11.2s |

---

## 7. Project integration status / governance

| Item | Status |
|---|---|
| V1.2.2 frozen MQL5 EAs (L1 demo / L3 real read-only) | ✅ built, pending D-010 MetaEditor compile |
| V1.2.3 Python engine (core/canonical_runs, core/money_management, core/conviction_filters) | ✅ integrated, parity-verified against research harness |
| V1.2.3 MQL5 EA port | ❌ not yet started (proposed next build: V1.2.3-L1 Demo) |
| L3 real-read-only cohabitation safety | ✅ V1.2.2-L3 uses only CopyRates/SymbolInfoDouble/FileWrite/ObjectCreate (zero OrderSend/PositionOpen) |
| Holdout (post-2026-06-23) validation | ❌ not yet available (data ends at 2026-06-23) |
| POLICIES.md / DECISION_LOG.jsonl D-001…D-010 | ✅ binding; no frozen V1.2.2 files mutated |
