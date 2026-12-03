/* slides engine: layout checker. Injected by `deck.py check` into a temporary copy of a deck,
   never shipped in a deck. Walks every slide with all reveals shown, measures it, and writes
   the findings as JSON into <script id="deck-check-result"> for deck.py to read from the DOM.

   Severity: "error" (broken: overflow, clipped content, failed image, a script error), "warn" (likely to look
   wrong or break a rule: gaps, off-centre, ragged columns, reveal count, small text,
   untraced numbers when the deck asks for sources), "info" (for the agent to look at). */
(async function () {
  "use strict";
  const T = Object.assign({ gap: 70, band: 100, center: 60, ragged: 120, minFont: 12, maxReveals: null, footZone: 40 }, window.__DECK_CHECK__ || {});
  const D = window.Deck;
  /* deck: findings that belong to no one slide (script errors, chart calls on a missing svg, fonts) */
  const result = { ok: true, slides: [], steps: [], errors: [], deck: [] };

  function finish() {
    const s = document.createElement("script");
    s.type = "application/json";
    s.id = "deck-check-result";
    s.textContent = JSON.stringify(result).replace(/</g, "\\u003c");
    document.body.appendChild(s);
  }
  if (!D) { result.ok = false; result.errors.push("window.Deck is missing: the engine did not run (see the console)."); finish(); return; }

  try { if (document.fonts && document.fonts.ready) await document.fonts.ready; } catch (e) { /* ignore */ }
  await new Promise((r) => setTimeout(r, 50));

  const cfg = D.config || {};
  const maxReveals = T.maxReveals ?? cfg.maxReveals ?? null;
  const trace = !!cfg.trace;

  /* Not content: notes, engine chrome, the part label, and decorations (the starfield, or anything marked data-decor) */
  const SKIP = "aside.notes, .foot, .deck-sources, .part, script, style, svg.stars, [data-decor]";
  function hidden(el) {
    const cs = getComputedStyle(el);
    return cs.display === "none" || cs.visibility === "hidden" || parseFloat(cs.opacity) === 0;
  }
  function desc(el) {
    let s = el.tagName.toLowerCase();
    if (el.id) s += "#" + el.id;
    if (el.classList.length) s += "." + Array.from(el.classList).slice(0, 3).join(".");
    const t = (el.textContent || "").trim().replace(/\s+/g, " ").slice(0, 40);
    return t ? `${s} "${t}"` : s;
  }
  const REPLACED = new Set(["IMG", "SVG", "CANVAS", "IFRAME", "VIDEO"]);

  /* Rectangles of visible content: text runs and replaced elements (not empty boxes). */
  function leafRects(root) {
    const rects = [];
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT, {
      acceptNode(n) {
        if (n.nodeType === 1) {
          if (n.matches(SKIP) || hidden(n)) return NodeFilter.FILTER_REJECT;
          if (REPLACED.has(n.tagName.toUpperCase())) {
            const r = n.getBoundingClientRect();
            if (r.width > 0 && r.height > 0) rects.push({ r, el: n });
            return NodeFilter.FILTER_REJECT;
          }
          return NodeFilter.FILTER_SKIP;
        }
        if (!n.textContent.trim()) return NodeFilter.FILTER_REJECT;
        const range = document.createRange();
        range.selectNodeContents(n);
        for (const r of range.getClientRects()) if (r.width > 0 && r.height > 0) rects.push({ r, el: n.parentElement });
        return NodeFilter.FILTER_REJECT;
      }
    });
    while (walker.nextNode()) { /* collect */ }
    return rects;
  }
  /* Boxes a viewer sees even when empty: a background, a border or a shadow. */
  function painted(el) {
    const cs = getComputedStyle(el);
    const alpha = (c) => { const m = c.match(/rgba?\(([^)]+)\)/); if (!m) return c === "transparent" ? 0 : 1; const v = m[1].split(/[ ,/]+/).filter(Boolean); return v.length > 3 ? parseFloat(v[3]) : 1; };
    if (alpha(cs.backgroundColor) > 0 || cs.backgroundImage !== "none" || cs.boxShadow !== "none") return true;
    return ["Top", "Right", "Bottom", "Left"].some((side) => parseFloat(cs[`border${side}Width`]) > 0 && cs[`border${side}Style`] !== "none" && alpha(cs[`border${side}Color`]) > 0);
  }
  function paintedRects(root) {
    const rects = [];
    root.querySelectorAll("*").forEach((el) => {
      if (el.closest(SKIP) || el.closest("svg") || hidden(el) || !painted(el)) return;
      const r = el.getBoundingClientRect();
      if (r.width > 0 && r.height > 0) rects.push({ r, el });
    });
    return rects;
  }
  function extent(rects) {
    if (!rects.length) return null;
    return {
      top: Math.min(...rects.map((x) => x.r.top)), bottom: Math.max(...rects.map((x) => x.r.bottom)),
      left: Math.min(...rects.map((x) => x.r.left)), right: Math.max(...rects.map((x) => x.r.right))
    };
  }
  function clippedByAncestor(el, slide) {
    for (let a = el.parentElement; a && a !== slide; a = a.parentElement) {
      const cs = getComputedStyle(a);
      if (cs.overflow !== "visible" || cs.overflowX !== "visible" || cs.overflowY !== "visible") return a;
    }
    return null;
  }

  for (let i = 0; i < D.slides.length; i++) {
    D.goto(i, 999);
    const sl = D.slides[i];
    const scale = sl.getBoundingClientRect().width / 1280 || 1;
    const px = (v) => Math.round(v / scale);
    const findings = [];
    const add = (sev, code, msg) => findings.push({ sev, code, msg });
    const title = sl.dataset.title || "";
    const kinds = ["title", "divider", "bleed"].filter((k) => sl.classList.contains(k));
    const nSteps = D.steps[i].length;
    result.steps.push({ steps: nSteps, iframe: !!sl.querySelector("iframe") });

    if (!title) add("warn", "no-title", 'Slide has no data-title (used in notes, checks and per-slide CSS).');
    if (maxReveals !== null && nSteps > maxReveals) add("warn", "reveals", `${nSteps} reveal steps; the deck allows ${maxReveals}.`);
    if (cfg.notes && !kinds.length && !sl.querySelector("aside.notes")) add("info", "no-notes", "No speaker notes.");

    const sr = sl.getBoundingClientRect();
    const cs = getComputedStyle(sl);
    const padB = parseFloat(cs.paddingBottom) * scale, padT = parseFloat(cs.paddingTop) * scale;
    const contentTop = sr.top + padT, contentBottom = sr.bottom - padB;

    /* Overflow past the slide edge, and content clipped inside a box */
    const reported = new Set();
    sl.querySelectorAll("*").forEach((el) => {
      if (el.closest(SKIP) || hidden(el)) return;
      if (el.closest("svg") && el.tagName.toLowerCase() !== "svg") return;
      if (el.tagName === "BR" || el.tagName === "WBR") return;
      const r = el.getBoundingClientRect();
      if (r.width === 0 && r.height === 0) return;
      const over = Math.max(sr.top - r.top, r.bottom - sr.bottom, sr.left - r.left, r.right - sr.right);
      if (over > 1 && !clippedByAncestor(el, sl)) {
        const key = "o" + desc(el);
        if (!reported.has(key)) { reported.add(key); add("error", "overflow", `${desc(el)} runs ${px(over)}px past the slide edge.`); }
      }
      const ecs = getComputedStyle(el);
      if (el.tagName !== "IFRAME" && !el.classList.contains("live-wrap")) {
        if (ecs.overflowY !== "visible" && el.scrollHeight - el.clientHeight > 2) add("error", "clipped", `${desc(el)} clips ${px(el.scrollHeight - el.clientHeight)}px of its content vertically.`);
        if (ecs.overflowX !== "visible" && el.scrollWidth - el.clientWidth > 2) add("error", "clipped", `${desc(el)} clips ${px(el.scrollWidth - el.clientWidth)}px of its content horizontally (a long word or token?).`);
      }
    });

    /* SVG labels and marks drawn outside their svg's viewport are clipped */
    sl.querySelectorAll("svg").forEach((svg) => {
      if (svg.closest(SKIP) || hidden(svg)) return;
      const r = svg.getBoundingClientRect();
      svg.querySelectorAll("text").forEach((t) => {
        if (!t.textContent.trim()) return;
        const b = t.getBoundingClientRect();
        const over = Math.max(r.left - b.left, b.right - r.right, r.top - b.top, b.bottom - r.bottom);
        if (over > 1) add("error", "svg-clipped", `SVG text "${t.textContent.trim().slice(0, 30)}" in ${desc(svg)} is cut off by ${px(over)}px (widen the viewBox or the label column).`);
      });
    });

    /* Text and images that run past the slide's own edge (the slide clips them) */
    leafRects(sl).forEach(({ r, el }) => {
      if (!el || el.closest("svg") || (el !== sl && getComputedStyle(el).overflow !== "visible") || clippedByAncestor(el, sl)) return;
      const over = Math.max(sr.left - r.left, r.right - sr.right, sr.top - r.top, r.bottom - sr.bottom);
      const key = "t" + desc(el);
      if (over > 1 && !reported.has(key)) { reported.add(key); add("error", "overflow", `Text or image in ${desc(el)} runs ${px(over)}px past the slide edge (a long word or token?).`); }
    });

    /* Images: failed loads and distorted aspect ratios */
    sl.querySelectorAll("img").forEach((img) => {
      if (!img.complete || img.naturalWidth === 0) { add("error", "image", `Image failed to load: ${img.getAttribute("src")}`); return; }
      const r = img.getBoundingClientRect();
      const fit = getComputedStyle(img).objectFit;
      if (r.height > 0 && fit !== "contain" && fit !== "cover" && fit !== "scale-down") {
        const want = img.naturalWidth / img.naturalHeight, got = r.width / r.height;
        if (Math.abs(got / want - 1) > 0.03) add("warn", "stretched", `Image ${img.getAttribute("src")} is drawn at ${got.toFixed(2)}:1 but is ${want.toFixed(2)}:1.`);
      }
      if (!img.getAttribute("alt")) add("info", "alt", `Image ${img.getAttribute("src")} has no alt text.`);
    });

    /* Text too small to read from the back of a room */
    const small = new Map();
    leafRects(sl).forEach(({ el }) => {
      if (!el || el.closest("svg")) return;
      const fs = parseFloat(getComputedStyle(el).fontSize);
      if (fs < T.minFont) small.set(desc(el), fs);
    });
    /* SVG text is drawn at its font size times the svg's scale (viewBox to rendered size) */
    sl.querySelectorAll("svg").forEach((svg) => {
      const vb = svg.viewBox && svg.viewBox.baseVal;
      if (svg.closest(SKIP) || hidden(svg) || !vb || !vb.width || !vb.height) return;
      const r = svg.getBoundingClientRect();
      const k = Math.min(r.width / vb.width, r.height / vb.height) / scale;
      svg.querySelectorAll("text").forEach((t) => {
        if (!t.textContent.trim() || hidden(t)) return;
        const fs = Math.round(parseFloat(getComputedStyle(t).fontSize) * k * 10) / 10;
        if (fs < T.minFont) small.set(`SVG text "${t.textContent.trim().slice(0, 30)}" in ${desc(svg)}`, fs);
      });
    });
    small.forEach((fs, d) => add("warn", "small-text", `${d} is ${fs}px (minimum ${T.minFont}px).`));

    /* Empty space and balance */
    const leaves = leafRects(sl);
    const boxes = paintedRects(sl);
    const visible = leaves.concat(boxes);
    const ext = extent(visible);
    if (ext && !kinds.includes("bleed")) {
      if (sl.querySelector(".foot") && ext.bottom > sr.bottom - T.footZone * scale) add("warn", "footer", "Content reaches into the footer.");
      const srcLine = sl.querySelector(".deck-sources");
      if (srcLine && ext.bottom > srcLine.getBoundingClientRect().top - 4) add("warn", "sources", "Content reaches into the source line above the footer.");
    }
    if (ext && !kinds.length && sl.dataset.check !== "nogap") {
      const gap = contentBottom - ext.bottom;
      if (px(gap) > T.gap) add("warn", "gap", `${px(gap)}px of empty space below the content (threshold ${T.gap}px). Fill, enlarge, or rebalance.`);
      /* Full-width empty bands inside the slide: merge the vertical extents of all content and look for holes */
      const iv = visible.map((x) => [x.r.top, x.r.bottom]).sort((p, q) => p[0] - q[0]);
      const merged = [];
      iv.forEach(([t, b]) => {
        if (merged.length && t <= merged[merged.length - 1][1]) merged[merged.length - 1][1] = Math.max(merged[merged.length - 1][1], b);
        else merged.push([t, b]);
      });
      for (let j = 1; j < merged.length; j++) {
        const hole = merged[j][0] - merged[j - 1][1];
        if (px(hole) > T.band) add("warn", "band", `${px(hole)}px empty band across the slide, from y=${px(merged[j - 1][1] - sr.top)} to y=${px(merged[j][0] - sr.top)} (threshold ${T.band}px).`);
      }
    }
    /* Large boxes with little in them (info: the agent decides from the screenshot) */
    boxes.forEach(({ r, el }) => {
      if (px(r.height) < 180 || el.classList.contains("live-wrap")) return;
      const inner = extent(leafRects(el));
      if (inner && (inner.bottom - inner.top) / r.height < 0.5) add("info", "hollow", `${desc(el)} is ${px(r.height)}px tall but its content fills ${Math.round(100 * (inner.bottom - inner.top) / r.height)}% of it.`);
    });
    if (ext && (kinds.includes("title") || kinds.includes("divider") || sl.dataset.check === "center")) {
      const above = ext.top - sr.top, below = sr.bottom - ext.bottom;
      if (Math.abs(px(above - below)) > T.center) add("warn", "off-centre", `Content sits off vertical centre: ${px(above)}px above, ${px(below)}px below.`);
    }

    /* Side-by-side columns whose tops align but whose content ends at very different heights */
    if (!kinds.length && sl.dataset.check !== "noragged") {
      sl.querySelectorAll("*").forEach((box) => {
        if (box.closest(SKIP) || box.closest("svg") || hidden(box)) return;
        const d = getComputedStyle(box).display;
        if (!/grid|flex/.test(d)) return;
        const kids = Array.from(box.children).filter((k) => !k.matches(SKIP) && !hidden(k));
        if (kids.length < 2) return;
        const rs = kids.map((k) => k.getBoundingClientRect());
        const sideBySide = rs.every((r, j) => j === 0 || (r.left >= rs[j - 1].right - 2 && Math.abs(r.top - rs[0].top) < 2 * scale));
        if (!sideBySide || px(box.getBoundingClientRect().height) < 200) return;
        const exts = kids.map((k) => extent(leafRects(k))).filter(Boolean);
        if (exts.length < 2) return;
        const tops = exts.map((e) => e.top), bots = exts.map((e) => e.bottom);
        if (px(Math.max(...tops) - Math.min(...tops)) < 20 && px(Math.max(...bots) - Math.min(...bots)) > T.ragged) {
          add("warn", "ragged", `Columns in ${desc(box)} start together but end ${px(Math.max(...bots) - Math.min(...bots))}px apart.`);
        }
      });
    }

    sl.querySelectorAll("[data-source]").forEach((e) => { if (!e.dataset.source.trim()) add("warn", "empty-source", `${desc(e)} has an empty data-source.`); });

    /* Numbers on the slide with no data-source (the trace-or-gap rule for decks) */
    /* Identifiers are names, not claims: letters glued to digits (ABC26, v1.6, r01, α2), and a hyphenated
       name whose letters include a capital (F-20, COVID-19), unless it follows a number, where it is a range
       ("10 MB-20 MB", "10 km-20 km"). When unsure, count the number: a needless warning costs an
       annotation, a missed one costs a wrong slide. The previous text node's tail gives the context, so a
       range split by markup ("<b>10</b> MB-20 MB") is still read as a range. */
    const ID_HYPHEN = /(?<![\p{L}\d_.])(?<!\d\s*)[\p{L}_]*\p{Lu}[\p{L}_]*[-‑]\d[\p{L}\d_]*(?:[-.‑]?\d[\p{L}\d_]*)*/gu;
    const ID = /(?<![\p{L}\d_.])\p{L}[\p{L}_]*(?:\.?\d[\p{L}\d_]*)+/gu;
    const NUM = /(?<![\p{L}\d_])\d+(?:[.,]\d+)*/gu;
    const blank = (s) => " ".repeat(s.length);
    /* Mask names left to right on the progressively masked text, so a name already recognised
       (F-20, ABC2026) can never look like a number in front of the next one (COVID-19) */
    function maskNames(t, from = 0) {   /* masks only names that start at or after `from`; earlier text is context */
      let out = t.replace(ID, (m, off) => (off >= from ? blank(m) : m)), pos = from;
      for (;;) {
        const re = new RegExp(ID_HYPHEN.source, "gu");
        re.lastIndex = pos;
        const m = re.exec(out);
        if (!m) return out;
        out = out.slice(0, m.index) + blank(m[0]) + out.slice(m.index + m[0].length);
        pos = m.index + m[0].length;
      }
    }
    /* Is this text actually rendered? It has boxes (no display:none on it or any ancestor, and display:contents
       parents are fine), it isn't visibility:hidden (inherited), and no ancestor is fully transparent. */
    function isShown(textNode, el) {
      const r = document.createRange();
      r.selectNodeContents(textNode);
      if (!r.getClientRects().length) return false;
      if (getComputedStyle(el).visibility === "hidden") return false;
      for (let a = el; a && a !== sl.parentElement; a = a.parentElement) if (parseFloat(getComputedStyle(a).opacity) === 0) return false;
      return true;
    }
    // A MathML subscript is part of a symbol's name (the 0 of tau_0, the 200 of M_200), not a quantity.
    function isSubscript(el) {
      let node = el.closest("mn");
      if (!node) return false;
      while (node.parentElement && node.parentElement.localName === "mrow") node = node.parentElement;   /* <msub><mi>M</mi><mrow><mn>200</mn></mrow></msub> */
      const box = node.parentElement;
      return !!box && (box.localName === "msub" || box.localName === "msubsup") && box.children[1] === node;
    }
    const untraced = [];
    const tw = document.createTreeWalker(sl, NodeFilter.SHOW_TEXT);
    const BLOCK = "p, li, dt, dd, td, th, h1, h2, h3, h4, h5, h6, figure, figcaption, blockquote, div, section, header, footer, aside";
    let tail = "", block = null;
    while (tw.nextNode()) {
      const n = tw.currentNode, p = n.parentElement;
      if (!p || p.closest(SKIP) || !n.textContent.trim() || !isShown(n, p)) continue;   /* only rendered text gives context */
      const b = p.closest(BLOCK);
      if (b !== block) { block = b; tail = ""; }          /* context runs within one block of text only */
      if (n.previousSibling && n.previousSibling.nodeName === "BR") tail = "";   /* and stops at a line break */
      const ctx = tail + " ";   /* a space, so text from two nodes never glues into one token */
      const text = maskNames(ctx + n.textContent, ctx.length);   /* this node masked once, seen with its (already masked) context */
      tail = text.slice(ctx.length).trimEnd().slice(-4);
      if (p.closest("[data-nosource], code, pre, .term, .cmd, .eqn")) continue;
      if (isSubscript(p)) continue;
      const traced = p.closest("[data-source]");
      if (traced && traced.dataset.source.trim()) continue;
      for (const m of text.matchAll(NUM)) if (m.index >= ctx.length) untraced.push(m[0]);
    }
    if (untraced.length) add(trace ? "warn" : "info", "untraced", `Numbers with no data-source: ${Array.from(new Set(untraced)).join(", ")}`);

    (D.problems || []).forEach((pr) => {
      const el = pr.id && document.getElementById(pr.id);
      if (el && sl.contains(el)) { add("error", "chart-data", pr.msg); pr.placed = true; }
    });

    findings.forEach((f) => { if (f.sev === "error") result.ok = false; });
    result.slides.push({ n: i + 1, title, steps: nSteps, findings });
  }
  D.goto(0, 0);

  (D.problems || []).forEach((pr) => { if (!pr.placed) result.deck.push({ sev: "error", code: "chart-data", msg: pr.msg }); });
  /* Collected by the listener deck.py puts first in <head>: an exception stops the rest of its script */
  (window.__DECK_ERRORS__ || []).forEach((msg) => result.deck.push({ sev: "error", code: "script", msg }));
  if (document.fonts) document.fonts.forEach((f) => {
    if (f.status === "error") result.deck.push({ sev: "warn", code: "font", msg: `The font "${f.family}" (${f.weight}) failed to load; the check measured a fallback font.` });
  });
  if (result.deck.some((f) => f.sev === "error")) result.ok = false;
  finish();
})();
