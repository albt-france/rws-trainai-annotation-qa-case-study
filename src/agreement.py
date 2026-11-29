"""Inter-annotator agreement: pooled Cohen's kappa (scikit-learn), Krippendorff's alpha (coded here and tested),
bootstrap confidence intervals, Wilson intervals for proportions.

    python src/agreement.py          -> self-test, then daily agreement tables in data/output/

Pooled pairwise Cohen's kappa: on every item, each pair of annotators gives one (x, y) pair; both orders are kept
so the two "raters" share the same marginals, then sklearn.cohen_kappa_score is applied to the pooled pairs.
Confidence intervals: 1,000 bootstrap resamples of items (seed 42), 2.5th and 97.5th percentiles.
Escalation: a day (or week) is escalated only if it has >= 30 items AND the upper bound of its Bonferroni-adjusted
interval (alpha = 0.05 / number of days or weeks tested) is below the 4-week baseline of the task.
"""
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "output"
MIN_N = 30                       # smallest number of items for a daily rate to be acted on


# ------------------------------------------------------------------ statistics
def _pairs(groups):
    """groups: list of arrays (judgements of one item). Returns symmetric pooled pairs."""
    xs, ys = [], []
    for g in groups:
        for a, b in combinations(g, 2):
            xs += [a, b]
            ys += [b, a]
    return xs, ys


def pooled_kappa(groups) -> float:
    xs, ys = _pairs(groups)
    if not xs:
        return float("nan")
    if len(set(xs)) == 1:
        return 1.0
    return float(cohen_kappa_score(xs, ys))


def bootstrap_ci(groups, stat=pooled_kappa, reps=1000, seed=42, alpha=0.05):
    rng = np.random.default_rng(seed)
    n = len(groups)
    vals = [stat([groups[i] for i in rng.integers(0, n, n)]) for _ in range(reps)]
    return float(np.nanpercentile(vals, 50 * alpha)), float(np.nanpercentile(vals, 100 - 50 * alpha))


def krippendorff_alpha(data, level="nominal") -> float:
    """data: 2-D array, rows = coders, columns = units, np.nan = missing. level: nominal or interval."""
    data = np.asarray(data, dtype=float)
    units = [col[~np.isnan(col)] for col in data.T]
    units = [u for u in units if len(u) >= 2]                     # only pairable units count
    values = np.unique(np.concatenate(units))
    idx = {v: i for i, v in enumerate(values)}
    o = np.zeros((len(values), len(values)))                      # coincidence matrix
    for u in units:
        m = len(u)
        for i, j in combinations(range(m), 2):
            a, b = idx[u[i]], idx[u[j]]
            o[a, b] += 1 / (m - 1)
            o[b, a] += 1 / (m - 1)
    n_c = o.sum(axis=1)
    n = n_c.sum()
    if level == "nominal":
        delta = 1 - np.eye(len(values))
    elif level == "interval":
        delta = (values[:, None] - values[None, :]) ** 2
    else:
        raise ValueError(level)
    d_o = (o * delta).sum() / n
    d_e = (np.outer(n_c, n_c) * delta).sum() / (n * (n - 1))
    return float(1 - d_o / d_e) if d_e > 0 else 1.0


def wilson(k, n, z=1.96):
    if n == 0:
        return float("nan"), float("nan")
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return float(c - h), float(c + h)


def self_test():
    """Reference example from Krippendorff (2011), 'Computing Krippendorff's Alpha-Reliability':
    4 coders, 12 units, missing values; published alpha = 0.743 (nominal) and 0.849 (interval)."""
    nan = np.nan
    ex = [[1, 2, 3, 3, 2, 1, 4, 1, 2, nan, nan, nan],
          [1, 2, 3, 3, 2, 2, 4, 1, 2, 5, nan, 3],
          [nan, 3, 3, 3, 2, 3, 4, 2, 2, 5, 1, nan],
          [1, 2, 3, 3, 2, 4, 4, 1, 2, 5, 1, nan]]
    a_nom, a_int = krippendorff_alpha(ex, "nominal"), krippendorff_alpha(ex, "interval")
    assert abs(a_nom - 0.743) < 0.001, a_nom
    assert abs(a_int - 0.849) < 0.001, a_int
    assert krippendorff_alpha([[1, 2, 3], [1, 2, 3]]) == 1.0
    assert abs(pooled_kappa([["a", "a"], ["b", "b"], ["a", "b"]]) - pooled_kappa([["a", "a"], ["b", "b"], ["b", "a"]])) < 1e-12
    lo, hi = wilson(68, 100)
    assert lo < 0.68 < hi and lo > 0.5
    print(f"self-test ok: Krippendorff alpha nominal {a_nom:.3f}, interval {a_int:.3f} (published 0.743 / 0.849)")


# ------------------------------------------------------------------ daily agreement on the cleaned data
TASKS = {"pairwise": "chosen_slot", "counting": "count_entered", "labels": "label"}


def load_clean(task):
    df = pd.read_csv(OUT / f"clean_{task}.csv")
    df["week"] = (pd.to_datetime(df.work_date) - pd.to_datetime(df.work_date).dt.weekday * pd.Timedelta(days=1)).dt.strftime("%Y-%m-%d")
    return df


def groups_of(df, col):
    return [g[col].tolist() for _, g in df.groupby("item_id") if len(g) >= 2]


def daily_agreement():
    rows, overall = [], []
    for task, col in TASKS.items():
        df = load_clean(task)
        all_groups = groups_of(df, col)
        base = pooled_kappa(all_groups)
        b_lo, b_hi = bootstrap_ci(all_groups, reps=300)
        units = df.pivot_table(index="annotator_id", columns="item_id", values=col, aggfunc="first")
        if task == "pairwise":
            units = units.apply(lambda c: c.map({"first": 0, "second": 1}))
        elif task == "labels":
            codes = {l: i for i, l in enumerate(sorted(df[col].unique()))}
            units = units.apply(lambda c: c.map(codes))
        alpha = krippendorff_alpha(units.to_numpy(dtype=float), "interval" if task == "counting" else "nominal")
        overall.append({"task": task, "items": len(all_groups), "kappa": base, "kappa_lo": b_lo, "kappa_hi": b_hi,
                        "krippendorff_alpha": alpha, "alpha_level": "interval" if task == "counting" else "nominal"})
        for period, key in [("day", "work_date"), ("week", "week")]:
            n_tests = df[key].nunique()                  # Bonferroni: one test per day (or week) of the period
            for p, d in df.groupby(key):
                g = groups_of(d, col)
                k = pooled_kappa(g)
                lo, hi = bootstrap_ci(g)
                _, hi_adj = bootstrap_ci(g, reps=2000, alpha=0.05 / n_tests)
                escalate = (len(g) >= MIN_N) and (hi_adj < base)
                reason = ("escalate: significantly below baseline" if escalate else
                          "small batch, not escalated" if len(g) < MIN_N else "within normal range")
                rows.append({"task": task, "period": period, "period_start": p, "items": len(g), "kappa": k,
                             "kappa_lo": lo, "kappa_hi": hi, "kappa_hi_adjusted": hi_adj, "baseline": base,
                             "escalate": escalate, "decision": reason})
    allp = pd.DataFrame(rows)
    allp[allp.period == "week"].drop(columns="period").round(4).to_csv(OUT / "agreement_weekly.csv", index=False)
    daily = allp[allp.period == "day"].drop(columns="period").rename(columns={"period_start": "work_date"})
    daily.round(4).to_csv(OUT / "agreement_daily.csv", index=False)
    pd.DataFrame(overall).round(4).to_csv(OUT / "agreement_overall.csv", index=False)
    low = daily.loc[daily.kappa.idxmin()]
    print(f"daily agreement: {len(daily)} task-days, escalated {int(daily.escalate.sum())}; lowest "
          f"{low.task} {low.work_date} kappa {low.kappa:.2f} (n={low['items']}, CI {low.kappa_lo:.2f}-{low.kappa_hi:.2f}) -> {low.decision}")
    return daily


if __name__ == "__main__":
    self_test()
    daily_agreement()
