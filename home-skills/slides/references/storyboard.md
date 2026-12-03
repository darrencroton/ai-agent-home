# Storyboard template

Write `storyboard.md` in the deck's directory before building. It is the approval gate: the user reads it, corrects it, and only then are slides built. Mark every decision the request didn't settle as **(proposed)**. For a talk, the storyboard becomes the running sheet once the deck is built (see *Running sheet* below). For a briefing, a compact version (*Message*, then one line per slide, then *Assumptions*) is enough.

```markdown
# <Deck title>: storyboard

**For:** <audience, and what they know> · **Setting:** <presented live | read alone | both>, <minutes or slide count>
**Recipe:** <talk | results report | briefing | hybrid: …> · **Style:** <indigo> · **Location:** <approved path>
**Sources:** <each source, with its path or URL; mark the ones on another machine>

## Message

> <One sentence the audience should leave with.>

How it is reinforced: <a recurring rule, a callback, a marker on the human's decisions, …>

## Arc

| Part | Slides | Minutes | Job |
|---|---|---|---|
| Hook | 1–4 | 3.5 | … |

## Agreed preferences

<The choices settled in step 2, one line each: recipe, style, length and slack, reveals per slide, notes, footer, visible sources, parts and dividers, live switches, tone, reviews, outputs. Mark any default taken without the user's word as (proposed).>

## Slides

| # | Title (the claim) | Purpose | Evidence (source) | Reveals | Switch | Notes (gist) | Min |
|---|---|---|---|---|---|---|---|
| 1 | <Title> | … | – | 0 | – | <what to say> | 0:45 |
| 2 | <A sentence stating the claim> | … | <value> (<file, section or line>) | 2 | – | <what to say; the transition> | 0:45 |

## Live switches (talks)

| Slide | Switch | Core or optional | Time | Prepare beforehand |
|---|---|---|---|---|

## Left out, and why

- <Material considered and not used, and the reason (time, audience, weak evidence).>

## Assumptions and open questions

- (proposed) <Each decision taken without the user's word, so they can overrule it.>
- <Questions only the user can answer, if any.>
```

## Running sheet

Once the deck is built, the storyboard grows into the running sheet. Keep the *Message*, *Arc* and *Slides* tables, update them to the built deck, and add:

- **The deck, three ways:**
  - web: the URL, if published (no notes)
  - local: the master HTML with `assets/` beside it (notes on N, works offline)
  - PDF: one page per reveal step, with no live pages and no notes
- **Keys:** arrows or space to move, F for full screen, N for notes (local copy only); `#slide.step` in the URL jumps to a slide.
- **Timing design:** minutes of slides and core demos, against the slot.
- **Late-running cut:** "If slide N is reached after M minutes, skip …"
- **Before the talk:** what to open, reset or pre-load, the backups to carry, and how to check that an embedded page works offline.
