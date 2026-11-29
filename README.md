# RWS TrainAI: what a French AI data specialist should check before a judgement counts

**[Read the report (PDF)](https://albt-france.github.io/rws-trainai-annotation-qa-case-study/report/rws_annotation_qa_case_study.pdf) · [Open the interactive dashboard](https://albt-france.github.io/rws-trainai-annotation-qa-case-study/dashboard/)**

<sub>If the site is down: [site/report/rws_annotation_qa_case_study.pdf](site/report/rws_annotation_qa_case_study.pdf) · [site/dashboard/index.html](site/dashboard/index.html)</sub>

An independent case study for the RWS TrainAI **AI Data Specialist - French** posting (freelance, remote in France).
**Question:** on French pairwise, counting and labelling tasks, which quality checks (gold questions, inter-annotator
agreement, position bias, drift after a guideline change) separate a good batch from a misleading one?

- **Real part (PUBLIC DATA):** RWS TrainAI facts as stated by RWS, the RWS Lever job board (145 postings), Eurostat AI
  adoption, and 1,422 French items of the public Aya dataset (used through ids and computed features only).
- **Simulated part (SIMULATED):** 12 fictitious annotators (`A01`-`A12`) judge those items for 4 weeks in three tasks:
  6,132 judgements after cleaning. Six issues were planted and then searched for.

## Key results

1. **Clean the export before any rate.** 120 rows came back twice in the week-3 export: same item, same person, same
   instant, stamped `+01:00` instead of `+02:00` after the clock change. Converted to UTC and removed.
2. **Hide the answer, then rank people within difficulty.** A `qa_hint` column leaked the gold answer: A11 scores 100%
   with it and 74% without, and drops from rank 7 to 12 of 12 once those items are excluded. A03 beats A09 overall
   (80% vs 75%) only because A03 got easier gold items; A09 is better on easy and on hard items (Simpson's paradox).
3. **Check position and drift per person.** A07 picks the left answer 68% of the time (95% CI 62-74%, n=247; positions
   are random). After guideline v2, A02, A05 and A10 kept the old counting rule (mean error +1.0 to +1.1); weekly
   counting kappa fell from 0.78 to 0.37 and was escalated.
4. **Do not escalate a small batch.** Wednesday 14 Oct has the lowest pairwise kappa (0.43), but on 14 items its 95%
   interval (0.06-0.80) covers the 0.76 baseline. Logged, not escalated: 0 of 28 days escalated.

**Worked annotation sample:** 20 constructed French items (8 pairwise, 6 counting, 6 labels) judged with the sample
guidelines, each with its answer and a one-line reason: [docs/annotation_sample.md](docs/annotation_sample.md)
(also in the dashboard, tab "Annotation sample").

![Dashboard, tab "RWS & the job"](site/img/dashboard.png)

## The job, in brief (PUBLIC DATA, read 29 Nov 2026)

- Posting on the official ATS: [jobs.lever.co/rws](https://jobs.lever.co/rws/b1053c62-4efb-400b-b012-8e8113358b03),
  created 20 Nov 2025; freelance, part-time, 10+ hours a week, flexible hours, USD 16.50 an hour ("rates vary per country").
- Tasks: data collection, evaluation and annotation; pairwise comparisons; counting tasks; labelling and tagging
  objects. Profile: native-level French, English B2-C2.
- As stated by RWS: a TrainAI community of 100,000+ AI data specialists
  ([TrainAI page](https://www.rws.com/artificial-intelligence/train-ai-data-services/)) and a linguistic network of
  43,000+ people in 197 countries ([About page](https://www.rws.com/about/)).
- The Lever board lists 145 postings, all in the TrainAI team; 126 were created in 2026.

## Methods

- **Collection** (`src/collect_public.py`): official APIs only, at most 1 request a second, neutral User-Agent, no
  login, no workaround; raw responses cached locally and not published. The Aya annotator-id column is dropped at
  ingestion and no Aya text is republished.
- **Simulation** (`src/simulate_annotation.py`, seed 42): model outputs are described by rule-based degradations of the
  human reference (truncation, register, changed fact, anglicism, step order, off-topic); no AI model is called.
  Assumptions: [docs/assumptions.md](docs/assumptions.md).
- **SQL** (`sql/`, DuckDB, CTEs and window functions): staging to UTC and deduplication, gold accuracy, agreement,
  position bias, drift; `sql/99_tests.sql` holds 14 tests that must all pass.
- **Statistics** (`src/agreement.py`): pooled pairwise Cohen's kappa (scikit-learn) with bootstrap intervals;
  Krippendorff's alpha coded by hand and tested on the published reference example (0.743 nominal, 0.849 interval);
  Wilson intervals; flags corrected for multiple tests (Bonferroni over 12 annotators or 28 days); no rate acted on
  below n = 30.
- **Checks** (`src/compare_truth.py`): the six events are detected from the outputs only; the answer key is kept private.
- **Business documents:** [annotation guidelines](docs/annotation_guidelines.md) for the three tasks (constructed
  examples), [worked annotation sample](docs/annotation_sample.md), [QA checklist](docs/qa_checklist.md),
  [data issues log](docs/data_issues_log.md).
- AI-assisted workflow: I used Claude, mainly to write scripts faster. I drove the project: I defined the questions, chose and validated the data sources, made the analytical decisions and checked every result.

## How to re-run

```
pip install -r requirements.txt
python run_all.py
```

`run_all.py` runs, in order: `src/annotation_sample.py` → `src/simulate_annotation.py` → `src/run_sql.py` (SQL + tests) → `src/agreement.py` →
`src/compare_truth.py` → `src/build_notebook.py` → `src/build_report.py` (needs Edge or Chrome) → `src/build_dashboard.py`.
To call the public APIs again first: `python run_all.py --collect` (the Lever board changes every day).
The notebook is [notebooks/rws_annotation_qa.ipynb](notebooks/rws_annotation_qa.ipynb). The dashboard loads Plotly
from its official CDN.

## Sources and licences

| Source | Use | Licence / terms | Read |
|---|---|---|---|
| RWS: [TrainAI page](https://www.rws.com/artificial-intelligence/train-ai-data-services/), [About page](https://www.rws.com/about/) | 3 figures, quoted as stated by RWS | quoted with link | 29 Nov 2026 (browser) |
| Lever postings API, [jobs.lever.co/rws](https://jobs.lever.co/rws) | the posting and the board | public job data; no names stored | 29 Nov 2026 |
| Aya dataset, `CohereLabs/aya_dataset` (Hugging Face) | 1,422 French items: ids, lengths, features | Apache-2.0 | 29 Nov 2026 |
| Eurostat `isoc_eb_ai` | enterprises using AI, France and EU27 | free reuse with source | 29 Nov 2026 |

## Limits

- Annotators, batches, guidelines and exports are simulated; they are not RWS's, and TrainAI's internal QA practices
  are not public. The checks are generic.
- The Aya items are crowd-written public data, not RWS data. RWS's end clients are not named.
- The Lever board is a 29 Nov 2026 snapshot. Eurostat has no 2022 survey; no cause is claimed for the trend.
- Thresholds (n = 30, Bonferroni) are choices; a real project would set its own.

## Repository

```
data/public/   public snapshots (no names, no Aya texts)    data/sim/     simulated exports
data/output/   SQL and Python results                       sql/          DuckDB queries and tests
src/           collection, simulation, statistics, builds   notebooks/    one executed notebook
docs/          guidelines, QA checklist, issues log, assumptions
site/          GitHub Pages: report PDF, dashboard, home page
```

---
Independent case study based on public data · not affiliated with or endorsed by RWS
