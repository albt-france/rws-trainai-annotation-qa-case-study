# Data issues log (SIMULATED exports)

Format: one row per issue, with rule, severity, records, decision and status.
Severity: **error** = the value is wrong or unusable · **warning** = possible but suspicious · **info** = context.

| ID | Found | Table | Rule | Severity | Records | Description | Decision | Status |
|---|---|---|---|---|---|---|---|---|
| DI-01 | W3 export | pairwise, counting, labels | UNIQ: one row per task, item, annotator | error | 120 rows (60 / 30 / 30) | The week-3 re-export after the DST change (25 Oct 2026) wrote some rows twice: same item, same annotator, same instant, but stamped `+01:00` one hour earlier instead of `+02:00`. | Convert to UTC, keep the copy whose offset matches Paris time on that date, drop the other (`sql/01_staging.sql`). Test: 0 duplicates left. | fixed |
| DI-02 | W1-W4 | pairwise, counting, labels | LEAK: no expected answer visible | error | 30% of gold items (42 items) | Column `qa_hint` holds the gold answer. A11 is right on 100% of those items vs 74% elsewhere. | Gold accuracy computed without hinted items; ask the tool owner to remove the column; A11's real rank is 12 of 12, not 7. | open (tool) |
| DI-03 | W3-W4 | counting | VERSION: rule in force | warning | 3 annotators, 219 rows after v2 | A02, A05 and A10 still count the opening line after v2 (mean error about +1). | Re-brief; recount their v2 items before delivery. | open |
| DI-04 | 14 Oct 2026 | pairwise | SAMPLE: n ≥ 30 per rate | info | 14 items | Daily kappa 0.43 vs 0.76 baseline, but 95% CI 0.06-0.80 covers the baseline. | Not escalated; shown with its n. | closed |
| DI-05 | W1-W4 | all | TIME: one time zone | info | 6,252 rows | Exports use local time with offset; daily batches use the local date. | All timestamps converted to UTC in staging. | fixed |
