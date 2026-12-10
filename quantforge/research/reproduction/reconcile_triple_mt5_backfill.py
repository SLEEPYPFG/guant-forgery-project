"""Deterministically reconcile LiteFinance MT5 Triple backfill with canonical Python trace."""
from pathlib import Path
import sys,json
import pandas as pd
ROOT=Path(__file__).parents[2];sys.path.insert(0,str(ROOT))

def read_mt5(path):
 x=pd.read_csv(path)
 x['entry_eligible_utc_open']=pd.to_datetime(x['entry_eligible_utc_open'],format='%Y.%m.%d %H:%M',utc=True)
 x=x[x.action=='ENTRY_CANDIDATE'].copy()
 return x

def main(path):
 mt5=read_mt5(path)
 canonical=pd.read_csv(ROOT/'reports/indicator_audits/TRIPLE_SR_V1_1_signal_trace_recent.csv')
 canonical['entry_eligible_open_utc']=pd.to_datetime(canonical['entry_eligible_open_utc'],utc=True)
 canonical=canonical.rename(columns={'entry_eligible_open_utc':'time','direction':'canonical_direction'})[['time','canonical_direction','signal_id']]
 mt5=mt5.rename(columns={'entry_eligible_utc_open':'time','direction':'mt5_direction','signal_id':'mt5_signal_id'})
 start=max(mt5.time.min(),canonical.time.min());end=min(mt5.time.max(),canonical.time.max())
 mt5o=mt5[(mt5.time>=start)&(mt5.time<=end)].copy();cano=canonical[(canonical.time>=start)&(canonical.time<=end)].copy()
 joined=cano.merge(mt5o[['time','mt5_direction','mt5_signal_id']],on='time',how='outer',indicator=True)
 joined['direction_match']=(joined.canonical_direction==joined.mt5_direction)&joined.canonical_direction.notna()&joined.mt5_direction.notna()
 result={'canonical_range':[str(canonical.time.min()),str(canonical.time.max())],'mt5_range':[str(mt5.time.min()),str(mt5.time.max())],'overlap_range':[str(start),str(end)],'canonical_events_in_overlap':len(cano),'mt5_events_in_overlap':len(mt5o),'exact_timestamp_direction_matches':int(joined.direction_match.sum()),'canonical_only':int((joined._merge=='left_only').sum()),'mt5_only':int((joined._merge=='right_only').sum()),'status':'RECONCILED' if len(cano) and len(mt5o) else 'NO_OVERLAPPING_CANDIDATE_EVENTS_OR_DATE_RANGE'}
 out=ROOT/'reports/indicator_audits/TRIPLE_MT5_BACKFILL_RECONCILIATION.json';out.write_text(json.dumps(result,indent=2)); joined.to_csv(ROOT/'reports/indicator_audits/TRIPLE_MT5_BACKFILL_RECONCILIATION_ROWS.csv',index=False);print(json.dumps(result,indent=2))
if __name__=='__main__':
 if len(sys.argv)!=2:raise SystemExit('usage: reconcile_triple_mt5_backfill.py /path/to/QF_Triple...csv')
 main(Path(sys.argv[1]))
