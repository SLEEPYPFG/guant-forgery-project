---
id: COMP-004
type: exit_rule
name: "Fixed structural stop ($16)"
version: "1.0"
status: ACCEPTED
code_paths: ["core/execution_lab.py"]
params: {stop_distance: 16.0}
why_it_worked: |
  $16 ≈ 3× ATR(14) on M5 gold; sits just beyond the recent swing high/low that triggered the signal,
  so noise doesn't take us out but structural breaks do. Tighter stops (<$12) increase stop-out rate;
  wider (>$20) waste R:R.
related_entries: ["V1.2.2"]
---
