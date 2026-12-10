"""Shared, evidence-only paper-demo gate for V8 and Triple.

It consumes external evidence; it never manufactures a trade, parity match, or
broker calibration result. A candidate may only move from PENDING when the
corresponding files contain real user/demo observations.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
from pathlib import Path
import csv, hashlib, json
from datetime import datetime, timezone

@dataclass(frozen=True)
class DemoCandidate:
    name: str
    trace_path: str
    pine_path: str
    expected_tpm_low: float
    expected_tpm_high: float
    min_alert_samples: int = 20
    min_demo_days: int = 28

CANDIDATES={
    'V8':DemoCandidate('V8','reports/indicator_audits/V8_LIVE_signal_trace.csv','adapters/pine/V8_QuantForge_Paper_Strategy.pine',22,75),
    'TRIPLE':DemoCandidate('TRIPLE','reports/indicator_audits/TRIPLE_chart_tf_signal_trace.csv','adapters/pine/Triple_QuantForge_Paper_Strategy.pine',22,75),
}
REQUIRED_SYMBOL_FIELDS=('SYMBOL_POINT','SYMBOL_DIGITS','SYMBOL_TRADE_TICK_SIZE','SYMBOL_TRADE_TICK_VALUE','SYMBOL_TRADE_CONTRACT_SIZE','SYMBOL_VOLUME_MIN','SYMBOL_VOLUME_STEP','server_timezone')

def sha256(path:Path)->str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def _read_csv(path:Path)->list[dict]:
    if not path.exists() or path.stat().st_size==0:return []
    with path.open(newline='',encoding='utf-8') as f:return list(csv.DictReader(f))

def evaluate(root:Path,candidate_name:str, alert_log:Path|None=None, demo_log:Path|None=None, symbol_metadata:Path|None=None)->dict:
    c=CANDIDATES[candidate_name.upper()]; trace=root/c.trace_path;pine=root/c.pine_path
    alerts=_read_csv(alert_log) if alert_log else []
    trades=_read_csv(demo_log) if demo_log else []
    metadata={}
    if symbol_metadata and symbol_metadata.exists():
        metadata=json.loads(symbol_metadata.read_text())
    missing_meta=[f for f in REQUIRED_SYMBOL_FIELDS if metadata.get(f) in (None,'','UNVERIFIED')]
    # Alert logs must be entered from actual TradingView notification/history.
    matched=[a for a in alerts if str(a.get('match_status','')).upper()=='MATCH']
    mismatched=[a for a in alerts if str(a.get('match_status','')).upper()=='MISMATCH']
    times=[]
    for row in trades:
        try:times.append(datetime.fromisoformat(row['actual_entry_time'].replace('Z','+00:00')))
        except (KeyError,ValueError,AttributeError):pass
    demo_days=(max(times)-min(times)).total_seconds()/86400 if len(times)>=2 else 0
    actual_spread=[]
    for row in trades:
        try:actual_spread.append(float(row['spread_points']))
        except (KeyError,ValueError,TypeError):pass
    checks={
      'canonical_trace_exists':trace.exists() and trace.stat().st_size>100,
      'pine_adapter_exists':pine.exists() and pine.stat().st_size>100,
      'symbol_metadata_verified':not missing_meta,
      'minimum_alert_sample':len(alerts)>=c.min_alert_samples,
      'alert_parity':len(alerts)>=c.min_alert_samples and not mismatched and len(matched)/len(alerts)>=.95,
      'four_week_demo_window':demo_days>=c.min_demo_days,
      'demo_trade_records_present':len(trades)>0,
    }
    passed=all(checks.values())
    return {'candidate':asdict(c),'generated_utc':datetime.now(timezone.utc).isoformat(),'config_hash':sha256(pine) if pine.exists() else None,
      'trace_hash':sha256(trace) if trace.exists() else None,'inputs':{'alert_log':str(alert_log) if alert_log else None,'demo_log':str(demo_log) if demo_log else None,'symbol_metadata':str(symbol_metadata) if symbol_metadata else None},
      'observed':{'alert_rows':len(alerts),'matched_alert_rows':len(matched),'mismatched_alert_rows':len(mismatched),'demo_trade_rows':len(trades),'demo_days':demo_days,'mean_spread_points':sum(actual_spread)/len(actual_spread) if actual_spread else None,'missing_symbol_metadata':missing_meta},
      'checks':checks,'status':'PAPER_DEMO_EVIDENCE_READY' if passed else 'PENDING_EXTERNAL_EVIDENCE',
      'safety_note':'A ready evidence gate authorizes review of a paper-demo record only. It is not a live-trading authorization or performance forecast.'}
