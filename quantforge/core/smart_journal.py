"""Local append-only research journal; no strategy mutation or broker execution."""
from __future__ import annotations
from pathlib import Path
from datetime import datetime, timezone
import csv,json,uuid
ROOT=Path(__file__).parents[1]
JOURNAL=ROOT/'journal'

def _utc(): return datetime.now(timezone.utc).isoformat()
def append_decision(decision:dict):
    JOURNAL.mkdir(exist_ok=True)
    payload={'event_id':str(uuid.uuid4()),'event_utc':_utc(),**decision}
    with (ROOT/'memory'/'DECISION_LOG.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(payload,sort_keys=True)+'\n')
    return payload
def append_trade_event(event:dict):
    path=JOURNAL/'trade_events.csv';headers=next(csv.reader((JOURNAL/'trade_event_schema.csv').open()),[])
    row={h:'' for h in headers};row.update(event);row['event_id']=row.get('event_id') or str(uuid.uuid4());row['event_utc']=row.get('event_utc') or _utc()
    exists=path.exists()
    with path.open('a',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=headers); 
        if not exists:w.writeheader()
        w.writerow(row)
    return row
def propose_hypothesis(observation,evidence_source,proposed_change,candidate_id='TRIPLE_SR_V1_2_2'):
    """Records an idea as quarantined; it cannot modify the frozen candidate."""
    path=JOURNAL/'hypothesis_queue.csv';headers=next(csv.reader((JOURNAL/'hypothesis_queue.csv').open()),[])
    row={'hypothesis_id':str(uuid.uuid4()),'created_utc':_utc(),'candidate_id':candidate_id,'observation':observation,'evidence_source':evidence_source,'proposed_change':proposed_change,'risk_of_overfit':'UNASSESSED','predeclared_test':'REQUIRED','holdout_requirement':'REQUIRED','status':'OBSERVED','decision':'','note':'Quarantined: no change to frozen strategy.'}
    with path.open('a',newline='',encoding='utf-8') as f:csv.DictWriter(f,fieldnames=headers).writerow(row)
    return row
