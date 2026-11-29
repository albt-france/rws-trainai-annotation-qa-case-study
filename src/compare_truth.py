"""Detect the six planted events from the analysis outputs only, then (when the file exists locally) compare with
data/_hidden_truth.csv. The truth file is not published, so the published repo shows detections only.
Also writes data/output/headline.json: every number quoted in the report, the dashboard and the README.

    python src/compare_truth.py
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT, PUB = ROOT / "data" / "output", ROOT / "data" / "public"
TRUTH = ROOT / "data" / "_hidden_truth.csv"


def r(name):
    return pd.read_csv(OUT / f"{name}.csv")


def main():
    pb, drift, dup = r("position_bias"), r("counting_drift"), r("duplicates_found")
    simp, leak, acc = r("simpson_check"), r("leak_check"), r("gold_accuracy_annotator")
    daily, weekly, overall = r("agreement_daily"), r("agreement_weekly"), r("agreement_overall")

    bias = pb[pb.flagged]
    low = daily[daily.task == "pairwise"].sort_values("kappa").iloc[0]
    drifted = drift[drift.flagged]
    s = simp.set_index(["annotator_id", "difficulty"]).accuracy
    simpson = (s["A03", "all"] > s["A09", "all"]) and all(s["A03", d] < s["A09", d] for d in ["easy", "hard"])
    lk = leak.iloc[0]
    found = pd.DataFrame([
        {"event_id": 1, "event": "position bias", "detected": ";".join(bias.annotator_id),
         "evidence": "; ".join(f"{a}: {x:.0%} left (95% CI {lo:.0%}-{hi:.0%}, n={n})" for a, x, lo, hi, n in
                               zip(bias.annotator_id, bias.left_share, bias.ci_lo, bias.ci_hi, bias.n)),
         "decision": "escalated: recalibrate, re-check its pairs"},
        {"event_id": 2, "event": "false signal", "detected": str(low.work_date),
         "evidence": f"pairwise kappa {low.kappa:.2f} on {int(low['items'])} items, 95% CI {low.kappa_lo:.2f}-{low.kappa_hi:.2f} covers baseline {low.baseline:.2f}",
         "decision": "not escalated" if not low.escalate else "ESCALATED (wrong)"},
        {"event_id": 3, "event": "duplicates", "detected": f"{int(dup.duplicate_rows_removed.sum())} rows",
         "evidence": "; ".join(f"{t} {w}: {n}" for t, w, n in zip(dup.task, dup.week, dup.duplicate_rows_removed)) +
                     " (same instant written with +01:00 after the DST change)",
         "decision": "removed in staging, logged (DI-01)"},
        {"event_id": 4, "event": "guideline drift", "detected": ";".join(drifted.annotator_id),
         "evidence": "; ".join(f"{a}: mean error {e:+.2f} after v2" for a, e in zip(drifted.annotator_id, drifted.mean_error)),
         "decision": "escalated: re-brief on v2, recount their v2 items"},
        {"event_id": 5, "event": "Simpson's paradox", "detected": "A03 vs A09" if simpson else "no",
         "evidence": f"overall A03 {s['A03', 'all']:.0%} vs A09 {s['A09', 'all']:.0%}; easy {s['A03', 'easy']:.0%} vs {s['A09', 'easy']:.0%}; hard {s['A03', 'hard']:.0%} vs {s['A09', 'hard']:.0%}",
         "decision": "compare annotators within difficulty, not overall"},
        {"event_id": 6, "event": "information leak", "detected": lk.annotator_id,
         "evidence": f"{lk.annotator_id}: {lk.acc_hinted:.0%} on hinted gold (n={int(lk.n_hinted)}) vs {lk.acc_unhinted:.0%} elsewhere (n={int(lk.n_unhinted)})",
         "decision": "hinted items excluded from gold accuracy; remove qa_hint from the export"},
    ])
    if TRUTH.exists():
        truth = pd.read_csv(TRUTH)
        expect = {1: "A07", 2: "2026-10-14", 3: "120 rows", 4: "A02;A05;A10", 5: "A03 vs A09", 6: "A11"}
        found["matches_truth"] = [expect[i] == d and (i != 2 or dec == "not escalated")
                                  for i, d, dec in zip(found.event_id, found.detected, found.decision)]
        assert len(truth) == 6
        print(f"events matching the hidden truth: {int(found.matches_truth.sum())}/6")
    found.to_csv(OUT / "events_found.csv", index=False)

    board = pd.read_csv(PUB / "lever_board.csv")
    eu = pd.read_csv(PUB / "eurostat_ai_use.csv").pivot(index="year", columns="geo", values="pct_enterprises_using_ai")
    items = pd.read_csv(PUB / "aya_french_items.csv")
    vol = r("volume_summary")
    a11 = acc.set_index("annotator_id")
    ov = overall.set_index("task")
    h = {
        "collected": "29 Nov 2026",
        "board_postings": len(board), "board_trainai": int((board.team == "TrainAI").sum()),
        "families": board.family.value_counts().to_dict(),
        "years": {int(k): int(v) for k, v in board.created_year.value_counts().sort_index().items()},
        "french_postings": int(board.french.sum()),
        "posting_created": pd.read_csv(PUB / "lever_posting.csv").created_utc[0],
        "eu_ai": eu["EU27_2020"].to_dict(), "fr_ai": eu["FR"].to_dict(),
        "aya_items": len(items), "aya_original": int((items.annotation_type == "original-annotations").sum()),
        "aya_median_words": int(items.response_words.median()),
        "judgements": int(vol.judgements.sum()), "exported_rows": int(vol.judgements.sum() + dup.duplicate_rows_removed.sum()),
        "judgements_by_task": dict(zip(vol.task, vol.judgements.astype(int))),
        "duplicates": int(dup.duplicate_rows_removed.sum()),
        "a07_left": float(bias.left_share.iloc[0]), "a07_lo": float(bias.ci_lo.iloc[0]), "a07_hi": float(bias.ci_hi.iloc[0]), "a07_n": int(bias.n.iloc[0]),
        "fake_day": str(low.work_date), "fake_kappa": float(low.kappa), "fake_n": int(low["items"]),
        "fake_lo": float(low.kappa_lo), "fake_hi": float(low.kappa_hi), "pair_baseline": float(low.baseline),
        "drift_annotators": list(drifted.annotator_id), "drift_errors": [float(x) for x in drifted.mean_error],
        "counting_week_kappa": dict(zip(weekly[weekly.task == "counting"].period_start, weekly[weekly.task == "counting"].kappa.round(2))),
        "simpson": {f"{a}_{d}": float(s[a, d]) for a in ["A03", "A09"] for d in ["all", "easy", "hard"]},
        "a11_hinted": float(lk.acc_hinted), "a11_unhinted": float(lk.acc_unhinted),
        "a11_rank_clean": int(a11.loc["A11", "rank_clean"]), "a11_rank_with_hint": int(a11.loc["A11", "rank_if_hinted_kept"]),
        "kappa": {t: float(ov.loc[t, "kappa"]) for t in ov.index},
        "alpha": {t: float(ov.loc[t, "krippendorff_alpha"]) for t in ov.index},
        "escalated_days": int(daily.escalate.sum()), "escalated_weeks": int(weekly.escalate.sum()),
    }
    (OUT / "headline.json").write_text(json.dumps(h, indent=1), encoding="utf-8")
    print(found[["event_id", "event", "detected", "decision"]].to_string(index=False))


if __name__ == "__main__":
    main()
