"""Build lab index from entries/ frontmatter. Run after adding entries."""
from __future__ import annotations
import re, yaml
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENT = ROOT/"research/lab/entries"
OUT = ROOT/"research/lab/INDEX.md"

def parse(p: Path):
    txt = p.read_text()
    m = re.match(r"^---\n(.*?)\n---", txt, re.S)
    if not m: return None
    try:
        return yaml.safe_load(m.group(1))
    except Exception as e:
        return {"_parse_error": str(e)}

rows=[]
for f in sorted(ENT.glob("*.md")):
    d=parse(f)
    if not d: continue
    rows.append((d.get("id","?"), d.get("type","?"), d.get("name","?"), d.get("status","?"),
                 d.get("metrics",{}).get("wr",""), d.get("metrics",{}).get("pf",""),
                 d.get("regime",{}).get("works_best_in",""), f.name))

lines=["# QuantForge Lab Index","",
"| ID | Type | Name | Status | WR | PF | Best Regime | File |",
"|----|------|------|--------|----|----|-------------|------|"]
for r in rows:
    reg = ", ".join(r[6]) if isinstance(r[6],list) else str(r[6])
    lines.append(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} | {r[5]} | {reg} | {r[7]} |")
OUT.write_text("\n".join(lines))
print(f"Wrote {OUT} with {len(rows)} entries")
