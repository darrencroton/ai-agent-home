# Recipe: results report

The outcomes of a finished piece of work, such as a campaign, a project, an analysis or a migration, for someone who wasn't there for it: the user's collaborators, a committee, a group meeting, or the user, a week later. It is usually read alone or presented briefly, so each slide must make sense on its own, and sources are shown on the slide.

The job is mostly **distillation**. Records of finished work are often long and densely traced. A findings file of several hundred lines has to become about a dozen slides without losing a number's trace or overstating a result.

## Establish

- **Which work, and which records.** Find every record before choosing what to show. Records are often in another directory or on another machine: read them read-only, and copy what the deck shows into `assets/`.
- **The reader.** The owner (who wants the verdict and the decisions), collaborators (who want the method and the evidence), the technical team who build and maintain what the work used or changed (who want the how: see *Technical reports*), or outsiders (who need context first). This sets how much method to show.
- **Presented or read.** If presented, ask about length and notes; if read, slides must stand alone.
- **Status.** Is the work signed off, or is the report part of sign-off? Never present an unaccepted result as final.

## Arc

1. **Title**: what the work was, the scope in one line, the date, and the status (for example "signed off 19 November").
2. **The answer first** (1 slide): the headline result in one sentence, with the two or three numbers that carry it. A reader who stops here has the gist.
3. **What was asked** (1 slide): the question or brief, the constraints, and what counts as success, in the brief's own terms.
4. **How it was tested** (1–2 slides): the method in outline, and above all what makes the result trustworthy: declarations before measurement, held-out data, controls, independent audit, reproducibility.
5. **Results** (one slide per main claim, or a claims table followed by the one or two claims that matter most): the claim as the title, the measured value against its declared threshold, a verdict pill, and the figure.
6. **Not tested, set aside, open** (1 slide): what the evidence does not cover, what was dropped and why, and the known limits. This slide is required.
7. **Cost and effort** (0–1 slide): time, compute, the size of the change, rounds of review, and the human attention spent. Show it when the reader cares how the work was done (as for automated or agent-run work).
8. **Decisions and next steps** (1 slide): what needs deciding, with a recommendation for each, and what follows.

## Records of the work

Finished work usually leaves records of a few recurring kinds, whatever their names in a particular project. Find each kind that exists, and map it to the arc:

| Kind of record | Often named | Use it for |
|---|---|---|
| The brief | `brief`, `spec`, `proposal`, the issue or ticket | What was asked: questions, targets, budgets, constraints. Quote its terms. |
| Findings | `findings`, `results`, `report`, a paper draft | The claims, verdicts, measured values, what was set aside. The richest source: take sections, not paragraphs. |
| A claims table | `ledger`, `summary`, a results table | Claim, value, threshold, verdict: a ready-made results slide. |
| Sign-off | `signoff`, `acceptance`, a review approval | The status and what the owner decided. Its summary is the arc's step 2 in draft. |
| A timeline | `retrospective`, `log`, `CHANGELOG`, commit history | Effort, the owner's attention, rounds of review: the cost slide. |
| Decisions | `decisions`, ADRs | Key decisions and why. Cite by their own labels (`decisions.md, D18`). |
| Evidence | `evidence`, lab notebook, run reports | Cite by entry (`evidence.md, E36`). Go to raw logs only for a specific number a slide needs. |
| Figures | `figures/`, `plots/` | Copy the image into `assets/` and keep its aspect ratio. |

The work may still be running, or its records may sit on another machine. Read only, with plain reads (`cat`, `ls`, `git log`), and never run its scripts, setup or launchers.

## Slide types (indigo components)

| Job | Components |
|---|---|
| The answer first | `.banner` or `.quote-banner` with the headline, and `.tiles` with its key numbers |
| Claims table | `table.data` with `td.num` values, `.status.good/.mixed/.bad`, and `tr.key` for the headline claim |
| One claim | header claim, `.figure` with a caption, a `.stat` for the value against its threshold, a `.callout` for the reading |
| Not tested / set aside | `ul.rows`, or a `.grid.g2` of "Not tested" and "Set aside" cards |
| Effort | `.tiles`, and a `table.data` or a timeline of owner attention |
| Decisions | `ol.numlist` with `li.key` for the one that matters most, each with its recommendation |
| Equation to code | `.eq` in a `.card` beside a `.term.code` excerpt, highlighted on the lines that implement it |
| The change | `.term.diff`, with a caption naming any hunks left out |

## Technical reports

For the people who build and maintain the code, platform or tools the work used, the arc stays the same, but the method part grows and gets specific:

- **The change itself.** The equation or specification next to the code that implements it, and the diff that switches it on. Write the equation as MathML in `.eq`. Make the code and diff panes (`.term.code`, `.term.diff`) with `deck.py code`, never by hand (`authoring.md`, *Equations, code and diffs*).
- **What the source left open,** and how the implementation decided each point: a `table.data`, one row per decision.
- **Interfaces and units.** What the change reads and writes, the unit conversions, and any trap in how the platform labels things.
- **The pipeline.** The chain from inputs to verdicts (`.flow`), with the controls on each instrument.
- **How the work ran.** Roles, review gates and the timeline, from the records (an SVG timeline or a `.flow`).
- **What the platform and tools made easy or hard,** quoted from the records (their notes on tooling friction, where they keep them), and the changes they argue for. Present those as the records' proposals, not as decisions.

Expect 20 or more slides for a 30-minute session. Keep code walk-throughs on slides rather than live switches unless the user asks for a live demo.

## Checks particular to reports

- `trace` is on (the `report` preset), so any number without `data-source` is a warning.
- Every verdict word matches the source's verdict. Don't upgrade "supported at two of three time steps" to "supported".
- Every claim's wording matches its declaration. Don't narrow or broaden it in paraphrase.
- The *not tested* slide covers everything the source's own limits section lists.
- Figures are copied, not linked, and their captions say what was plotted and for which data.
