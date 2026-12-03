# Recipe: results report

The outcomes of a finished piece of work, such as a campaign, a project, an analysis or a migration, for someone who wasn't there for it: the user's collaborators, a committee, a group meeting, or the user, a week later. It is usually read alone or presented briefly, so each slide must make sense on its own, and sources are shown on the slide.

The job is mostly **distillation**. Records of finished work, especially campaign dossiers, are long and densely traced. A 769-line findings file has to become about a dozen slides without losing a number's trace or overstating a result.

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
7. **Cost and effort** (0–1 slide): time, compute, the size of the change, rounds of review, and the human attention spent. Show it when the reader cares how the work was done (as for agent-run campaigns).
8. **Decisions and next steps** (1 slide): what needs deciding, with a recommendation for each, and what follows.

## Campaign dossiers (Mode C campaigns)

A campaign directory (for example `~/Local/git-repos/campaigns/<name>/` on the Mac Studio) has a regular shape. Map it like this:

| File | Use it for | Notes |
|---|---|---|
| `brief.md` | What was asked: questions, targets, budgets, what's protected | The owner's contract; quote its terms |
| `findings.md` | The claims, verdicts, measured values, what was set aside, cost tables | The richest source; take sections from here, not paragraphs |
| `ledger.md` | The claims table (claim, value, threshold, verdict) | Usually short: a ready-made results slide |
| `signoff.md` | The status, what the owner decided, the one-paragraph summary | Its *What the campaign found* is the arc's step 2 in draft |
| `retrospective.md` | Owner attention (a timeline), questions asked, stops, plan versions | The "how much did the human do" slide |
| `decisions.md` | Key decisions (D1, D2, …) and why | Cite as `decisions.md, D18` |
| `evidence.md` | Evidence entries (E1, E2, …) | Cite as `evidence.md, E36` |
| `work.md` | Campaign map, nodes, budgets | Node counts, the timeline |
| `figures/` | Result figures (PNG with PDF beside it) | Copy the PNG into `assets/` and keep its aspect ratio |
| `validation/`, `nodes/` | Run reports, audit rounds, logs | Only for a specific number the slide needs |

Campaigns may still be running. Read only, with plain reads (`cat`, `ls`, `git log`), and never run their scripts, setup or launchers.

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
- **What the platform and tools made easy or hard,** quoted from the records (for a campaign, the `Platform:` and `Machinery:` entries in `evidence.md`), and the changes they argue for. Present those as the records' proposals, not as decisions.

Expect 20 or more slides for a 30-minute session. Keep code walk-throughs on slides rather than live switches unless the user asks for a live demo.

## Checks particular to reports

- `trace` is on (the `report` preset), so any number without `data-source` is a warning.
- Every verdict word matches the source's verdict. Don't upgrade "supported at two of three time steps" to "supported".
- Every claim's wording matches its declaration. Don't narrow or broaden it in paraphrase.
- The *not tested* slide covers everything the source's own limits section lists.
- Figures are copied, not linked, and their captions say what was plotted and for which data.
