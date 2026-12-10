"""Lightweight static warnings for disconnected Pine indicator dashboards."""
from __future__ import annotations
import re

def audit(source: str) -> dict:
    issues = []
    lower = source.lower()
    if 'indicator(' in lower and re.search(r'(monthly|profit factor|\bpf\b|\bwr\b|drawdown|\btpm\b)', lower):
        issues.append('indicator_contains_strategy_performance_claims')
    if 'table.cell' in lower and re.search(r'\d+(?:\.\d+)?%\s*(?:mo|monthly|dd)', lower):
        issues.append('dashboard_contains_static_percentage_claim')
    if 'box.new' in lower and 'strategy.' not in lower:
        issues.append('visual_order_boxes_without_strategy_ledger')
    # MTF policy (2026-08-12): any request.security MUST use lookahead_off so that
    # the HTF value reflects the LAST FULLY CLOSED HTF bar, never the forming one.
    if 'request.security' in lower:
        if 'lookahead_off' not in lower:
            issues.append('mtf_request_without_lookahead_off_policy_violation')
        if 'barmerge.gaps_off' not in lower:
            issues.append('mtf_request_without_explicit_barmerge_flags_review')
    if 'lookahead_on' in lower:
        issues.append('lookahead_on_present_forbidden')
    if source.startswith('// @version'):
        issues.append('possible_invalid_version_directive_spacing')
    return {'issues': issues, 'status': 'PASS' if not issues else 'REVIEW_REQUIRED'}
