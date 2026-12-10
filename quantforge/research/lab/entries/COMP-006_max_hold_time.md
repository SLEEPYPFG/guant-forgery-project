---
id: COMP-006
type: exit_rule
name: "72-bar hard time exit"
version: "1.0"
status: ACCEPTED
code_paths: ["core/execution_lab.py"]
params: {max_hold_bars: 72}
why_it_worked: "After 6 hours (72×5min), if neither stop nor runner activated, exit at market close rather than holding dead money through swap events."
related_entries: ["V1.2.2"]
---
