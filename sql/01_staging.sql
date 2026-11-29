-- 01 Staging: parse local timestamps to UTC, remove duplicated export rows, one long table of answers.
-- SIMULATED exports (data/sim). The week-3 re-export after the DST change (25 Oct 2026) wrote some rows twice:
-- same item, same annotator, same instant, but written with +01:00 instead of +02:00 (one hour apart locally).

CREATE OR REPLACE MACRO to_utc(ts) AS
    CASE WHEN substr(ts, 20, 1) = '+'
         THEN CAST(substr(ts, 1, 19) AS TIMESTAMP) - to_hours(CAST(substr(ts, 21, 2) AS INTEGER))
         ELSE CAST(substr(ts, 1, 19) AS TIMESTAMP) + to_hours(CAST(substr(ts, 21, 2) AS INTEGER)) END;

CREATE OR REPLACE MACRO wilson_lo(k, n) AS
    ((k / n) + 1.96 ^ 2 / (2 * n) - 1.96 * sqrt((k / n) * (1 - k / n) / n + 1.96 ^ 2 / (4 * n ^ 2))) / (1 + 1.96 ^ 2 / n);

CREATE OR REPLACE MACRO wilson_hi(k, n) AS
    ((k / n) + 1.96 ^ 2 / (2 * n) + 1.96 * sqrt((k / n) * (1 - k / n) / n + 1.96 ^ 2 / (4 * n ^ 2))) / (1 + 1.96 ^ 2 / n);

-- Offset Paris time should carry on that date (keeps the original row, drops the re-exported copy).
CREATE OR REPLACE MACRO paris_offset(ts) AS
    CASE WHEN CAST(substr(ts, 1, 19) AS TIMESTAMP) < TIMESTAMP '2026-10-25 03:00' THEN '+02:00' ELSE '+01:00' END;

CREATE OR REPLACE TABLE raw_all AS
SELECT 'pairwise' AS task, row_id, item_id, annotator_id, ts_local, guideline_version, qa_hint FROM pairwise
UNION ALL SELECT 'counting', row_id, item_id, annotator_id, ts_local, guideline_version, CAST(qa_hint AS VARCHAR) FROM counting
UNION ALL SELECT 'labels', row_id, item_id, annotator_id, ts_local, guideline_version, qa_hint FROM labels;

CREATE OR REPLACE TABLE dup_flags AS
WITH t AS (
    SELECT *, to_utc(ts_local) AS ts_utc FROM raw_all
)
SELECT *,
       ROW_NUMBER() OVER (PARTITION BY task, item_id, annotator_id, ts_utc
                          ORDER BY CASE WHEN substr(ts_local, 20, 6) = paris_offset(ts_local) THEN 0 ELSE 1 END, row_id) AS copy_no,
       COUNT(*)     OVER (PARTITION BY task, item_id, annotator_id) AS copies_same_key
FROM t;

-- output: duplicates_found
SELECT task,
       'W' || CAST(1 + (CAST(substr(ts_local, 1, 10) AS DATE) - DATE '2026-10-05') // 7 AS VARCHAR) AS week,
       substr(ts_local, 20, 6) AS utc_offset_written,
       COUNT(*) AS duplicate_rows_removed
FROM dup_flags
WHERE copy_no > 1
GROUP BY ALL
ORDER BY task;

CREATE OR REPLACE MACRO keep_rows(task_name) AS TABLE
    SELECT row_id, ts_utc FROM dup_flags WHERE task = task_name AND copy_no = 1;

CREATE OR REPLACE TABLE stg_pairwise AS
SELECT p.*, k.ts_utc, CAST(substr(p.ts_local, 1, 10) AS DATE) AS work_date
FROM pairwise p JOIN keep_rows('pairwise') k USING (row_id);

CREATE OR REPLACE TABLE stg_counting AS
SELECT c.*, k.ts_utc, CAST(substr(c.ts_local, 1, 10) AS DATE) AS work_date
FROM counting c JOIN keep_rows('counting') k USING (row_id);

CREATE OR REPLACE TABLE stg_labels AS
SELECT l.*, k.ts_utc, CAST(substr(l.ts_local, 1, 10) AS DATE) AS work_date
FROM labels l JOIN keep_rows('labels') k USING (row_id);

-- output: clean_pairwise
SELECT * FROM stg_pairwise ORDER BY row_id;

-- output: clean_counting
SELECT * FROM stg_counting ORDER BY row_id;

-- output: clean_labels
SELECT * FROM stg_labels ORDER BY row_id;

-- One long table of answers, used for agreement.
CREATE OR REPLACE TABLE answers AS
SELECT 'pairwise' AS task, item_id, annotator_id, work_date, guideline_version, chosen_slot AS answer FROM stg_pairwise
UNION ALL SELECT 'counting', item_id, annotator_id, work_date, guideline_version, CAST(count_entered AS VARCHAR) FROM stg_counting
UNION ALL SELECT 'labels', item_id, annotator_id, work_date, guideline_version, label FROM stg_labels;

-- output: volume_summary
SELECT task, COUNT(*) AS judgements, COUNT(DISTINCT item_id) AS items, COUNT(DISTINCT annotator_id) AS annotators,
       MIN(work_date) AS first_day, MAX(work_date) AS last_day
FROM answers GROUP BY task ORDER BY task;

-- Weekly hours per annotator (cap: 10 h a week).
-- output: weekly_hours
WITH d AS (
    SELECT annotator_id, work_date, duration_s FROM stg_pairwise
    UNION ALL SELECT annotator_id, work_date, duration_s FROM stg_counting
    UNION ALL SELECT annotator_id, work_date, duration_s FROM stg_labels
)
SELECT annotator_id, 1 + (work_date - DATE '2026-10-05') // 7 AS week, COUNT(*) AS judgements,
       ROUND(SUM(duration_s) / 3600.0, 2) AS hours
FROM d GROUP BY ALL ORDER BY annotator_id, week;
