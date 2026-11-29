"""Static charts for the PDF report (matplotlib -> site/img/*.png). Each chart carries its PUBLIC DATA / SIMULATED tag.

    python src/charts.py
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT, PUB, IMG = ROOT / "data" / "output", ROOT / "data" / "public", ROOT / "site" / "img"
IMG.mkdir(parents=True, exist_ok=True)
BLUE, ORANGE, GREEN, GREY, INK, LINE = "#2A78D6", "#EB6834", "#1BAF7A", "#A3A19A", "#2B2A27", "#E1E0D9"
plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 10, "axes.edgecolor": LINE,
                     "axes.labelcolor": INK, "xtick.color": "#52514E", "ytick.color": "#52514E",
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#EFEEE9",
                     "grid.linewidth": 0.8, "axes.axisbelow": True, "figure.dpi": 150, "savefig.dpi": 150})


def fig(w=7.0, h=3.3):
    return plt.subplots(figsize=(w, h))


def finish(f, ax, name, tag, title):
    ax.set_title(title, loc="left", fontsize=11.5, fontweight="bold", color=INK, pad=10)
    color = "#1C5CAB" if tag == "PUBLIC DATA" else "#9A3B12"
    f.text(0.995, 0.985, tag, ha="right", va="top", fontsize=8, fontweight="bold", color=color,
           bbox=dict(boxstyle="round,pad=0.3", fc="#E3EEFB" if tag == "PUBLIC DATA" else "#FBE9E0", ec="none"))
    f.tight_layout(rect=(0, 0, 1, 0.94))         # room above the title for the tag
    f.savefig(IMG / f"{name}.png", facecolor="white")
    plt.close(f)


def r(n, d=OUT):
    return pd.read_csv(d / f"{n}.csv")


def board():
    b = r("lever_board", PUB)
    t = b.groupby(["family", "created_year"]).size().unstack(fill_value=0)
    t = t.loc[t.sum(axis=1).sort_values().index]
    f, ax = fig(5.2, 5.0)
    left = 0
    for yr, col in zip([2024, 2025, 2026], ["#C9D9EE", "#7FA8DC", BLUE]):
        vals = t.get(yr, 0)
        ax.barh(t.index, vals, left=left, color=col, label=str(yr), height=0.65)
        left = left + vals
    for i, v in enumerate(t.sum(axis=1)):
        ax.text(v + 0.5, i, str(v), va="center", fontsize=9, color=INK)
    ax.set_xlabel("postings on the RWS Lever board, by creation year")
    ax.legend(frameon=False, fontsize=8, loc="lower right", title="created", title_fontsize=8)
    ax.grid(axis="y", visible=False)
    finish(f, ax, "p1_board", "PUBLIC DATA", f"All {len(b)} postings are TrainAI roles\n(Lever board, read 29 Nov 2026)")


def eurostat():
    e = r("eurostat_ai_use", PUB)
    f, ax = fig(5.2, 5.0)
    for g, col, lab in [("EU27_2020", GREY, "EU27"), ("FR", BLUE, "France")]:
        d = e[e.geo == g]
        ax.plot(d.year, d.pct_enterprises_using_ai, marker="o", color=col, lw=2.2, label=lab)
        for x, y in zip(d.year, d.pct_enterprises_using_ai):
            ax.annotate(f"{y:.2f}", (x, y), textcoords="offset points", xytext=(0, 7 if g == "EU27_2020" else -14),
                        ha="center", fontsize=8, color=col)
    ax.set_xticks([2021, 2023, 2024, 2025])
    ax.set_ylabel("% of enterprises (10+ employees)")
    ax.set_ylim(0, 25)
    ax.legend(frameon=False, fontsize=9, loc="upper left")
    ax.text(2022, 1.2, "no 2022 survey", ha="center", fontsize=7.5, color=GREY)
    finish(f, ax, "p1_eurostat", "PUBLIC DATA", "Enterprises using at least one AI technology (Eurostat)")


def gold_acc():
    a = r("gold_accuracy_annotator").sort_values("accuracy")
    f, ax = fig(5.2, 5.6)
    cols = [ORANGE if x in ("A11",) else BLUE for x in a.annotator_id]
    ax.hlines(a.annotator_id, a.ci_lo * 100, a.ci_hi * 100, color=LINE, lw=3)
    ax.scatter(a.accuracy * 100, a.annotator_id, color=cols, zorder=3, s=28)
    for _, x in a.iterrows():
        ax.text(x.ci_hi * 100 + 0.8, x.annotator_id, f"{x.accuracy:.0%}  n={x.n}", va="center", fontsize=7.5, color="#52514E")
    ax.set_xlim(55, 108)
    ax.set_xlabel("gold accuracy, hinted items excluded (95% Wilson CI)")
    ax.grid(axis="y", visible=False)
    finish(f, ax, "p2_gold", "SIMULATED", "Gold accuracy per annotator, all tasks")


def position():
    p = r("position_bias").sort_values("annotator_id", ascending=False)
    f, ax = fig(5.2, 5.6)
    cols = [ORANGE if fl else (GREY if abs(z) > 1.96 else BLUE) for fl, z in zip(p.flagged, p.z_vs_half)]
    ax.hlines(p.annotator_id, p.ci_lo * 100, p.ci_hi * 100, color=LINE, lw=3)
    ax.scatter(p.left_share * 100, p.annotator_id, color=cols, zorder=3, s=28)
    ax.axvline(50, color=INK, lw=1, ls="--")
    for _, x in p.iterrows():
        if x.flagged or abs(x.z_vs_half) > 1.96:
            ax.text(x.ci_hi * 100 + 1, x.annotator_id, f"{x.left_share:.0%} left, n={x.n}" + ("  flagged" if x.flagged else "  watch"),
                    va="center", fontsize=8, color=ORANGE if x.flagged else "#52514E")
    ax.set_xlim(35, 90)
    ax.set_xlabel("share of 'left' choices (95% CI); positions are random → 50%")
    ax.grid(axis="y", visible=False)
    finish(f, ax, "p2_position", "SIMULATED", "Position bias per annotator, pairwise task")


def daily_kappa():
    d = r("agreement_daily")
    d = d[d.task == "pairwise"].copy()
    d["work_date"] = pd.to_datetime(d.work_date)
    f, ax = fig(5.4, 5.6)
    ax.fill_between(d.work_date, d.kappa_lo, d.kappa_hi, color="#C9D9EE", alpha=0.7, lw=0, label="95% CI")
    ax.plot(d.work_date, d.kappa, color=BLUE, marker="o", ms=3.5, lw=1.6, label="daily kappa")
    base = d.baseline.iloc[0]
    ax.axhline(base, color=INK, lw=1, ls="--")
    ax.text(d.work_date.iloc[-1], base + 0.03, f"4-week baseline {base:.2f}", ha="right", fontsize=8)
    low = d.loc[d.kappa.idxmin()]
    ax.scatter([low.work_date], [low.kappa], color=ORANGE, zorder=4, s=40)
    ax.annotate(f"{low.work_date:%a %d %b}: {low.kappa:.2f}, n={int(low['items'])}\nsmall batch, not escalated",
                (low.work_date, low.kappa), xytext=(18, -32), textcoords="offset points", fontsize=8, color=ORANGE,
                arrowprops=dict(arrowstyle="-", color=ORANGE, lw=0.8))
    ax.set_ylim(-0.05, 1.05)
    ax.set_ylabel("pooled Cohen's kappa")
    ax.xaxis.set_major_locator(matplotlib.dates.WeekdayLocator(byweekday=0))
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("Mon %d %b"))
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    finish(f, ax, "p2_kappa", "SIMULATED", "Daily agreement, pairwise (about 32 items a day)")


def drift():
    d = r("counting_drift_daily")
    d["work_date"] = pd.to_datetime(d.work_date)
    f, ax = fig(5.2, 5.6)
    for g, col in [("others", BLUE), ("flagged after v2", ORANGE)]:
        x = d[d.grp == g]
        ax.plot(x.work_date, x.mean_error, color=col, marker="o", ms=3, lw=1.6,
                label="A02, A05, A10" if g != "others" else "the 9 others")
    ax.axvline(pd.Timestamp("2026-10-19"), color=INK, lw=1, ls="--")
    ax.text(pd.Timestamp("2026-10-19"), 1.55, " guideline v2", fontsize=8)
    ax.axhline(0, color=GREY, lw=0.8)
    ax.set_ylim(-0.6, 1.8)
    ax.set_ylabel("mean count error vs reference")
    ax.xaxis.set_major_locator(matplotlib.dates.WeekdayLocator(byweekday=0))
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("Mon %d %b"))
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    finish(f, ax, "p3_drift", "SIMULATED", "Counting error per day: three annotators kept rule v1")


def simpson():
    s = r("simpson_check")
    f, ax = fig(5.2, 5.6)
    cats = ["all", "easy", "hard"]
    for i, (a, col) in enumerate([("A03", BLUE), ("A09", ORANGE)]):
        x = s[s.annotator_id == a].set_index("difficulty").loc[cats]
        pos = [c + (i - 0.5) * 0.36 for c in range(3)]
        ax.bar(pos, x.accuracy * 100, width=0.34, color=col, label=a)
        for p_, v, n in zip(pos, x.accuracy, x.n):
            ax.text(p_, v * 100 + 1.2, f"{v:.0%}\nn={n}", ha="center", fontsize=7.5)
    ax.set_xticks(range(3), ["overall", "easy items", "hard items"])
    ax.set_ylim(0, 112)
    ax.set_ylabel("gold accuracy, %")
    ax.legend(frameon=False, fontsize=8, loc="upper right", ncol=2)
    ax.grid(axis="x", visible=False)
    finish(f, ax, "p3_simpson", "SIMULATED", "A03 leads overall, trails at each level")


def leak():
    lk = r("leak_check")
    a = lk[lk.annotator_id == "A11"].iloc[0]
    others = lk[lk.annotator_id != "A11"]
    f, ax = fig(5.2, 5.6)
    vals = [a.acc_hinted, a.acc_unhinted, (others.acc_hinted * others.n_hinted).sum() / others.n_hinted.sum(),
            (others.acc_unhinted * others.n_unhinted).sum() / others.n_unhinted.sum()]
    ns = [a.n_hinted, a.n_unhinted, others.n_hinted.sum(), others.n_unhinted.sum()]
    pos = [0, 0.8, 2.0, 2.8]
    ax.bar(pos, [v * 100 for v in vals], width=0.7, color=[ORANGE, "#F3B394", BLUE, "#9DBFEA"])
    for p_, v, n in zip(pos, vals, ns):
        ax.text(p_, v * 100 + 1.5, f"{v:.0%}\nn={int(n)}", ha="center", fontsize=7.5)
    ax.set_xticks(pos, ["A11\nhint shown", "A11\nno hint", "others\nhint shown", "others\nno hint"])
    ax.set_ylim(0, 115)
    ax.set_ylabel("gold accuracy, %")
    ax.grid(axis="x", visible=False)
    finish(f, ax, "p3_leak", "SIMULATED", "The qa_hint column leaks the answer")


def build_all():
    for fn in [board, eurostat, gold_acc, position, daily_kappa, drift, simpson, leak]:
        fn()
    return {p.stem: p for p in IMG.glob("p*.png")}


if __name__ == "__main__":
    print(len(build_all()), "charts written")
