"""Data gap audit — identify what quantforge is missing from uploads/."""
from __future__ import annotations
import sys, json, hashlib
from pathlib import Path
import pandas as pd

ROOT = Path("/home/user")
QF = ROOT / "quantforge"
UP = ROOT / "uploads"
sys.path.insert(0, str(QF))

from core.data import load_ohlc, load_preflight_m5  # noqa

def sha256_head(path: Path, nbytes: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read(nbytes))
    return h.hexdigest()[:16]

def inspect_csv(path: Path) -> dict:
    try:
        df = pd.read_csv(path, nrows=5)
        return {"cols": list(df.columns), "head0": df.iloc[0].to_dict() if len(df) else None}
    except Exception as e:
        # tab-separated MT5 format
        try:
            df = pd.read_csv(path, sep="\t", skiprows=1, nrows=5)
            return {"cols": list(df.columns), "head0": df.iloc[0].to_dict() if len(df) else None,
                    "format": "mt5-txt"}
        except Exception as e2:
            return {"error": f"{e}; {e2}"}

audit = {"generated_utc": pd.Timestamp.utcnow().isoformat(),
         "data_files": [], "missing_from_validated_manifest": [],
         "textual_research_docs": [], "screenshots": 0,
         "coverage": {}}

# All CSV/TXT data files in uploads
data_exts = {".csv", ".txt"}
for p in sorted(UP.iterdir()):
    if p.suffix.lower() not in data_exts:
        continue
    if p.suffix.lower() == ".png":
        continue
    rec = {"name": p.name, "size_kb": round(p.stat().st_size/1024,1),
           "head_sha": sha256_head(p)}
    if p.suffix.lower() == ".csv" or p.name.startswith("GOLD") or p.name.startswith("XAUUSD"):
        info = inspect_csv(p)
        rec.update(info)
        # Try to load full range if parseable
        try:
            if p.name.startswith("QF_Preflight_PERIOD"):
                df,_ = load_preflight_m5(p)
                rec["rows"] = len(df)
                rec["first"] = str(df.time.iloc[0]); rec["last"] = str(df.time.iloc[-1])
                rec["close_min"] = float(df.close.min()); rec["close_max"]=float(df.close.max())
                if "spread_points" in df.columns:
                    rec["median_spread"] = float(df.spread_points.median())
            elif p.name.startswith("GOLD") and p.suffix.lower()==".txt":
                df,_ = load_ohlc(p)
                rec["rows"] = len(df)
                rec["first"] = str(df.time.iloc[0]); rec["last"] = str(df.time.iloc[-1])
                rec["close_min"] = float(df.close.min()); rec["close_max"]=float(df.close.max())
            elif p.name.startswith("XAUUSD_o") and p.suffix.lower()==".csv":
                df = pd.read_csv(p, sep="\t", skiprows=1)
                rec["rows_mt5"] = len(df)
            elif "Backfill" in p.name:
                df = pd.read_csv(p)
                rec["rows"] = len(df); rec["cols"]=list(df.columns)
                if "entry_time" in df.columns or "time" in df.columns:
                    tc = "entry_time" if "entry_time" in df.columns else "time"
                    t = pd.to_datetime(df[tc], utc=True, errors="coerce")
                    rec["first"] = str(t.min()); rec["last"]=str(t.max())
                if "event_type" in df.columns:
                    rec["event_counts"] = df.event_type.value_counts().to_dict()
        except Exception as e:
            rec["load_error"] = str(e)[:120]
        audit["data_files"].append(rec)
    else:
        # textual research doc
        rec["is_research_doc"] = True
        audit["textual_research_docs"].append(rec)

audit["screenshots"] = len(list(UP.glob("*.png")))

# Coverage: check what the manifest misses
manifest = json.loads((QF/"data/validated/manifest.json").read_text())
manifested_sources = {m["source"].split("quantforge/")[-1] for m in manifest}
for rec in audit["data_files"]:
    if rec["name"].startswith("QF_") or rec["name"].startswith("DateRange"):
        audit["missing_from_validated_manifest"].append(rec["name"])

# Also check whether uploads/ data/raw GOLD*.txt files are byte-identical to quantforge copies
identical = []
divergent = []
for p in UP.glob("GOLD *.txt"):
    qf_p = QF/"data/raw"/p.name
    if not qf_p.exists():
        divergent.append({"name":p.name,"reason":"missing_from_quantforge"})
        continue
    if p.stat().st_size != qf_p.stat().st_size:
        divergent.append({"name":p.name,"reason":"size_diff",
                          "up":p.stat().st_size,"qf":qf_p.stat().st_size})
        continue
    # content
    if sha256_head(p, p.stat().st_size) != sha256_head(qf_p, qf_p.stat().st_size):
        divergent.append({"name":p.name,"reason":"content_hash_diff"})
    else:
        identical.append(p.name)
for p in UP.glob("XAUUSD_o_*.csv"):
    qf_p = QF/"data/raw"/p.name
    if not qf_p.exists():
        divergent.append({"name":p.name,"reason":"missing_from_quantforge"})
    elif p.stat().st_size != qf_p.stat().st_size:
        divergent.append({"name":p.name,"reason":"size_diff"})
    else:
        identical.append(p.name)

audit["copy_check"] = {"identical": identical, "divergent": divergent}

# Coverage gap summary
audit["coverage"]["M5_available"] = []
for rec in audit["data_files"]:
    if rec.get("first"):
        audit["coverage"]["M5_available"].append(
            {"name":rec["name"],"first":rec["first"],"last":rec["last"],"rows":rec.get("rows")})

out = QF/"reports/DATA_GAP_AUDIT_20260811.json"
out.write_text(json.dumps(audit, indent=2, default=str))
print(json.dumps({
    "data_files": len(audit["data_files"]),
    "research_docs": len(audit["textual_research_docs"]),
    "screenshots": audit["screenshots"],
    "missing_from_validated_manifest": audit["missing_from_validated_manifest"],
    "copy_divergent": audit["copy_check"]["divergent"],
    "M5_coverage": audit["coverage"]["M5_available"],
}, indent=2, default=str))
print(f"\nWrote {out}")
