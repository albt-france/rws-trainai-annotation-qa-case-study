"""Run every query in sql/ with DuckDB and export the results to data/output/.

Every CSV in data/sim/ and data/public/ becomes a view named after the file; every output is also
registered as <name>_v for later files (the tests read them).
Files run in name order; a statement ends with ';' at the end of a line.
A statement preceded by a comment line '-- output: <name>' is exported to data/output/<name>.csv.
sql/99_tests.sql must return 0 failures for every test, otherwise the script stops with an error.

    python src/run_sql.py
"""
import re
import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT, SQL = ROOT / "data" / "output", ROOT / "sql"
OUT.mkdir(parents=True, exist_ok=True)


def main():
    con = duckdb.connect()
    for folder in ["sim", "public"]:
        for f in sorted((ROOT / "data" / folder).glob("*.csv")):
            header = f.open(encoding="utf-8").readline().strip().split(",")
            keep_text = {c: "VARCHAR" for c in ["ts_local", "qa_hint"] if c in header}   # parsed in SQL, not by the reader
            types = f", types={keep_text}" if keep_text else ""
            con.execute(f"CREATE OR REPLACE VIEW {f.stem} AS SELECT * FROM read_csv_auto('{f.as_posix()}', header=true{types})")
    for sql_file in sorted(SQL.glob("*.sql")):
        for statement in re.split(r";\s*$", sql_file.read_text(encoding="utf-8"), flags=re.MULTILINE):
            if not re.search(r"^\s*[A-Za-z(]", statement, flags=re.MULTILINE):
                continue
            m = re.search(r"--\s*output:\s*(\w+)", statement)
            if m:
                df = con.execute(statement).df()
                for c in df.select_dtypes("float").columns:
                    df[c] = df[c].round(6)
                df.to_csv(OUT / f"{m.group(1)}.csv", index=False)
                con.register(f"{m.group(1)}_v", df)        # outputs are readable by later files as <name>_v
            else:
                con.execute(statement)
        print(f"{sql_file.name} done")
    tests = pd.read_csv(OUT / "test_results.csv")
    failed = tests[tests.failures > 0]
    print(f"SQL tests: {len(tests) - len(failed)}/{len(tests)} passed")
    if len(failed):
        print(failed.to_string(index=False))
        sys.exit(1)


if __name__ == "__main__":
    main()
