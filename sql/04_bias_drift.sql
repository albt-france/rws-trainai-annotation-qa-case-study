-- 04 Position bias (pairwise) and guideline drift (counting), SIMULATED.

-- Left/right share per annotator; positions are randomised, so ~50% left is expected.
-- 12 annotators are tested at once, so the flag uses a Bonferroni threshold (|z| > 2.87), not the 95% interval.
-- output: position_bias
WITH s AS (
    SELECT annotator_id, COUNT(*) AS n,
           COUNT(*) FILTER (WHERE choice = 'left')  AS n_left,
           COUNT(*) FILTER (WHERE choice = 'right') AS n_right
    FROM stg_pairwise GROUP BY annotator_id
)
SELECT annotator_id, n, n_left, n_right, n_left / n AS left_share, n_right / n AS right_share,
       wilson_lo(n_left, n) AS ci_lo, wilson_hi(n_left, n) AS ci_hi,
       (n_left / n - 0.5) / sqrt(0.25 / n) AS z_vs_half,
       abs((n_left / n - 0.5) / sqrt(0.25 / n)) > 2.87 AS flagged   -- Bonferroni: 0.05 / 12 annotators, two-sided
FROM s ORDER BY annotator_id;

-- Weekly left share per annotator, with the change from the previous week (window function).
-- output: position_bias_weekly
WITH w AS (
    SELECT annotator_id, 1 + (work_date - DATE '2026-10-05') // 7 AS week, COUNT(*) AS n,
           AVG(CAST(choice = 'left' AS INT)) AS left_share
    FROM stg_pairwise GROUP BY ALL
)
SELECT *, left_share - LAG(left_share) OVER (PARTITION BY annotator_id ORDER BY week) AS change_vs_prev_week
FROM w ORDER BY annotator_id, week;

-- Counting error vs the scripted reference count of the rule in force (v1 before 19 Oct, v2 after).
-- output: counting_drift
WITH e AS (
    SELECT annotator_id, guideline_version, count_entered - expected_count AS err FROM stg_counting
), s AS (
    SELECT annotator_id, guideline_version, COUNT(*) AS n, AVG(err) AS mean_error,
           AVG(CAST(err = 0 AS INT)) AS exact_share, AVG(CAST(err = 1 AS INT)) AS plus_one_share
    FROM e GROUP BY ALL
)
SELECT *, mean_error - LAG(mean_error) OVER (PARTITION BY annotator_id ORDER BY guideline_version) AS change_after_v2,
       guideline_version = 'v2' AND mean_error > 0.5 AS flagged
FROM s ORDER BY annotator_id, guideline_version;

-- Daily mean counting error of the team, flagged and unflagged annotators apart.
-- output: counting_drift_daily
WITH f AS (
    SELECT DISTINCT annotator_id FROM counting_drift_v WHERE flagged
)
SELECT work_date, CASE WHEN annotator_id IN (SELECT annotator_id FROM f) THEN 'flagged after v2' ELSE 'others' END AS grp,
       COUNT(*) AS n, AVG(count_entered - expected_count) AS mean_error
FROM stg_counting GROUP BY ALL ORDER BY work_date, grp;
