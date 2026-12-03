# Style: indigo (default)

The default style:

- white slides with indigo headings and one warm orange accent
- a starfield title slide on an indigo gradient
- Raleway headings (extra bold) over Helvetica Neue body text

It reads as clear, friendly and scientific, and suits talks to research audiences, results reports and briefings alike.

Build the gallery to see every component: `python3 scripts/deck.py gallery --style indigo --out <dir>`.

## Palette and type

| Token | Value | Use |
|---|---|---|
| `--indigo` | #5458c9 | Slide titles, big numbers, primary bars |
| `--indigo-deep` | #45427a | Sub-headings, banners, strong text |
| `--indigo-mid`, `--indigo-soft`, `--indigo-pale` | #6e72e0, #7b7fe6, #b9bcf2 | Shades for sequences (headed cards, chart series) |
| `--accent`, `--accent-ink`, `--accent-soft` | #ea580c, #c2410c, #fff4e5 | The single accent: kickers, header rule, reveal numbers, "YOU", warm callouts |
| `--panel`, `--callout`, `--line` | #f7f8ff, #eef2ff, #e5e7eb | Card fills, callout fills, rules |
| `--good-*`, `--mixed-*`, `--bad-*` | green, amber, red pairs | Status pills only |

- Headings use `--head`: Raleway 800, embedded in every deck from `fonts/` (SIL Open Font License, `fonts/OFL.txt`), so it looks the same offline and on any machine.
- Body text uses `--body` (Helvetica Neue, else Arial) at 21px; dense lists use 19px.
- Code uses `--mono` (SF Mono, Menlo or Consolas); equations use `--math` (STIX Two Math or Cambria Math).
- The body, code and maths fonts are the machine's own, so their widths differ a little between macOS, Windows and Linux. When a slide is tight, run the final `check` on the kind of machine that will present.

**Use the accent sparingly.** It marks the human's decisions, the rule being taught, and the one number that matters. If everything is orange, nothing is.

## Voice

- Each slide has a kicker: a small orange label for context (such as "You told us", or a link to the repository the slide is about).
- The `h2` is the claim.
- The body is the evidence, and a callout or banner says what it means.
- If the deck has a rule or idea to call back, it goes in a `.rule` pill. That is optional, and only if the material supplies one.

## Snippets

The snippets use placeholders. The comments give an example of each, not content to reuse.

Title slide:

```html
<section class="slide title" data-title="Title">
  <svg class="stars" data-stars="260" data-decor></svg>
  <div class="eyebrow">Event or context</div>                 <!-- e.g. "Annual Meeting 2026 · Methods session" -->
  <h1>The message,<br>in a few words.</h1>                   <!-- e.g. "Small pilots, then full rollout." -->
  <p class="sub">One-line tagline.</p>
  <div class="chips"><span>Format</span><span><b>What follows</b> · length</span></div>   <!-- optional -->
  <p class="speaker"><span class="name">Speaker name</span><span class="aff">Department<br>Institution</span></p>
</section>
```

Divider, with a part label on the slides that follow:

```html
<section class="slide divider" data-title="Part 1"><p class="pnum">Part 1</p><p class="pname">Part name</p></section>
<!-- then on each content slide of the part: -->
<div class="part"><b>Part 1</b> · Part name</div>
```

Stats beside a chart:

```html
<div class="grid grow" style="grid-template-columns: 330px 1fr; gap: 40px;">
  <div class="stack">
    <div class="stat frag" data-frag="1"><div class="big" data-source="<source>">N <small>of M</small></div><p>what the number counts, with <strong>the key phrase</strong>.</p></div>
  </div>
  <div class="frag" data-frag="2">
    <p class="chart-title">The question the chart answers</p><p class="chart-sub">Who answered, and how many.</p>
    <svg id="chart-id" width="100%" data-source="<source>"></svg>
  </div>
</div>
```

A claim against its evidence, then the rule:

```html
<div class="pair grow">
  <div class="term"><div class="bar"><i></i><i></i><i></i><span>The claim</span></div><pre><span class="ok">What was said or reported</span></pre></div>
  <div class="term frag" data-frag="1"><div class="bar"><i></i><i></i><i></i><span>The evidence</span></div><pre><span class="dim">$ the command that checks it</span>
<span class="del">- the line that was removed</span>
<span class="add">+ the line that was added, with the <span class="hl">part that matters</span></span></pre></div>
</div>
<div class="rule-banner frag" data-frag="2" style="margin-top: 24px;">
  <p>“A quotation or principle that names the point.”<span class="src">Where it is from</span></p>
  <span class="rule">Short rule</span>
</div>
<!-- e.g. a summary saying "every target met" against the table showing two missed -->
```

A ladder: headed cards in rising heights. Set the heights per slide in `#deck-local`.

```html
<div class="hcards" style="align-items: end;">
  <div class="hcard frag" data-frag="1" style="min-height: 262px;"><div class="head h4"><div class="n">Level 1</div><div class="t">The simplest form</div></div><div class="body"><p>…</p><p class="foot-row"><span class="lbl">Label</span>…</p></div></div>
  <div class="hcard frag" data-frag="2" style="min-height: 302px;"><div class="head h3"><div class="n">Level 2</div><div class="t">The next step up</div></div><div class="body">…</div></div>
</div>
```

A results row with a verdict:

```html
<table class="data">
  <thead><tr><th>Claim</th><th>What it says</th><th class="num">Measured</th><th class="num">Threshold</th><th>Verdict</th></tr></thead>
  <tbody><tr class="key"><td>C1</td><td>The claim as declared</td><td class="num" data-source="<source>">value</td><td class="num">&gt; threshold</td><td><span class="status good">verdict</span></td></tr></tbody>
</table>
```

Guess, then reveal:

```html
<div class="question frag" data-frag="1"><p>The question the room answers first?</p></div>
<div class="bignum frag" data-frag="2" data-source="<source>">N<small>the context for the number</small></div>
```

Close on the message:

```html
<div class="banner push"><p><strong>The deck's message, said once more.</strong></p></div>
```

An equation with its label, and a code pane (write panes with `deck.py code`, never by hand):

```html
<div class="card" data-source="Author et al. (2013), Section 4, eq. (8); Table 1">
  <div class="eq"><math display="block"><mi>τ</mi><mo>=</mo><msub><mi>τ</mi><mn>0</mn></msub><mfrac><msub><mi>M</mi><mtext>ref</mtext></msub><mi>M</mi></mfrac></math><span class="eqn">eq. (8)</span></div>
</div>
<!-- paste the output of: deck.py code src/file.c --lines 70-82,99-106 --hl 73 --dim-comments --label "src/file.c @ 5569efd6" -->
```

Code and diffs are set at 15px (`.term.code`, `.term.diff`), smaller than body text: a full-width pane holds about 120 columns and 22 lines. Display equations are 30px; inline maths is 10% larger than the text around it, in STIX Two Math.

`styles/gallery.html` shows every other component, with the class names written on the slides.

## Diagrams

Loops and branches (such as a slice → build → audit → review → approve loop with a "next slice" arrow back) are hand-written SVG:

- colours: boxes `#f7f8ff` with stroke `#e5e7eb`; gate boxes `#fff4e5` with stroke `#fed7aa`; human boxes white with a 2.5px `#ea580c` stroke and an orange `YOU` tab
- arrows: `#5458c9` forward and `#ea580c` back, with `marker-end` arrowheads
- text: 17px bold `#45427a`, with 12.5px `#5f5d66` sub-labels

## Extras

None: every class here is in `CONTRACT.md`.
