"""Build and execute notebooks/rws_annotation_qa.ipynb (short outputs, empty metadata).

    python src/build_notebook.py
"""
from pathlib import Path

import nbformat
from nbconvert.preprocessors import ExecutePreprocessor
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

ROOT = Path(__file__).resolve().parents[1]
NB = ROOT / "notebooks" / "rws_annotation_qa.ipynb"

cells = [
    ("md", """# RWS TrainAI: what a French AI data specialist should check before a judgement counts

Real part (PUBLIC DATA): RWS TrainAI facts as stated by RWS, its Lever job board, Eurostat AI adoption, 1,422 French items
of the public Aya dataset. Simulated part (SIMULATED): 12 fictitious annotators, 4 weeks, three task types.
Independent case study based on public data · not affiliated with or endorsed by RWS."""),
    ("code", """import json, pandas as pd
pd.set_option("display.precision", 3); pd.set_option("display.width", 120)
OUT, PUB = "../data/output/", "../data/public/"
h = json.load(open(OUT + "headline.json"))
r = lambda n, d=OUT: pd.read_csv(d + n + ".csv")"""),
    ("md", "## 1. Real context (PUBLIC DATA)\nThe posting is one of a large, always-open pool: every posting on the board belongs to TrainAI."),
    ("code", """b = r("lever_board", PUB)
print(len(b), "postings, teams:", b.team.unique(), "| posting created", h["posting_created"])
b.groupby(["family", "created_year"]).size().unstack(fill_value=0)"""),
    ("code", """r("eurostat_ai_use", PUB).pivot(index="year", columns="geo", values="pct_enterprises_using_ai")"""),
    ("md", "## 2. The French Aya items (PUBLIC DATA, texts not shown)"),
    ("code", """a = r("aya_french_items", PUB)
print(a.shape); a[["prompt_chars", "response_chars", "response_words", "response_sentences"]].describe().loc[["mean", "50%", "max"]]"""),
    ("md", "## 3. Cleaning the exports (SIMULATED)\nDuplicates come from the week-3 re-export after the DST change."),
    ("code", """r("duplicates_found")"""),
    ("md", "## 4. Gold accuracy, without leaked items"),
    ("code", """r("gold_accuracy_annotator")[["annotator_id", "n", "accuracy", "ci_lo", "ci_hi", "rank_clean"]]"""),
    ("md", "## 5. Agreement: overall and by day"),
    ("code", """r("agreement_overall")"""),
    ("code", """d = r("agreement_daily"); d[d.task == "pairwise"].nsmallest(3, "kappa")[["work_date", "items", "kappa", "kappa_lo", "kappa_hi", "decision"]]"""),
    ("md", "## 6. Position bias (12 annotators tested: Bonferroni threshold |z| > 2.87)"),
    ("code", """r("position_bias").query("abs(z_vs_half) > 1.96")[["annotator_id", "n", "left_share", "ci_lo", "ci_hi", "z_vs_half", "flagged"]]"""),
    ("md", "## 7. Drift after guideline v2 (counting)"),
    ("code", """dr = r("counting_drift"); dr[dr.annotator_id.isin(h["drift_annotators"] + ["A01"])][["annotator_id", "guideline_version", "n", "mean_error", "flagged"]]"""),
    ("code", """r("agreement_weekly").query("task == 'counting'")[["period_start", "items", "kappa", "kappa_lo", "kappa_hi", "decision"]]"""),
    ("md", "## 8. Simpson's paradox: compare within difficulty"),
    ("code", """r("simpson_check").pivot(index="difficulty", columns="annotator_id", values="accuracy")"""),
    ("md", "## 9. Information leak through `qa_hint`"),
    ("code", """r("leak_check").head(3)"""),
    ("md", "## 10. All six events, and the false signal set aside"),
    ("code", """r("events_found")[["event", "detected", "decision"]]"""),
]

nb = new_notebook(cells=[new_markdown_cell(c) if t == "md" else new_code_cell(c) for t, c in cells])
nb.metadata = {"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}}
ExecutePreprocessor(timeout=300, kernel_name="python3").preprocess(nb, {"metadata": {"path": str(NB.parent)}})
for c in nb.cells:
    c.metadata = {}
    if c.cell_type == "code":
        c.execution_count = None
        for o in c.get("outputs", []):
            if o.get("output_type") == "execute_result":
                o["execution_count"] = None
            if "metadata" in o:
                o["metadata"] = {}
nb.metadata = {"kernelspec": nb.metadata["kernelspec"]}
NB.parent.mkdir(exist_ok=True)
nbformat.write(nb, NB)
print("written", NB.relative_to(ROOT), len(nb.cells), "cells")
