# Style contract

A style is a folder `styles/<name>/` holding:

- `style.css`: tokens (CSS custom properties) and every component below. Its first comment line is `/* Style: <name> (<one-line description>)`, which `deck.py styles` lists.
- `STYLE.md`: the style's character, when to use it, its palette and type, and a snippet for each component.

A deck written against these class names can be restyled with `deck.py restyle` and keep its structure. A style should implement every component below. Any it can't support goes under *Not supported* in its `STYLE.md`, so an agent knows not to use it with that style. A style may add components of its own. A deck that uses them won't restyle cleanly, so list them under *Extras* in `STYLE.md`.

## Engine boundary

The engine (`engine/deck.css`, `engine/deck.js`) owns the stage size (1280×720), slide stacking, reveals, the chrome (progress bar, help hint, notes panel), the footer and source-line positions, embed loading and the print rules. A style must not change these. It sets their look through tokens and colours:

| Token | Used for |
|---|---|
| `--page-bg` | Behind the stage (letterboxing) |
| `--slide-bg`, `--slide-radius`, `--slide-pad` | The slide |
| `--progress` | Progress bar and notes-panel rule |
| `--chart-1` … `--chart-6`, `--chart-highlight` | Chart helpers and tallies |
| `--mono`, `--math` | Code panes and equations (set them even if the style changes nothing else about them) |

It also colours `.foot` and `.deck-sources`.

## Components

**Type and layout**

- `header` (inside a slide), with `.kicker` (links, `.path` and `code` allowed, kept in their own case), `h2`, `.lead`
- `p`, `li`, `strong`, `a`, `code`, `.cmd`, `.muted`, `.footnote`, `.tag`, `.bigq`
- `.grid` with `.g2`, `.g3`, `.g4`; `.grow`, `.stack`, `.center`, `.push`; `.slide.spread` (even vertical spacing; `.push` is inert inside it)

**Lists**

- `ul.tight`, `ol.tight`, `ol.steps`, `ul.rows`, `ol.numlist` (+ `li.key`), `ol.bigsteps`, `ul.xlist`, `ul.checklist`

**Boxes**

- `.card` (+ `.card-feature`, `.card.mini` with `h3`), `.callout` (+ `.callout-warm`)
- `.banner`, `.quote-banner` (+ `.src`), `.rule`, `.rule-banner` (+ `p`, `.src`, `.rule`)
- `.stat` (+ `.big`, `.big small`), `.tiles`, `.bignum` (+ `small`), `.question` (+ `p`)
- `.hcards` / `.hcard`, with `.head` (`.h1` … `.h4`, `.n`, `.t`, `.m`), `.body`, `.lbl`, `.foot-row`
- `.status` (+ `.good`, `.mixed`, `.bad`), `.badge`, `.live`, `.chips`

**Tables**

- `table.matrix` (first cell of each row is the row label)
- `table.data` (+ `td.num`, `th.num`, `tr.key`)

**Relations**

- `.map` with `.row`, `.q`, `.arrow`, `.a`
- `.flow` with `.node` (+ `.gate`, `.human`, `small`), `.arr`, and `.flow-label`
- `.vs` (+ `.who`), `.tally`

**Panes**

- `.pair`
- `.term` (+ `.bar` with `i` and `span`, `pre`, `.ok`, `.add`, `.del`, `.dim`, `.hl`)
- `.term.code` and `.term.diff`, the panes `deck.py code` writes (+ `.bar .path`, `.ln`, `.gap`; `.term.code.wrap` from `--wrap`, with each line a `.cl` and the line-number width in `--ln` on `pre`, wraps long lines under the text)
- `.pane-paper` (+ `.bar`, `.page`)
- `.shot` (+ `.bar`, `img`)
- `.figure` (+ `img`, `figcaption`), `.cap`

**Equations**

- `math` (native MathML, inline or `display="block"`), `.eq` (+ `.eqn`)

**Charts**

- `.chart-title`, `.chart-sub`, and the SVG text classes the chart helpers emit: `.bar-label`, `.bar-value`, `.bar-count`, `.bar-inside` (+ `.dark`), `.axis-label`, `.axis-line`, `.chart-svg-title`, `.mark`

**Slide types**

- `.slide.title`, with `svg.stars`, `.eyebrow`, `h1`, `.sub`, `.chips`, `.speaker` (`.name`, `.aff`)
- `.slide.divider`, with `.pnum`, `.pname`
- `.part` (+ `b`)
- `.slide.bleed`, with `.live-wrap` and `.live-corner`

## Adding a style

1. Copy `styles/indigo/` to `styles/<name>/`, and change the first comment line of `style.css`.
2. Change the tokens first: colours, fonts, radius. Then rework the components that should look different. Keep the class names. Keep body text at 18px or more, and nothing under 12px.
3. Build and check the gallery. `styles/gallery.html` exercises every component above:

   ```bash
   python3 scripts/deck.py gallery --style <name> --out <scratch folder>/gallery-<name>
   python3 scripts/deck.py check <scratch folder>/gallery-<name>/gallery-<name>.html --shots all
   ```

   It must have no errors. Look at every screenshot, comparing with indigo's gallery where helpful.
4. Write `STYLE.md`: its character, when to use it, the palette, the type, and anything that differs from indigo.
5. If the style can't support a component, say so in `STYLE.md` under *Not supported*.
