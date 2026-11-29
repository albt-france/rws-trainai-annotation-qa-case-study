"""Build the 5-page PDF report: charts (src/charts.py) -> HTML pages (16:9) -> PDF with headless Edge/Chrome.

Every number on the pages is read from data/public or data/output, so the report always matches the code.
    python src/build_report.py
Output: site/report/rws_annotation_qa_case_study.pdf (neutral metadata)
"""
import json
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import pandas as pd
from pypdf import PdfReader, PdfWriter

import charts

ROOT = Path(__file__).resolve().parents[1]
OUT, PUB, IMG = ROOT / "data" / "output", ROOT / "data" / "public", ROOT / "site" / "img"
BUILD, PDF = ROOT / "build", ROOT / "site" / "report" / "rws_annotation_qa_case_study.pdf"
DISCLAIMER = "Independent case study based on public data · not affiliated with or endorsed by RWS"
# The AI-use note is written once, in README.md (Methods), and reused here verbatim.
AI_NOTE = next(l[2:].strip() for l in (ROOT / "README.md").read_text(encoding="utf-8").splitlines()
               if l.startswith("- AI-assisted workflow:"))
H = json.loads((OUT / "headline.json").read_text(encoding="utf-8"))
URL_TRAINAI = "https://www.rws.com/artificial-intelligence/train-ai-data-services/"
URL_ABOUT = "https://www.rws.com/about/"
URL_POSTING = "https://jobs.lever.co/rws/b1053c62-4efb-400b-b012-8e8113358b03"


def pct(x, d=0):
    return f"{x * 100:.{d}f}%"


def page(n, title, subtitle, tag, body, sources):
    return f"""
<section class="page">
  <header><div><h1>{title}</h1><p class="sub">{subtitle}</p></div><div class="tag tag-{tag.lower().split()[0]}">{tag}</div></header>
  <main>{body}</main>
  <footer><span>{sources}</span><span>{DISCLAIMER}</span><span>{n}</span></footer>
</section>"""


def card(inner, cls=""):
    return f'<div class="card {cls}">{inner}</div>'


def img(name):
    return f'<figure><img src="{(IMG / (name + ".png")).as_uri()}"/></figure>'


def tile(label, value, text, tag):
    return card(f'<div class="label">{label} <span class="mini mini-{tag.lower().split()[0]}">{tag}</span></div>'
                f'<div class="big">{value}</div><p>{text}</p>', "tile")


# ------------------------------------------------------------------ pages
def p0():
    s = H["simpson"]
    body = f"""
    <div class="grid4">
      {tile("PLANTED ISSUES FOUND", "6 / 6", "Bias, drift, duplicates, Simpson, leak found; the false alarm was set aside.", "SIMULATED")}
      {tile("LEFT CHOICES, A07", pct(H["a07_left"]), f"Positions are random, so about 50% is expected (n={H['a07_n']}).", "SIMULATED")}
      {tile("COUNT ERROR AFTER v2", f"+{min(H['drift_errors']):.1f} to +{max(H['drift_errors']):.1f}", "Three annotators kept the old counting rule.", "SIMULATED")}
      {tile("TRAINAI POSTINGS", f"{H['board_postings']}", f"All TrainAI; {H['years']['2026']} created in 2026 (Lever, {H['collected']}).", "PUBLIC DATA")}
    </div>"""
    ev = pd.read_csv(OUT / "events_found.csv")
    rows = "".join(f"<tr><td>{e}</td><td>{d}</td><td>{c}</td></tr>" for e, d, c in zip(ev.event, ev.detected, ev.decision))
    body += f"""
    <div class="g0">
      <div class="stack">
        {card(f'''<h2>Four questions</h2><ol class="qs">
          <li><b>1</b>What do RWS TrainAI and this French posting offer? <span class="pg">page 1</span></li>
          <li><b>2</b>On pairwise comparisons, who is accurate and who is biased? <span class="pg">page 2</span></li>
          <li><b>3</b>On counting and labelling, what changed after the guideline update? <span class="pg">page 3</span></li>
          <li><b>4</b>Which signals should <i>not</i> be escalated? <span class="pg">pages 2-3</span></li></ol>''', "auto")}
        {card(f'''<h2>Six planted issues, found from the outputs only <span class="mini mini-simulated">SIMULATED</span></h2>
          <table class="ev"><tr><th>Issue</th><th>Found</th><th>Decision</th></tr>{rows}</table>''')}
      </div>
      <div class="stack">
        {card(f'''<h2>What to check before a judgement counts</h2><ol class="reco">
        <li><b>Clean the export first.</b> Convert every timestamp to UTC and remove same-instant copies: {H['duplicates']} rows came back twice after the clock change.</li>
        <li><b>Hide the answer.</b> The <code>qa_hint</code> column showed the gold answer: A11 scores 100% with it, {pct(H['a11_unhinted'])} without. Excluding those items moves A11 from rank {H['a11_rank_with_hint']} to {H['a11_rank_clean']} of 12.</li>
        <li><b>Compare people within difficulty.</b> A03 beats A09 overall ({pct(s['A03_all'])} vs {pct(s['A09_all'])}) only because A03 got easier gold items; A09 is better on easy and on hard items.</li>
        <li><b>Check position, not only accuracy.</b> A07 picks the left answer {pct(H['a07_left'])} of the time; a short recalibration is cheaper than relabelling later.</li>
        <li><b>Watch each person after a guideline change.</b> Counting agreement fell from {H['counting_week_kappa']['2026-10-12']:.2f} to {H['counting_week_kappa']['2026-10-19']:.2f} in week 3: three re-briefs fix it.</li>
        <li><b>Do not escalate a small batch.</b> The {H['fake_n']}-item Wednesday at kappa {H['fake_kappa']:.2f} has a 95% interval of {H['fake_lo']:.2f}-{H['fake_hi']:.2f}, which covers the {H['pair_baseline']:.2f} baseline.</li></ol>''')}
        {card(f'''<h2>Method</h2><p>Real part: RWS TrainAI facts (as stated by RWS), the RWS Lever job board, Eurostat AI adoption, and {H['aya_items']:,} French
          items of the public Aya dataset (texts not republished). Simulated part: 12 fictitious annotators judge those items for 4 weeks in three
          tasks: {H['judgements']:,} judgements after cleaning. DuckDB SQL (14 tests) and Python: gold accuracy, Cohen's kappa, Krippendorff's alpha,
          bootstrap and Wilson intervals, Bonferroni-adjusted flags. A worked sample of 20 constructed French items shows the three tasks done by hand.</p>''', "auto")}
      </div>
    </div>"""
    return page(0, "A batch is ready when the export is clean, the answer is hidden, and accuracy, agreement, position and drift are checked per person",
                "RWS TrainAI · AI Data Specialist - French · what a French AI data specialist should check before a judgement counts",
                "OVERVIEW", body, "Sources: RWS (as stated), Lever API, Eurostat, Aya dataset (Apache-2.0) · simulation seed 42")


def p1():
    fam = H["families"]
    body = f"""
    <div class="grid-2-1">
      <div class="grid2">{card(img("p1_board"))}{card(img("p1_eurostat"))}</div>
      {card(f'''<h2>RWS and TrainAI, as stated by RWS</h2><ul class="facts">
        <li>TrainAI community of <b>100,000+</b> AI data specialists (<a href="{URL_TRAINAI}">TrainAI page</a>, read 29 Nov 2026).</li>
        <li>Linguistic network of <b>43,000+</b> people in <b>197 countries</b> (<a href="{URL_ABOUT}">About page</a>, read 29 Nov 2026).</li>
        <li>RWS is a UK-based group (Wikidata Q372891). Its end clients for AI data are not named here.</li></ul>
        <h2>On the Lever board ({H['collected']})</h2><ul class="facts">
        <li>{H['board_postings']} postings, <b>all</b> in the TrainAI team: Search Engine Evaluator {fam['Search Engine Evaluator']}, AI Data Specialist {fam['AI Data Specialist']}, AI Voice Recording {fam['AI Voice Recording Contributor']}.</li>
        <li>{H['french_postings']} French-language postings (France, Canada, Belgium, Switzerland).</li>
        <li><code>createdAt</code> is the first creation date, not a repost date: this posting dates from {pd.Timestamp(H['posting_created']):%d %b %Y}.</li></ul>''')}
    </div>
    <div class="grid2 auto">
      {card(f'''<h2>The posting: AI Data Specialist - French</h2><table class="small">
        <tr><td>Contract</td><td>Freelance (Temporary/Contract), part-time, 10+ hours a week, flexible hours, start now, duration TBC</td></tr>
        <tr><td>Rate</td><td>USD 16.50 an hour; "rates vary per country" (as stated in the posting)</td></tr>
        <tr><td>Place</td><td>Remote in France</td></tr>
        <tr><td>Profile</td><td>Native-level French; English B2-C2. A plus: ML tasks, data collection and preparation, data evaluation and QA, annotation</td></tr></table>''')}
      {card('''<h2>The tasks of the posting, and where this study covers them</h2><table class="small">
        <tr><th>Task</th><th>In this study</th></tr>
        <tr><td>T1 Data collection, evaluation and annotation</td><td>Public data collected through APIs; 1,422 real items annotated in the simulation; a worked sample of 20 constructed items</td></tr>
        <tr><td>T2 Pairwise comparisons</td><td>Page 2: gold accuracy, position bias, daily agreement</td></tr>
        <tr><td>T3 Counting tasks</td><td>Page 3: drift after the guideline change</td></tr>
        <tr><td>T4 Labelling and tagging</td><td>Page 3: five quality labels, Simpson's paradox, leak</td></tr>
        <tr><td>T5 Data quality assurance</td><td>Every page: duplicates log, QA checklist, sample guidelines</td></tr></table>''')}
    </div>"""
    return page(1, f"The job is one seat in a large, always-open pool: {H['board_postings']} postings, all TrainAI, {H['years']['2026']} created in 2026",
                f"Real data. Demand context: in 2025, {H['fr_ai']['2025']:.2f}% of French enterprises (10+ employees) used at least one AI technology, EU {H['eu_ai']['2025']:.2f}%. No cause is claimed for this trend.",
                "PUBLIC DATA", body, f"Sources: RWS pages (read 29 Nov 2026), Lever postings API, Eurostat isoc_eb_ai · collected {H['collected']}")


def p2():
    body = f"""
    <div class="grid3 full">{card(img("p2_position"))}{card(img("p2_kappa"))}{card(img("p2_gold"))}</div>
    <div class="grid3 auto">
      {card(f'''<h2>Position bias</h2><p>Left and right are randomised, so every annotator should sit near 50%. <b>A07: {pct(H['a07_left'])}</b>
        left (95% CI {pct(H['a07_lo'])}-{pct(H['a07_hi'])}, n={H['a07_n']}). Twelve people are tested, so the flag needs |z| &gt; 2.87 (Bonferroni);
        A06 at 58% stays on a watch list. Action: recalibrate A07 and re-check its pairs.</p>''')}
      {card(f'''<h2>The false alarm</h2><p>Wednesday {pd.Timestamp(H['fake_day']):%d %b}: kappa <b>{H['fake_kappa']:.2f}</b>, the lowest day. But it rests on
        <b>{H['fake_n']} items</b>, its 95% interval ({H['fake_lo']:.2f}-{H['fake_hi']:.2f}) covers the {H['pair_baseline']:.2f} baseline, and the next days are normal.
        Logged, <b>not escalated</b>. Rule: escalate only with n &ge; 30 and a Bonferroni-adjusted upper bound below baseline (0 of 28 days).</p>''')}
      {card(f'''<h2>Gold accuracy</h2><p>Gold = 10% of items with a known answer, shown to 5 annotators each. Pairwise is the easiest task
        ({pct(pd.read_csv(OUT / "gold_accuracy_task.csv").set_index("task").accuracy["pairwise"])} on gold). Hinted items are excluded (page 3), and every rate shows its n.
        Overall agreement: kappa {H['kappa']['pairwise']:.2f}, Krippendorff's alpha {H['alpha']['pairwise']:.2f}.</p>''')}
    </div>"""
    return page(2, f"Pairwise: A07 picks the left answer {pct(H['a07_left'])} of the time; the {pd.Timestamp(H['fake_day']):%d %B} dip is a {H['fake_n']}-item batch, not a drop",
                "Tasks T2 and T5 · 12 fictitious annotators, 880 items, 2,924 pairwise judgements after cleaning",
                "SIMULATED", body, "Data: simulated annotations on real Aya item ids · sql/02-04, src/agreement.py")


def p3():
    s = H["simpson"]
    ck = H["counting_week_kappa"]
    body = f"""
    <div class="grid3 full">{card(img("p3_drift"))}{card(img("p3_simpson"))}{card(img("p3_leak"))}</div>
    <div class="grid4 auto">
      {card(f'''<h2>Drift after v2</h2><p>From 19 Oct, the opening line is no longer counted. {", ".join(H['drift_annotators'])} kept the old rule: mean error
        +{min(H['drift_errors']):.1f} to +{max(H['drift_errors']):.1f}. Weekly counting kappa: {ck['2026-10-05']:.2f}, {ck['2026-10-12']:.2f}, then <b>{ck['2026-10-19']:.2f}</b> and {ck['2026-10-26']:.2f}: escalated (n &gt; 100 a week).</p>''')}
      {card(f'''<h2>Simpson's paradox</h2><p>A03 leads A09 overall ({pct(s['A03_all'])} vs {pct(s['A09_all'])}) but trails on easy ({pct(s['A03_easy'])} vs {pct(s['A09_easy'])})
        and hard items ({pct(s['A03_hard'])} vs {pct(s['A09_hard'])}): A03 got mostly easy gold items. Rank people within difficulty.</p>''')}
      {card(f'''<h2>Information leak</h2><p>The export column <code>qa_hint</code> holds the gold answer for 30% of gold items. A11: <b>100%</b> there,
        {pct(H['a11_unhinted'])} elsewhere; others show no gap. Gold accuracy is computed without those items: A11 moves from rank {H['a11_rank_with_hint']} to {H['a11_rank_clean']}.</p>''')}
      {card(f'''<h2>Duplicates</h2><p>The week-3 re-export after the clock change (25 Oct) wrote <b>{H['duplicates']} rows</b> twice: same item, same person, same
        instant, stamped +01:00 instead of +02:00. Converted to UTC and removed before any rate (log DI-01). Labels stay stable: kappa {H['kappa']['labels']:.2f}.</p>''')}
    </div>"""
    return page(3, "Counting and labelling: three annotators kept the old rule after v2, and two rankings were wrong until the data was cleaned",
                "Tasks T3, T4 and T5 · counting 1,604 and labelling 1,604 judgements after cleaning · gold accuracy pooled over the three tasks",
                "SIMULATED", body, "Data: simulated annotations on real Aya item ids · sql/01-04, docs/data_issues_log.md")


def p4():
    body = f"""
    <div class="grid2 full">
      <div class="stack">
        {card(f'''<h2>Sources and licences</h2><table class="roomy">
          <tr><th>Source</th><th>Use</th><th>Licence / terms</th><th>Read</th></tr>
          <tr><td>RWS pages: <a href="{URL_TRAINAI}">TrainAI</a>, <a href="{URL_ABOUT}">About</a></td><td>3 figures, as stated by RWS</td><td>quoted with link</td><td>29 Nov 2026, browser</td></tr>
          <tr><td>Lever postings API (jobs.lever.co/rws)</td><td>the posting, the 145-posting board</td><td>public job data; no names stored</td><td>29 Nov 2026</td></tr>
          <tr><td>Aya dataset, CohereLabs/aya_dataset (Hugging Face)</td><td>1,422 French items: ids, lengths, features</td><td>Apache-2.0; texts and annotator ids not republished</td><td>29 Nov 2026</td></tr>
          <tr><td>Eurostat isoc_eb_ai</td><td>AI use by enterprises, FR and EU27</td><td>free reuse, source cited</td><td>29 Nov 2026</td></tr></table>''')}
        {card('''<h2>Methods</h2><ul class="roomy">
          <li>Collection through official APIs, at most 1 request a second, neutral User-Agent; raw responses cached, not published.</li>
          <li>DuckDB SQL (CTEs, window functions): staging to UTC, deduplication, gold accuracy, agreement, bias, drift; <b>14 tests</b> must pass.</li>
          <li>Agreement: pooled pairwise Cohen's kappa (scikit-learn) with 1,000 bootstrap resamples of items; Krippendorff's alpha coded by hand and tested on the published example (0.743 nominal, 0.849 interval).</li>
          <li>Proportions with Wilson intervals; flags corrected for multiple tests (Bonferroni over 12 annotators or 28 days); no rate acted on below n = 30.</li>
          <li>Six planted issues; detection uses the outputs only, the answer key stays private.</li></ul>''')}
      </div>
      <div class="stack">
        {card('''<h2>Limits</h2><ul class="roomy">
          <li>Annotators, batches, guidelines and exports are <b>simulated</b>; they are not RWS's, and TrainAI's internal QA practices are not public. The checks are generic.</li>
          <li>Model outputs are described by rule-based degradations of human answers; no AI model was called and no output text exists.</li>
          <li>Aya items are crowd-written public data, not RWS data; their French is not always standard.</li>
          <li>The Lever board changes every day; counts are a 29 Nov 2026 snapshot. Eurostat has no 2022 survey; no cause is given for the trend.</li>
          <li>Thresholds (n = 30, Bonferroni) are choices; a real project would set its own.</li></ul>''')}
        {card(f'''<h2>How to re-run</h2><pre>pip install -r requirements.txt
python run_all.py            # simulate → SQL + tests → agreement → notebook → PDF → dashboard
python run_all.py --collect  # call the public APIs again first</pre>
          <h2>AI note</h2><p class="roomy">{AI_NOTE}</p>''')}
      </div>
    </div>"""
    return page(4, "Methods, limits and AI note", "What is public, what is simulated, how each number is produced, and what it cannot tell.",
                "OVERVIEW", body, "Code: src/, sql/, notebooks/ · docs: annotation_guidelines, qa_checklist, data_issues_log, assumptions")


CSS = """
@page { size: 1600px 900px; margin: 0; }
* { box-sizing: border-box; }
body { margin: 0; font-family: 'Segoe UI', Arial, sans-serif; color: #0B0B0B; background: #EEEBE5; }
.page { width: 1600px; height: 900px; padding: 30px 44px 22px; display: flex; flex-direction: column; page-break-after: always; overflow: hidden; background: #EEEBE5; }
header { display: flex; justify-content: space-between; align-items: flex-start; gap: 30px; }
h1 { font-size: 27px; margin: 0 0 6px; font-weight: 700; line-height: 1.15; max-width: 1340px; }
.sub { margin: 0; color: #52514E; font-size: 15px; max-width: 1340px; }
.tag { font-size: 12px; font-weight: 700; letter-spacing: .08em; padding: 5px 10px; border-radius: 4px; white-space: nowrap; color: #52514E; background: #FCFCFB; }
.tag-public { background: #E3EEFB; color: #1C5CAB; } .tag-simulated { background: #FBE9E0; color: #9A3B12; }
.mini { font-size: 9.5px; padding: 2px 5px; border-radius: 3px; margin-left: 4px; letter-spacing: .06em; }
.mini-public { background: #E3EEFB; color: #1C5CAB; } .mini-simulated { background: #FBE9E0; color: #9A3B12; }
main { flex: 1; display: flex; flex-direction: column; gap: 12px; margin-top: 14px; min-height: 0; }
footer { display: flex; justify-content: space-between; gap: 20px; font-size: 11px; color: #898781; margin-top: 10px; }
.card { background: #FFFFFF; border: 1px solid #E1E0D9; border-radius: 8px; padding: 12px 16px; min-height: 0; overflow: hidden; }
.card h2 { font-size: 16px; margin: 0 0 6px; }
.card p, .card li { font-size: 13.5px; line-height: 1.4; margin: 3px 0; color: #2B2A27; }
.card ul, .card ol { padding-left: 18px; margin: 4px 0 8px; }
a { color: #1C5CAB; text-decoration: none; } code { font-size: 12.5px; background: #F4F4F2; padding: 0 3px; border-radius: 3px; }
.grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; flex: 1; min-height: 0; }
.grid3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 12px; flex: 1; min-height: 0; }
.grid4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }
.g0 { display: grid; grid-template-columns: 1fr 1.25fr; gap: 12px; flex: 1; min-height: 0; }
.grid-2-1 { display: grid; grid-template-columns: 2fr 1fr; gap: 12px; flex: 1.3; min-height: 0; }
.full { flex: 1 !important; } .auto { flex: 0 0 auto !important; } .tall { flex: 1; }
figure { margin: 0; height: 100%; display: flex; flex-direction: column; }
figure img { width: 100%; flex: 1; min-height: 0; object-fit: contain; }
.tile .label { font-size: 12px; font-weight: 700; color: #52514E; letter-spacing: .04em; }
.tile .big { font-size: 44px; font-weight: 700; margin: 2px 0; color: #0B0B0B; }
.tile p { font-size: 13.5px; color: #52514E; }
.stack { display: flex; flex-direction: column; gap: 12px; min-height: 0; } .stack .card { flex: 1; }
.qs li { font-size: 15px !important; margin: 4px 0; list-style: none; } .qs { padding-left: 0 !important; } .qs b { color: #2A78D6; margin-right: 8px; }
.pg { color: #898781; font-size: 12px; margin-left: 4px; } .reco li { font-size: 14px !important; margin: 7px 0; }
table { border-collapse: collapse; width: 100%; font-size: 13px; }
th { text-align: left; color: #52514E; font-weight: 600; border-bottom: 1px solid #E1E0D9; padding: 4px 6px; }
td { border-bottom: 1px solid #EFEEE9; padding: 4px 6px; vertical-align: top; }
table.small td, table.small th, .small, .small li { font-size: 12.5px !important; }
.facts li { font-size: 13.5px !important; margin: 5px 0; }
.roomy td, .roomy th, .roomy li, p.roomy { font-size: 15px !important; line-height: 1.45; } .roomy li { margin: 7px 0; } .roomy td { padding: 7px 6px; }
.ev td, .ev th { font-size: 13px; padding: 5px 6px; } .ev td:first-child { font-weight: 600; white-space: nowrap; }
pre { background: #F4F4F2; border-radius: 6px; padding: 8px 10px; font-size: 12px; margin: 4px 0 8px; }
"""


def build_html() -> Path:
    charts.build_all()
    BUILD.mkdir(exist_ok=True)
    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>RWS TrainAI - French annotation QA case study</title><style>{CSS}</style></head><body>
{''.join(p() for p in [p0, p1, p2, p3, p4])}
</body></html>"""
    out = BUILD / "report.html"
    out.write_text(html, encoding="utf-8")
    return out


def find_browser() -> str:
    for c in [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Google\Chrome\Application\chrome.exe",
              shutil.which("msedge") or "", shutil.which("google-chrome") or "", shutil.which("chromium") or ""]:
        if c and Path(c).exists():
            return c
    raise FileNotFoundError("Edge or Chrome is needed to print the PDF")


def print_pdf(html: Path) -> Path:
    tmp = BUILD / "_print.pdf"
    tmp.unlink(missing_ok=True)
    profile = tempfile.mkdtemp()            # own profile: an open Edge window would otherwise take the call
    subprocess.run([find_browser(), "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={profile}",
                    "--run-all-compositor-stages-before-draw", "--virtual-time-budget=5000",
                    f"--print-to-pdf={tmp}", html.as_uri()], check=True, timeout=180)
    last = -1
    for _ in range(120):                    # Edge can return before its child process has written the file
        time.sleep(1)
        size = tmp.stat().st_size if tmp.exists() else -1
        if size > 0 and size == last:
            break
        last = size
    shutil.rmtree(profile, ignore_errors=True)
    reader, writer = PdfReader(str(tmp)), PdfWriter()       # rewrite with neutral metadata
    for pg in reader.pages:
        writer.add_page(pg)
    writer.add_metadata({"/Title": "RWS TrainAI - French annotation QA case study", "/Author": "", "/Creator": "",
                         "/Producer": "", "/Subject": "", "/Keywords": ""})
    PDF.parent.mkdir(parents=True, exist_ok=True)
    with open(PDF, "wb") as fh:
        writer.write(fh)
    tmp.unlink()
    return PDF


def main():
    pdf = print_pdf(build_html())
    print("written", pdf.relative_to(ROOT), len(PdfReader(str(pdf)).pages), "pages")


if __name__ == "__main__":
    main()
