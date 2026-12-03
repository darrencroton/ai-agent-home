# Authoring a deck

How a deck file is put together, and how to fix what `deck.py check` finds. Components and their markup are in the style's `STYLE.md`. The names every style shares are in `styles/CONTRACT.md`.

## Anatomy

`deck.py new` writes one HTML file. Its blocks, in order:

| Block | Edit? | Holds |
|---|---|---|
| `<!-- slides:engine-css -->` … `<!-- /slides:engine-css -->` | No (`deck.py update-engine`) | Stage, reveals, chrome, print rules |
| `<!-- slides:style name="…" -->` … `<!-- /slides:style -->` | No (`deck.py restyle`) | The style: tokens and components |
| `<style id="deck-local">` | Yes | This deck's own CSS, scoped per slide with `[data-title="…"]` |
| `<script type="application/json" id="deck-config">` | Yes | Settings (below) |
| `<div id="deck"><div id="stage">` … | Yes | The slides: one `<section class="slide">` each |
| `<script id="deck-data">` | Yes | The numbers behind charts, each line ending `// src: …` |
| `<!-- slides:engine-js -->` … | No | Navigation, notes, footer, sources, charts API |
| `<script id="deck-charts">` | Yes | Calls to `Deck.charts.*` (runs after the engine) |

Put images, screenshots and embedded pages in `assets/` beside the deck, and refer to them as `assets/<file>`. To trim a figure's margins or shrink a large image, use whatever image tool the machine has, without installing one:

- macOS: `sips --cropToHeightWidth 900 1200 in.png --out assets/out.png` crops around the centre; `sips -Z 1600 in.png --out assets/out.png` caps the longest side.
- ImageMagick, where installed: `magick in.png -gravity center -crop 1200x900+0+0 assets/out.png`; `magick in.png -resize 1600x1600 assets/out.png`.

Write the result into `assets/`; never edit the source image in place.

A CSS crop also works. Give the image a fixed box and use `object-fit: cover` with `object-position`, for example `<img src="assets/fig.png" style="width: 520px; height: 360px; object-fit: cover; object-position: 50% 30%;">`. That only hides part of the image: the full file is still published. Crop the file itself (above) when the hidden part must not be published. `check` reports any local reference that is missing, or that points outside the deck folder.

## deck-config

```json
{ "footer": "Speaker Name, Institution", "numbers": true, "footerOnTitle": false,
  "notes": true, "showSources": false, "maxReveals": 3, "trace": false, "help": "" }
```

- `footer`: left footer text (`""` for none).
- `numbers`: slide number on the right, with no total.
- `footerOnTitle`: also show the footer on `.title` slides.
- `notes`: the N key toggles the notes panel.
- `showSources`: print each slide's `data-source` values in a line above the footer.
- `maxReveals` and `trace` are read only by `deck.py check`:
  - `maxReveals`: warn when a slide has more reveal steps than this.
  - `trace`: warn (rather than only note) about numbers that have no source.
- `help`: the first-key hint (`""` for the default).

## Slides

```html
<section class="slide" data-title="Usage by team">          <!-- data-title: unique, short; used by notes, checks, CSS -->
  <div class="part"><b>Part 1</b> · The pilot</div>           <!-- optional part label -->
  <header>
    <div class="kicker">You told us</div>
    <h2>Engineers use the platform far more often than managers</h2>   <!-- the claim -->
    <p class="lead">Optional one-line lead.</p>
  </header>
  … body …
  <aside class="notes">What to say; the transition to the next slide.</aside>
</section>
```

Slide classes:

- `title`: the title slide.
- `divider`: a part divider.
- `bleed`: no padding, for full-slide embeds.
- `spread`: share the leftover height evenly between the blocks.

Slide attributes:

- `data-foot="off"`: no footer on this slide.
- `data-check="nogap"`, `"noragged"` or `"center"`: tell the checker a layout is intended. These silence only the gap, ragged-column and centring checks; overflow, clipping and footer collisions are always checked.

Mark a purely decorative element with `data-decor`, as the starfield's `svg.stars` is, so the checker ignores it when measuring the content.

## Reveals

Add `class="frag" data-frag="n"` to any element. It appears at step n, and elements with the same n appear together. Step numbers can skip (1, 3); the steps are counted in order. Group reveals by idea, not by element, and keep within the deck's `maxReveals`. For an SVG element, `frag` fades without the slide-up.

Unrevealed content keeps its space, so a slide's layout is the same at every step. It can't be clicked or tabbed to until it appears.

In the URL, `#5` opens slide 5, `#5.2` opens it with two steps shown, and `#5.99` shows all its steps. `deck.py check` and `pdf` use this to render each state.

## Sources

- Put `data-source="<where it is from>"` on the smallest element that holds the number: a `.big`, a `td`, a `strong`, or a chart's `svg`.
- A good source is `findings.md, section 3`, `survey.csv, column F (58 rows)`, `decisions.md, D18`, `ledger.md:12`, or a URL.
- Prefer file names relative to the work over absolute paths. `deck.py public` strips `data-source` from public copies anyway.
- An empty `data-source=""` is not a source: the checker warns about it.
- Use `data-nosource` for numbers that are not claims (dates, clock times, list labels). Some names are recognised as names, not numbers, and need no annotation:
  - letters joined directly to digits (`ABC26`, `D58`, `v1.6`, `r01`, in any alphabet)
  - a hyphenated name whose letters include a capital (`F-20`, `COVID-19`)

  Anything else is counted, including a number with a unit after it (`78k`, `24.3M`) or a lowercase hyphenation (`km-20`), so when in doubt the checker warns.
- Numbers inside `code`, `pre` and `.term` are treated as illustrations and are not checked. Numbers in equations (`<math>`) are checked, except subscripts and `.eqn` labels.
- In `deck-data`, end each value's line with `// src: …`. `deck.py facts` lists both kinds for the numbers check. Quotes in these notes must come in pairs (`"By day"`, not an apostrophe), and the script must stay plain data: `deck.py public` removes notes only from data-like scripts (values, strings, comments and arithmetic, with no regular expressions, `${…}` or `++`), and keeps any other script exactly as it is and reports it.

## Equations, code and diffs

Technical decks show the equation, the code that implements it, and the change. Each has a component, and each is a quotation that the numbers check compares with its source.

**Equations** are native MathML. Chrome draws it with no library and no network, so it works offline and in the PDF. Write `<math display="block">` inside `.eq` for a display equation, with an `.eqn` label giving its number in the source, and plain `<math>` inline. Put `data-source` on the element that holds them (the paper, section and equation number), because the numbers in `<mn>` are checked like any others (the `.eqn` label and subscripts such as the 0 of τ₀ are taken as names). Keep inline maths in body-size text (18px or more): sub- and superscripts render at about 70% and `check` flags anything under 12px. Copy an equation from the source paper exactly, including its sign. If you read it differently from how it is printed, say so on the slide. Write a prime as `<mi>γ</mi><mo>′</mo>`, not inside `<msup>`: the prime character is already raised, so a superscript lifts it twice.

```html
<div class="eq"><math display="block"><msub><mi>t</mi><mtext>reinc</mtext></msub><mo>=</mo><mi>γ</mi><mo>′</mo><mfrac><mrow><msup><mn>10</mn><mn>10</mn></msup><msub><mi>M</mi><mo>⊙</mo></msub></mrow><msub><mi>M</mi><mtext>vir</mtext></msub></mfrac></math><span class="eqn">eq. (8)</span></div>
```

**Code excerpts and diffs** come from `deck.py code`, never retyped. It reads a local copy of the file and prints a `.term.code` pane: the lines verbatim and HTML-escaped, line numbers, a `⋮` line between ranges, `--hl` lines highlighted, and `--dim-comments` dimming whole-line comments (lines that start with `#`, `//`, `/*`, `*`, `--`, `%`, `;` or `"""`, but not C preprocessor lines such as `#define`; a highlighted line is never dimmed). `--diff OLD NEW` prints a `.term.diff` pane, a unified diff with `--context` lines of context (default 1), and `--hunks` picks which hunks to show. Files that differ only in line endings or the final newline are refused: say that in words. Paste the output into the slide. It also prints the pane's width at 15px, so you can choose the layout before checking.

- Copy the file at the commit the deck describes into `build/` first (for example `git show <commit>:<path>` over ssh), and pass `--label "<path in the repository> @ <commit>"`. The label goes in the bar and in the pane's `data-source`.
- For prose sources with long lines (LaTeX, Markdown), add `--wrap`: each line wraps with continuation lines hanging under its text, not under the line numbers.
- Show the few lines that carry the slide's claim, at most about 22 lines. Cut the rest with ranges rather than shrinking the font: 15px is already below body size, and 13px is the floor for code.
- Describe a diff as what it is ("unified diff, one line of context"), not as a command you did not run. If you leave hunks out, say which on the slide or in a caption.
- Numbers inside panes are not checked for sources, so the numbers check compares every excerpt and diff with the file, line by line.
- In a kicker, wrap a path in `<span class="path">` or `<code>` so the kicker's capitals don't change it.

## Charts

`Deck.charts` draws into an `<svg id="…" width="100%">`. Colours come from the style's `--chart-1` to `--chart-6` and `--chart-highlight`.

```js
Deck.charts.hbar("concerns", [["Cost", 23], ["Training time", 18]], { total: 40 });
//   options: labelWidth 270, barMax 200, rowHeight 32, highlight 0 (index drawn in the highlight colour; null for none), format(v)
Deck.charts.hist("conf", [1, 3, 8, 6, 4], { title: "Confidence, 1 to 5", subtitle: "22 answered · average 3.4" });
//   options: labels (x ticks, default 1..n), color, barWidth 58, gap 14
Deck.charts.stacked("freq", [["Engineers", [9, 4, 2, 1, 0]]], ["Daily", "Weekly", "Monthly", "Tried", "Never"], { darkText: [2, 3] });
//   options: colors, labelWidth 210, barWidth 530, rowHeight 76, barHeight 46, unit "people", darkText (segment indices with dark labels)
```

Each helper sets a `viewBox` if the svg has none. Every mark has a hover tooltip.

For diagrams (loops, branches, ladders with arrows), write SVG by hand:

- Use a `viewBox`, `role="img"` and an `aria-label`.
- Take colours from the style's palette (the style's `STYLE.md` → *Diagrams*).
- Use the body font, and put `marker-end` arrows on the paths.
- Keep text at 12px or more as drawn: `check` scales SVG text by the svg's size, and warns.

## Embedded pages

To show a live page (a tool, an interactive figure) inside the deck:

```html
<section class="slide bleed" data-title="Demo, live">
  <div class="live-wrap"><iframe data-src="assets/demo.html" title="The finished page, live"></iframe></div>
  <span class="live live-corner">Live: demo</span>
</section>
```

The page needs to:

- **Load lazily.** `data-src` loads the page only when its slide is reached. This `data-src` belongs to the iframe; it is not the source attribute.
- **Fit the slide.** Scale it with CSS on the iframe in `#deck-local`. For example, a 1477×787 page fills the slide with `width: 1477px; height: 787px; transform: scale(0.8666); transform-origin: 0 0`.
- **Work offline.** It must be self-contained (scripts and data inline).
- **Hand keys back to the deck.** Add this to the embedded page:

```html
<script>
document.addEventListener("keydown", function (e) {
  var t = e.target && e.target.tagName;
  if (t === "SELECT" || t === "INPUT" || t === "TEXTAREA" || e.metaKey || e.ctrlKey || e.altKey) return;
  var keys = ["ArrowRight", "ArrowLeft", "ArrowUp", "ArrowDown", "PageDown", "PageUp", " ", "Enter", "Backspace", "Home", "End", "f", "F", "n", "N"];
  if (window.parent !== window && keys.indexOf(e.key) >= 0) { e.preventDefault(); window.parent.postMessage({ deckKey: e.key }, "*"); }
});
</script>
```

Moving the mouse off the iframe also returns the keyboard to the deck. The deck listens only to frames on the current slide.

`check` confirms that the embedded file exists, and its screenshots show the page as loaded. Always put a still of the page on the slide before it, as the fallback.

## Fixing what check finds

| Finding | Usual fixes, in order of preference |
|---|---|
| `script`, `chart-data` (error, reported for the deck or a slide) | A script threw an exception, which also stops the scripts after it in that block, or a chart call names no `<svg>` or has bad data. Fix the call the message names. |
| `font` (warning, for the deck) | A font failed to load, so the check measured a fallback font. Fix the style's font file before trusting the layout. |
| `overflow`, `clipped` (error) | Cut words. Then use a smaller component (`.card.mini`, `ul.tight`). Then reduce the font size for that slide only. Never let text run under the footer. |
| `gap`: space below the content | Add `.spread` to the slide. Or let the main block grow (`.grow` with content that fills, such as a larger chart or figure). Or add the missing callout or banner the slide needs. Or move content up from a crowded neighbour. |
| `band`: a hole between blocks | Usually a `.push` element or a vertically centred grid. Use `.spread`, or remove `align-items: center`, or put the parts closer together. |
| `ragged`: columns end far apart | Balance their content, stretch the shorter column's last box (`flex: 1`), or centre the columns on each other deliberately (`align-items: center`). |
| `off-centre` (title, divider) | Rebalance the margins between the title group's parts. Don't add space only at the top. |
| `hollow` (note) | A big box with little inside: shrink it, centre its content, or fill it with the evidence it should hold. |
| `reveals` | Merge steps that are one idea. Drop reveals on slides that move fast. |
| `small-text` | Raise it to at least 12px (labels) or 18px (body). Cut words if that overflows. |
| `untraced` | Add `data-source`, or `data-nosource` if the number is not a claim. |
| `stretched` | Remove the fixed width or height, or use `object-fit: contain`, or re-crop the image to the shape it is shown at. |
| `footer`, `sources` | The content is too tall: cut, or use `.spread` with less content. |

Thresholds can be changed per run (`--gap`, `--band`, `--min-font`, `--max-reveals`), but prefer fixing the slide.
