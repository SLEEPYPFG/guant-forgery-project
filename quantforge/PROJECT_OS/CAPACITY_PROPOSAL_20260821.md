# Capacity Preservation Proposal — CP-C-025 (2026-08-21)

**Trigger:** workspace at **129 MB**. The binding limit is not disk (20 GB free) —
it is the Arena snapshot cap of **~128 MB**. We are just over it, which is why
persistence is failing.

**Target:** get to ~95 MB with zero loss of anything that cannot be regenerated
in under a minute or is not already duplicated elsewhere.

**Nothing below has been deleted.** Per D-003 every item needs your explicit
approval. Approve by tier.

---

## TIER 1 — My own session scratch. Zero risk. **0.4 MB**

Files I created this session that duplicate something else already in the workspace.

| Path | Size | Why it is safe |
|---|---:|---|
| `COMPILE_THESE/` | 128 KB | Byte-identical copies of `quantforge/MT5_DELIVERY/` — verified. Staging folder only. |
| `uploads/parity_run/` | 144 KB | Ledgers I reconstructed from the Aug-17 log. Superseded by the real `Ledger.csv`. Regenerable from the log. |
| `QF_SHADOW_SUITE/` **or** `QF_SHADOW_SUITE_v2.zip` | 124 KB / 32 KB | The zip contains the folder. Keep one. Recommend keeping the **zip** (it is what you download). |

Recommend: **approve all.** Saves ~0.4 MB. Small, but it removes three
wrong-file hazards.

---

## TIER 2 — Exact byte-duplicates. **6.28 MB**

Verified sha256-identical, both copies present.

| Delete | Keep (canonical) | Size |
|---|---|---:|
| `uploads/QF_Preflight_Ticks.csv` | `quantforge/data/collected/real_preflight_20260813/QF_Preflight_Ticks.csv` | **5.59 MB** |
| `parity_runs/run1_20260820/20260820.log` | `uploads/20260820.log` | **0.69 MB** |

The uploads copy is your staging area; the project copy is canonical and is the
one referenced by the data registry. Recommend: **approve.**

---

## TIER 3 — Golden equity curves. **26.21 MB** ← the big one

`GOLDEN_Equity.csv` is one row per bar (100,022 rows, 3.3 MB each), eight files
across the two golden sets.

**`compare_parity.py` never opens them.** Verified — the gate reads only
`GOLDEN_Ledger.csv` and `GOLDEN_Summary.json`. The equity curves are a
by-product.

| Set | Files | Size | Recommendation |
|---|---:|---:|---|
| `reports/parity_golden_q/*/GOLDEN_Equity.csv` | 4 | **13.11 MB** | **Delete.** I generated this set today; one command, ~50 s, fully reproducible. |
| `reports/parity_golden/*/GOLDEN_Equity.csv` | 4 | **13.10 MB** | **Keep.** This is the FROZEN governance baseline. Deleting part of a frozen artifact breaks the property that makes it useful. |

Regeneration if ever needed:
```bash
python3 scripts/parity/gen_parity_golden.py --out reports/parity_golden_q \
        --lot-step 0.01 --lot-round round --max-lot 1.0
```

Recommend: **approve the `_q` half only** (13.11 MB). Leave the frozen set intact.

---

## TIER 4 — Superseded run archive. **3.61 MB** — your call

| Path | Size | Note |
|---|---:|---|
| `parity_runs/run1_20260820/Equity.csv` | 3.61 MB | Run #1's per-bar curve. Run #2 (v1.236) supersedes it. |

Run #1's `Ledger.csv`, `Periods.csv`, `Summary.txt` and `MANIFEST.md` are tiny —
**keep those**, they are the audit trail proving the before/after. Only the bulky
equity curve is in question, and it can be re-derived from the ledger if ever
needed.

Recommend: **defer** unless you need the space. It is real evidence, not junk.

---

## EXPLICITLY NOT PROPOSED — do not delete these

| Path | Size | Why it stays |
|---|---:|---|
| `uploads/QF_History_*_Rates.csv` | **41.8 MB** | **Referenced by live code** — `research/indicators/hx008_pullback_confirmation.py`, `MT5_DELIVERY/QF_MultiTF_HistoryCapture.mq5`, `reports/V122_PARITY_20260814_2023.json`. Also the only surviving real-account MultiTF capture (G-501 records the originals as lost in a sandbox reset). Irreplaceable. |
| `quantforge/data/raw/GOLD *.txt` | 22.6 MB | The Python canonical dataset. Every golden number derives from it. |
| `quantforge/data/collected/**` | 15 MB | Reconciled demo/real ledgers, parity evidence. |
| `uploads/Equity.csv`, `Ledger.csv` | 3.7 MB | **Run #2 — current evidence, not yet fully analysed.** |
| `uploads/2026081*.log`, `20260821.log` | 3.0 MB | Compile/run provenance for every claim in the parity report. |
| `quantforge/reports/indicator_audits/` | 2.4 MB | 153 audit JSONs, catalogued. |

---

## Totals

| Approve | Recovers | Workspace after |
|---|---:|---:|
| Tier 1 only | 0.4 MB | 128.6 MB |
| Tiers 1+2 | 6.7 MB | 122.3 MB |
| **Tiers 1+2+3(_q only)** | **19.8 MB** | **≈109 MB** ← recommended |
| Tiers 1+2+3+4 | 23.4 MB | ≈105.6 MB |

Recommended stopping point is **≈109 MB** — comfortably under the 128 MB cap with
headroom for the next few runs, and nothing lost that is not either duplicated
or regenerable in under a minute.

## Longer-term note

Each tester run you upload adds ~4 MB (`Equity.csv` dominates). At 8 shadow
variants writing per-bar equity, this will recur. Two options for later:
1. Only upload `Equity.csv` when a bar-level diagnosis is actually needed.
2. Add an `InpEquityEveryNBars` input to thin the curve (e.g. every 12 bars =
   hourly) — 12× smaller, still fine for drawdown reconstruction.

Recommend option 2 as a small CP before the shadow week starts.

---

# EXECUTION RECORD — CP-C-025 APPROVED AND COMPLETED (2026-08-21)

**Approval:** user, 2026-08-21, "delete all your recommendations stop at 109 mb"
= Tiers 1 + 2 + 3(`_q` only). Tier 4 **not** executed (deferred).

**Pre-deletion hash gate: PASS** — every canonical survivor verified present and
byte-identical before anything was removed. 5/5 `COMPILE_THESE` files matched
`MT5_DELIVERY`; zip integrity + 4 members + 8/8 presets verified; both Tier-2
duplicates confirmed sha256-identical to their surviving canonicals; all four
`_q` scenarios confirmed to retain `GOLDEN_Ledger.csv` + `GOLDEN_Summary.json`.

| Tier | Item | Recovered |
|---|---|---:|
| 1 | `COMPILE_THESE/` | 128 KB |
| 1 | `uploads/parity_run/` | 144 KB |
| 1 | `QF_SHADOW_SUITE/` (zip retained) | 124 KB |
| 2 | `uploads/QF_Preflight_Ticks.csv` | 5.59 MB |
| 2 | `parity_runs/run1_20260820/20260820.log` | 0.69 MB |
| 3 | `parity_golden_q/{BASE,BEST,MID,WORST}/GOLDEN_Equity.csv` | 13.11 MB |
| | **TOTAL** | **20 MB** |

**Workspace: 129 MB → 109 MB.** Now 19 MB under the ~128 MB snapshot cap.

## Post-deletion verification — all PASS

- Frozen golden **untouched**: BASE summary `ac65fac6f216`, net **$23,154.89**,
  all four `GOLDEN_Equity.csv` retained (3.3–3.4 MB each).
- `_q` golden still gate-usable: all four scenarios retain ledger + summary
  (BASE $22,650.56 / BEST $24,532.30 / MID $19,667.50 / WORST $15,404.12).
- Canonical `QF_Preflight_Ticks.csv` survives in `data/collected/real_preflight_20260813/`.
- `uploads/20260820.log`, `uploads/Ledger.csv`, `uploads/Equity.csv` (run #2
  evidence) all intact.
- `QF_SHADOW_SUITE_v2.zip` intact — the 8-variant deliverable is unaffected.
- Zero project source, config, `core/`, `memory/`, `journal/`, `data/raw/`,
  `data/collected/` or `MT5_DELIVERY/` files touched.

## Regeneration recipe for the one deleted derived artifact

```bash
cd /home/user/quantforge
python3 scripts/parity/gen_parity_golden.py --out reports/parity_golden_q \
        --lot-step 0.01 --lot-round round --max-lot 1.0     # ~50 s, restores Equity.csv
```

## Deferred / not executed

- **Tier 4** `parity_runs/run1_20260820/Equity.csv` (3.61 MB) — retained. It is
  genuine before/after evidence, and we are already under the cap.
- `uploads/QF_History_*_Rates.csv` (41.8 MB) — **protected**. Referenced by live
  code and the only surviving real-account MultiTF capture (G-501).

## Standing risk

Each uploaded tester run costs ~4 MB, ~95% of it `Equity.csv`. Eight shadow
variants writing per-bar equity will breach the cap again within days.
**Recommended CP before the shadow week:** add `InpEquityEveryNBars` to both
suite EAs (12 = hourly sampling, 12× smaller, still sufficient to reconstruct
drawdown).
