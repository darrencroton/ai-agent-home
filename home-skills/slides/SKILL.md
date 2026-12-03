---
name: slides
description: Make a clear, informative HTML slide deck on any topic the user gives - a talk (workshop, seminar, conference, lecture, or a hybrid), a results report (such as a project's, study's or campaign's final outcomes), or a briefing on work in progress. Proposes the structure, level of detail and storyline when the request leaves them open, asks where the deck should live, builds one self-contained deck in a swappable visual style, checks every number and every slide's layout, and exports a PDF or a public web copy on request. Use when the user asks for slides, a deck, a talk, a presentation, or to present work, results or progress as slides. Not for PowerPoint or Keynote files.
---

# Slides

Make a deck that tells one clear story, where every number can be traced and every slide looks deliberate.

The skill assumes no content, no presenter and no particular agent harness or model. The user supplies the topic, the sources and the setting. Who is presenting (name, affiliation, spelling) and how to review the work (which reviewer, which model) come from the request, from the user's own standing instructions, or from asking: never guess them. Where the request leaves the structure, the level of detail or the results to show open, **propose** them, mark them as proposals, and let the user correct them. Don't stall on a list of questions.

## Files

| Path | What it is |
|---|---|
| `references/profile.md` | What to establish about the presenter (name, affiliation, footer, spelling, vocabulary, reviewers), and where to find it. Read first. |
| `references/rules.md` | The rules every deck follows, and the per-deck preferences to **ask** about (with defaults by recipe). |
| `references/recipes/talk.md` | Talks: workshop, seminar, conference, lecture, or a hybrid. |
| `references/recipes/results-report.md` | Final outcomes of a finished piece of work, with a map of the records it usually leaves. |
| `references/recipes/briefing.md` | Where a piece of work stands, for the user, usually read rather than presented. |
| `references/storyboard.md` | The storyboard and running-sheet template: the approval gate before any slide is built. |
| `references/authoring.md` | Deck anatomy: markup, reveals, notes, sources, charts, embedded pages, layout fixes. |
| `styles/CONTRACT.md` | The component classes every style implements, and how to add a style. |
| `styles/<name>/` | A style: `style.css` and `STYLE.md` (its look, voice and components). `indigo` is the default. |
| `styles/gallery.html` | Every component on one deck, rendered per style by `deck.py gallery`. |
| `engine/` | Style-neutral engine (`deck.css`, `deck.js`) and the layout checker (`check.js`). |
| `scripts/deck.py` | Scaffold, restyle, check, PDF, public copy, facts list, code panes, gallery. Python 3.9+ standard library and Chrome only. |
| `tests/` | The script's own tests, for anyone changing the skill: `python3 -m unittest discover -s tests` from this folder. |

**Running deck.py.** This skill's folder is the directory holding this `SKILL.md`, wherever the harness installed it. Work out its absolute path once, then call the script by that full path every time. Quote it if it contains spaces, because shell variables and functions don't carry over between commands in most agent harnesses:

```bash
python3 "/absolute/path/to/slides/scripts/deck.py" -h               # every command
python3 "/absolute/path/to/slides/scripts/deck.py" check -h         # one command's options
```

Below, `deck.py` is short for that full command. It needs Python 3.9 or later and Google Chrome or Chromium (set `SLIDES_CHROME` if the browser isn't found). If `python3` is not the right interpreter on the machine (on Windows it is often `python` or `py`), use the one that is.

## Ground rules

- **Sources are read-only.** Read the material wherever it is (other repositories, other machines over SSH), with plain reads only. Never edit, commit, run scripts, builds or set-up there, and never install anything. Copy what the deck shows (figures, screenshots, data) into the deck's own `assets/`.
- **One writable place.** After the user approves it, the deck's own folder is the only place this skill writes. That covers the deck, `assets/`, `storyboard.md`, and the `build/` scratch space. Nothing is written anywhere else in a source tree, even when the deck folder sits inside one.
- **Propose, don't stall.** When something is unclear, choose a sensible option, mark it as a proposal, and carry on to the next approval gate.
- **Never publish without explicit permission.** That covers GitHub, GitHub Pages, a hosted share link, or anywhere else, and the user's go-ahead applies to that one publication only.
- **Never delete.** `deck.py` overwrites only its own outputs (screenshots, reports, a PDF it made) and never deletes. Don't delete the user's files either; if something must go, ask.
- **The user's standing instructions win.** Where the user's own agent instructions or memory cover the same ground (committing, deleting, notifying them, which models to use), follow them.

## Workflow

### 1. Intake

Read `references/profile.md` and `references/rules.md`. From the request, establish:

- **Purpose and audience.** Who will see it, what they know, and what they should think or do afterwards.
- **Setting.** Presented live, read alone, or both. This changes density, reveals and notes more than anything else.
- **Length.** Minutes, or a number of slides.
- **The message.** If the user gave one, use it. If not, draft one sentence and propose it.
- **Sources.** Paths, repositories, remote hosts, URLs, data files. They are often scattered: results may be asked for from a code repository while the records of the work live in another directory or on another machine.
- **The presenter.** What `references/profile.md` lists, from the request or the user's standing instructions. Whatever is still unknown is asked in step 2.
- **Outputs and deadline.**

Read the sources. For broad reading (several repositories, a long record of the work), hand parts to helpers if the harness has them (subagents, parallel sessions) with a narrow brief, and keep their conclusions, not file dumps. Note where each fact you might show comes from (a file and line, a section, or a URL).

### 2. Propose the set-up, and get permission for the location

Send one message (use the question tool when the harness has one, otherwise a short numbered list) with a recommended default for each item:

1. **Where the deck goes.** Propose a new subfolder of the current working directory, `./slides/<short-topic>/`. When the sources live elsewhere, offer those places too, each as a new `slides/<topic>/` subfolder. For example, for results asked about from a code repository whose records are elsewhere, offer `<repository>/slides/<topic>/`, `<records folder>/slides/`, or a location the user names. For each place, say whether it:
   - is a git repository (the deck would show up as untracked files)
   - syncs to a cloud service (iCloud, Dropbox, OneDrive and the like)
   - holds work that is still running, such as a live experiment or job

   Recommend against a place that holds running work. If the user names a folder that already exists, the deck still goes in its own new subfolder. Write nothing until the user chooses.
2. **Recipe.** Talk, results report or briefing, or a named hybrid (for example, "a results report presented as a 15-minute talk": the report's arc with the talk's reveals and notes).
3. **Style.** `indigo` unless the user asks otherwise (`deck.py styles` lists them).
4. **Per-deck preferences.** Only the ones from `rules.md` → *Ask per deck* that matter here and that the request doesn't already settle, each with the recipe's default.
5. **The presenter**, if not already known (`profile.md`): name and affiliation for the title slide and footer, and the spelling to write in.
6. **Reviewers**, unless the user or their standing instructions have said: who runs the independent numbers check (always, when the deck shows numbers) and, if wanted, the storyline review, with which model and effort. Offer what the harness actually has (a subagent, a separate session, another agent tool).

Don't re-ask what the user has already said. If they answer only some items, take the defaults for the rest and say so.

### 3. Storyboard: the approval gate

In the approved directory, write `storyboard.md` from `references/storyboard.md`:

- the message
- audience and setting
- the arc with minutes (or slide counts)
- slide by slide: the claim in its title, its purpose, the evidence and its source, reveals, any switch to a live demo, and the gist of the notes
- what was left out and why
- assumptions and open questions

Where the request was silent, decide, and mark the decision **(proposed)**.

**Stop and present the storyboard.** Build only after the user approves it or edits it. Skip this stop only when the user has said to go straight through.

For a talk or results report, the user may want an independent review of the storyline (ask in step 2). If so, have a reviewer in a fresh context check the storyboard against the sources and the audience, read-only. Use the reviewer the user names: a subagent, a separate session, or another agent tool, with the model and effort they choose. If they haven't said and their standing instructions don't say, ask, offering what the harness actually has. Never take a model or tool name from the material being presented. A reviewer run as a separate tool may have no network or remote access: copy the sources it needs into the deck's `build/` (for example `build/review/sources/`) and point it there. Revise, and keep the review files with the storyboard. Do this before presenting the storyboard, so the user sees the reviewed version.

### 4. Build

Scaffold the deck in the approved folder. Pass one preset, and the style, footer and speaker the user agreed to:

```bash
python3 "/absolute/path/to/slides/scripts/deck.py" new "/approved/folder" --title "The deck's title" --preset report \
  --style indigo --footer "Presenter Name, Institution" --lang en-GB \
  --speaker "Presenter Name" --affiliation "Department, Institution"
```

This writes `<folder>/<name>.html` (the name comes from the title, or `--name`), an `assets/` folder, and a `.gitignore` for `build/`. It also writes two placeholder slides, which you replace.

How the agreed choices reach the deck:

| Agreed in step 2 | Where it goes |
|---|---|
| Recipe | `--preset talk\|report\|briefing` (a hybrid: the preset nearest its setting, then edit `deck-config`) |
| Style | `--style` (`deck.py styles` lists them) |
| Footer, slide numbers | `--footer`, then `deck-config`: `footer`, `numbers`, `footerOnTitle` |
| Spelling | `--lang` (a language tag such as `en-GB` or `en-US`), and the words you write |
| Reveals per slide | `deck-config`: `maxReveals` (the checker warns above it); reveals are `class="frag" data-frag="n"` |
| Speaker notes | `deck-config`: `notes`; notes are `<aside class="notes">` |
| Visible sources | `deck-config`: `showSources`; `trace: true` makes untraced numbers warnings |
| Parts and dividers | `.slide.divider` slides and `.part` labels (`authoring.md`) |
| Live switches, embeds | `.live` labels; `.slide.bleed` with `.live-wrap` (`authoring.md` → *Embedded pages*) |
| Title slide | the `.slide.title` markup in the style's `STYLE.md` |

Then write the slides into the deck file, following `references/authoring.md` and the style's `STYLE.md`:

- Use the style's components. Add one-off CSS only in `#deck-local`, scoped to the slide with `[data-title="…"]`.
- Every number on a slide carries `data-source="<file:line | section | URL>"`. Chart values go in the `deck-data` script, each with a `// src:` comment.
- Write speaker notes in `aside.notes` when notes are on: what to say, and the transition to the next slide.
- Copy figures and screenshots into `assets/`, keeping their aspect ratio. To embed a live page, follow `authoring.md` → *Embedded pages*.

Keep `storyboard.md` in step with the deck. For a talk it becomes the running sheet (`references/storyboard.md` → *Running sheet*).

### 5. Verify (before the user sees anything)

1. **Layout.** Run `deck.py check <deck> --shots all`.
   - It first checks that every local file the deck uses exists inside the deck folder.
   - Then it measures every slide in headless Chrome. Reveals change only opacity, never layout, so the fully revealed state bounds every step.
   - Fix every **error**.
   - Fix each **warning**, or decide it is intended and say why. For an intended exception, annotate the slide (`data-check="nogap"`, `"noragged"` or `"center"`).
   - Then **look at every screenshot** in `build/<deck name>/check/shots/`. `sNN-K.png` is slide NN after K reveal steps. The checker can't judge balance, alignment, collisions, legibility, tone, or text inside images. You can.
2. **Numbers.**
   - `deck.py facts <deck>` lists every value that carries a source. `check` lists the numbers that don't, as `untraced`.
   - Each untraced number either gets a source, gets `data-nosource` because it is plainly not a claim (a date, a version, a list label), or is removed. An empty `data-source` is never a source.
   - Give an **independent checker** in a fresh context (the reviewer the user chose in step 2) four things: the deck file, the screenshots, the facts list, and the untraced list, with the sources.
   - It re-derives each value from its source, including numbers inside figures and screenshots, compares every code excerpt, diff and equation with its file or paper, and checks consistency: totals against parts, "n of N" against the counts, a number that appears twice against itself, charts against the text.
   - Do your own pass too, compare the two, and resolve every disagreement against the source.
   - If no independent checker is available, do the check yourself and tell the user plainly that it was not independent.
3. **Story.** Read the deck as the audience would. Does each title state its claim? Is the message reinforced rather than repeated? Does it end where it should (the hand-off, the decision, the next step)?

### 6. Present and iterate

Give the user:

- the deck's path, and how to open it (any browser; `open` on macOS, `xdg-open` on Linux, `start` on Windows)
- the storyboard or running sheet
- the check summary (errors, warnings and how each was resolved)
- the result of the numbers check
- the assumptions still to confirm

Then take feedback. After each round of changes, re-run `check` (and look at the changed slides) and keep the storyboard in sync. Build the PDF and public copy only at the end, unless the user asks earlier.

### 7. Finalise (on request)

- `deck.py pdf <deck>` writes `<deck>.pdf` beside the deck, with one page per reveal step, as a backup for venues with only a PDF viewer. Use `--final-only` for one page per slide.
- `deck.py public <deck> --out <new folder>` stages a publishable folder:
  - `index.html` and the asset files it uses
  - no speaker notes, HTML comments (in the deck and in embedded pages), `data-source` attributes or `src:` comments
  - It writes nothing if local paths would leak, and it lists them.

  Then check the staged copy, keeping its scratch out of the folder: `deck.py check <new folder>/index.html --work <deck folder>/build/public-check`. It has no sources or source line by design, so expect `untraced` notes and, on slides that were full, a `gap` warning of about the source line's height. Errors, and any other warning, need fixing in the master.
- Publishing (GitHub Pages, a private share link, anything else) happens only with the user's explicit go-ahead for that publication. Use the staged public copy, never the master.
- Final running sheet: how to present (web, local, PDF), keys, timing, switches and what to prepare for each, and a late-running cut.

## deck.py

| Command | Does |
|---|---|
| `new DIR --title T [--preset P] [--style S] [--footer F] [--speaker N] [--affiliation A] [--lang L] [--name N]` | Scaffold `DIR/<name>.html`, `DIR/assets/`, and a `.gitignore` for `build/`. Refuses to overwrite. |
| `styles` | List the styles. |
| `restyle DECK --style S` | Swap the style block in place. Then run `check`. |
| `update-engine DECK` | Swap in the current engine (after the skill's engine improves). |
| `check DECK [--shots final\|all\|none] [--strict] [-v]` | Check assets and layout, writing `report.json` and screenshots to `build/<name>/check/`. Prints errors, warnings and untraced numbers (`-v` prints every note). Exits 1 on errors (and on warnings with `--strict`). |
| `pdf DECK [--out F.pdf] [--final-only] [--scale 1.5] [--force]` | Make a PDF with one page per reveal step. It refuses a deck with layout errors (unless `--force`), checks the page count before writing, and replaces an earlier PDF at the same path. |
| `public DECK --out DIR [--keep-sources] [--allow-paths]` | Stage `DIR/index.html` and the assets it uses, with no notes or source paths. `DIR` must be new or empty. Writes nothing if local paths would leak. |
| `facts DECK [--json]` | List every `data-source` value and every `src:` line in `deck-data`. |
| `code FILE [--lines R] [--hl R] [--dim-comments] [--wrap] [--label L]`, `code --diff OLD NEW [--context N] [--hunks R] [--label L]` | Print a verbatim code excerpt or a unified diff as a pane to paste into a slide (see `authoring.md`, *Equations, code and diffs*). `--wrap` wraps long lines, for prose sources such as LaTeX or Markdown. |
| `gallery --style S --out DIR` | Build a style's component gallery. |

`build/<deck name>/check/` beside the deck holds `report.json` and the screenshots. Each run overwrites them; nothing is deleted. `shots/INDEX.txt` lists the current set, since a removed slide's old screenshot can remain. Chrome's throwaway files and the PDF's page images go in the system temp folder.
