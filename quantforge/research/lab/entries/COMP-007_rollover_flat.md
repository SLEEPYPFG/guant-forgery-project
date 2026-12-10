---
id: COMP-007
type: exit_rule
name: "UTC 20:55 forced flat (pre-swap)"
version: "1.0"
status: ACCEPTED
code_paths: ["core/execution_lab.py"]
params: {utc_hour: 20, utc_minute: 55, server_offset: 3}
why_it_worked: "Closes position before broker server-midnight triple-swap window; aligns with V1.2.2 MQ5 parity ordering (fires AT BAR OPEN before evaluating H/L)."
related_entries: ["V1.2.2"]
---
