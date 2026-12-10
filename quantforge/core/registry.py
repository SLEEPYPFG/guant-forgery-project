import json, hashlib
from pathlib import Path
from datetime import datetime, timezone

def save_experiment(root, config, data_report, result):
    payload={"timestamp":datetime.now(timezone.utc).isoformat(),"config":config,"data":data_report,"result":result}
    payload['id']=hashlib.sha256(json.dumps(payload,sort_keys=True,default=str).encode()).hexdigest()[:16]
    p=Path(root)/'reports'; p.mkdir(exist_ok=True)
    out=p/f"experiment_{payload['id']}.json"; out.write_text(json.dumps(payload,indent=2,default=str)); return out
