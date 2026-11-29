"""Simulate 4 weeks of French annotation work by 12 fictitious annotators (A01-A12) on the 1,422 real French items
of the public Aya dataset (seed 42). SIMULATED: no annotator, batch or guideline here is RWS's.

Model outputs are described, not written: each item gets 1 to 3 outputs derived from its human reference by a
rule-based degradation (truncation, register shift, changed fact, anglicism, step order, off-topic). Only ids,
degradation types and computed counts are stored; no text is generated or published.

Tasks (each item judged by 3 annotators on the same day, gold items by 5):
  pairwise.csv  which of two outputs is better (left/right position randomised per judgement)
  counting.csv  count the sentences of an output (reference count from the counting rule in force)
  labels.csv    one quality label out of 5
Six hidden events are planted (list in data/_hidden_truth.csv, not published).

    python src/simulate_annotation.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from agreement import bootstrap_ci, pooled_kappa  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PUB, SIM = ROOT / "data" / "public", ROOT / "data" / "sim"
SIM.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(42)

START, V2_START = pd.Timestamp("2026-10-05"), pd.Timestamp("2026-10-19")
FAKE_DAY = pd.Timestamp("2026-10-14")          # Wednesday of week 2
DST_END = pd.Timestamp("2026-10-25 03:00")      # Paris: +02:00 before, +01:00 after
DAYS = pd.date_range(START, periods=28)
ANN = [f"A{i:02d}" for i in range(1, 13)]
DRIFT = ["A02", "A05", "A10"]                   # keep the v1 counting rule after v2
BIAS_ANN, BIAS_W = "A07", 0.36                  # 0.36 + 0.64 * 0.5 = 68% left
LABELS = ["fluent", "minor issues", "factual error", "wrong register", "off-topic"]
TRUE_LABEL = {"none": "fluent", "truncation": "minor issues", "step_order": "minor issues", "anglicism": "minor issues",
              "fact_changed": "factual error", "register": "wrong register", "off_topic": "off-topic"}
CONFUSE = {"fluent": ["minor issues"], "minor issues": ["fluent", "factual error", "wrong register"],
           "factual error": ["minor issues"], "wrong register": ["minor issues", "fluent"],
           "off-topic": ["factual error"]}
EASY = {"truncation", "off_topic", "step_order"}
N_PAIRWISE, N_COUNTING, N_LABELS, N_GOLD, FAKE_N = 880, 440, 440, 142, 14
PAIR_EASE = 0.45                                # pairwise error rate = 45% of the labelling error rate
GOLD_RATERS = 5                                 # gold (honeypot) items are shown to more annotators

# --------------------------------------------------------------- annotators (fictitious, no personal data)
skill = {a: {"easy": rng.uniform(0.95, 0.99), "hard": rng.uniform(0.89, 0.94)} for a in ANN}
skill["A03"] = {"easy": 0.90, "hard": 0.55}     # Simpson: worse than A09 at each level ...
skill["A09"] = {"easy": 0.95, "hard": 0.62}     # ... but A03 gets mostly easy gold items
skill["A11"] = {"easy": 0.84, "hard": 0.65}     # ~71% when the hint is not visible
annotators = pd.DataFrame({"annotator_id": ANN, "tenure_months": rng.integers(2, 30, 12),
                           "native_language": "French", "weekly_hours_cap": 10})

# --------------------------------------------------------------- items and outputs
items = pd.read_csv(PUB / "aya_french_items.csv")
ids = items.item_id.to_numpy()
sent = dict(zip(items.item_id, items.response_sentences.clip(1, 40)))
chars = dict(zip(items.item_id, items.response_chars))
countable = items.loc[items.response_sentences <= 10, "item_id"].to_numpy()
gold_ids = rng.choice(countable, N_GOLD, replace=False)
pool = np.setdiff1d(ids, gold_ids)
pair_ids = np.concatenate([gold_ids, rng.choice(pool, N_PAIRWISE - N_GOLD, replace=False)])
count_ids = np.concatenate([gold_ids, rng.choice(np.setdiff1d(countable, gold_ids), N_COUNTING - N_GOLD, replace=False)])
label_ids = np.concatenate([gold_ids, rng.choice(pool, N_LABELS - N_GOLD, replace=False)])
DEG = ["truncation", "register", "fact_changed", "anglicism", "step_order", "off_topic"]
DEG_P = [0.2, 0.2, 0.2, 0.2, 0.1, 0.1]

out_rows, pair_of = [], {}
pair_set = set(pair_ids)
for it in ids:
    n_out = (3 if rng.random() < 0.4 else 2) if it in pair_set else 1
    kinds = ["none"] + list(rng.choice(DEG, n_out - 1, replace=False, p=DEG_P)) if n_out > 1 else \
        [rng.choice(["none"] + DEG, p=[0.3] + [p * 0.7 for p in DEG_P])]
    nums = rng.permutation(n_out) + 1                   # numbering does not reveal the clean output
    for k, num in zip(kinds, nums):
        s = sent[it]
        if k == "truncation":
            s = int(np.ceil(s / 2))
        elif k == "off_topic":
            s = sent[rng.choice(ids)]
        c = chars[it] // 2 if k == "truncation" else chars[it]
        out_rows.append({"output_id": f"{it}-o{num}", "item_id": it, "degradation": k, "sentences": min(int(s), 10),
                         "chars": int(c)})
outputs = pd.DataFrame(out_rows).sort_values("output_id").reset_index(drop=True)
odeg = dict(zip(outputs.output_id, outputs.degradation))
osent = dict(zip(outputs.output_id, outputs.sentences))
by_item = outputs.groupby("item_id").output_id.apply(list).to_dict()
for it in pair_ids:                                     # pair = clean output vs first degraded one
    outs = by_item[it]
    clean = next(o for o in outs if odeg[o] == "none")
    worse = next(o for o in outs if odeg[o] != "none")
    pair_of[it] = (clean, worse) if rng.random() < 0.5 else (worse, clean)   # listing order random
label_out = {it: rng.choice(by_item[it]) for it in label_ids}
count_out = {it: rng.choice(by_item[it]) for it in count_ids}


def difficulty(it):
    degr = [odeg[o] for o in by_item[it] if odeg[o] != "none"]
    return "easy" if (not degr or degr[0] in EASY) else "hard"


gold = pd.DataFrame({"item_id": gold_ids})
gold["difficulty"] = gold.item_id.map(difficulty)
gold["better_output"] = gold.item_id.map(lambda i: next(o for o in pair_of[i] if odeg[o] == "none"))
gold["count_output"] = gold.item_id.map(count_out)
gold["gold_count_v1"] = gold.count_output.map(osent) + 1        # v1: the opening line counts as a sentence
gold["gold_count_v2"] = gold.count_output.map(osent)            # v2: the opening line is not counted
gold["label_output"] = gold.item_id.map(label_out)
gold["gold_label"] = gold.label_output.map(lambda o: TRUE_LABEL[odeg[o]])
hinted = set(rng.choice(gold_ids, int(0.3 * N_GOLD), replace=False))     # qa_hint filled for these items
gdiff = dict(zip(gold.item_id, gold.difficulty))
gold_set = set(gold_ids)

guidelines = pd.DataFrame([
    {"version": "v1", "valid_from": "2026-10-05", "valid_to": "2026-10-18",
     "counting_rule": "Count every sentence of the output, including its opening line."},
    {"version": "v2", "valid_from": "2026-10-19", "valid_to": "2026-11-01",
     "counting_rule": "Count every sentence of the output except its opening line (e.g. 'Voici ...:')."}])

# --------------------------------------------------------------- assignment: day, 3 annotators per item
active = {d: set(rng.choice(ANN, 9, replace=False)) for d in DAYS}


def spread(task_ids, fake=False):
    """Give each item a work day; on FAKE_DAY the pairwise batch is only FAKE_N items."""
    task_ids = rng.permutation(task_ids)
    if not fake:
        return dict(zip(task_ids, rng.choice(DAYS, len(task_ids))))
    days = {it: FAKE_DAY for it in task_ids[:FAKE_N]}
    others = [d for d in DAYS if d != FAKE_DAY]
    days.update(zip(task_ids[FAKE_N:], np.array(others)[np.arange(len(task_ids) - FAKE_N) % len(others)]))
    return days


def raters(it, day):
    cand = sorted(active[day])
    w = np.ones(len(cand))
    if it in gold_set:                                  # A03 mostly easy gold items, A09 mostly hard ones
        easy = gdiff[it] == "easy"
        for i, a in enumerate(cand):
            if a == "A03":
                w[i] = 3 if easy else 0.5
            elif a == "A09":
                w[i] = 1 if easy else 2
    return list(rng.choice(cand, GOLD_RATERS if it in gold_set else 3, replace=False, p=w / w.sum()))


def frame(task, task_ids, fake=False):
    days = spread(task_ids, fake)
    rows = [{"task": task, "item_id": it, "work_date": d, "annotator_id": a}
            for it, d in days.items() for a in raters(it, d)]
    df = pd.DataFrame(rows)
    df["gold"] = df.item_id.isin(gold_set)
    df["hinted"] = df.item_id.isin(hinted)
    df["difficulty"] = np.where(df.gold, df.item_id.map(gdiff), df.item_id.map(difficulty))
    return df


J = pd.concat([frame("pairwise", pair_ids, fake=True), frame("counting", count_ids), frame("labels", label_ids)],
              ignore_index=True)

# --------------------------------------------------------------- correctness (skill), gold rows stratified
J["p"] = [skill[a][d] for a, d in zip(J.annotator_id, J.difficulty)]
J.loc[J.task == "pairwise", "p"] = 1 - (1 - J.p) * PAIR_EASE              # clean vs degraded: easier than labelling
J.loc[(J.annotator_id == "A11") & J.hinted, "p"] = 1.0                    # leak: A11 reads the hint
J["skill_ok"] = rng.random(len(J)) < J.p
for _, g in J[J.gold].groupby(["task", "annotator_id", "difficulty", "hinted"]):   # exact designed rates
    k = int(round(g.p.iloc[0] * len(g)))
    J.loc[g.index, "skill_ok"] = rng.permutation([True] * k + [False] * (len(g) - k))


def answer_pairwise(df, r):
    df = df.copy()
    left_first = r.random(len(df)) < 0.5            # True: first listed output shown on the left
    first = df.item_id.map(lambda i: pair_of[i][0])
    second = df.item_id.map(lambda i: pair_of[i][1])
    better = df.item_id.map(lambda i: next(o for o in pair_of[i] if odeg[o] == "none"))
    worse = np.where(first == better, second, first)
    chosen = np.where(df.skill_ok, better, worse)
    df["output_left"] = np.where(left_first, first, second)
    df["output_right"] = np.where(left_first, second, first)
    bias = (df.annotator_id == BIAS_ANN) & (r.random(len(df)) < BIAS_W)
    chosen = np.where(bias, df.output_left, chosen)
    df["choice"] = np.where(chosen == df.output_left, "left", "right")
    df["chosen_output"] = chosen
    df["chosen_slot"] = np.where(chosen == first, "first", "second")
    ok = chosen == better
    df["confidence"] = np.where(ok, r.integers(3, 6, len(df)), r.integers(2, 5, len(df)))
    df["duration_s"] = r.integers(60, 121, len(df))
    return df


def kappa_day(df):
    return [g.chosen_slot.tolist() for _, g in df.groupby("item_id")]


P = answer_pairwise(J[J.task == "pairwise"], rng)
# Event 2 (false signal): the 14-item Wednesday batch, drawn from the same process, happens to score ~0.41.
base = pooled_kappa(kappa_day(P))
fake_idx = P.index[P.work_date == FAKE_DAY]
for k in range(2000):
    r = np.random.default_rng(1000 + k)
    trial = P.loc[fake_idx].copy()
    trial["skill_ok"] = r.random(len(trial)) < trial.p
    trial = answer_pairwise(trial, r)
    kap = pooled_kappa(kappa_day(trial))
    if 0.39 <= kap <= 0.43 and bootstrap_ci(kappa_day(trial), reps=300)[1] >= base:
        P.loc[fake_idx] = trial
        J.loc[fake_idx, "skill_ok"] = trial.skill_ok
        break

C = J[J.task == "counting"].copy()
C["output_id"] = C.item_id.map(count_out)
v1 = C.output_id.map(osent) + 1
v2 = C.output_id.map(osent)
after = C.work_date >= V2_START
C["guideline_version"] = np.where(after, "v2", "v1")
C["expected_count"] = np.where(after, v2, v1)                      # scripted reference, rule in force
uses_v1 = ~after | C.annotator_id.isin(DRIFT)                       # event 4: drift after v2
by_rule = np.where(uses_v1, v1, v2)
miss = rng.choice([-1, 1, 1, 2], len(C))
C["count_entered"] = np.where(C.skill_ok, by_rule, np.maximum(by_rule + miss, 0))
C["duration_s"] = rng.integers(30, 91, len(C))

L = J[J.task == "labels"].copy()
L["output_id"] = L.item_id.map(label_out)
true_l = L.output_id.map(lambda o: TRUE_LABEL[odeg[o]])
L["label"] = [t if ok else rng.choice(CONFUSE[t]) for t, ok in zip(true_l, L.skill_ok)]
L["duration_s"] = rng.integers(30, 81, len(L))


# --------------------------------------------------------------- export format (local time, qa_hint, duplicates)
def stamp(df):
    sec = rng.integers(8 * 3600, 22 * 3600, len(df))
    local = pd.to_datetime(df.work_date) + pd.to_timedelta(sec, unit="s")
    off = np.where(local < DST_END, "+02:00", "+01:00")
    return local, off


def export(df, cols, hint):
    df = df.copy()
    local, off = stamp(df)
    df["ts_local"] = local.dt.strftime("%Y-%m-%dT%H:%M:%S").to_numpy() + off
    df["guideline_version"] = np.where(df.work_date >= V2_START, "v2", "v1")
    df["qa_hint"] = np.where(df.hinted, hint(df), "")
    df = df.sort_values("ts_local").reset_index(drop=True)
    return df[["item_id", "annotator_id"] + cols + ["duration_s", "ts_local", "guideline_version", "qa_hint"]]


better_of = dict(zip(gold.item_id, gold.better_output))
pw = export(P, ["output_left", "output_right", "choice", "chosen_output", "chosen_slot", "confidence"],
            lambda d: d.item_id.map(better_of))
ct = export(C, ["output_id", "expected_count", "count_entered"], lambda d: d.expected_count.astype(str))
lb = export(L, ["output_id", "label"], lambda d: d.item_id.map(dict(zip(gold.item_id, gold.gold_label))))


def add_duplicates(df, n):
    """Event 3: the week-3 re-export after the DST change wrote some rows a second time, same instant, +01:00."""
    wk3 = df.index[(df.ts_local >= "2026-10-19") & (df.ts_local < "2026-10-25")]
    dup = df.loc[rng.choice(wk3, n, replace=False)].copy()
    t = pd.to_datetime(dup.ts_local.str[:19]) - pd.Timedelta(hours=1)
    dup["ts_local"] = t.dt.strftime("%Y-%m-%dT%H:%M:%S") + "+01:00"
    df = pd.concat([df, dup]).sort_values("ts_local", kind="stable").reset_index(drop=True)
    df.insert(0, "row_id", np.arange(1, len(df) + 1))
    return df


pw, ct, lb = add_duplicates(pw, 60), add_duplicates(ct, 30), add_duplicates(lb, 30)

for name, df in {"annotators": annotators, "outputs": outputs, "gold": gold, "guidelines_versions": guidelines,
                 "pairwise": pw, "counting": ct, "labels": lb}.items():
    df.to_csv(SIM / f"{name}.csv", index=False)

truth = pd.DataFrame([
    {"event_id": 1, "event": "position bias", "who": BIAS_ANN, "planted": "chooses left in ~68% of pairs (expected ~50%)"},
    {"event_id": 2, "event": "false signal", "who": "all", "planted": f"{FAKE_DAY.date()} pairwise batch of {FAKE_N} items, kappa ~0.41, CI covers baseline; do NOT escalate"},
    {"event_id": 3, "event": "duplicates", "who": "export", "planted": "120 week-3 rows exported twice after DST change (+01:00 instead of +02:00)"},
    {"event_id": 4, "event": "guideline drift", "who": ";".join(DRIFT), "planted": "keep v1 counting rule after v2 (+1 systematic)"},
    {"event_id": 5, "event": "Simpson's paradox", "who": "A03;A09", "planted": "A03 better overall on gold, worse at each difficulty"},
    {"event_id": 6, "event": "information leak", "who": "A11", "planted": "qa_hint holds the gold answer; A11 100% on hinted items, ~74% elsewhere"},
])
truth.to_csv(ROOT / "data" / "_hidden_truth.csv", index=False)

n = len(pw) + len(ct) + len(lb)
print(f"simulated: {n} exported rows (pairwise {len(pw)}, counting {len(ct)}, labels {len(lb)}), gold items {N_GOLD}, "
      f"fake-day kappa {pooled_kappa(kappa_day(P[P.work_date == FAKE_DAY])):.2f} vs baseline {base:.2f}")
