# Assumptions of the simulation (`src/simulate_annotation.py`, seed 42)

Everything below is **SIMULATED**. Annotators, batches, guidelines and exports are fictitious and are not RWS's.
Only the items are real: 1,422 French rows of the public Aya dataset (Apache-2.0), used through ids, lengths and
computed features. No Aya text is republished and the dataset's annotator-id column is dropped at ingestion.

| Topic | Assumption | Why |
|---|---|---|
| Team | 12 annotators `A01`-`A12`, native French, tenure 2-29 months (random) | No personal data; a size where per-person rates still need care |
| Period | 4 weeks, Mon 5 Oct - Sun 1 Nov 2026; 9 of the 12 annotators active on any day (about 5 days a week each) | Freelance work with free hours |
| Workload | 6,132 judgements after cleaning (pairwise 2,924, counting 1,604, labels 1,604); 2.6 h a week per annotator on average, 3.6 h at most | Stays under the 10 h a week of the posting; this queue would be one of several |
| Duration | pairwise 60-120 s, counting 30-90 s, labels 30-80 s | Reading two short outputs takes longer than counting |
| Items | Pairwise 880 items, counting 440, labels 440; every item judged by 3 annotators on the same day | Enough overlap to measure agreement |
| Gold | 142 items (10%), each shown to 5 annotators in each task; difficulty easy (truncation, off-topic, step order) or hard (changed fact, register, anglicism) | Honeypots are usually reused; gives n ≥ 30 per displayed rate |
| Model outputs | 1-3 per item, described by a rule-based degradation of the human reference: truncation, register shift, changed fact, anglicism, step order, off-topic. Only ids, type and sentence counts are stored; no text is written | No AI model is called; outputs stay checkable |
| Skill | Probability of a correct answer: easy 0.95-0.99, hard 0.89-0.94 (A03, A09, A11 lower by design); pairwise error rate = 45% of the labelling error rate | Comparing a clean and a degraded output is easier than labelling |
| Counting rule | v1 counts the opening line, v2 (from 19 Oct) does not; the reference count follows the rule in force | A typical guideline change |
| Exports | Local time with offset; Paris switches from +02:00 to +01:00 on 25 Oct 2026 | Source of the duplicate issue |
| Escalation | Daily or weekly agreement escalated only if n ≥ 30 and the Bonferroni-adjusted upper bound is below the 4-week baseline; position bias flagged if \|z\| > 2.87 | 28 days and 12 people are tested at once: fewer false alarms |

## Planted events (checked by `src/compare_truth.py`)

1. Position bias (one annotator chooses left about 68% of the time).
2. A false signal: one small daily batch with low agreement that must **not** be escalated.
3. Duplicated rows in the week-3 export.
4. Drift after the guideline change (three annotators keep the old counting rule).
5. Simpson's paradox between two annotators' gold accuracy.
6. An information leak through an export column.

The answer key (`data/_hidden_truth.csv`) is kept out of the repository; the detections in
`data/output/events_found.csv` are computed from the analysis outputs only.
