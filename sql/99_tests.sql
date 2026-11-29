-- 99 Tests: every row must show 0 failures (src/run_sql.py stops otherwise).
-- output: test_results
SELECT 'unique key (task, item, annotator) after cleaning' AS test, COUNT(*) AS failures
FROM (SELECT task, item_id, annotator_id FROM answers GROUP BY ALL HAVING COUNT(*) > 1)
UNION ALL
SELECT 'no duplicate left in clean tables', COUNT(*) - COUNT(DISTINCT (task, item_id, annotator_id)) FROM answers
UNION ALL
SELECT 'duplicates removed = 120', abs((SELECT SUM(duplicate_rows_removed) FROM duplicates_found_v) - 120)
UNION ALL
SELECT 'every duplicate is an exact same-instant copy', COUNT(*) FROM dup_flags WHERE copies_same_key > 1 AND copy_no = 1
       AND copies_same_key <> (SELECT COUNT(*) FROM dup_flags d2 WHERE d2.task = dup_flags.task AND d2.item_id = dup_flags.item_id
                               AND d2.annotator_id = dup_flags.annotator_id AND d2.ts_utc = dup_flags.ts_utc)
UNION ALL
SELECT 'left + right = 100% for each annotator', COUNT(*) FROM position_bias_v WHERE abs(left_share + right_share - 1) > 1e-9
UNION ALL
SELECT 'n >= 30 behind every position-bias rate', COUNT(*) FROM position_bias_v WHERE n < 30
UNION ALL
SELECT 'n >= 30 behind every gold accuracy rate', COUNT(*) FROM gold_accuracy_annotator_v WHERE n < 30
UNION ALL
SELECT 'n >= 30 behind every Simpson cell', COUNT(*) FROM simpson_check_v WHERE n < 30
UNION ALL
SELECT 'n >= 30 behind every drift rate', COUNT(*) FROM counting_drift_v WHERE n < 30
UNION ALL
SELECT 'n >= 30 behind A11 leak rates', COUNT(*) FROM leak_check_v WHERE annotator_id = 'A11' AND (n_hinted < 30 OR n_unhinted < 30)
UNION ALL
SELECT 'every judgement has a guideline version matching its date', COUNT(*) FROM answers
       WHERE guideline_version <> CASE WHEN work_date >= DATE '2026-10-19' THEN 'v2' ELSE 'v1' END
UNION ALL
SELECT 'weekly hours within the 10 h cap', COUNT(*) FROM weekly_hours_v WHERE hours > 10
UNION ALL
SELECT 'gold items = 10% of items (142 of 1,422)', abs((SELECT COUNT(*) FROM gold) - 142) + abs((SELECT COUNT(*) FROM aya_french_items) - 1422)
UNION ALL
SELECT 'durations between 30 and 120 s', (SELECT COUNT(*) FROM stg_pairwise WHERE duration_s NOT BETWEEN 30 AND 120)
       + (SELECT COUNT(*) FROM stg_counting WHERE duration_s NOT BETWEEN 30 AND 120)
       + (SELECT COUNT(*) FROM stg_labels WHERE duration_s NOT BETWEEN 30 AND 120);
