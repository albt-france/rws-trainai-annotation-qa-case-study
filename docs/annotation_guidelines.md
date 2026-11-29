# Sample annotation guidelines - French AI output evaluation (SIMULATED)

These guidelines were written for this case study. They are **not** RWS or TrainAI guidelines (those are not public).
The three examples are constructed for this document; none is taken from the Aya dataset.

Version history: **v1** (5 Oct 2026) · **v2** (19 Oct 2026): counting rule changed, see Task 2.

---

## General rules (all tasks)

1. Read the prompt first, then the output(s). Judge the output **for a French-speaking user in France**.
2. Judge what is written, not what the model "meant". Do not search the web unless the task says so.
3. One judgement per item. If the item is broken (empty output, wrong language), use the *off-topic* label or skip with a reason.
4. Never use hidden fields, hints or previous answers visible in the tool. If you see one, report it and skip the item.
5. Take the time you need: speed is not scored, consistency is.

## Task 1 - Pairwise comparison

**Question:** which of the two outputs better answers the prompt?

| Criterion, in order | Meaning |
|---|---|
| 1. Correctness | No false fact, no wrong number, no wrong step |
| 2. Completeness | Answers the whole question; not cut off |
| 3. Language | Natural French, right register (*vous* for a general audience), no needless anglicism |
| 4. Form | Clear structure, steps in the right order |

- Always pick one side. The left/right position is random: **position is never a reason**.
- Confidence 1-5: 5 = obvious, 3 = a real trade-off, 1 = guess.
- Edge cases: both wrong → pick the less harmful one, confidence ≤ 2. Same content, one more polite → language decides.

**Example (constructed).** Prompt: *« Combien de temps faut-il pour cuire un œuf dur ? »*
- A: *« Comptez environ 9 à 10 minutes dans l'eau bouillante, puis refroidissez l'œuf dans l'eau froide. »*
- B: *« Il faut environ 3 minutes, c'est super easy. »*
→ **A** (B is wrong on the fact - 3 minutes gives a soft-boiled egg - and uses an anglicism). Confidence 5.

## Task 2 - Counting

**Question:** how many sentences does the output contain?

- A sentence ends with `.`, `!`, `?` or `…`. Each list item counts as one sentence.
- **v1:** count every sentence, including the opening line (e.g. *« Voici trois conseils : »*).
- **v2 (from 19 Oct):** **do not count the opening line** when it only introduces the answer and ends with a colon.
- Edge cases: an abbreviation (*M.*, *etc.*) does not end a sentence; a number with a dot (*3.5*) does not either.

**Example (constructed).** *« Voici deux conseils : 1. Buvez de l'eau. 2. Dormez huit heures. »*
→ v1 = **3**, v2 = **2**.

## Task 3 - Quality label

Pick **one** label for the output:

| Label | Use when | Not when |
|---|---|---|
| fluent | correct, complete, natural French | a small slip exists → minor issues |
| minor issues | cut off, one anglicism, steps out of order, small slip | a fact is wrong → factual error |
| factual error | a date, number, name of a place or fact is wrong | only the tone is wrong |
| wrong register | familiar tone (*tu*, slang) where *vous* is expected, or the reverse | facts are wrong too → factual error wins |
| off-topic | does not answer this prompt, or not in French | partly answers → minor issues |

Priority if several apply: **off-topic > factual error > wrong register > minor issues > fluent**.

**Example (constructed).** Prompt: *« Quelle est la capitale de l'Australie ? »* Output: *« La capitale de l'Australie est Sydney. »*
→ **factual error** (the capital is Canberra).

## When the guideline is unclear

Do not guess a rule. Note the item id and the question in the project's feedback channel, apply the closest written
rule, and flag the item. Ambiguities found by several annotators are the main input of the next guideline version.
