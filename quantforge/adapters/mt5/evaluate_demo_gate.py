#!/usr/bin/env python3
"""Run: python adapters/mt5/evaluate_demo_gate.py V8|TRIPLE [alert.csv] [demo.csv] [symbol.json]"""
from pathlib import Path
import sys,json
ROOT=Path(__file__).parents[2];sys.path.insert(0,str(ROOT))
from core.demo_gate import evaluate
if __name__=='__main__':
    if len(sys.argv)<2:
        raise SystemExit('Usage: evaluate_demo_gate.py V8|TRIPLE [alert.csv] [demo.csv] [symbol.json]')
    args=sys.argv[2:]
    paths=[Path(a) for a in args]+[None]*(3-len(args))
    result=evaluate(ROOT,sys.argv[1],*paths[:3])
    out=ROOT/'reports'/'demo_gate'
    out.mkdir(exist_ok=True)
    file=out/f'{sys.argv[1].upper()}_status.json';file.write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
