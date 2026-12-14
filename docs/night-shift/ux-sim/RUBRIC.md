# UX-SIM2 — Scoring Rubric

The tasks in PERSONAS.md are scored with this rubric. The scorer speaks through the **step breakdown + quotes** in the persona record; it does not say "it happened" on its own. Code is not examined; the snapshot text is the basis.

## Scores (per task)

| Score | Name | Definition |
|---|---|---|
| 2 | **Completed** | The measurable output defined in the criterion occurred: the correct command/panel was reached, the desired selection was made, the confirmation/result message was seen. The persona verified this with a quote. |
| 1 | **Partial** | The core output of the criterion occurred **but** at least one of the following is present: (a) ≥1 wrong path was entered and recovery was only possible by going back, (b) at least one stuck point was experienced (misreading text, not finding a field, hesitating and stepping back), (c) a secondary part of the criterion is missing (e.g. the result was reached but the confirmation feedback was not seen/could not be verified). |
| 0 | **Failed** | The criterion was not met: the target surface was not reached, the task was left half done, it was accomplished on the wrong object (e.g. mistaking someone else's balance for one's own), or even if the persona reached the correct result, it could not verify this from the snapshot text. |

**Boundary rules**

- Measurable output = at least one concrete event in the criterion line (reaching a command/panel/button, making a selection, confirmation text visible on screen). "I understood / I think it worked" is not a score.
- If the persona arrived at the right place for the wrong reason and cannot defend this with a quote, it receives at most **Partial**.
- If a criterion in a task is written in parts (two conditions), core condition + one secondary condition = Completed; core condition alone = Partial.
- In P4 tasks the language condition is part of the criterion: if the flow did not finish with English texts, even if the result seems to have been obtained it receives at most **Partial**; if a Turkish step breaks the task itself (P4-2) it may be **Failed**.

## Metrics (filled in for each task)

### 1. Step count
- Definition: Every action recorded for the persona is one step — typing a command, making a button/selection, opening a menu. Pure reading does not count as a step; staying on the same screen without making a selection is not a step.
- Record example: `Adım: 5 (optimal yol: 3)`.
- Optimal path: the shortest path the evaluator estimates by reading the task text over the snapshots. Deviation = steps − optimal.

### 2. Stuck point (with quote)
- Definition: The moment the persona could not proceed, made a wrong selection, or hesitated.
- Mandatory record: (a) the persona's sentence at that moment, (b) a **verbatim quote** from the text on screen, (c) why they got stuck (text ambiguous / label not found / two options could not be distinguished etc.).
- A stuck record without a quote is invalid; saying "they struggled" is not used in scoring.

### 3. Wrong path count
- Definition: The number of options the persona selected that did not work. Each wrong selection (a menu returned from, entering the wrong panel, a command sent in vain) is one wrong path; falling into the same mistake again is counted separately.
- Recovery from expectation is not automatically counted: if the persona realized they had gone to the wrong place and returned themselves, this is recorded as wrong path + recovery (affects Partial).
- Record example: `Yanlış yol: 2 (P3-2 adım 3: geçmişi DM'de aradı; adım 6: yanlış sekme)`.

### 4. "0 knowledge" test
Question: **Can this task be solved only with the snapshot texts presented at that moment + visible labels?** If the persona succeeded by knowing a command name/term/jargon that does not appear in the snapshot, the answer is no.

| Result | Meaning |
|---|---|
| **Yes** | The task can be done through the texts/labels in the snapshot, without external knowledge. |
| **Partially** | The task can be done, but a critical piece of information appears indirectly/ambiguously in the snapshot (e.g. the command name exists, what it will open is unclear). What the missing information is is written with a quote. |
| **No** | Success requires information not visible in the snapshot (invisible command name, term with no counterpart in the snapshot, shortcut outside help etc.). This is a finding about the **surface**, not the task definition; the task is recorded as "No — surface deficiency". |

The evaluator marks this test separately for each task; even if the persona failed, if the 0-knowledge test is "Yes" the problem is in the persona record, not the surface — and vice versa.

## Task record form (one copy per task)

```
Task:       P3-1
Score:      2 / 1 / 0 — Completed / Partial / Failed
Steps:      N (optimal: M) — deviation: N-M
Wrong path: K — [short list]
Stuck:      none / <step no>: "<the persona's sentence>" | screen quote: "<...>"
With 0 knowledge: Yes / Partially / No — <missing information, if any>
Evidence:   <quote from the confirmation/result text meeting the criterion>
```

## Persona total and interpretation thresholds

Persona score = sum of task scores / (number of tasks × 2). This is a **finding summary**, not a verdict; the thresholds only show which surface should be examined first:

| Ratio | Interpretation |
|---|---|
| ≥ 0.85 | The surface is fluent for this persona; the remaining stuck points are listed as individual friction. |
| 0.60–0.84 | Certain steps (generally the first entry / panel location) produce systematic friction; the stuck quotes are examined step by step. |
| < 0.60 | The persona cannot use the surface with "0 knowledge"; first review the entry point (tour/setup/help) and the error language. |

## Consistency rules

1. If the same stuck point was experienced in **two different personas** too, this is a surface finding; if it was experienced in a single persona, the record counts only as that persona's experience.
2. If a stuck quote points to the same text in two records, both are gathered under the same finding heading (single text, double quote).
3. A "No" 0-knowledge test is reported separately regardless of the score: the information missing from the surface's snapshot is written explicitly.
4. The score must be based on the quotes in the record form; a Completed record without a quote is downgraded to Partial, and a Partial record without a quote is dropped as score-less ("no evidence").
