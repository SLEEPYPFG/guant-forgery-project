"""Small, file-hash based source registry; avoids loading the whole archive."""
from __future__ import annotations
from hashlib import sha256
from pathlib import Path
import json

def register_source(path: str | Path, category: str, implementation_status: str, notes: list[str]):
    p=Path(path); raw=p.read_bytes(); return {
        'file':str(p), 'sha256':sha256(raw).hexdigest(), 'bytes':len(raw),
        'category':category, 'implementation_status':implementation_status, 'notes':notes,
    }

def write_registry(items, output: str | Path):
    Path(output).write_text(json.dumps(items,indent=2)); return Path(output)
