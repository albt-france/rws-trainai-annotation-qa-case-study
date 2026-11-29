# QA checklist - before a batch of judgements counts

Use on every batch, in this order. Each check has a threshold and an action. Thresholds are the ones used in this
case study (SIMULATED data); a real project would set its own.

| # | Check | How | Threshold | If it fails |
|---|---|---|---|---|
| 1 | **Export integrity** | One row per (task, item, annotator) after converting every timestamp to UTC | 0 duplicates left | Remove exact same-instant copies, log them (`data_issues_log.md`) |
| 2 | **Guideline version** | Every judgement carries the version in force on its date | 100% match | Re-tag; never mix versions in one rate |
| 3 | **No leaked answer** | Look for any column that could show the expected answer (`qa_hint`, pre-filled fields) | none visible to annotators | Exclude those items from gold accuracy; remove the column; compare accuracy with vs without |
| 4 | **Gold accuracy** | Share of gold items answered correctly, per annotator, **within each difficulty** | n ≥ 30 per rate; compare within difficulty | Calibrate the annotator; do not rank people on an overall rate if their gold mix differs |
| 5 | **Agreement** | Pooled Cohen's kappa per day and per week (bootstrap 95% CI), Krippendorff's alpha per task | escalate only if n ≥ 30 **and** the Bonferroni-adjusted upper bound is below the 4-week baseline | Small batch: note it, do not escalate. Real drop: look for a guideline change or a person |
| 6 | **Position bias** | Share of "left" choices per annotator (positions are random) | flag if \|z\| > 2.87 (0.05 / 12 annotators) | Recalibrate; re-check that annotator's pairs; watch borderline cases next week |
| 7 | **Drift after a guideline change** | Mean error vs the reference count, before and after the change, per annotator | mean error after the change > 0.5 | Re-brief on the new rule; recount affected items |
| 8 | **Speed vs quality** | Duration per task vs accuracy | durations far below the task's usual range | Review a sample; speed is not a problem by itself |

**Before sign-off:** every displayed rate shows its n; nothing is escalated on fewer than 30 items; every exclusion is
written in the issues log with the number of rows.
