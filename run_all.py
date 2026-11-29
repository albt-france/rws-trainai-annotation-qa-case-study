"""Re-run the whole case study, in order.

    python run_all.py              (uses the public snapshots in data/public)
    python run_all.py --collect    (calls the public APIs again first; results change with the date)

Steps: [collect] -> annotation sample -> simulate -> SQL + tests -> agreement -> event check -> notebook -> charts/report PDF -> dashboard
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STEPS = [["src/annotation_sample.py"], ["src/simulate_annotation.py"], ["src/run_sql.py"], ["src/agreement.py"], ["src/compare_truth.py"],
         ["src/build_notebook.py"], ["src/build_report.py"], ["src/build_dashboard.py"]]
if "--collect" in sys.argv:
    STEPS.insert(0, ["src/collect_public.py", "--refresh"])

for step in STEPS:
    print(f"\n=== {' '.join(step)}")
    subprocess.run([sys.executable, *step], cwd=ROOT, check=True)
print("\nall steps done")
