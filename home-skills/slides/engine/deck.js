/* slides engine: navigation, reveals, notes, footer, sources, embeds, charts.
   Style-neutral. Reads its settings from <script type="application/json" id="deck-config">.
   Exposes window.Deck so the deck's own scripts (charts) and deck.py (check, pdf) can drive it.

   Keys: → ↓ space Enter PageDown = next · ← ↑ Backspace PageUp = back · Home / End
         F = full screen · N = speaker notes (when config.notes is true)
   URL:  #3 opens slide 3; #3.2 opens it with two reveal steps shown; #3.99 shows them all. */
(function () {
  "use strict";

  const DEFAULTS = {
    footer: "",            // left footer text; "" for none
    numbers: true,         // slide number on the right of the footer (no total)
    footerOnTitle: false,  // footer on slides with class "title"
    notes: true,           // N toggles the speaker-notes panel
    showSources: false,    // print each slide's data-source values in a small line above the footer
    help: ""               // hint shown until the first key press; "" for the default
  };
  let config = Object.assign({}, DEFAULTS);
  const cfgEl = document.getElementById("deck-config");
  if (cfgEl) {
    try { config = Object.assign(config, JSON.parse(cfgEl.textContent)); }
    catch (e) { console.error("deck-config is not valid JSON:", e); }
  }

  const NS = "http://www.w3.org/2000/svg";
  function svgEl(tag, attrs, parent, text) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (text !== undefined) e.textContent = text;
    if (parent) parent.appendChild(e);
    return e;
  }
  function cssVar(name, fallback) {
    const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
    return v || fallback;
  }
  /* The chart's <svg>, or null after recording a problem (a mistyped id must not stop the other charts) */
  function svgOf(target, chart) {
    const svg = typeof target === "string" ? document.getElementById(target) : target;
    if (svg instanceof SVGSVGElement) return svg;
    problems.push({ id: null, msg: `${chart}: no <svg> element with id "${target}"; chart not drawn` });
    console.warn(`${chart}: no <svg> with id "${target}"`);
    return null;
  }

  /* ---------- Charts (colours come from the style's --chart-* variables) ---------- */
  const palette = () => [1, 2, 3, 4, 5, 6].map((i) => cssVar(`--chart-${i}`, ["#5458c9", "#7b7fe6", "#b9bcf2", "#fdba8c", "#ea580c", "#45427a"][i - 1]));
  /* Chart data problems: logged, and kept in Deck.problems so deck.py check reports them as errors. */
  const problems = [];
  function problem(svg, msg) {
    problems.push({ id: svg.id, msg });
    console.warn(msg);
  }
  const isCount = (v) => typeof v === "number" && isFinite(v) && v >= 0;
  /* Colours for n series: the palette, or opts.colors; more series than colours is an authoring error. */
  function colorsFor(n, given, where) {
    const c = given || palette();
    if (n > c.length) problems.push({ id: where.split(" ")[1], msg: `${where}: ${n} series but only ${c.length} colours; pass opts.colors (colours repeat).` });
    return Array.from({ length: n }, (_, i) => c[i % c.length]);
  }
  /* Width of a label in px, measured with the font its SVG class will use (works on hidden slides). */
  const measureCtx = document.createElement("canvas").getContext("2d");
  function textWidth(text, cls, svg) {
    const probe = svgEl("text", { class: cls, visibility: "hidden" }, svg, "x");
    const cs = getComputedStyle(probe);
    measureCtx.font = `${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
    probe.remove();
    return measureCtx.measureText(String(text)).width;
  }

  /* Horizontal bars. rows: [[label, value], ...]. opts.total adds "of N" to tooltips;
     opts.highlight is the index drawn in --chart-highlight (default 0; null for none). */
  function hbar(target, rows, opts = {}) {
    const svg = svgOf(target, "hbar");
    if (!svg) return;
    if (!Array.isArray(rows) || !rows.every((d) => Array.isArray(d) && isCount(d[1]))) { problem(svg, `hbar ${svg.id}: rows must be [label, number >= 0] pairs; chart not drawn`); return; }
    const labelW = opts.labelWidth ?? 270, barMax = opts.barMax ?? 200, rowH = opts.rowHeight ?? 32, top = 6;
    const hi = opts.highlight === undefined ? 0 : opts.highlight;
    const base = opts.color || cssVar("--chart-2", "#7b7fe6");
    const hiColor = opts.highlightColor || cssVar("--chart-highlight", "#ea580c");
    if (!svg.getAttribute("viewBox")) svg.setAttribute("viewBox", `0 0 ${labelW + barMax + 60} ${top * 2 + rows.length * rowH}`);
    const max = Math.max(0, ...rows.map((d) => d[1])) || 1;   /* all-zero series: draw no bars, not NaN */
    rows.forEach(([label, v], i) => {
      const y = top + i * rowH;
      svgEl("text", { x: labelW - 12, y: y + rowH / 2 + 6, "text-anchor": "end", class: "bar-label" }, svg, label);
      const w = v > 0 ? Math.max(3, (v / max) * barMax) : 0;   /* a zero draws no bar; a tiny value stays visible */
      const g = svgEl("g", { class: "mark" }, svg);
      svgEl("rect", { x: labelW, y: y + 6, width: w, height: rowH - 12, rx: 4, fill: i === hi ? hiColor : base }, g);
      svgEl("title", {}, g, opts.total ? `${label}: ${v} of ${opts.total}` : `${label}: ${v}`);
      svgEl("text", { x: labelW + w + 8, y: y + rowH / 2 + 6, class: "bar-value" }, svg, opts.format ? opts.format(v) : `${v}`);
    });
  }

  /* Vertical histogram of counts. opts.labels are the x tick labels (default 1..n). */
  function hist(target, counts, opts = {}) {
    const svg = svgOf(target, "hist");
    if (!svg) return;
    if (!Array.isArray(counts) || !counts.every(isCount)) { problem(svg, `hist ${svg.id}: counts must be finite numbers >= 0 (not strings); chart not drawn`); return; }
    const left = 20, bottom = opts.title ? 250 : 200, h = 170, bw = opts.barWidth ?? 58, gap = opts.gap ?? 14;
    const color = opts.color || cssVar("--chart-1", "#5458c9");
    const labels = opts.labels || counts.map((_, i) => String(i + 1));
    if (!svg.getAttribute("viewBox")) svg.setAttribute("viewBox", `0 0 ${left * 2 + counts.length * (bw + gap)} ${bottom + 34}`);
    const max = Math.max(...counts, 1);
    if (opts.title) svgEl("text", { x: left, y: 22, class: "chart-svg-title" }, svg, opts.title);
    if (opts.subtitle) svgEl("text", { x: left, y: 46, class: "axis-label" }, svg, opts.subtitle);
    svgEl("line", { x1: left, x2: left + counts.length * (bw + gap) - gap, y1: bottom, y2: bottom, class: "axis-line" }, svg);
    counts.forEach((c, i) => {
      const x = left + i * (bw + gap), bh = (c / max) * h;
      const g = svgEl("g", { class: "mark" }, svg);
      if (c > 0) svgEl("path", { d: `M${x},${bottom} V${bottom - bh + 4} q0,-4 4,-4 H${x + bw - 4} q4,0 4,4 V${bottom} Z`, fill: color }, g);
      svgEl("rect", { x, y: bottom - h - 10, width: bw, height: h + 10, fill: "transparent" }, g);
      svgEl("title", {}, g, `${labels[i]}: ${c}`);
      svgEl("text", { x: x + bw / 2, y: bottom - bh - 8, "text-anchor": "middle", class: "bar-count" }, svg, c > 0 ? c : "");
      svgEl("text", { x: x + bw / 2, y: bottom + 24, "text-anchor": "middle", class: "axis-label" }, svg, labels[i]);
    });
  }

  /* 100% stacked bars. rows: [[label, [counts...]], ...]; keys name each segment. */
  function stacked(target, rows, keys, opts = {}) {
    const svg = svgOf(target, "stacked");
    if (!svg) return;
    if (!Array.isArray(keys) || !keys.every((k) => typeof k === "string")) { problem(svg, `stacked ${svg.id}: keys must be an array of strings; chart not drawn`); return; }
    const labelW = opts.labelWidth ?? 210, barW = opts.barWidth ?? 530, rowH = opts.rowHeight ?? 76, barH = opts.barHeight ?? 46;
    const colors = colorsFor(keys.length, opts.colors, `stacked ${svg.id}`);
    if (!Array.isArray(rows) || !rows.every((r) => Array.isArray(r) && Array.isArray(r[1]))) {
      problem(svg, `stacked ${svg.id}: rows must be [label, [counts...]] pairs; chart not drawn`); return;
    }
    for (const [label, counts] of rows) {
      if (counts.length !== keys.length) { problem(svg, `stacked ${svg.id}: row "${label}" has ${counts.length} values for ${keys.length} keys; chart not drawn`); return; }
      if (!counts.every(isCount)) { problem(svg, `stacked ${svg.id}: row "${label}" has a value that is not a finite number >= 0 (not a string); chart not drawn`); return; }
    }
    const unit = opts.unit ?? "people";
    /* Legend: measured, wrapping onto further lines so no key is clipped */
    let lx = labelW, ly = 8;
    keys.forEach((k, j) => {
      const w = 22 + textWidth(k, "bar-value", svg) + 22;
      if (lx > labelW && lx + w > labelW + barW) { lx = labelW; ly += 26; }
      svgEl("rect", { x: lx, y: ly, width: 16, height: 16, rx: 3, fill: colors[j] }, svg);
      svgEl("text", { x: lx + 22, y: ly + 14, class: "bar-value" }, svg, k);
      lx += w;
    });
    const top0 = ly + 44;
    if (!svg.getAttribute("viewBox")) svg.setAttribute("viewBox", `0 0 ${labelW + barW + 20} ${top0 + rows.length * rowH}`);
    rows.forEach(([label, counts], i) => {
      const n = counts.reduce((a, b) => a + b, 0), y = top0 + i * rowH;
      svgEl("text", { x: labelW - 14, y: y + barH / 2 - 2, "text-anchor": "end", class: "bar-label", "font-weight": 700 }, svg, label);
      svgEl("text", { x: labelW - 14, y: y + barH / 2 + 18, "text-anchor": "end", class: "bar-value" }, svg, `${n} ${unit}`);
      let x = labelW;
      counts.forEach((c, j) => {
        const w = n ? (c / n) * barW : 0;
        const g = svgEl("g", { class: "mark" }, svg);
        svgEl("rect", { x: x + 1, y, width: Math.max(0, w - 2), height: barH, rx: 3, fill: colors[j] }, g);
        svgEl("title", {}, g, `${label}, ${keys[j]}: ${c} of ${n}`);
        if (w > 26) {
          const dark = (opts.darkText || []).includes(j);
          svgEl("text", { x: x + w / 2, y: y + barH / 2 + 6, "text-anchor": "middle", class: "bar-inside" + (dark ? " dark" : "") }, svg, c);
        }
        x += w;
      });
    });
  }

  /* ---------- Decorations ---------- */
  /* <svg class="stars" data-stars="260"></svg> inside a slide draws a seeded starfield. */
  function stars(svg) {
    const n = parseInt(svg.dataset.stars, 10) || 260;
    svg.setAttribute("viewBox", "0 0 1280 720");
    svg.setAttribute("preserveAspectRatio", "xMidYMid slice");
    svg.setAttribute("aria-hidden", "true");
    let s = parseInt(svg.dataset.seed, 10) || 7;
    const r = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
    for (let i = 0; i < n; i++) {
      svgEl("circle", { cx: r() * 1280, cy: r() * 720, r: r() < 0.92 ? r() * 1.1 + 0.3 : r() * 1.8 + 1, fill: "#fff", opacity: (0.25 + r() * 0.6).toFixed(2) }, svg);
    }
  }
  document.querySelectorAll("svg.stars").forEach(stars);

  /* ---------- Deck ---------- */
  const stage = document.getElementById("stage");
  const slides = Array.from(document.querySelectorAll("#stage > .slide"));

  function chrome(id, tag, parent) {
    let e = document.getElementById(id);
    if (!e) { e = document.createElement(tag || "div"); e.id = id; (parent || document.body).appendChild(e); }
    return e;
  }
  const progress = chrome("deck-progress");
  const help = chrome("deck-help");
  const notes = chrome("deck-notes");
  notes.innerHTML = '<h4 id="deck-notes-title">Notes</h4><div id="deck-notes-body"></div>';
  const notesTitle = document.getElementById("deck-notes-title");
  const notesBody = document.getElementById("deck-notes-body");
  help.textContent = config.help || ("← → or space · F full screen" + (config.notes ? " · N notes" : ""));

  slides.forEach((sl, k) => {
    const isTitle = sl.classList.contains("title");
    if (config.showSources) {
      const srcs = [];
      sl.querySelectorAll("[data-source]").forEach((e) => {
        if (e.closest("aside.notes")) return;
        const v = e.dataset.source.trim();
        if (v && !srcs.includes(v)) srcs.push(v);
      });
      if (srcs.length) {
        const p = document.createElement("p");
        p.className = "deck-sources";
        p.textContent = "Sources: " + srcs.join("; ");
        sl.appendChild(p);
        sl.classList.add("has-sources");
      }
    }
    if (sl.dataset.foot === "off" || (isTitle && !config.footerOnTitle)) return;
    if (!config.footer && !config.numbers) return;
    const f = document.createElement("div");
    f.className = "foot";
    const left = document.createElement("span");
    left.textContent = config.footer || "";
    const right = document.createElement("span");
    right.textContent = config.numbers ? String(k + 1) : "";
    f.append(left, right);
    sl.appendChild(f);
  });

  const steps = slides.map((s) => {
    const nums = Array.from(s.querySelectorAll(".frag")).map((f) => parseInt(f.dataset.frag, 10) || 1);
    return Array.from(new Set(nums)).sort((a, b) => a - b);
  });

  let cur = 0, step = 0;

  function fit() {
    const sc = Math.min(window.innerWidth / 1280, window.innerHeight / 720);
    stage.style.transform = `translate(-50%, -50%) scale(${sc})`;
  }

  function render() {
    slides.forEach((s, k) => s.classList.toggle("active", k === cur));
    slides[cur].querySelectorAll("iframe[data-src]").forEach((f) => {
      if (!f.getAttribute("src")) f.setAttribute("src", f.dataset.src);
    });
    const shownUpTo = step > 0 ? steps[cur][step - 1] : 0;
    slides[cur].querySelectorAll(".frag").forEach((f) => {
      const on = (parseInt(f.dataset.frag, 10) || 1) <= shownUpTo;
      f.classList.toggle("on", on);
      if (!(f instanceof SVGElement)) f.inert = !on;   /* hidden content can't take focus or clicks, even mid-fade */
      if (!on && f.contains(document.activeElement)) document.activeElement.blur();
    });
    const total = steps[cur].length;
    progress.style.width = `${((cur + (total ? step / total : 1)) / slides.length) * 100}%`;
    const n = slides[cur].querySelector("aside.notes");
    notesTitle.textContent = `Notes · ${cur + 1} · ${slides[cur].dataset.title || ""}` + (total ? ` · step ${step}/${total}` : "");
    notesBody.textContent = n ? n.textContent.trim() : "(no notes for this slide)";
    try { history.replaceState(null, "", `#${cur + 1}.${step}`); } catch (e) { /* file:// may refuse */ }
  }

  function goto(i, s) {
    cur = Math.max(0, Math.min(slides.length - 1, i));
    step = Math.max(0, Math.min(steps[cur].length, s));
    render();
  }
  function next() {
    if (step < steps[cur].length) { step += 1; render(); }
    else if (cur < slides.length - 1) goto(cur + 1, 0);
  }
  function prev() {
    if (step > 0) { step -= 1; render(); }
    else if (cur > 0) goto(cur - 1, steps[cur - 1].length);
  }

  function handleKey(k) {
    help.classList.add("gone");
    if (["ArrowRight", "ArrowDown", "PageDown", " ", "Enter"].includes(k)) { next(); return true; }
    if (["ArrowLeft", "ArrowUp", "PageUp", "Backspace"].includes(k)) { prev(); return true; }
    if (k === "Home") { goto(0, 0); return true; }
    if (k === "End") { goto(slides.length - 1, Infinity); return true; }
    if (k === "f" || k === "F") {
      if (document.fullscreenElement) document.exitFullscreen();
      else if (document.documentElement.requestFullscreen) document.documentElement.requestFullscreen();
      return true;
    }
    if (config.notes && (k === "n" || k === "N")) { notes.classList.toggle("show"); return true; }
    return false;
  }

  document.addEventListener("keydown", (e) => {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.target.closest && e.target.closest("input, textarea, select, [contenteditable]")) return;
    if ((e.key === "Enter" || e.key === " ") && e.target.closest && e.target.closest("a, button")) return;   /* let a focused link or button activate */
    if (handleKey(e.key)) e.preventDefault();
  });

  /* An embedded page can forward keys: parent.postMessage({ deckKey: e.key }, "*").
     Only the frames on the current slide are listened to. */
  window.addEventListener("message", (e) => {
    if (!e.data || typeof e.data.deckKey !== "string") return;
    const fromActive = Array.from(slides[cur].querySelectorAll("iframe")).some((f) => f.contentWindow === e.source);
    if (fromActive) handleKey(e.data.deckKey);
  });

  /* Moving the mouse off an embedded page hands the keyboard back to the deck */
  document.querySelectorAll(".live-wrap iframe").forEach((f) => {
    f.addEventListener("mouseleave", () => {
      if (document.activeElement === f) f.blur();
      window.focus();
    });
  });

  let touchX = null, lastSwipe = 0;
  document.addEventListener("touchstart", (e) => { touchX = e.touches[0].clientX; }, { passive: true });
  document.addEventListener("touchend", (e) => {
    if (touchX === null) return;
    const dx = e.changedTouches[0].clientX - touchX;
    if (Math.abs(dx) > 50) { lastSwipe = Date.now(); (dx < 0 ? next : prev)(); }
    touchX = null;
  });

  /* Click the right half to advance, the left half to go back (not on links, notes or controls) */
  document.addEventListener("click", (e) => {
    if (e.target.closest("#deck-notes, a, button, input, select, textarea, label, [data-no-advance]") || Date.now() - lastSwipe < 600) return;
    if (e.clientX > window.innerWidth / 2) next(); else prev();
  });

  window.addEventListener("resize", fit);
  fit();

  window.Deck = {
    config, slides, steps,
    goto, next, prev,
    current: () => ({ slide: cur, step }),
    charts: { hbar, hist, stacked },
    problems,
    svg: svgEl
  };

  /* #5 or #5.2 in the address opens that slide and step, on load and whenever the address changes */
  function fromHash() {
    const m = (location.hash || "").match(/^#(\d+)(?:\.(\d+))?$/);
    if (m) goto(parseInt(m[1], 10) - 1, m[2] ? parseInt(m[2], 10) : 0);
    return !!m;
  }
  window.addEventListener("hashchange", fromHash);
  if (!fromHash()) goto(0, 0);
})();
