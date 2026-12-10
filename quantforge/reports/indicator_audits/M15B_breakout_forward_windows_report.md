# M15B breakout-only — locked forward windows

## Method
- 16 sequential 3-month deployment windows from 2022-06 through 2026-03.
- Parameters locked: BB20/EMA50 breakout-only, 20/80 8/8 immediate runner, 0.75% risk, LiteFinance mock baseline costs.
- Seven-day signal warmup before each window; no parameter changes between windows.
- Preliminary pass: PF>=1.2, net monthly>=5%, DD<=15%.

## Result
7/16 windows pass (43.75%).

High-quality windows emerge mainly after 2024 and especially in 2025–2026. Earlier 2022–2023 windows are mostly below 5% monthly or negative, including 2023-06 at -0.67% with PF 0.91.

## Decision
`REJECTED_AS_PRIMARY_STRATEGY; ARCHIVE_BREAKOUT_COMPONENT`

M15B breakout is a valid research component with good recent behavior, but the locked 4-year forward-window result is too regime-dependent to satisfy the balanced acceptance profile. Do not scale risk merely to force the 10% target; that would convert poor historical windows into unacceptable drawdown.
