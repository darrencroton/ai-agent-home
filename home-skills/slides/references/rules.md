# Rules

Two kinds of rule. **Always** holds for every deck, whatever its topic, recipe or style. **Ask per deck** lists choices that depend on the occasion: propose the recipe's default and let the user change it. The defaults are what tends to work for live talks and read-alone decks, not laws; the user's own preferences win.

## Always

### Story

1. **One message.** Know the one sentence the audience should leave with before building anything, and make every slide serve it. Reinforce it by showing it at work (a recurring rule, a callback, a marker), not by repeating it on every slide.
2. **Titles state claims.** A content slide's title is a sentence that says what the slide shows ("Engineers use the platform far more often than managers"), not a topic label ("Usage by team"). The body is the evidence for that sentence. Exceptions: the title slide, dividers, and instruction slides ("Start here").
3. **One job per slide.** If a slide makes two points, split it. If two slides make the same point, merge them, and say which one you kept and why.
4. **Show, don't assert.** Put the evidence next to the claim: the output, the figure, the screenshot, the quotation, the number with its context.
5. **Honest scope.** Say what the evidence covers and what it doesn't: what was not tested, what was set aside, and the caveats. Never word a claim more strongly than its source does. A results deck always has a *limits* or *not tested* slide.

### Numbers

6. **Every number is traceable.** Each number on a slide carries `data-source`, and each chart value has a `src:` comment. A number with no source is either given one or removed.
7. **Every number is checked independently.** A fresh-context checker re-derives each value from its source, including numbers shown inside figures and screenshots. Check internal consistency too: totals against parts, "n of N" against the counts, the same quantity wherever it appears, charts against the sentences beside them. One wrong sum undermines the whole deck.
8. **Numbers carry their context.** Give the base for a survey or sample statistic ("31 of 40", "38 answered"), units, the threshold or comparison it is judged against, and the date or version for anything that changes.

### Layout

9. **Nothing overflows or clips.** `deck.py check` must report no errors.
10. **No unintended empty space.** Whitespace separates groups. It never appears as a hole: a large gap below the content, an empty band across the slide, columns that end far apart, or a big box with little in it. Fill, enlarge, rebalance or `.spread` (see `authoring.md`), then look again.
11. **Balanced and aligned.** Title and divider slides are centred vertically. Side-by-side columns either align or are visibly centred on each other. Repeated elements share sizes.
12. **Images keep their shape.** Never stretch a figure or screenshot. Crop browser screenshots to a natural window shape, not a wide strip.
13. **One visual language.** Use the style's components. One-off CSS goes in `#deck-local`, scoped to its slide with `[data-title="…"]`.

### Legibility and access

14. **Readable from the back.** On the 1280×720 stage, body text is at least 18px and nothing is under 12px. On talk slides, aim for no more than about 40 words of body text. Briefings may be denser, but must stay scannable.
15. **Colour is never the only carrier.** Label the categories in a chart directly, give status pills words as well as colours, and keep contrast high.
16. **Alt text and labels.** Every image has `alt`, and every SVG diagram has `role="img"` and an `aria-label`.

### Craft

17. **Self-contained.** The deck and its `assets/` folder are all it needs. It works offline (the style's fonts are embedded) and on someone else's laptop. Never link to files outside the deck's directory.
18. **Plain words.** Write in the presenter's spelling and vocabulary (`profile.md`), define jargon the audience won't know, and use the user's own terms for their own work.
19. **Sources are read-only.** See SKILL.md → *Ground rules*.
20. **The master copy keeps everything.** The master deck keeps its notes and sources. Public copies are made with `deck.py public`, and the PDF is made when the deck is final (unless the user asks sooner).

## Ask per deck

Propose these in step 2 with the recipe's default (talk / report / briefing). Skip any the request already settles or that don't apply.

| Preference | Talk | Results report | Briefing | Notes |
|---|---|---|---|---|
| Length, and slack | Content for about two thirds of the slot (20 of 30 minutes), leaving time to pause, go deeper and take questions | 10–15 slides | 5–8 slides | Ask for minutes or a slide count if neither is clear. |
| Reveal steps per slide (maximum) | 3 | 2 | 0 | Each step is something to remember to click. Group reveals naturally, and use none where the talk is moving fast. |
| Speaker notes | Yes | Yes if presented | No | The N key shows them in the local copy. They are stripped from public copies. |
| Footer | Name and affiliation on the left, slide number (no total) on the right | The same | Short title and number | From the presenter details (`profile.md`). |
| Visible sources on slides | No (kept in the markup) | Yes | Yes | `showSources` prints each slide's sources above the footer. |
| Parts, divider slides, part labels | Yes for 3 or more parts | Optional | No | Dividers give the audience a moment to change gear. Each content slide gets a small "Part N · Name" label. Leave the label off a lead-in slide. |
| Live switches | Plan them, and mark each with `.live` ("Live: terminal") | Rarely | No | Every switch needs a fallback still on the slide before it, and a line in the running sheet saying what to prepare. |
| Embedded live page | If there is a page to show | Rarely | No | Embedded with an iframe. Self-contained, so it works offline. |
| Audience interaction | Yes: ask the room, or guess before the reveal | No | No | Mark each one in the running sheet. |
| Tone | Engaging and concrete | Measured and precise | Direct | Ask if the occasion is unclear (a keynote or a committee). |
| Style | `indigo` | `indigo` | `indigo` | Or any style in `styles/`. |
| Independent storyline review | Ask (whether, and which reviewer, model and effort) | Ask | No | A fresh-context reviewer, read-only, before the storyboard goes to the user. |
| Independent numbers check | Yes (ask which reviewer, model and effort) | Yes (ask) | Yes, a light one (ask) | Never skipped when a deck shows numbers. |
| Outputs | HTML and running sheet; PDF backup at the end | HTML; PDF | HTML | Ask about a public web copy, a private share link (if the user has a way to host one), or a zip bundle. |
| Title slide | Event eyebrow, title, tagline, format chips, speaker block | Title, scope line, date | Title, date, one-line status | |
| Branding | None | None | None | Ask whether a logo or institutional template is required. |
