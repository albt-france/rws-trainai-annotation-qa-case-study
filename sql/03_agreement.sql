-- 03 Agreement by day and task (SIMULATED): share of annotator pairs giving the same answer on an item,
-- with the number of items behind each rate. Chance-corrected kappa and its bootstrap CI: src/agreement.py.

CREATE OR REPLACE TABLE answer_pairs AS
SELECT a.task, a.item_id, a.work_date, a.annotator_id AS ann_a, b.annotator_id AS ann_b,
       a.answer = b.answer AS same
FROM answers a
JOIN answers b
  ON a.task = b.task AND a.item_id = b.item_id AND a.annotator_id < b.annotator_id;

-- output: agreement_raw_daily
SELECT task, work_date, COUNT(DISTINCT item_id) AS items, COUNT(*) AS pairs,
       AVG(CAST(same AS INT)) AS pct_agreement,
       strftime(work_date, '%a') AS weekday
FROM answer_pairs GROUP BY task, work_date ORDER BY task, work_date;

-- output: agreement_raw_annotator
-- How often each annotator agrees with the others (low values point to people to calibrate).
WITH x AS (
    SELECT task, ann_a AS annotator_id, same FROM answer_pairs
    UNION ALL SELECT task, ann_b, same FROM answer_pairs
)
SELECT task, annotator_id, COUNT(*) AS pairs, AVG(CAST(same AS INT)) AS pct_agreement,
       AVG(CAST(same AS INT)) - AVG(AVG(CAST(same AS INT))) OVER (PARTITION BY task) AS vs_task_mean
FROM x GROUP BY task, annotator_id ORDER BY task, annotator_id;
