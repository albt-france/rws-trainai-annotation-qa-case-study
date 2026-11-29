-- 02 Gold accuracy (SIMULATED). Gold = 10% of items with a reference answer for each task.
-- Leak: the export column qa_hint holds the gold answer for part of the gold items, so accuracy is computed
-- WITHOUT those items (hinted = true); the hinted/unhinted gap per annotator is kept as a check.

CREATE OR REPLACE TABLE gold_judgements AS
SELECT 'pairwise' AS task, p.item_id, p.annotator_id, p.work_date, g.difficulty,
       coalesce(CAST(p.qa_hint AS VARCHAR), '') <> '' AS hinted,
       p.chosen_output = g.better_output AS correct
FROM stg_pairwise p JOIN gold g USING (item_id)
UNION ALL
SELECT 'counting', c.item_id, c.annotator_id, c.work_date, g.difficulty,
       coalesce(CAST(c.qa_hint AS VARCHAR), '') <> '',
       c.count_entered = CASE WHEN c.guideline_version = 'v1' THEN g.gold_count_v1 ELSE g.gold_count_v2 END
FROM stg_counting c JOIN gold g USING (item_id)
UNION ALL
SELECT 'labels', l.item_id, l.annotator_id, l.work_date, g.difficulty,
       coalesce(CAST(l.qa_hint AS VARCHAR), '') <> '',
       l.label = g.gold_label
FROM stg_labels l JOIN gold g USING (item_id);

-- output: gold_accuracy_annotator
WITH a AS (
    SELECT annotator_id,
           COUNT(*) FILTER (WHERE NOT hinted)                AS n,
           COUNT(*) FILTER (WHERE NOT hinted AND correct)    AS k,
           COUNT(*)                                          AS n_with_hinted,
           COUNT(*) FILTER (WHERE correct)                   AS k_with_hinted
    FROM gold_judgements GROUP BY annotator_id
)
SELECT annotator_id, n, k, k / n AS accuracy, wilson_lo(k, n) AS ci_lo, wilson_hi(k, n) AS ci_hi,
       k_with_hinted / n_with_hinted AS accuracy_if_hinted_kept,
       RANK() OVER (ORDER BY k / n DESC) AS rank_clean,
       RANK() OVER (ORDER BY k_with_hinted / n_with_hinted DESC) AS rank_if_hinted_kept
FROM a ORDER BY annotator_id;

-- output: gold_accuracy_difficulty
SELECT annotator_id, difficulty, COUNT(*) AS n, COUNT(*) FILTER (WHERE correct) AS k,
       COUNT(*) FILTER (WHERE correct) / COUNT(*) AS accuracy,
       COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY annotator_id) AS share_of_gold
FROM gold_judgements WHERE NOT hinted
GROUP BY annotator_id, difficulty ORDER BY annotator_id, difficulty;

-- Simpson check: overall vs within each difficulty, for the two annotators compared in reviews.
-- output: simpson_check
WITH o AS (
    SELECT annotator_id, 'all' AS difficulty, COUNT(*) AS n, AVG(CAST(correct AS INT)) AS accuracy
    FROM gold_judgements WHERE NOT hinted AND annotator_id IN ('A03', 'A09') GROUP BY annotator_id
), d AS (
    SELECT annotator_id, difficulty, COUNT(*) AS n, AVG(CAST(correct AS INT)) AS accuracy
    FROM gold_judgements WHERE NOT hinted AND annotator_id IN ('A03', 'A09') GROUP BY ALL
)
SELECT * FROM o UNION ALL SELECT * FROM d ORDER BY difficulty, annotator_id;

-- output: leak_check
WITH s AS (
    SELECT annotator_id, hinted, COUNT(*) AS n, AVG(CAST(correct AS INT)) AS accuracy
    FROM gold_judgements GROUP BY ALL
)
SELECT h.annotator_id, h.n AS n_hinted, h.accuracy AS acc_hinted, u.n AS n_unhinted, u.accuracy AS acc_unhinted,
       h.accuracy - u.accuracy AS gap
FROM s h JOIN s u ON h.annotator_id = u.annotator_id AND h.hinted AND NOT u.hinted
ORDER BY gap DESC;

-- output: gold_accuracy_task
SELECT task, COUNT(*) AS n, AVG(CAST(correct AS INT)) AS accuracy
FROM gold_judgements WHERE NOT hinted GROUP BY task ORDER BY task;

-- Daily gold accuracy of the whole team, with a 7-day rolling mean (window function).
-- output: gold_accuracy_daily
WITH d AS (
    SELECT work_date, COUNT(*) AS n, AVG(CAST(correct AS INT)) AS accuracy
    FROM gold_judgements WHERE NOT hinted GROUP BY work_date
)
SELECT *, SUM(accuracy * n) OVER w / SUM(n) OVER w AS rolling_7d_accuracy
FROM d WINDOW w AS (ORDER BY work_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)
ORDER BY work_date;
