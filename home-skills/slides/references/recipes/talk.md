# Recipe: talk

A deck someone presents live: a workshop talk, seminar, conference talk, lecture or keynote. The differences between these are mostly **length**, **audience** and **what happens next** (an exercise, questions, a discussion), so establish those three and adapt the arc below. If the request suggests something else (a talk that is also a report, or a panel opener), propose a hybrid and name it.

The worked example is the OzGrav 2026 talk (see `profile.md` → *Past decks*). It was 30 minutes designed for 20: a survey of the room, two parts on the speaker's own practice, and a part that hands off into a hands-on exercise.

## Establish

- **The slot.** The minutes available, and whether questions come during or after. Design content for about two thirds of the slot unless told otherwise.
- **The room.** Who they are and what they already know. If there is audience data (a survey, a registration list), it makes the strongest opening, because the audience sees itself.
- **What follows the talk.** An exercise, a discussion, nothing. The talk should end exactly where that begins.
- **The message.** One sentence. A good one survives being said aloud at the start and the end.
- **Live moments.** The speaker's demos, switches to a terminal or browser, questions to the room. Ask what the speaker likes to do; some switch often to keep the room engaged.

## Arc

A dependable shape; change it when the material asks for something else.

1. **Title** (1 slide): the message as the title or tagline, the event, the format (chips: length, what follows), the speaker.
2. **Hook** (1–4 slides): the audience's own data, a striking result, or a question. End the hook on *the question this talk answers*, and signpost the parts.
3. **Lead-in** (0–1 slide): one concrete example that shows the problem. If the talk has a rule or idea worth calling back later, introduce it here. That is optional, a technique the OzGrav talk used, not a requirement.
4. **Parts** (2–4 parts, each with a divider): each part makes one move in the argument. Build up in levels (simple to ambitious), and end each part on something concrete from the material: an example, a result, a demonstration, with its numbers when the material has them.
5. **Pattern** (0–1 slide): what the parts have in common, which is the message seen from above.
6. **Hand-off** (1–3 slides): what the audience does next, concretely. In a workshop that means what they'll practise, what they'll build, and a "Start here" slide. Elsewhere it is the takeaway, the open question, or the ask.
7. **Close**: the message, said once more (a banner on the last slide is enough).

## Slide types (indigo components)

| Job | Components |
|---|---|
| Audience data | `.stat` tiles with "n of N", plus `Deck.charts.hbar` / `hist` / `stacked`, and a `.callout` saying what it means |
| A claim against its evidence | `.pair` with `.term` or `.pane-paper` on each side, and a `.rule-banner` naming the rule |
| A ladder or progression | `.hcards` with shaded heads and rising heights, or an SVG diagram |
| A process or loop | `.flow` for a straight line; SVG for loops and branches |
| A real example with numbers | `.tiles` of stats, then a `.question` to guess before a `.bignum` reveal |
| Two settings side by side | `table.matrix` |
| Concerns and responses | `.map` rows |
| Instructions | `ol.bigsteps` plus `.card.mini` reference cards, and a `.banner` with the message |
| Changing gear | `.slide.divider` |
| A live demo | `.slide.bleed` with an embedded page, after a still of the same page |

## Timing

- Budget roughly 1 minute per content slide, 10 seconds per divider, 0.5–1 minute per live switch, and more for a guess-and-reveal or a question to the room.
- Put a time per slide in the running sheet, and add a **late-running cut**: which slides to skip, and from what clock time, if the talk runs long.

## Notes and running sheet

- When notes are on (the default for a talk), every content slide gets notes: what to say (the point, the numbers and where they come from), what to click, and the transition line into the next slide.
- The running sheet (`storyboard.md` → *Running sheet*) covers the ways to present (web, local, PDF), the keys, the arc with minutes, each switch (core or optional, its time, and what to open beforehand), slide-by-slide timings, the late cut, and a "before the talk" checklist.

## Checks particular to talks

- Reveal count per slide is within the agreed maximum (the checker warns).
- Each live switch has a still on the slide before it, in case the live part fails.
- The PDF backup (`deck.py pdf`) has one page per reveal step, so a talk given from a PDF still unfolds in order.
- An embedded page works offline and hands the keyboard back to the deck.
