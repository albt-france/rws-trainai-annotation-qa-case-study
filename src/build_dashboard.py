"""Build the light interactive dashboard: site/dashboard/index.html (4 tabs, Plotly from its official CDN, data embedded).

    python src/build_dashboard.py
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT, PUB = ROOT / "data" / "output", ROOT / "data" / "public"
DEST = ROOT / "site" / "dashboard" / "index.html"


def rec(path, cols=None):
    df = pd.read_csv(path)
    return json.loads((df[cols] if cols else df).to_json(orient="records"))


def data():
    b = pd.read_csv(PUB / "lever_board.csv")
    fam = b.groupby(["family", "created_year"]).size().reset_index(name="n")
    return {
        "h": json.loads((OUT / "headline.json").read_text(encoding="utf-8")),
        "fam": json.loads(fam.to_json(orient="records")),
        "eu": rec(PUB / "eurostat_ai_use.csv"),
        "daily": rec(OUT / "agreement_daily.csv", ["task", "work_date", "items", "kappa", "kappa_lo", "kappa_hi", "baseline", "decision"]),
        "weekly": rec(OUT / "agreement_weekly.csv", ["task", "period_start", "items", "kappa", "kappa_lo", "kappa_hi", "decision"]),
        "gold_daily": rec(OUT / "gold_accuracy_daily.csv"),
        "acc": rec(OUT / "gold_accuracy_annotator.csv", ["annotator_id", "n", "accuracy", "ci_lo", "ci_hi", "accuracy_if_hinted_kept", "rank_clean", "rank_if_hinted_kept"]),
        "pos": rec(OUT / "position_bias.csv", ["annotator_id", "n", "left_share", "ci_lo", "ci_hi", "z_vs_half", "flagged"]),
        "drift": rec(OUT / "counting_drift_daily.csv"),
        "simpson": rec(OUT / "simpson_check.csv"),
        "leak": rec(OUT / "leak_check.csv"),
        "events": rec(OUT / "events_found.csv", ["event", "detected", "evidence", "decision"]),
        "sample": json.loads(pd.read_csv(ROOT / "data" / "annotation_sample.csv", dtype=str).fillna("").to_json(orient="records", force_ascii=False)),
    }


HTML = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>RWS TrainAI - French annotation QA dashboard</title>
<script src="https://cdn.plot.ly/plotly-2.35.2.min.js" charset="utf-8"></script>
<style>
:root { --bg:#EEEBE5; --card:#FFFFFF; --ink:#0B0B0B; --muted:#52514E; --line:#E1E0D9; --blue:#2A78D6; --orange:#EB6834; --grey:#A3A19A; }
* { box-sizing:border-box; } body { margin:0; font-family:'Segoe UI', Arial, sans-serif; background:var(--bg); color:var(--ink); }
header { padding:22px 28px 0; } h1 { font-size:22px; margin:0 0 4px; } .sub { color:var(--muted); margin:0 0 14px; font-size:14px; }
nav { display:flex; gap:6px; padding:0 28px; flex-wrap:wrap; } nav button { border:1px solid var(--line); background:#F7F6F2; padding:8px 14px; border-radius:6px 6px 0 0; font:inherit; font-size:14px; cursor:pointer; color:var(--muted); }
nav button.on { background:var(--card); color:var(--ink); font-weight:600; border-bottom-color:var(--card); }
main { padding:0 28px 20px; } .tab { display:none; } .tab.on { display:block; }
.grid { display:grid; grid-template-columns:repeat(auto-fit, minmax(420px, 1fr)); gap:12px; margin-top:12px; }
.card { background:var(--card); border:1px solid var(--line); border-radius:8px; padding:12px 16px; }
.card h2 { font-size:15px; margin:0 0 6px; display:flex; justify-content:space-between; gap:8px; align-items:center; } .card p, .card li { font-size:13.5px; line-height:1.45; color:#2B2A27; }
.tag { font-size:10.5px; font-weight:700; letter-spacing:.06em; padding:3px 7px; border-radius:4px; white-space:nowrap; }
.pub { background:#E3EEFB; color:#1C5CAB; } .sim { background:#FBE9E0; color:#9A3B12; }
.plot { height:360px; } .kpis { display:grid; grid-template-columns:repeat(auto-fit, minmax(200px, 1fr)); gap:12px; margin-top:12px; }
.kpi .v { font-size:30px; font-weight:700; } .kpi .l { font-size:12px; color:var(--muted); font-weight:600; letter-spacing:.04em; }
table { border-collapse:collapse; width:100%; font-size:13px; } th, td { text-align:left; padding:5px 6px; border-bottom:1px solid #EFEEE9; vertical-align:top; } th { color:var(--muted); font-weight:600; }
select { font:inherit; padding:3px 6px; } footer { padding:10px 28px 24px; font-size:12px; color:#898781; } a { color:#1C5CAB; }
</style></head><body>
<header><h1>RWS TrainAI: what a French AI data specialist should check before a judgement counts</h1>
<p class="sub">Public data on RWS TrainAI and the job, then a simulated 4-week French annotation project on 1,422 real items of the public Aya dataset. <a href="../report/rws_annotation_qa_case_study.pdf">Read the report (PDF)</a></p></header>
<nav><button data-t="t1" class="on">RWS &amp; the job</button><button data-t="t2">Batch quality</button><button data-t="t3">Annotator review</button><button data-t="t4">Annotation sample</button></nav>
<main>
<section id="t1" class="tab on">
  <div class="kpis" id="k1"></div>
  <div class="grid">
    <div class="card"><h2>Postings on the RWS Lever board, by family and creation year <span class="tag pub">PUBLIC DATA</span></h2><div id="fam" class="plot"></div>
      <p>Every posting belongs to the TrainAI team. <code>createdAt</code> is the first creation date; the board changes daily (read 29 Nov 2026).</p></div>
    <div class="card"><h2>Enterprises (10+ employees) using at least one AI technology, % <span class="tag pub">PUBLIC DATA</span></h2><div id="eu" class="plot"></div>
      <p>Eurostat isoc_eb_ai; no 2022 survey. Context for demand only: no cause is claimed.</p></div>
  </div>
  <div class="grid"><div class="card"><h2>The posting and RWS, as stated by RWS <span class="tag pub">PUBLIC DATA</span></h2><ul>
    <li><b>AI Data Specialist - French</b>: freelance, part-time, 10+ hours a week, flexible hours, USD 16.50 an hour ("rates vary per country"), remote in France. Created 20 Nov 2025 on <a href="https://jobs.lever.co/rws/b1053c62-4efb-400b-b012-8e8113358b03">jobs.lever.co/rws</a>.</li>
    <li>Tasks: data collection, evaluation and annotation; pairwise comparisons; counting tasks; labelling and tagging objects (audio, video, images, collected data). Profile: native-level French, English B2-C2.</li>
    <li>TrainAI community of 100,000+ AI data specialists (<a href="https://www.rws.com/artificial-intelligence/train-ai-data-services/">TrainAI page</a>); linguistic network of 43,000+ people in 197 countries (<a href="https://www.rws.com/about/">About page</a>); both read 29 Nov 2026.</li></ul></div></div>
</section>
<section id="t2" class="tab">
  <div class="grid">
    <div class="card"><h2><span>Daily agreement (pooled Cohen's kappa, 95% CI) <select id="task"><option>pairwise</option><option>counting</option><option>labels</option></select></span><span class="tag sim">SIMULATED</span></h2><div id="kd" class="plot"></div>
      <p id="kdnote"></p></div>
    <div class="card"><h2>Weekly agreement by task <span class="tag sim">SIMULATED</span></h2><div id="kw" class="plot"></div>
      <p>Counting agreement falls in weeks 3-4, after guideline v2: escalated (n &gt; 100 items a week). Pairwise and labels stay stable.</p></div>
    <div class="card"><h2>Team gold accuracy per day, hinted items excluded <span class="tag sim">SIMULATED</span></h2><div id="gd" class="plot"></div></div>
    <div class="card"><h2>Six planted issues, found from the outputs only <span class="tag sim">SIMULATED</span></h2><div id="ev"></div></div>
  </div>
</section>
<section id="t3" class="tab">
  <div class="grid">
    <div class="card"><h2>Position bias: share of 'left' choices (95% CI) <span class="tag sim">SIMULATED</span></h2><div id="pos" class="plot"></div>
      <p>Positions are random, so ~50% is expected. Flag: |z| &gt; 2.87 (Bonferroni over 12 annotators). A07 flagged; A06 on a watch list.</p></div>
    <div class="card"><h2>Counting error per day, before and after guideline v2 <span class="tag sim">SIMULATED</span></h2><div id="dr" class="plot"></div></div>
    <div class="card"><h2>Simpson's paradox: gold accuracy of A03 and A09 <span class="tag sim">SIMULATED</span></h2><div id="sp" class="plot"></div>
      <p>A03 leads overall only because it got mostly easy gold items. Compare people within difficulty.</p></div>
    <div class="card"><h2>Information leak: accuracy with and without the qa_hint column <span class="tag sim">SIMULATED</span></h2><div id="lk" class="plot"></div>
      <div id="rank"></div></div>
  </div>
</section>
<section id="t4" class="tab">
  <div class="card" style="margin-top:12px"><h2><span>Worked sample: 20 constructed French items, judged with the sample guidelines (counting rule v2)
    <select id="stask"><option value="all">all tasks</option><option>pairwise</option><option>counting</option><option>labels</option></select></span>
    <span class="tag sim">CONSTRUCTED</span></h2>
    <p>None of these items comes from the Aya dataset; they contain no person names. Each judgement gives the answer and a one-line reason,
    as in a review queue. Guidelines: <a href="https://github.com/albt-france/rws-trainai-annotation-qa-case-study/blob/main/docs/annotation_guidelines.md">docs/annotation_guidelines.md</a>.</p>
    <div id="sample"></div></div>
</section>
</main>
<footer>Independent case study based on public data · not affiliated with or endorsed by RWS · annotators A01-A12 are fictitious · Aya dataset (Apache-2.0) used through item ids and computed features only.</footer>
<script>
const D = __DATA__;
const cfg = {displaylogo:false, responsive:true};
const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const L = (o={}) => Object.assign({margin:{l:50,r:16,t:10,b:44}, paper_bgcolor:'rgba(0,0,0,0)', plot_bgcolor:'rgba(0,0,0,0)',
  font:{family:'Segoe UI, Arial', size:12, color:'#2B2A27'}, legend:{orientation:'h', y:-0.18}, hovermode:'closest'}, o);
const pct = x => (x*100).toFixed(0)+'%';
document.querySelectorAll('nav button').forEach(b => b.onclick = () => {
  document.querySelectorAll('nav button').forEach(x => x.classList.toggle('on', x===b));
  document.querySelectorAll('.tab').forEach(t => t.classList.toggle('on', t.id===b.dataset.t));
  window.dispatchEvent(new Event('resize')); });
const H = D.h;
// ---- tab 1
document.getElementById('k1').innerHTML = [
  ['POSTINGS ON THE BOARD', H.board_postings, 'all TrainAI · PUBLIC DATA'], ['CREATED IN 2026', H.years['2026'], 'of '+H.board_postings+' · PUBLIC DATA'],
  ['FRENCH-LANGUAGE POSTINGS', H.french_postings, 'FR, CA, BE, CH · PUBLIC DATA'], ['FRENCH AYA ITEMS', H.aya_items.toLocaleString('en'), 'Apache-2.0 · PUBLIC DATA']]
  .map(k => `<div class="card kpi"><div class="l">${k[0]}</div><div class="v">${k[1]}</div><div class="l">${k[2]}</div></div>`).join('');
const fams = [...new Set(D.fam.map(r=>r.family))].sort((a,b)=>D.fam.filter(r=>r.family===a).reduce((s,r)=>s+r.n,0)-D.fam.filter(r=>r.family===b).reduce((s,r)=>s+r.n,0));
Plotly.newPlot('fam', [2024,2025,2026].map((y,i)=>({type:'bar', orientation:'h', name:String(y), y:fams,
  x:fams.map(f=>(D.fam.find(r=>r.family===f && r.created_year===y)||{n:0}).n), marker:{color:['#C9D9EE','#7FA8DC','#2A78D6'][i]},
  hovertemplate:'%{y}<br>'+y+': %{x}<extra></extra>'})), L({barmode:'stack', margin:{l:20,r:16,t:10,b:44}, yaxis:{automargin:true}, xaxis:{title:'postings'}, legend:{orientation:'h', y:-0.28}}), cfg);
Plotly.newPlot('eu', [['EU27_2020','EU27','#A3A19A'],['FR','France','#2A78D6']].map(([g,n,c])=>{const d=D.eu.filter(r=>r.geo===g);
  return {x:d.map(r=>String(r.year)), y:d.map(r=>r.pct_enterprises_using_ai), name:n, mode:'lines+markers+text', text:d.map(r=>r.pct_enterprises_using_ai.toFixed(2)),
  textposition:g==='FR'?'bottom center':'top center', line:{color:c, width:2.5}, hovertemplate:n+' %{x}: %{y:.2f}%<extra></extra>'}}),
  L({yaxis:{title:'% of enterprises', range:[0,25]}, xaxis:{type:'category'}}), cfg);
// ---- tab 2
function kd() { const t = document.getElementById('task').value, d = D.daily.filter(r=>r.task===t), x = d.map(r=>r.work_date);
  const small = d.filter(r=>r.decision.startsWith('small'));
  Plotly.react('kd', [
    {x, y:d.map(r=>r.kappa_hi), mode:'lines', line:{width:0}, showlegend:false, hoverinfo:'skip'},
    {x, y:d.map(r=>r.kappa_lo), mode:'lines', line:{width:0}, fill:'tonexty', fillcolor:'rgba(42,120,214,0.18)', name:'95% CI', hoverinfo:'skip'},
    {x, y:d.map(r=>r.kappa), mode:'lines+markers', line:{color:'#2A78D6', width:2}, name:'daily kappa', customdata:d.map(r=>[r.items, r.decision]),
     hovertemplate:'%{x}: kappa %{y:.2f}<br>n=%{customdata[0]} items<br>%{customdata[1]}<extra></extra>'},
    {x:small.map(r=>r.work_date), y:small.map(r=>r.kappa), mode:'markers', marker:{color:'#EB6834', size:9, symbol:'circle-open', line:{width:2}}, name:'n < 30: not escalated', hoverinfo:'skip'}],
    L({yaxis:{title:'kappa', range:[-0.1,1.05]}, shapes:[{type:'line', xref:'paper', x0:0, x1:1, y0:d[0].baseline, y1:d[0].baseline, line:{dash:'dash', color:'#2B2A27', width:1}}],
      annotations: t==='pairwise' ? [{x:H.fake_day, y:H.fake_kappa, text:'small batch (n='+H.fake_n+'), not escalated', showarrow:true, ax:60, ay:40, font:{color:'#EB6834', size:11}}] : []}), cfg);
  document.getElementById('kdnote').textContent = t==='pairwise'
    ? `Lowest day: ${H.fake_day}, kappa ${H.fake_kappa.toFixed(2)} on ${H.fake_n} items; its 95% CI (${H.fake_lo.toFixed(2)}-${H.fake_hi.toFixed(2)}) covers the ${H.pair_baseline.toFixed(2)} baseline. Escalate only with n ≥ 30 and a Bonferroni-adjusted upper bound below baseline: 0 days escalated.`
    : 'Counting and labelling batches hold fewer than 30 items a day: read them weekly (next chart).'; }
document.getElementById('task').onchange = kd; kd();
Plotly.newPlot('kw', ['pairwise','counting','labels'].map((t,i)=>{const d=D.weekly.filter(r=>r.task===t);
  return {x:d.map(r=>'week of '+r.period_start.slice(5)), y:d.map(r=>r.kappa), name:t, type:'bar', marker:{color:['#2A78D6','#EB6834','#1BAF7A'][i]},
    error_y:{type:'data', symmetric:false, array:d.map(r=>r.kappa_hi-r.kappa), arrayminus:d.map(r=>r.kappa-r.kappa_lo), color:'#52514E', thickness:1},
    customdata:d.map(r=>[r.items, r.decision]), hovertemplate:t+' %{x}: %{y:.2f}<br>n=%{customdata[0]} items<br>%{customdata[1]}<extra></extra>'}}),
  L({barmode:'group', yaxis:{title:'kappa', range:[0,1]}}), cfg);
Plotly.newPlot('gd', [{x:D.gold_daily.map(r=>r.work_date), y:D.gold_daily.map(r=>r.accuracy), mode:'markers', name:'daily', marker:{color:'#A3A19A'},
   customdata:D.gold_daily.map(r=>r.n), hovertemplate:'%{x}: %{y:.0%} (n=%{customdata})<extra></extra>'},
  {x:D.gold_daily.map(r=>r.work_date), y:D.gold_daily.map(r=>r.rolling_7d_accuracy), mode:'lines', name:'7-day rolling', line:{color:'#2A78D6', width:2.5}, hovertemplate:'%{y:.1%}<extra>7-day</extra>'}],
  L({yaxis:{tickformat:'.0%', title:'gold accuracy', range:[0.6,1]}, shapes:[{type:'line', yref:'paper', x0:'2026-10-19', x1:'2026-10-19', y0:0, y1:1, line:{dash:'dot', color:'#2B2A27', width:1}}],
     annotations:[{x:'2026-10-19', y:0.98, text:'guideline v2', showarrow:false, xanchor:'left'}]}), cfg);
document.getElementById('ev').innerHTML = '<table><tr><th>Issue</th><th>Found</th><th>Evidence</th><th>Decision</th></tr>' +
  D.events.map(e=>`<tr><td><b>${e.event}</b></td><td>${e.detected}</td><td>${e.evidence}</td><td>${e.decision}</td></tr>`).join('') + '</table>';
// ---- tab 3
const P = [...D.pos].reverse();
Plotly.newPlot('pos', [{x:P.map(r=>r.left_share), y:P.map(r=>r.annotator_id), mode:'markers', type:'scatter',
  marker:{size:10, color:P.map(r=>r.flagged?'#EB6834':(Math.abs(r.z_vs_half)>1.96?'#A3A19A':'#2A78D6'))},
  error_x:{type:'data', symmetric:false, array:P.map(r=>r.ci_hi-r.left_share), arrayminus:P.map(r=>r.left_share-r.ci_lo), color:'#C9C7C0', thickness:2},
  customdata:P.map(r=>[r.n, r.z_vs_half, r.flagged?'flagged':'not flagged']), hovertemplate:'%{y}: %{x:.0%} left<br>n=%{customdata[0]}, z=%{customdata[1]:.2f}<br>%{customdata[2]}<extra></extra>'}],
  L({xaxis:{tickformat:'.0%', range:[0.35,0.85], title:"share of 'left' choices"}, shapes:[{type:'line', yref:'paper', x0:0.5, x1:0.5, y0:0, y1:1, line:{dash:'dash', color:'#2B2A27', width:1}}], showlegend:false}), cfg);
Plotly.newPlot('dr', [['others','the 9 others','#2A78D6'],['flagged after v2','A02, A05, A10','#EB6834']].map(([g,n,c])=>{const d=D.drift.filter(r=>r.grp===g);
  return {x:d.map(r=>r.work_date), y:d.map(r=>r.mean_error), name:n, mode:'lines+markers', line:{color:c, width:2}, customdata:d.map(r=>r.n), hovertemplate:n+' %{x}: %{y:+.2f} (n=%{customdata})<extra></extra>'}}),
  L({yaxis:{title:'mean count error vs reference', zeroline:true}, shapes:[{type:'line', yref:'paper', x0:'2026-10-19', x1:'2026-10-19', y0:0, y1:1, line:{dash:'dash', color:'#2B2A27', width:1}}],
     annotations:[{x:'2026-10-19', y:1.5, text:' guideline v2', showarrow:false, xanchor:'left'}]}), cfg);
const cats = ['all','easy','hard'];
Plotly.newPlot('sp', [['A03','#2A78D6'],['A09','#EB6834']].map(([a,c])=>{const d=cats.map(k=>D.simpson.find(r=>r.annotator_id===a && r.difficulty===k));
  return {type:'bar', name:a, x:['overall','easy items','hard items'], y:d.map(r=>r.accuracy), marker:{color:c}, text:d.map(r=>pct(r.accuracy)+'<br>n='+r.n), textposition:'outside',
    hovertemplate:a+' %{x}: %{y:.1%}<extra></extra>'}}), L({barmode:'group', yaxis:{tickformat:'.0%', range:[0,1.15]}}), cfg);
const a11 = D.leak.find(r=>r.annotator_id==='A11'), oth = D.leak.filter(r=>r.annotator_id!=='A11');
const w = (k,n) => oth.reduce((s,r)=>s+r[k]*r[n],0)/oth.reduce((s,r)=>s+r[n],0);
Plotly.newPlot('lk', [{type:'bar', x:['A11, hint shown','A11, no hint','others, hint shown','others, no hint'],
  y:[a11.acc_hinted, a11.acc_unhinted, w('acc_hinted','n_hinted'), w('acc_unhinted','n_unhinted')], marker:{color:['#EB6834','#F3B394','#2A78D6','#9DBFEA']},
  text:[a11.acc_hinted, a11.acc_unhinted, w('acc_hinted','n_hinted'), w('acc_unhinted','n_unhinted')].map(pct), textposition:'outside', hovertemplate:'%{x}: %{y:.1%}<extra></extra>'}],
  L({yaxis:{tickformat:'.0%', range:[0,1.15]}, showlegend:false}), cfg);
document.getElementById('rank').innerHTML = '<p>Rank on gold accuracy, with and without the leaked items:</p><table><tr><th>Annotator</th><th>n</th><th>Accuracy (clean)</th><th>Rank clean</th><th>Rank if hinted kept</th></tr>' +
  D.acc.map(r=>`<tr${r.annotator_id==='A11'?' style="color:#9A3B12;font-weight:600"':''}><td>${r.annotator_id}</td><td>${r.n}</td><td>${pct(r.accuracy)}</td><td>${r.rank_clean}</td><td>${r.rank_if_hinted_kept}</td></tr>`).join('') + '</table>';
// ---- tab 4
function sample() { const t = document.getElementById('stask').value, rows = D.sample.filter(r => t==='all' || r.task===t);
  document.getElementById('sample').innerHTML = '<table><tr><th>Item</th><th>Task</th><th>Prompt</th><th>Output(s)</th><th>Answer</th><th>Why</th></tr>' +
    rows.map(r => `<tr><td>${r.item_id}</td><td>${r.task}</td><td>${r.prompt}</td><td>${r.output_b ? '<b>A:</b> '+r.output_a+'<br><b>B:</b> '+r.output_b : r.output_a}</td>` +
      `<td><b>${r.answer}</b>${r.confidence ? '<br>conf. '+r.confidence+'/5' : ''}</td><td>${r.rationale}</td></tr>`).join('') + '</table>'; }
document.getElementById('stask').onchange = sample; sample();
</script></body></html>"""


def main():
    DEST.parent.mkdir(parents=True, exist_ok=True)
    DEST.write_text(HTML.replace("__DATA__", json.dumps(data(), ensure_ascii=False)), encoding="utf-8")
    print("written", DEST.relative_to(ROOT), f"{DEST.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
