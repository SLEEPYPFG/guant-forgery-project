"""QuantForge CLI + local dashboard.

Paper-only causal research platform. This application does not connect to a
broker or place orders. Results are research outputs — not investment advice.
"""
from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from datetime import datetime, timezone

import pandas as pd

from core.canonical_runs import (
    REGISTRY,
    TRIPLE_V1_2_COSTS,
    TRIPLE_V1_2_PROFILE,
    TRIPLE_V1_2_RISK,
    TRIPLE_V1_3_RC1_PROFILE,
    V1_3_PARAMS,
    V8_V1_2_COSTS,
    V8_V1_2_PROFILE,
    V8_V1_2_RISK,
    costs_with_real_spread,
    run_triple_v1_2,
    run_triple_v1_2_csv,
    run_triple_v1_3_rc1,
    run_v8_v1_2,
)
from core.consistency import config_hash, reconcile_ledger
from core.data import demo_data, load_ohlc, load_preflight_m5
from core.engine import ExecutionConfig, PaperBroker
from core.risk import RiskConfig
from core.strategy import TrendConfig, signals
from core.validation import validate

ROOT = Path(__file__).parent


# ---------------------------------------------------------------------------
# Analysis helpers
# ---------------------------------------------------------------------------

def _strategy_spec(name: str) -> dict:
    if name == "trend":
        return {"version": "demo", "profile": TrendConfig(), "costs": ExecutionConfig(),
                "risk": RiskConfig(), "description": "KAMA+ADX+chop+movement synthetic smoke test"}
    if name in ("triple", "triple_v1_2"):
        p = TRIPLE_V1_2_PROFILE(); c = TRIPLE_V1_2_COSTS(); r = TRIPLE_V1_2_RISK()
        return {"version": "V1.2.2 (frozen, parity-verified)", "profile": p, "costs": c, "risk": r,
                "description": "Triple SR chart-TF HA/TIA EMA52 + HT2+HT4; SL16, +16 runner, +1 lock, step trail, 72-bar cap, rollover flat 20:55 UTC; $1000 reference / 0.01 lot"}
    if name in ("triple_v1_3_rc1", "v1_3", "rc1"):
        p = TRIPLE_V1_3_RC1_PROFILE(); c = TRIPLE_V1_2_COSTS(); r = TRIPLE_V1_2_RISK()
        return {"version": "V1.3.0-RC1 (PROPOSED)", "profile": p, "costs": c, "risk": r,
                "description": f"RESEARCH CANDIDATE: HX002 exits (SL{int(V1_3_PARAMS['stop'])}/TP{int(V1_3_PARAMS['target'])}, lock{V1_3_PARAMS['lock']}, delay{V1_3_PARAMS['delay']}, trail{V1_3_PARAMS['trigger']}/{V1_3_PARAMS['step']}, max{V1_3_PARAMS['max_bars']}) + ER14 >= {V1_3_PARAMS['er_filter']} entry filter. Not parity-verified against MQ5; default-off."}
    if name in ("v8", "v8_v1_2"):
        p = V8_V1_2_PROFILE(); c = V8_V1_2_COSTS(); r = V8_V1_2_RISK()
        return {"version": "V1.2 (archived)", "profile": p, "costs": c, "risk": r,
                "description": "V8 no-churn quality runner; archived — fails balanced DD/PF/TPM after UTC+3 recalibration"}
    raise ValueError(f"Unknown strategy: {name}")


def run_demo_smoke() -> dict:
    """Backward-compatible synthetic smoke test (baseline kama+adx trend)."""
    df = demo_data()
    report = {"source": "synthetic demonstration only", "rows_valid": len(df),
              "data_hash": "demo", "note": "Random-walk data; negative result expected."}
    sig = signals(df, TrendConfig())
    risk = RiskConfig()
    ex = ExecutionConfig()
    trades, curve, summary = PaperBroker(risk, ex).run(sig)
    validation = validate(sig, risk, ex)
    return {"data": report, "summary": summary, "validation": validation,
            "ledger_preview": trades.tail(12).to_dict("records") if len(trades) else []}


def run_strategy_csv(strategy: str, csv_path: Path, cost_profile: str = "mock",
                     holdout_cutoff: str | None = None) -> dict:
    allowed = set(REGISTRY) | {"triple_v1_3_rc1", "v1_3", "rc1", "trend"}
    if strategy not in allowed:
        raise ValueError(f"Unknown strategy '{strategy}'. Available: {sorted(allowed)}")
    # Detect loader
    header = open(csv_path, "r", encoding="utf-8-sig", errors="replace").readline().lower()
    if "server_bar_open" in header:
        df, meta = load_preflight_m5(csv_path)
    else:
        df, meta = load_ohlc(csv_path)
    spec = _strategy_spec(strategy)
    costs = spec["costs"]
    if cost_profile == "real":
        costs = costs_with_real_spread(df)
    runner = REGISTRY.get(strategy)
    if strategy in ("triple_v1_3_rc1", "v1_3", "rc1"):
        result = run_triple_v1_3_rc1(df, costs=costs, risk=spec["risk"])
    elif runner is not None:
        result = runner(df, costs=costs, risk=spec["risk"])
    else:
        raise ValueError(strategy)
    out = {
        "strategy": result.name,
        "version": result.version,
        "description": spec["description"],
        "data": meta,
        "cost_profile": cost_profile,
        "profile_hash": config_hash(result.profile),
        "cost_hash": config_hash(result.costs),
        "risk_hash": config_hash(result.risk),
        "summary": result.summary,
        "ledger_preview": result.ledger.tail(12).to_dict("records") if len(result.ledger) else [],
        "ledger_totals": reconcile_ledger(result.ledger, result.risk.initial_equity),
    }
    if holdout_cutoff:
        # Split: before cutoff = in-sample, from cutoff = holdout
        cut = pd.Timestamp(holdout_cutoff, tz="UTC")
        insample = df[df.time < cut].copy().reset_index(drop=True)
        holdout = df[df.time >= cut].copy().reset_index(drop=True)
        if len(insample) > 250 and len(holdout) > 50:
            if strategy in ("triple_v1_3_rc1", "v1_3", "rc1"):
                r_in = run_triple_v1_3_rc1(insample, costs=costs, risk=spec["risk"])
                r_h = run_triple_v1_3_rc1(holdout, costs=costs, risk=spec["risk"])
            elif strategy in ("triple", "triple_v1_2"):
                r_in = run_triple_v1_2(insample, costs=costs, risk=spec["risk"])
                r_h = run_triple_v1_2(holdout, costs=costs, risk=spec["risk"])
            else:
                r_in = run_v8_v1_2(insample, costs=costs, risk=spec["risk"])
                r_h = run_v8_v1_2(holdout, costs=costs, risk=spec["risk"])
            out["holdout"] = {
                "cutoff_utc": str(cut),
                "in_sample_bars": len(insample),
                "holdout_bars": len(holdout),
                "in_sample_summary": r_in.summary,
                "holdout_summary": r_h.summary,
            }
    return out


# ---------------------------------------------------------------------------
# HTTP dashboard
# ---------------------------------------------------------------------------

HTML = """<!doctype html><html><head><meta charset="utf-8"><title>QuantForge Research Lab</title>
<style>
body{margin:0;background:#0b1020;color:#e8edf7;font:14px system-ui,Segoe UI,Roboto,sans-serif}
.wrap{max-width:1200px;margin:auto;padding:28px}
.hero{display:flex;justify-content:space-between;align-items:end;border-bottom:1px solid #27324c;padding-bottom:20px}
.tag{color:#74d6b7;font-weight:700;letter-spacing:.12em}
h1{margin:8px 0 4px 0}
.sub{color:#aebbd0;margin:0}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin:18px 0}
.card{background:#121a2d;border:1px solid #263451;border-radius:12px;padding:16px}
.card.warn{background:#2b1f21;border-color:#633b42;color:#ffc8c8}
.card.ok{background:#10231f;border-color:#2d5a4f;color:#c8f0df}
.card h3{margin:0 0 6px 0;color:#74d6b7}
button{background:#74d6b7;color:#07140f;border:0;padding:11px 16px;border-radius:8px;font-weight:700;cursor:pointer;margin-right:6px}
button.secondary{background:#263451;color:#e8edf7}
select,input{background:#0f1728;color:#e8edf7;border:1px solid #27324c;border-radius:8px;padding:8px;margin:4px 6px 4px 0}
.controls{margin:14px 0}
pre{white-space:pre-wrap;overflow:auto;background:#09101e;padding:16px;border-radius:10px;max-height:520px}
.metric{font-size:22px;font-weight:700;color:#74d6b7}
.row{display:flex;gap:10px;flex-wrap:wrap}
footer{color:#8794ac;margin-top:24px;font-size:12px;border-top:1px solid #27324c;padding-top:12px}
a{color:#74d6b7}
</style></head><body><main class="wrap">
<div class="hero">
  <div>
    <div class="tag">PAPER-ONLY RESEARCH PLATFORM</div>
    <h1>QuantForge</h1>
    <p class="sub">Causal signals · conservative OHLC · explicit costs · parity-verified ledgers · no broker orders</p>
  </div>
  <div>
    <button onclick="runDemo()">Run synthetic smoke</button>
    <button class="secondary" onclick="loadLeaderboard()">View research leaderboard</button>
  </div>
</div>

<div class="controls">
  <label>Strategy:
    <select id="strat">
      <option value="triple" selected>Triple SR V1.2.2 (frozen)</option>
      <option value="triple_v1_3_rc1">Triple SR V1.3.0-RC1 (PROPOSED)</option>
      <option value="v8">V8 V1.2 (archived)</option>
      <option value="trend">Baseline KAMA/ADX smoke</option>
    </select>
  </label>
  <label>Dataset:
    <select id="ds">
      <option value="preflight" selected>Real preflight (Jun-Aug 2026)</option>
      <option value="gold_recent">Recent (Jun-Jul 2026)</option>
      <option value="gold_historical">Historical GOLD M5</option>
    </select>
  </label>
  <label>Costs:
    <select id="cost">
      <option value="mock" selected>Mock (35pt / 3pt slip conservative)</option>
      <option value="real">Real median spread (22pt)</option>
    </select>
  </label>
  <label>Holdout cutoff: <input id="cutoff" value="" placeholder="YYYY-MM-DD (optional)"></label>
  <button onclick="runStrat()">Run</button>
</div>

<div class="grid">
  <div class="card"><h3>Data integrity</h3><p>OHLC validation, cadence, gap detection, immutable data hash. Server UTC+3 normalized to UTC.</p></div>
  <div class="card"><h3>Execution realism</h3><p>Next-bar entry, pessimistic stop-first ties, swap/rollover/Wed triple, commission per deal.</p></div>
  <div class="card"><h3>Parity &amp; validation</h3><p>Python ↔ Pine ↔ MT5 parity; cost stress; walk-forward; Monte Carlo; config/data hashes.</p></div>
</div>

<div class="card warn">
  <h3>Safety boundary</h3>
  <p>This application does not connect to a broker or place orders. MT5 adapters are read-only virtual monitors. A demo executor exists (default <code>AllowDemoOrders=false</code>) and will not send orders until you explicitly enable it after review. Results are research outputs — not investment advice, a signal service, or a promise of returns.</p>
</div>

<div id="status"></div>
<h2>Latest run</h2>
<pre id="out">Pick a strategy and dataset, then click "Run". The canonical runner (<code>core/canonical_runs.py</code>) reproduces the parity-verified ledger bit-for-bit (1023 / 142 reference trades). CLI: <code>python app.py --strategy triple --csv data/raw/XAUUSD_o_M5_202606010105_202607211355.csv</code></pre>

<h2>Research leaderboard <span class="sub" id="lbmeta"></span></h2>
<div id="lb"></div>

<footer>
QuantForge · <a href="memory/PROJECT_MEMORY.md">Project memory</a> · <a href="memory/DECISION_LOG.jsonl">Decision log</a> · <a href="REASONING_HANDOFF.md">Session handoff</a> · <a href="journal/SMART_JOURNAL_POLICY.md">Smart journal policy</a>
</footer>
</main>
<script>
const FILES={
  preflight:'data/preflight/QF_Preflight_PERIOD_M5_Rates.csv',
  gold_recent:'data/raw/XAUUSD_o_M5_202606010105_202607211355.csv',
  gold_historical:'data/raw/GOLD m5.txt',
};
function renderSummary(s){
  if(!s)return '';
  return `trades=${s.trades|0}  WR=${(s.win_rate*100||0).toFixed(1)}%  PF=${s.profit_factor?s.profit_factor.toFixed(2):'n/a'}  net=${s.return_pct?s.return_pct.toFixed(2)+'%':'n/a'}  DD=${s.max_drawdown_pct?s.max_drawdown_pct.toFixed(2)+'%':'n/a'}  TPM=${s.tpm?s.tpm.toFixed(1):'n/a'}  signals=${s.signals|0}`;
}
async function runDemo(){
  document.querySelector('#out').textContent='Running synthetic smoke...';
  let r=await fetch('/api/demo').then(r=>r.json());
  document.querySelector('#out').textContent=JSON.stringify(r,null,2);
}
async function loadLeaderboard(){
  document.querySelector('#lb').innerHTML='<div class="card">Loading leaderboards…</div>';
  const [ex,rg] = await Promise.all([
    fetch('/api/reports/exit_matrix').then(r=>r.json()).catch(()=>({error:'no exit matrix'})),
    fetch('/api/reports/regime_refined').then(r=>r.json()).catch(()=>({error:'no regime data'})),
  ]);
  let html='';
  if(!ex.error && ex.baseline_v1_2_2 && ex.top_25){
    const b=ex.baseline_v1_2_2;
    html+=`<div class="card"><h3>Exit matrix (Phase 3) — baseline V1.2.2</h3>
      <p>IS: WR=${(b.is.win_rate*100).toFixed(1)}% PF=${b.is.profit_factor.toFixed(2)}  ·  Holdout: WR=${(b.oos.win_rate*100).toFixed(1)}% PF=${b.oos.profit_factor.toFixed(2)} mo=${b.oos.monthly_pct.toFixed(1)}% TPM=${b.oos.tpm.toFixed(0)}</p>
      <p class="sub">${ex.total_configs||ex.unique_evals||'?'} configs evaluated; baseline score ${b.score.toFixed?b.score.toFixed(1):b.score}</p></div>`;
    html+=`<div class="card"><h3>Top exits (holdout score)</h3><table style="width:100%;border-collapse:collapse;font-size:12px">
      <tr style="color:#74d6b7"><th>#</th><th>SL</th><th>TP</th><th>Lk</th><th>Dly</th><th>Trg</th><th>Stp</th><th>MB</th><th>IS PF</th><th>OOS WR</th><th>OOS PF</th><th>OOS Mo%</th><th>TPM</th></tr>`;
    ex.top_25.slice(0,8).forEach((r,i)=>{
      const p=r.params;const o=r.oos;
      html+=`<tr style="border-top:1px solid #263451"><td>${i+1}</td><td>${p.stop}</td><td>${p.target}</td><td>${p.lock}</td><td>${p.delay}</td><td>${p.trigger}</td><td>${p.step}</td><td>${p.max_bars}</td>
        <td>${r.is.profit_factor.toFixed(2)}</td><td>${(o.win_rate*100).toFixed(1)}%</td><td>${o.profit_factor.toFixed(2)}</td><td>${o.monthly_pct.toFixed(1)}%</td><td>${o.tpm.toFixed(0)}</td></tr>`;
    });
    html+=`</table></div>`;
  }
  if(!rg.error && rg.baselines && rg.top_pareto){
    const rows=rg.top_pareto.slice(0,6);
    html+=`<div class="card ok"><h3>Regime + exit candidates (Phase 4b) — HOLD gate: TPM≥25 OOS PF≥1.2</h3>
      <table style="width:100%;border-collapse:collapse;font-size:12px">
      <tr style="color:#74d6b7"><th>Profile</th><th>Rules</th><th>IS WR</th><th>IS PF</th><th>OOS WR</th><th>OOS PF</th><th>OOS Mo%</th><th>TPM</th><th>HIST WR</th><th>HIST PF</th></tr>`;
    rows.forEach(r=>{
      const rules=r.rules.map(x=>x[0]+x[1]+x[2]).join(' + ')||'(none)';
      const h=r.hist||{};
      html+=`<tr style="border-top:1px solid #263451"><td>${r.prof}</td><td>${rules}</td>
        <td>${(r.is.win_rate*100).toFixed(1)}%</td><td>${r.is.profit_factor.toFixed(2)}</td>
        <td><b>${(r.oos.win_rate*100).toFixed(1)}%</b></td><td><b>${r.oos.profit_factor.toFixed(2)}</b></td>
        <td>${r.oos.monthly_pct.toFixed(1)}%</td><td>${r.oos.tpm.toFixed(0)}</td>
        <td>${h.win_rate?(h.win_rate*100).toFixed(1)+'%':'—'}</td><td>${h.profit_factor?h.profit_factor.toFixed(2):'—'}</td></tr>`;
    });
    html+=`</table><p class="sub">See reports/PHASE3_4_SUMMARY_20260811.md for full walk-forward analysis and caveats.</p></div>`;
  }
  if(!html) html='<div class="card warn">No leaderboard data yet. Run phase 3+4 scripts first.</div>';
  document.querySelector('#lb').innerHTML=html;
  document.querySelector('#lbmeta').textContent=rg.elapsed_s?`(${rg.evals_cached} evals cached · ${rg.elapsed_s.toFixed(0)}s compute)`:'';
}

async function runStrat(){
  const strat=document.querySelector('#strat').value;
  const ds=document.querySelector('#ds').value;
  const cost=document.querySelector('#cost').value;
  const cutoff=document.querySelector('#cutoff').value;
  document.querySelector('#out').textContent='Running canonical '+strat+' on '+ds+' ('+cost+' costs)...';
  const params=new URLSearchParams({strategy:strat,dataset:ds,cost_profile:cost});
  if(cutoff)params.set('holdout_cutoff',cutoff);
  let r=await fetch('/api/run?'+params.toString()).then(r=>r.json());
  if(r.error){document.querySelector('#out').textContent='ERROR: '+r.error;return;}
  let html=`<div class="card ok"><h3>${r.strategy} ${r.version}</h3>
    <p>${r.description||''}</p>
    <p class="metric">${renderSummary(r.summary)}</p>
    <p class="sub">data: ${r.data.source} · rows ${r.data.rows_valid} · hash ${r.data.data_hash} · profile ${r.profile_hash} · costs ${r.cost_hash}</p>
    </div>`;
  if(r.holdout){
    html+=`<div class="grid">
      <div class="card"><h3>In-sample</h3><p class="metric">${renderSummary(r.holdout.in_sample_summary)}</p><p>bars ${r.holdout.in_sample_bars}</p></div>
      <div class="card"><h3>Holdout</h3><p class="metric">${renderSummary(r.holdout.holdout_summary)}</p><p>bars ${r.holdout.holdout_bars} · cutoff ${r.holdout.cutoff_utc}</p></div>
    </div>`;
  }
  document.querySelector('#status').innerHTML=html;
  document.querySelector('#out').textContent=JSON.stringify(r,null,2);
}
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def _json(self, obj, status=200):
        body = json.dumps(obj, indent=2, default=str).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _load_json(self, rel: str):
        p = ROOT / rel
        if not p.exists(): return None
        try: return json.loads(p.read_text())
        except Exception: return None

    def do_GET(self):
        if self.path == "/api/demo":
            return self._json(run_demo_smoke())
        if self.path == "/api/reports/exit_matrix":
            data = self._load_json("reports/exit_matrix_leaderboard.json")
            return self._json(data or {"error": "not found"}, 200 if data else 404)
        if self.path == "/api/reports/regime_refined":
            data = self._load_json("reports/regime_filter_refined.json")
            return self._json(data or {"error": "not found"}, 200 if data else 404)
        if self.path.startswith("/api/run"):
            from urllib.parse import urlparse, parse_qs
            q = parse_qs(urlparse(self.path).query)
            try:
                strategy = q.get("strategy", ["triple"])[0]
                dataset = q.get("dataset", ["gold_recent"])[0]
                cost = q.get("cost_profile", ["mock"])[0]
                cutoff = q.get("holdout_cutoff", [None])[0] or None
                paths = {
                    "preflight": ROOT / "data/preflight/QF_Preflight_PERIOD_M5_Rates.csv",
                    "gold_recent": ROOT / "data/raw/XAUUSD_o_M5_202606010105_202607211355.csv",
                    "gold_historical": ROOT / "data/raw/GOLD m5.txt",
                }
                csv_path = paths.get(dataset)
                if csv_path is None or not csv_path.exists():
                    return self._json({"error": f"dataset '{dataset}' not found"}, 404)
                return self._json(run_strategy_csv(strategy, csv_path, cost_profile=cost, holdout_cutoff=cutoff))
            except Exception as e:
                return self._json({"error": f"{type(e).__name__}: {e}"}, 500)
        if self.path.startswith("/memory/") or self.path.startswith("/journal/") or self.path.startswith("/REASONING_HANDOFF") or self.path.startswith("/reports/"):
            # serve supporting markdown/text files as plain text
            fname = self.path.lstrip("/")
            p = ROOT / fname
            if p.exists() and p.is_file():
                data = p.read_text(errors="replace").encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
        body = HTML.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def main():
    p = argparse.ArgumentParser(description="QuantForge causal paper-only research platform")
    p.add_argument("--strategy", default="trend", choices=["trend", "triple", "v8", "triple_v1_3_rc1"],
                   help="Which strategy/runner to execute")
    p.add_argument("--csv", help="Path to OHLC CSV (auto-detects MT5/Preflight formats)")
    p.add_argument("--cost-profile", default="mock", choices=["mock", "real"],
                   help="Use conservative mock spread or median observed real spread")
    p.add_argument("--holdout-cutoff", help="UTC date YYYY-MM-DD for in-sample/holdout split")
    p.add_argument("--demo", action="store_true", help="Run the synthetic smoke test")
    p.add_argument("--serve", action="store_true", help="Start the local dashboard")
    p.add_argument("--port", type=int, default=8000)
    a = p.parse_args()

    if a.serve:
        print(f"QuantForge dashboard: http://0.0.0.0:{a.port}")
        ThreadingHTTPServer(("0.0.0.0", a.port), Handler).serve_forever()
        return

    if a.demo or (a.strategy == "trend" and not a.csv):
        print(json.dumps(run_demo_smoke(), indent=2, default=str))
        return

    if a.csv:
        csv_path = Path(a.csv)
        if not csv_path.is_absolute():
            csv_path = (Path.cwd() / csv_path).resolve()
        if not csv_path.exists():
            raise SystemExit(f"CSV not found: {csv_path}")
        if a.strategy in ("triple", "v8", "triple_v1_3_rc1"):
            out = run_strategy_csv(a.strategy, csv_path, cost_profile=a.cost_profile,
                                   holdout_cutoff=a.holdout_cutoff)
        else:
            # trend baseline
            header = open(csv_path, "r", encoding="utf-8-sig", errors="replace").readline().lower()
            if "server_bar_open" in header:
                df, meta = load_preflight_m5(csv_path)
            else:
                df, meta = load_ohlc(csv_path)
            sig = signals(df, TrendConfig())
            risk = RiskConfig()
            ex = ExecutionConfig()
            trades, curve, summary = PaperBroker(risk, ex).run(sig)
            validation = validate(sig, risk, ex)
            out = {"data": meta, "summary": summary, "validation": validation,
                   "ledger_preview": trades.tail(12).to_dict("records") if len(trades) else []}
        print(json.dumps(out, indent=2, default=str))
        return

    p.print_help()


if __name__ == "__main__":
    main()
