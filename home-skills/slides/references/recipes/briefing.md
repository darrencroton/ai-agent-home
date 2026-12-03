# Recipe: briefing

A short deck that tells the user where a piece of work stands: a long-running implementation, a campaign in progress, a review, an investigation. The user reads it on their own (on a laptop or a phone), usually between other things, so it gets to the point at once and asks for decisions plainly. Think of it as a status report with the clarity of slides.

## Establish

- **Which work, and since when.** "Where things stand" versus "what changed since the last briefing" (link to that deck if there was one).
- **What the user must decide.** That sets the last slide, and it is the reason the briefing exists.
- **Where it will be read.** On a phone, keep text to the larger sizes and the tables narrow. A private share link reaches a phone, if the user has a way to host one, and only with their go-ahead.

## Arc (5–8 slides)

1. **Status in one sentence** (title slide): the work, the date, a status pill (`.status.good` "on track", `.mixed` "needs a decision", `.bad` "blocked"), and the one-sentence state of play.
2. **Progress against plan** (1 slide): what was planned, what is done, what is left, as a `table.data` with status pills or `.hcards` per phase, with numbers (slices done, tests, time spent against budget).
3. **What changed and what was learned** (1–2 slides): results, surprises, problems found and fixed, each traced to its evidence (a commit, a report, a log line).
4. **Risks and blockers** (0–1 slide): each with its likelihood or impact and what is being done about it.
5. **Decisions needed** (1 slide, always last): numbered, each with options and a recommendation, and what happens if no decision is made.

## Defaults

- No reveals, no notes, and sources shown on the slides (the `briefing` preset).
- The footer is the short topic and the date, with the slide number.
- Denser than a talk but still scannable: tables, pills and short lines, not paragraphs. Body text stays at 18px or more.

## Process

- The storyboard can be a compact list (one line per slide). Still stop for the user's approval unless they said to go straight through.
- No independent storyline review by default. A light numbers check is still done by a fresh checker.
- Finish with the deck's path, and the decisions restated in the reply.
