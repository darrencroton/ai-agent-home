#!/usr/bin/env python3
"""deck.py: scaffold, restyle, check, export and publish single-file HTML slide decks.

A deck is one self-contained HTML file (plus an assets/ folder beside it). The engine
(engine/deck.css, engine/deck.js) and a style (styles/<name>/style.css) are inlined between
marker comments, so a deck works offline and on any laptop, and can be restyled or given a
newer engine later without touching its slides.

Subcommands
  new DIR --title T [--preset talk|report|briefing] [--style S] [--footer F] [--speaker N]
          [--affiliation A] [--lang L] [--name N]
                                          scaffold DIR/<name>.html and DIR/assets/
  styles                                  list the available styles
  restyle DECK --style S                  swap the deck's style block in place
  update-engine DECK                      swap the deck's engine blocks for the current engine
  check DECK [--shots final|all|none]     check assets and layout in headless Chrome; screenshots
  pdf DECK [--out FILE.pdf]               one PDF page per reveal step (a backup for a talk)
  public DECK --out DIR                   DIR/index.html + the assets it uses (DIR new or empty), without notes or
                                          source paths, ready to publish (after approval)
  facts DECK [--json]                     every sourced value (data-source and deck-data src comments)
  code FILE [--lines R] [--hl R] [--dim-comments] [--wrap] [--label L]
  code --diff OLD NEW [--context N] [--hunks R] [--label L]
                                          print a verbatim code excerpt (line numbers, gaps, highlights) or a
                                          unified diff as an HTML pane to paste into a slide; --wrap wraps
                                          long lines (prose sources such as LaTeX or Markdown)
  gallery --style S --out DIR             every component of a style on one deck, for review

Screenshots go in <deck dir>/build/<deck name>/check/shots/ (overwritten each run, never deleted). Only
Python 3.9 or later (standard library only) and Google Chrome (or Chromium) are needed; set SLIDES_CHROME to the
browser binary if it is not found. Exit status: 0 success, 1 the deck failed a check or a step
failed, 2 bad usage.
"""

from __future__ import annotations

import argparse
import atexit
import base64
import concurrent.futures as cf
import difflib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

SKILL = Path(__file__).resolve().parent.parent
ENGINE = SKILL / "engine"
STYLES = SKILL / "styles"

MARK = {
    "engine-css": ("<!-- slides:engine-css -->", "<!-- /slides:engine-css -->"),
    "style": ("<!-- slides:style", "<!-- /slides:style -->"),
    "engine-js": ("<!-- slides:engine-js -->", "<!-- /slides:engine-js -->"),
}

PRESETS = {
    # Engine settings plus check settings (maxReveals, trace), stored in the deck's deck-config.
    "talk": {
        "numbers": True,
        "notes": True,
        "showSources": False,
        "maxReveals": 3,
        "trace": False,
    },
    "report": {
        "numbers": True,
        "notes": True,
        "showSources": True,
        "maxReveals": 2,
        "trace": True,
    },
    "briefing": {
        "numbers": True,
        "notes": False,
        "showSources": True,
        "maxReveals": 0,
        "trace": True,
    },
}

# Top folders whose absolute paths are local to one machine: home, temp and volume folders, and
# HPC project and scratch storage (/fred is OzSTAR/NT's). `public` adds the deck's own top folder,
# so a site whose storage has another name is still covered.
LEAK_ROOTS = (
    "Users",
    "home",
    "Volumes",
    "private",
    "var/folders",
    "tmp",
    "mnt",
    "root",
    "fred",
    "scratch",
    "gpfs",
    "lustre",
)


def _root_re(roots: tuple[str, ...]) -> str:
    """A regex for the start of an absolute path under one of roots, not inside a URL or path."""
    return r"(?<![\w.:/])/(?:" + "|".join(re.escape(r) for r in roots) + ")/"


# For binary files (images, PDFs), whose compressed bytes match short patterns such as "~/" or
# "C:\" by chance: only patterns long enough to mean a path (an absolute Unix path, a file URL,
# or a drive path with at least one named folder). ASCII matching, since a byte such as 0xff
# decodes to a letter ("ÿ") that would otherwise hide a path written right after it.
_BIN_PATH = (
    r"[^\x00-\x20\x7f-\xff\"'<>)]"  # a path ends at a control, space or non-ASCII byte
)


def leak_patterns(
    roots: tuple[str, ...] = LEAK_ROOTS,
) -> tuple[list[re.Pattern], list[re.Pattern]]:
    """The local-path patterns for text, and the long-match-only ones for binary files."""
    text = [
        re.compile(_root_re(roots) + r"[^\s\"'<>)]*"),
        re.compile(r"(?<![\w/])~/[^\s\"'<>)]+"),
        re.compile(r"\b[A-Za-z]:\\[^\s\"'<>]+"),
        re.compile(r"file://[^\s\"'<>)]+", re.I),
    ]
    binary = [
        re.compile(_root_re(roots) + _BIN_PATH + "*", re.ASCII),
        re.compile(r"file://" + _BIN_PATH + "+", re.I | re.ASCII),
        re.compile(r"\b[A-Za-z]:\\[\w .-]{3,}\\" + _BIN_PATH + "*", re.ASCII),
    ]
    return text, binary


LEAK_RES, BINARY_LEAK_RES = leak_patterns()


def die(msg: str, code: int = 1) -> None:
    print(f"deck.py: {msg}", file=sys.stderr)
    sys.exit(code)


def deck_arg(p: str) -> Path:
    d = Path(p).expanduser().resolve()
    if not d.is_file():
        die(f"no such deck: {d}", 2)
    return d


# ---------------------------------------------------------------- blocks


def engine_css_block() -> str:
    a, b = MARK["engine-css"]
    return f"{a}\n<style>\n{(ENGINE / 'deck.css').read_text(encoding='utf-8')}</style>\n{b}"


def engine_js_block() -> str:
    a, b = MARK["engine-js"]
    return f"{a}\n<script>\n{(ENGINE / 'deck.js').read_text(encoding='utf-8')}</script>\n{b}"


STYLE_FILE_TYPES = {
    ".woff2": "font/woff2",
    ".woff": "font/woff",
    ".ttf": "font/ttf",
    ".otf": "font/otf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".svg": "image/svg+xml",
}


def inline_style_files(css: str, folder: Path) -> str:
    """Replace each url() naming one of the style's own files (its fonts, say) with a data: URI,
    so a deck carries everything it needs: no network, and no file from the skill folder."""

    def data_uri(m: re.Match) -> str:
        ref = next((g for g in m.groups() if g is not None), "")
        if not ref or re.match(r"^(?:[a-z][a-z0-9+.-]*:|//|#)", ref, re.I):
            return m.group(0)  # data:, a URL or an anchor: not a style file
        f = (folder / ref).resolve()
        kind = STYLE_FILE_TYPES.get(f.suffix.lower())
        if folder.resolve() not in f.parents or not f.is_file() or not kind:
            die(
                f"style file {ref!r} in {folder.name}/style.css is missing or of an unknown type",
                1,
            )
        return f'url("data:{kind};base64,{base64.b64encode(f.read_bytes()).decode()}")'

    return URL_RE.sub(data_uri, css)


def style_block(name: str) -> str:
    css = STYLES / name / "style.css"
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", name) or not css.is_file():
        die(f"no style named {name!r} (see: deck.py styles)", 2)
    a, b = MARK["style"]
    body = inline_style_files(css.read_text(encoding="utf-8"), css.parent)
    return f'{a} name="{name}" -->\n<style>\n{body}</style>\n{b}'


def replace_block(doc: str, key: str, new: str) -> str:
    a, b = MARK[key]
    i = doc.find(a)
    j = doc.find(b, i if i >= 0 else 0)
    if i < 0 or j < 0:
        die(
            f"the deck has no {key} markers ({a} ... {b}); it was not made by deck.py new"
        )
    return doc[:i] + new + doc[j + len(b) :]


TAG_NAME = re.compile(r"<([A-Za-z][^\s/>]*)")
# Elements whose contents are text, never markup or comments (plaintext runs to the end)
TEXT_ELEMENTS = frozenset({"script", "style", "textarea", "title", "xmp", "plaintext"})
COMMENT_END = re.compile(r"--!?>")


def tag_end(text: str, i: int) -> int:
    """The offset just past the ">" that ends the start tag at i, or len(text) if it never ends.
    As in a browser, a quote opens a string only as an attribute value (after "=" and blanks), so
    "<!--" inside a value is never a comment and a stray quote elsewhere is just a character."""
    j, n = i + 1, len(text)
    while j < n:
        if text[j] == ">":
            return j + 1
        if text[j] == "=":
            k = j + 1
            while k < n and text[k] in " \t\n\r\f":
                k += 1
            if k < n and text[k] in "\"'":
                close = text.find(text[k], k + 1)
                if close < 0:
                    return n
                j = close + 1
                continue
        j += 1
    return n


def comment_spans(text: str) -> list[tuple[int, int]]:
    """The (start, end) offsets of every HTML comment, found as a browser finds them: not inside
    a tag or inside script, style or the other text-only elements, ended by "-->" or "--!>" (or
    an abrupt "<!-->" / "<!--->"), and running to the end of the text if never closed. A scanner
    rather than html.parser, whose comment rules differ between Python versions."""
    spans: list[tuple[int, int]] = []
    i, n = 0, len(text)
    while True:
        i = text.find("<", i)
        if i < 0:
            return spans
        if text.startswith("<!--", i):
            if text.startswith(">", i + 4):
                end = i + 5
            elif text.startswith("->", i + 4):
                end = i + 6
            else:
                m = COMMENT_END.search(text, i + 4)
                end = m.end() if m else n
            spans.append((i, end))
            i = end
            continue
        m = TAG_NAME.match(text, i)
        if not m:
            i += 1
            continue
        i = tag_end(text, i)
        name = m.group(1).lower()
        if (
            name in TEXT_ELEMENTS and text[i - 2 : i] != "/>"
        ):  # an SVG <title/> holds no text
            close = re.compile(r"</" + name + r"[\s/>]", re.I).search(text, i)
            i = close.start() if close and name != "plaintext" else n


def strip_comments(text: str, keep=None) -> str:
    """The text without its HTML comments; keep(comment) may spare some (the block markers)."""
    out, last = [], 0
    for a, b in comment_spans(text):
        if keep and keep(text[a:b]):
            continue
        out.append(text[last:a])
        last = b
    out.append(text[last:])
    return "".join(out)


# The block markers exactly as deck.py writes them (replace_block finds them by this exact text),
# so a working note that only starts like one, e.g. "<!-- slides:style TODO -->", is not kept.
MARKERS = {m for pair in MARK.values() for m in pair if m.endswith("-->")}
STYLE_OPEN = re.compile(
    re.escape(MARK["style"][0]) + r' name="[A-Za-z0-9][A-Za-z0-9_-]*" -->'
)


def is_marker(comment: str) -> bool:
    return comment in MARKERS or bool(STYLE_OPEN.fullmatch(comment))


def strip_blocks(doc: str) -> str:
    """The deck's own markup: without the engine and style blocks or HTML comments."""
    for a, b in MARK.values():
        doc = re.sub(re.escape(a) + r".*?" + re.escape(b), "", doc, flags=re.S)
    return strip_comments(doc)


def read_config(doc: str) -> dict:
    m = re.search(
        r'<script type="application/json" id="deck-config">(.*?)</script>', doc, re.S
    )
    if not m:
        return {}
    try:
        return json.loads(m.group(1))
    except json.JSONDecodeError as e:
        die(f"deck-config is not valid JSON: {e}")
    return {}


def write_config(doc: str, cfg: dict) -> str:
    new = (
        '<script type="application/json" id="deck-config">\n'
        + json.dumps(cfg, indent=2, ensure_ascii=False)
        + "\n</script>"
    )
    out, n = re.subn(
        r'<script type="application/json" id="deck-config">.*?</script>',
        lambda _m: new,
        doc,
        count=1,
        flags=re.S,
    )
    if n != 1:
        die("the deck has no deck-config block")
    return out


# ---------------------------------------------------------------- local references

URL_RE = re.compile(r"""url\(\s*(?:"([^"]*)"|'([^']*)'|([^'")\s]+))\s*\)""", re.I)
REF_ATTRS = {"src", "href", "data-src", "poster", "xlink:href"}


def srcset_urls(value: str) -> list[str]:
    """The URLs in a srcset value, tokenised as the HTML standard does (a URL may contain commas)."""
    urls, i, n = [], 0, len(value)
    while i < n:
        while i < n and (value[i].isspace() or value[i] == ","):
            i += 1
        j = i
        while j < n and not value[j].isspace():
            j += 1
        url = value[i:j]
        if url.endswith(","):
            url = url.rstrip(",")
        else:  # skip the descriptors, up to the next comma outside parentheses
            depth = 0
            while j < n and not (value[j] == "," and depth == 0):
                depth += value[j] == "("
                depth -= value[j] == ")"
                j += 1
        if url:
            urls.append(url)
        i = j + 1
    return urls


class _Refs(HTMLParser):
    """Reference values from parsed markup: src, href, data-src, poster, xlink:href and srcset
    attributes (character references decoded), and url() in style attributes and <style> elements.
    Comments and script text are not markup, so nothing in them is collected."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.values: list[str] = []
        self.in_style = 0

    def handle_starttag(self, tag, attrs):
        for k, v in attrs:
            if v is None:
                continue
            if k in REF_ATTRS:
                self.values.append(v)
            elif k == "srcset":
                self.values += srcset_urls(v)
            elif k == "style":
                self.values += css_urls(v)
        if tag == "style":
            self.in_style += 1

    handle_startendtag = handle_starttag

    def handle_endtag(self, tag):
        if tag == "style" and self.in_style:
            self.in_style -= 1

    def handle_data(self, data):
        if self.in_style:
            self.values += css_urls(data)


def css_urls(css: str) -> list[str]:
    return [
        next((g for g in m.groups() if g is not None), "")
        for m in URL_RE.finditer(re.sub(r"/\*.*?\*/", "", css, flags=re.S))
    ]


def local_refs(text: str, kind: str = "html") -> list[str]:
    """Relative references to files beside the document (kind "html" for HTML/SVG, "css" for CSS)."""
    if kind == "css":
        values = css_urls(text)
    else:
        p = _Refs()
        p.feed(text)
        p.close()
        values = p.values
    out = []
    for v in values:
        v = v.strip()
        if not v or re.match(r"^(?:[a-z][a-z0-9+.-]*:|//|#)", v, re.I):
            continue  # external (http:, data:, mailto:, ...), protocol-relative, or an in-page anchor
        v = unquote(v.split("#", 1)[0].split("?", 1)[0])
        if v and v not in out:
            out.append(v)
    return out


def asset_closure(deck: Path, doc: str, clean=None) -> tuple[list[str], list[str]]:
    """Every local file the deck needs, as paths relative to the deck folder (following references
    inside HTML/CSS/SVG assets, and keeping the names the markup uses), and the problems found.
    clean, if given, is applied to each HTML asset before its references are read (as public does)."""
    root = deck.parent
    root_real = root.resolve()
    files: list[str] = []
    problems: list[str] = []
    queue = [(".", deck.name, strip_blocks(doc), "html")]
    while queue:
        base, where, text, kind = queue.pop()
        for ref in local_refs(text, kind):
            rel = os.path.normpath(os.path.join(base, ref))
            label = f"{ref} (in {where})"
            if rel == ".." or rel.startswith(".." + os.sep) or os.path.isabs(rel):
                problems.append(
                    f"{label} is outside the deck folder: copy it into assets/"
                )
            elif not (root / rel).is_file():
                problems.append(f"{label} does not exist")
            elif root_real not in (root / rel).resolve().parents:
                problems.append(
                    f"{label} is a link to a file outside the deck folder: copy the file into assets/"
                )
            elif rel not in files and rel != deck.name:
                files.append(rel)
                suffix = Path(rel).suffix.lower()
                if suffix in {".html", ".htm", ".css", ".svg"}:
                    text = (root / rel).read_text(encoding="utf-8", errors="replace")
                    if clean and suffix in {".html", ".htm"}:
                        text = clean(
                            text
                        )  # public: references only in removed notes are not needed
                    queue.append(
                        (
                            os.path.dirname(rel) or ".",
                            rel,
                            text,
                            "css" if suffix == ".css" else "html",
                        )
                    )
    return files, problems


def leaks(text: str, patterns: list[re.Pattern] = LEAK_RES) -> list[str]:
    """The local paths (under LEAK_ROOTS, ~/, drive paths, file URLs) found in text."""
    found: list[str] = []
    for r in patterns:
        found += r.findall(text)
    return sorted(set(found))


TEXT_SUFFIXES = {
    ".html",
    ".htm",
    ".css",
    ".js",
    ".svg",
    ".json",
    ".txt",
    ".md",
    ".csv",
    ".tsv",
    ".xml",
}


def file_leaks(
    f: Path,
    patterns: tuple[list[re.Pattern], list[re.Pattern]] = (LEAK_RES, BINARY_LEAK_RES),
) -> list[str]:
    """Local paths in a file: all patterns for text (UTF-8, or a known text type in any encoding),
    the long ones for binary files. patterns is a (text, binary) pair from leak_patterns()."""
    text_res, binary_res = patterns
    data = f.read_bytes()
    try:
        return leaks(data.decode("utf-8"), text_res)
    except UnicodeDecodeError:
        if f.suffix.lower() in TEXT_SUFFIXES:
            return leaks(data.decode("utf-8", errors="replace"), text_res)
        return leaks(data.decode("latin-1"), binary_res)  # latin-1 keeps every byte


# ---------------------------------------------------------------- new

DEFAULT_CHARTS = '/* Draw charts here, after the engine, from the values in deck-data, e.g.\n   Deck.charts.hbar("svg-id", DATA.rows, { total: DATA.n }) */'
DEFAULT_DATA = ""

TITLE_SLIDE = """<!-- 1. Title -->
<section class="slide title" data-title="Title">
  <svg class="stars" data-stars="260" data-decor></svg>
  <div class="eyebrow">Event or context</div>
  <h1>{title}</h1>
  <p class="sub">One-line tagline: the message of the deck.</p>
  <p class="speaker"><span class="name">{speaker}</span><span class="aff">{affiliation}</span></p>
</section>
"""

FIRST_SLIDE = """
<!-- 2. First content slide: the title states the claim; the body is the evidence for it.
     Replace these placeholder slides with the storyboard's slides. -->
<section class="slide" data-title="First claim">
  <header>
    <div class="kicker">Kicker</div>
    <h2>A sentence that states what this slide shows</h2>
  </header>
  <div class="grid g2 grow">
    <div class="card"><h3>Evidence</h3><p>A value with its source: <strong data-source="path/to/source.md:12">42</strong>.</p></div>
    <div class="callout{frag}"><p>What it means.</p></div>
  </div>{notes}
</section>
"""

TEMPLATE = """<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="">
{engine_css}
{style}
<style id="deck-local">
/* This deck's own CSS. Prefer the style's components; scope one-slide tweaks with [data-title="..."]. */
</style>
<script type="application/json" id="deck-config">
{config}
</script>
</head>
<body>
<div id="deck"><div id="stage">

{slides}
</div></div>

<script id="deck-data">
/* The numbers behind this deck's charts. End each value's line with a line comment giving its source,
   starting "src:" (a file:line, a file and section, or a URL). deck.py facts lists them. */
{data}
</script>
{engine_js}
<script id="deck-charts">
{charts}
</script>
</body>
</html>
"""


def fill(text: str, **values: str) -> str:
    """Replace {name} placeholders without str.format, so CSS and JS braces are left alone."""
    for k, v in values.items():
        text = text.replace("{" + k + "}", v)
    return text


def build_doc(
    title: str,
    lang: str,
    style: str,
    cfg: dict,
    slides: str,
    charts: str,
    data: str = DEFAULT_DATA,
) -> str:
    return fill(
        TEMPLATE,
        lang=html.escape(lang),
        title=html.escape(title),
        engine_css=engine_css_block(),
        style=style_block(style),
        engine_js=engine_js_block(),
        config=json.dumps(cfg, indent=2, ensure_ascii=False),
        slides=slides,
        charts=charts,
        data=data,
    )


def cmd_new(a: argparse.Namespace) -> None:
    out_dir = Path(a.dir).expanduser().resolve()
    slug = (
        a.name or re.sub(r"[^a-z0-9]+", "-", a.title.lower()).strip("-")[:60] or "deck"
    )
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", slug) or slug.endswith(".html"):
        die(
            f"--name must be a plain file name without .html (letters, digits, . _ -), not {slug!r}",
            2,
        )
    deck = out_dir / f"{slug}.html"
    if deck.exists():
        die(f"{deck} already exists; choose another --name or directory")
    cfg = {"footer": a.footer or ""}
    cfg.update(PRESETS[a.preset])
    first = fill(
        FIRST_SLIDE,
        frag=' frag" data-frag="1' if cfg["maxReveals"] > 0 else "",
        notes='\n  <aside class="notes">What to say on this slide, and the transition to the next.</aside>'
        if cfg["notes"]
        else "",
    )
    slides = fill(
        TITLE_SLIDE + first,
        title=html.escape(a.title),
        speaker=html.escape(a.speaker or "Speaker name"),
        affiliation=html.escape(a.affiliation or "Affiliation"),
    )
    doc = build_doc(a.title, a.lang, a.style, cfg, slides, DEFAULT_CHARTS)
    (out_dir / "assets").mkdir(parents=True, exist_ok=True)
    deck.write_text(doc, encoding="utf-8")
    gi = out_dir / ".gitignore"
    note = "# deck.py working files (screenshots, PDF pages)\nbuild/\n"
    if not gi.exists():
        gi.write_text(note, encoding="utf-8")
    else:
        old = gi.read_text(encoding="utf-8", errors="replace")
        if not re.search(r"^/?build/?\s*$", old, re.M):
            gi.write_text(
                old + ("" if old.endswith("\n") or not old else "\n") + note,
                encoding="utf-8",
            )
    print(
        f"created {deck}\n  style {a.style}, preset {a.preset}: {json.dumps(cfg, ensure_ascii=False)}\n"
        f"  put figures and screenshots in {out_dir / 'assets'}"
    )


def cmd_styles(_a: argparse.Namespace) -> None:
    for d in sorted(p for p in STYLES.iterdir() if (p / "style.css").is_file()):
        first = ""
        for line in (d / "style.css").read_text(encoding="utf-8").splitlines():
            m = re.match(r"/\*\s*Style:\s*(.*)", line)
            if m:
                first = m.group(1).strip().rstrip("*/").strip()
                break
        print(f"{d.name:12s} {first}")


def cmd_restyle(a: argparse.Namespace) -> None:
    deck = deck_arg(a.deck)
    deck.write_text(
        replace_block(deck.read_text(encoding="utf-8"), "style", style_block(a.style)),
        encoding="utf-8",
    )
    print(
        f"{deck}: style is now {a.style}. Run check: components a style lacks render unstyled."
    )


def cmd_update_engine(a: argparse.Namespace) -> None:
    deck = deck_arg(a.deck)
    doc = replace_block(
        deck.read_text(encoding="utf-8"), "engine-css", engine_css_block()
    )
    deck.write_text(
        replace_block(doc, "engine-js", engine_js_block()), encoding="utf-8"
    )
    print(f"{deck}: engine updated")


# ---------------------------------------------------------------- browser

_TMP: Path | None = None


def tmp_root() -> Path:
    """Per-run scratch in the system temp dir: Chrome profiles and capture pages (never beside the deck)."""
    global _TMP
    if _TMP is None:
        _TMP = Path(tempfile.mkdtemp(prefix="slides-"))
        atexit.register(shutil.rmtree, _TMP, True)
    return _TMP


def chrome_path() -> str:
    env = os.environ.get("SLIDES_CHROME")
    if env:  # a path or a command on PATH; never silently replaced by another browser
        found = shutil.which(env)
        if not found:
            die(f"SLIDES_CHROME={env} is not an executable file or a command on PATH")
        return found
    cands = [  # macOS, then Windows, then whatever is on PATH (Linux and others)
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
    ]
    for var in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        if os.environ.get(var):
            cands.append(
                str(
                    Path(os.environ[var])
                    / "Google"
                    / "Chrome"
                    / "Application"
                    / "chrome.exe"
                )
            )
    cands += [
        shutil.which(name) or ""
        for name in (
            "google-chrome",
            "google-chrome-stable",
            "chromium",
            "chromium-browser",
            "chrome",
        )
    ]
    for c in cands:
        if c and shutil.which(c):
            return c
    die("Google Chrome or Chromium not found; set SLIDES_CHROME to the browser binary")
    return ""


def chrome(
    args: list[str],
    profile: str,
    what: str,
    out: Path | None = None,
    timeout: int = 120,
) -> subprocess.CompletedProcess:
    """Run headless Chrome on `what` (named in the error), trying once more if it fails.

    Chrome can exit non-zero after writing its output (on macOS a teardown watchdog), so when it
    writes `out`, a non-empty `out` that this call created or changed counts as success."""
    base = [
        chrome_path(),
        "--headless=new",
        "--hide-scrollbars",
        "--no-first-run",
        "--no-default-browser-check",
        "--use-angle=swiftshader",
        "--enable-unsafe-swiftshader",
        f"--user-data-dir={tmp_root() / ('profile-' + profile)}",
    ]
    # A file left by an earlier run keeps its mtime, so it can't pass for this call's output
    before = out.stat().st_mtime_ns if out and out.exists() else None
    for _attempt in range(2):
        # Chrome writes UTF-8 whatever the locale (Windows defaults to a code page)
        p = subprocess.run(
            base + args,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        if p.returncode == 0:
            return p
        if out and out.is_file():
            st = out.stat()
            if st.st_size and st.st_mtime_ns != before:
                return p
    tail = "\n    ".join(p.stderr.strip().splitlines()[-5:])
    raise RuntimeError(
        f"Chrome failed twice on {what} (exit status {p.returncode}); the end of its log:\n    {tail}"
    )


def capture_copy(
    deck: Path, inject_check: bool, thresholds: dict | None = None
) -> Path:
    """A private copy of the deck (in the temp dir) that still finds its assets through <base>,
    with the engine chrome hidden and transitions off; optionally with the layout checker."""
    doc = deck.read_text(encoding="utf-8")
    base = f'<base href="{deck.parent.resolve().as_uri()}/">'
    hide = "<style>#deck-help, #deck-progress, #deck-notes { display: none !important; } .frag { transition: none !important; }</style>"
    # First in <head>, so an exception in any of the deck's scripts is caught and reported by check
    catch = (
        "<script>window.__DECK_ERRORS__ = []; window.addEventListener('error', function (e) { "
        "window.__DECK_ERRORS__.push((e.message || 'error') + (e.lineno ? ' (line ' + e.lineno + ')' : '')); }); "
        "window.addEventListener('unhandledrejection', function (e) { "
        "window.__DECK_ERRORS__.push('unhandled rejection: ' + e.reason); });</script>"
    )
    # No added newlines, so a script error's line number is the deck's own line number
    doc = re.sub(r"<head>", lambda _m: "<head>" + base + catch, doc, count=1)
    doc = doc.replace("</head>", hide + "</head>", 1)
    if inject_check:
        js = (ENGINE / "check.js").read_text(encoding="utf-8")
        t = json.dumps(thresholds or {})
        doc = doc.replace(
            "</body>",
            f"<script>window.__DECK_CHECK__ = {t};</script>\n<script>\n{js}</script>\n</body>",
            1,
        )
    fd, name = tempfile.mkstemp(
        prefix="check-" if inject_check else "capture-", suffix=".html", dir=tmp_root()
    )
    os.close(fd)
    out = Path(name)
    out.write_text(doc, encoding="utf-8")
    return out


def inspect(deck: Path, thresholds: dict) -> dict:
    page = capture_copy(deck, True, thresholds)
    p = chrome(
        [
            "--window-size=1280,720",
            "--virtual-time-budget=15000",
            "--dump-dom",
            page.as_uri(),
        ],
        "inspect",
        "the layout check",
    )
    m = re.search(
        r'<script type="application/json" id="deck-check-result">(.*?)</script>',
        p.stdout,
        re.S,
    )
    if not m:
        sys.stderr.write(p.stderr[-2000:])
        die(
            "the checker produced no result (the deck's scripts may have failed; open it in a browser and read the console)"
        )
    res = json.loads(m.group(1))
    if res.get("errors"):  # the deck could not be measured at all (e.g. no window.Deck)
        for e in res["errors"]:
            print(f"ERROR {e}")
        sys.exit(1)
    return res


def screenshots(
    deck: Path, states: list[tuple[int, int, bool]], scale: float, outdir: Path
) -> list[Path]:
    """One PNG per (slide, step) state, in parallel, into outdir (this deck's own scratch folder)."""
    page = capture_copy(deck, False)
    outdir.mkdir(parents=True, exist_ok=True)

    def shot(state: tuple[int, int, bool]) -> Path:
        n, step, iframe = state
        f = outdir / f"s{n:02d}-{step}.png"
        budget = "8000" if iframe else "2500"
        chrome(
            [
                f"--force-device-scale-factor={scale}",
                "--window-size=1280,720",
                f"--virtual-time-budget={budget}",
                f"--screenshot={f}",
                f"{page.as_uri()}#{n}.{step}",
            ],
            f"shot-{threading.get_ident()}",
            f"the screenshot of slide {n} step {step}",
            f,
        )
        if not f.is_file() or f.stat().st_size == 0:
            raise RuntimeError(f"no screenshot for slide {n} step {step}")
        return f

    with cf.ThreadPoolExecutor(max_workers=4) as ex:
        files = list(ex.map(shot, states))
    # Files are overwritten, never deleted: INDEX.txt names this run's set (a removed slide's old file may remain)
    (outdir / "INDEX.txt").write_text(
        "".join(f"{f.name}\n" for f in files), encoding="utf-8"
    )
    return files


def work_dir(deck: Path, given: str | None, sub: str) -> Path:
    """<root>/<deck name>/<sub>: each deck keeps its own scratch, so decks sharing a folder never collide."""
    root = Path(given).expanduser().resolve() if given else deck.parent / "build"
    w = root / deck.stem / sub
    w.mkdir(parents=True, exist_ok=True)
    return w


def states_of(res: dict, every_step: bool) -> list[tuple[int, int, bool]]:
    out = []
    if len(res["slides"]) != len(res["steps"]):
        die("the checker's result is inconsistent (slides and steps differ in number)")
    for s, st in zip(res["slides"], res["steps"]):  # noqa: B905 (strict= needs 3.10; checked above)
        rng = range(st["steps"] + 1) if every_step else [st["steps"]]
        out += [(s["n"], k, st["iframe"]) for k in rng]
    return out


# ---------------------------------------------------------------- check


def cmd_check(a: argparse.Namespace) -> None:
    deck = deck_arg(a.deck)
    work = work_dir(deck, a.work, "check")
    doc = deck.read_text(encoding="utf-8")
    _files, problems = asset_closure(deck, doc)
    th = {
        k: v
        for k, v in {
            "gap": a.gap,
            "band": a.band,
            "minFont": a.min_font,
            "maxReveals": a.max_reveals,
        }.items()
        if v is not None
    }
    res = inspect(deck, th)
    counts = {"error": len(problems), "warn": 0, "info": 0}
    lines = [f"  ERROR asset: {p}" for p in problems]
    for f in res.get("deck", []):
        counts[f["sev"]] += 1
        lines.append(f"  {f['sev'].upper():5s} deck {f['code']}: {f['msg']}")
    for s in res["slides"]:
        for f in s["findings"]:
            counts[f["sev"]] += 1
            if f["sev"] != "info" or a.verbose or f["code"] == "untraced":
                lines.append(
                    f"  {f['sev'].upper():5s} slide {s['n']:>2} [{s['title']}] {f['code']}: {f['msg']}"
                )
    res["assets"] = problems
    (work / "report.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    total_states = sum(s["steps"] + 1 for s in res["slides"])
    print(
        f"{deck.name}: {len(res['slides'])} slides, {total_states} reveal states; "
        f"{counts['error']} errors, {counts['warn']} warnings, {counts['info']} notes (all in {work / 'report.json'})"
    )
    print("\n".join(lines) if lines else "  no errors or warnings")
    if a.shots != "none":
        files = screenshots(deck, states_of(res, a.shots == "all"), 1.0, work / "shots")
        print(
            f"screenshots: {len(files)} in {work / 'shots'}, listed in INDEX.txt (sNN-K.png = slide NN after K "
            "reveal steps); look at every one"
        )
    bad = counts["error"] or (a.strict and counts["warn"])
    sys.exit(1 if bad else 0)


# ---------------------------------------------------------------- pdf


def cmd_pdf(a: argparse.Namespace) -> None:
    deck = deck_arg(a.deck)
    out = Path(a.out).expanduser().resolve() if a.out else deck.with_suffix(".pdf")
    raw_out = Path(a.out).expanduser() if a.out else deck.with_suffix(".pdf")
    if raw_out.is_symlink():
        die(f"{raw_out} is a symlink; give a plain file path in the deck folder", 2)
    if deck.parent.resolve() not in out.parents:
        die(
            "--out must be inside the deck folder (the only place this skill writes)", 2
        )
    if out.suffix.lower() != ".pdf" or out == deck or out.is_dir():
        die(
            "--out must be a .pdf file path (not the deck, not a folder); an existing PDF there is replaced",
            2,
        )
    _files, problems = asset_closure(deck, deck.read_text(encoding="utf-8"))
    if problems:
        die("missing or outside assets (run check): " + "; ".join(problems))
    res = inspect(deck, {})
    errors = [
        f"slide {s['n']}: {f['msg']}"
        for s in res["slides"]
        for f in s["findings"]
        if f["sev"] == "error"
    ] + [f"deck: {f['msg']}" for f in res.get("deck", []) if f["sev"] == "error"]
    if errors and not a.force:
        die(
            "the deck has layout errors (run check, or pass --force):\n  "
            + "\n  ".join(errors[:10])
        )
    pngs = screenshots(
        deck, states_of(res, not a.final_only), a.scale, tmp_root() / "pages"
    )
    imgs = []
    for f in pngs:
        if shutil.which("sips"):
            j = f.with_suffix(".jpg")
            subprocess.run(
                [
                    "sips",
                    "-s",
                    "format",
                    "jpeg",
                    "-s",
                    "formatOptions",
                    "88",
                    str(f),
                    "--out",
                    str(j),
                ],
                capture_output=True,
                check=True,
            )
            imgs.append(j)
        else:
            imgs.append(f)
    book = tmp_root() / "book.html"
    body = "\n".join(f'<img src="{p.as_uri()}">' for p in imgs)
    book.write_text(
        '<!doctype html><html><head><meta charset="utf-8"><style>@page { size: 1280px 720px; margin: 0; } '
        "html, body { margin: 0; } img { display: block; width: 1280px; height: 720px; break-after: page; } "
        f"img:last-child {{ break-after: auto; }}</style></head><body>\n{body}\n</body></html>",
        encoding="utf-8",
    )
    tmp_pdf = tmp_root() / "out.pdf"
    chrome(
        [
            "--disable-gpu",
            "--no-pdf-header-footer",
            "--virtual-time-budget=20000",
            f"--print-to-pdf={tmp_pdf}",
            book.as_uri(),
        ],
        "pdf",
        "the PDF",
        tmp_pdf,
        timeout=600,
    )
    if not tmp_pdf.is_file() or tmp_pdf.stat().st_size == 0:
        die("Chrome wrote no PDF")
    n = len(re.findall(rb"/Type\s*/Page[^s]", tmp_pdf.read_bytes()))
    if n != len(imgs):
        die(
            f"page count mismatch: {n} PDF pages for {len(imgs)} states; nothing written"
        )
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(tmp_pdf), out)
    print(
        f"{out}: {len(res['slides'])} slides, {len(imgs)} states, {n} PDF pages, {out.stat().st_size / 1e6:.1f} MB"
    )


# ---------------------------------------------------------------- public

# One attribute inside a start tag's raw text, matched left to right so a value is never read as a name
WS = "[ \\t\\n\\f\\r]"  # HTML's whitespace (a no-break space is part of a value, not a separator)
ATTR_RE = re.compile(
    rf"""{WS}*([^ \t\n\f\r"'>/=]+)(?:{WS}*={WS}*("[^"]*"|'[^']*'|[^ \t\n\f\r>]+))?|{WS}*/"""
)


class Unsure(Exception):
    """The tokenizer met JavaScript outside the subset it reads with certainty."""


LINE_END = re.compile("[\n\r\u2028\u2029]")  # JavaScript's line terminators
SRC_NOTE = re.compile(r"//\s*src:")  # a provenance note, also inside another comment
JS_WORDS = frozenset(
    "await break case catch class const continue debugger default delete do else enum export "
    "extends false finally for function if import in instanceof let new null of return static "
    "super switch this throw true try typeof var void while with yield".split()
)  # reserved and contextual words: a "/" after one may start a regex
# "(...)" after one of these is a header, not a value
CONTROL_WORDS = {"if", "while", "for", "with"}


def strip_js_src_comments(js: str) -> str:
    """Remove '// src: ...' notes from data-like JavaScript, with the blanks before each. A note
    ends a line comment, alone ("// src: a.csv") or after other comment text ("// old // src: b").

    It reads a subset with certainty: strings, templates without ${...}, comments, and a "/" only
    where it can be nothing but division, on the same line as the token before it, which is a
    number, a plain name (not a reserved word, not a property after "." or "?."), "]", or a ")"
    that does not close an if/while/for/with header. There are no regex literals. Anything else
    (any other "/", a ${...} substitution, ++, --, <!--, a backslash outside a string, an
    unbalanced ")", an unterminated string or comment, a note inside a block comment, a note with
    an unpaired quote, "*/" or "</") raises Unsure, and the caller keeps the script byte for byte and reports it. So a
    script is never broken, and a note is never kept silently."""
    cut: list[tuple[int, int]] = []
    i, n = 0, len(js)
    # the last token: value (a "/" after it divides), ctl (if/while/for/with) or op
    prev = "op"
    newline = dot = False  # a line terminator since the last token / that token was "."
    parens: list[bool] = []  # for each open "(": is it a control header?
    while i < n:
        c = js[i]
        if c.isspace():
            newline |= bool(LINE_END.match(c))
            i += 1
            continue
        if js.startswith("//", i):
            m = LINE_END.search(js, i)
            end = m.start() if m else n
            at = SRC_NOTE.search(js, i, end)
            if at:
                # never start inside the comment's own "//" ("/// src:" matches one slash in)
                first = at.start() if at.start() == i else max(at.start(), i + 2)
                note = js[first:end]
                if (
                    any(note.count(q) % 2 for q in "\"'`")
                    or "*/" in note
                    or "</" in note
                ):
                    # a cut inside a string, template or block comment would leave its closer
                    # behind (an odd quote, */ or </script>); a real note's quotes come in pairs
                    raise Unsure("a src: comment with an unpaired quote or a closer")
                start = first  # blanks before it are code's or the comment's own
                while start > 0 and js[start - 1] in " \t":
                    start -= 1
                cut.append((start, end))
            i = end
            continue
        if js.startswith("/*", i):
            end = js.find("*/", i + 2)
            if end < 0:
                raise Unsure("an unterminated block comment")
            if SRC_NOTE.search(js, i, end):
                raise Unsure("a src: note inside a block comment")
            newline |= bool(LINE_END.search(js, i, end))
            i = end + 2
            continue
        if c == "/" and (newline or prev != "value"):
            raise Unsure("a '/' that might start a regex")
        if c == "\\" or js.startswith(("++", "--", "<!--"), i):
            raise Unsure(f"{js[i : i + 2]!r} outside a string")
        # a name after "." (or "?.", even across blanks and comments) is a property, even "if"
        prop, newline, dot = dot, False, False
        j = i + 1
        if c in "\"'`":  # a string or template
            while j < n and js[j] != c:
                if js[j] == "\\":
                    j += 1
                elif c == "`" and js.startswith("${", j):
                    raise Unsure("a template substitution")
                elif c != "`" and LINE_END.match(js, j):
                    raise Unsure("an unterminated string")
                j += 1
            if j >= n:
                raise Unsure("an unterminated string")
            i, prev = j + 1, "op"
        elif c.isdigit() or (c == "." and js[j : j + 1].isdigit()):  # 26, .5, 1e3
            while j < n and (js[j].isalnum() or js[j] in "_."):
                j += 1
            i, prev = j, "value"
        elif c.isalnum() or c in "_$":  # a name
            while j < n and (js[j].isalnum() or js[j] in "_$"):
                j += 1
            name, i = js[i:j], j
            if prop:
                prev = "op"
            elif name in CONTROL_WORDS or (name == "await" and prev == "ctl"):
                prev = "ctl"  # if, while, for, with, and the await of "for await"
            else:
                prev = "op" if name in JS_WORDS else "value"
        else:  # punctuation, one character at a time
            if c == "(":
                parens.append(prev == "ctl")
                prev = "op"
            elif c == ")":
                if not parens:
                    raise Unsure("an unbalanced ')'")
                prev = "op" if parens.pop() else "value"
            else:
                prev = "value" if c == "]" else "op"
            dot, i = c == ".", j
    out, last = [], 0
    for a, b in cut:
        out.append(js[last:a])
        last = b
    out.append(js[last:])
    return "".join(out)


# Elements whose contents are text, even if they look like tags. Newer HTMLParsers know some of
# them; Python 3.9's knows none, so the parsers below skip tags inside them. A <plaintext> never ends.
RAW_TEXT = frozenset({"textarea", "title", "xmp", "plaintext"})


class _RawTextAware(HTMLParser):
    """An HTMLParser whose subclasses track the open RAW_TEXT element in self._raw. Inside one, a
    <script> or <style> is text: it must not swallow the element's end tag (Python 3.9 would)."""

    _raw: str | None = None

    def set_cdata_mode(self, elem, **kwargs):
        if self._raw in (None, elem):
            super().set_cdata_mode(elem, **kwargs)


class _ScriptBodies(_RawTextAware):
    """Offsets of the body of every real <script> element (optionally only those with a given id),
    found by an HTML parser, so script-like text in other elements is never touched."""

    def __init__(self, text: str, script_id: str | None) -> None:
        super().__init__(convert_charrefs=True)
        starts = [0]
        for line in text.split("\n"):
            starts.append(starts[-1] + len(line) + 1)
        self._starts, self._id = starts, script_id
        self.bodies: list[tuple[int, int]] = []
        self._open: int | None = None
        self._raw: str | None = None

    def _at(self) -> int:
        line, col = self.getpos()
        return self._starts[line - 1] + col

    def handle_starttag(self, tag, attrs):
        if self._raw:
            return
        if tag in RAW_TEXT:
            self._raw = tag
        elif tag == "script" and (
            self._id is None or dict(attrs).get("id") == self._id
        ):
            self._open = self._at() + len(self.get_starttag_text() or "")

    def handle_startendtag(self, tag, attrs):
        """A self-closed <script .../> has no body (HTMLParser would otherwise report it twice)."""

    def handle_endtag(self, tag):
        if self._raw:
            if tag == self._raw != "plaintext":
                self._raw = None
            return
        if tag == "script" and self._open is not None:
            self.bodies.append((self._open, self._at()))
            self._open = None


def strip_src_comments(text: str, script_id: str | None = None) -> tuple[str, int]:
    """Remove '// src:' provenance comments from the bodies of real script elements (only the one
    with id `script_id` if given), leaving the tags and everything outside scripts untouched.
    Returns the text and how many scripts with a '// src:' note were kept unchanged because the
    tokenizer could not read them with certainty."""
    p = _ScriptBodies(text, script_id)
    p.feed(text)
    p.close()
    out, last, unsure = [], 0, 0
    for a, b in p.bodies:
        body = text[a:b]
        try:
            body = strip_js_src_comments(body)
        except Unsure:
            unsure += bool(SRC_NOTE.search(body))
        out.append(text[last:a] + body)
        last = b
    out.append(text[last:])
    return "".join(out), unsure


class _StartTags(_RawTextAware):
    """Offsets and raw text of every real start tag, found by an HTML parser: text, escaped markup,
    comments and the contents of <script>, <style> and the RAW_TEXT elements are never tags."""

    def __init__(self, text: str) -> None:
        super().__init__(convert_charrefs=True)
        starts = [0]  # line starts, counting "\n" only, as HTMLParser.getpos() does
        for line in text.split("\n"):
            starts.append(starts[-1] + len(line) + 1)
        self._starts = starts
        self.tags: list[tuple[int, str]] = []
        self._raw: str | None = None

    def handle_starttag(self, tag, attrs):
        self.handle_startendtag(tag, attrs)
        if not self._raw and tag in RAW_TEXT:
            self._raw = tag

    def handle_startendtag(self, tag, attrs):
        """Record a tag; a self-closed one (an SVG <title/>) opens no raw text."""
        if self._raw:
            return
        raw = self.get_starttag_text() or ""
        line, col = self.getpos()
        self.tags.append((self._starts[line - 1] + col, raw))

    def handle_endtag(self, tag):
        if tag == self._raw != "plaintext":
            self._raw = None


def drop_source_attr(raw: str) -> tuple[str, int]:
    """A start tag's raw text without its data-source attribute(s), everything else byte for byte."""
    m = re.match(r"<[^ \t\n\f\r/>]+", raw)
    if not m:
        return raw, 0
    out, pos, n = [m.group(0)], m.end(), 0
    while pos < len(raw):
        a = ATTR_RE.match(raw, pos)
        if not a or a.end() == pos:
            out.append(raw[pos:])
            break
        if (a.group(1) or "").lower() == "data-source":
            n += 1
        else:
            out.append(raw[pos : a.end()])
        pos = a.end()
    return "".join(out), n


def strip_source_attrs(text: str) -> tuple[str, int]:
    """Remove data-source attributes from real start tags only; return the text and how many went."""
    p = _StartTags(text)
    p.feed(text)
    p.close()
    out, last, n = [], 0, 0
    for at, raw in p.tags:
        if not raw or text[at : at + len(raw)] != raw:
            continue  # the parser's offset doesn't match the text exactly: leave this tag alone
        new, k = drop_source_attr(raw)
        if k:
            out.append(text[last:at] + new)
            last, n = at + len(raw), n + k
    out.append(text[last:])
    return "".join(out), n


class _NotesSpans(HTMLParser):
    """Character spans of every <aside> whose class list contains "notes", including everything
    inside it (nested elements, comments, scripts), found by a real HTML parser."""

    def __init__(self, text: str) -> None:
        super().__init__(convert_charrefs=True)
        starts = [
            0
        ]  # offsets of each line start, counting "\n" only, exactly as HTMLParser.getpos() does
        for line in text.split("\n"):
            starts.append(starts[-1] + len(line) + 1)
        self._starts, self._text = starts, text
        self.spans: list[tuple[int, int]] = []
        self._depth, self._begin = 0, 0

    def _offset(self) -> int:
        line, col = self.getpos()
        return self._starts[line - 1] + col

    def handle_starttag(self, tag, attrs):
        if tag != "aside":
            return
        if self._depth:
            self._depth += 1
        elif "notes" in (dict(attrs).get("class") or "").split():
            self._depth, self._begin = 1, self._offset()

    def handle_endtag(self, tag):
        if tag == "aside" and self._depth:
            self._depth -= 1
            if self._depth == 0:
                at = self._offset()
                end = self._text.find(">", at)
                self.spans.append(
                    (self._begin, len(self._text) if end < 0 else end + 1)
                )

    def close(self):
        super().close()
        if self._depth:  # an unclosed notes block: drop the rest rather than publish it
            self.spans.append((self._begin, len(self._text)))
            self._depth = 0


def strip_notes(text: str) -> tuple[str, int]:
    """Remove every notes <aside> with all its content; returns the text and how many were removed."""
    p = _NotesSpans(text)
    p.feed(text)
    p.close()
    out, pos = [], 0
    for a, b in p.spans:
        out.append(text[pos:a])
        pos = b
    out.append(text[pos:])
    return "".join(out), len(p.spans)


def sanitize(doc: str, keep_sources: bool) -> tuple[str, int, int, int]:
    doc, n_notes = strip_notes(doc)
    # A raw scan, independent of the parser that stripped them. Deliberately broad: refusing a deck
    # whose aside merely mentions "notes" (class="side-notes") is safer than missing real notes
    # written in markup the parser reads differently from a browser (e.g. duplicate class attributes)
    if re.search(r"<aside\b[^>]*\bnotes\b", doc, re.I):
        die(
            "speaker notes remain after stripping (unusual markup?); fix the deck's aside.notes and retry"
        )
    # HTML comments other than the block markers can hold working notes
    doc = strip_comments(doc, keep=is_marker)
    cfg = read_config(doc)
    cfg["notes"] = False
    n_src = unsure = 0
    if not keep_sources:
        doc, n_src = strip_source_attrs(doc)
        cfg["showSources"] = False
        cfg["trace"] = (
            False  # sources are gone on purpose, so checking the copy must not ask for them
        )
        doc, unsure = strip_src_comments(doc)
    return write_config(doc, cfg), n_notes, n_src, unsure


class _NotesFinder(HTMLParser):
    """Finds any <aside> whose class list (after decoding character references) contains "notes"."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.found = 0

    def handle_starttag(self, tag, attrs):
        if tag == "aside" and "notes" in (dict(attrs).get("class") or "").split():
            self.found += 1


def notes_left(text: str) -> int:
    f = _NotesFinder()
    f.feed(text)
    return f.found


class _CommentFinder(HTMLParser):
    """Counts the comments html.parser finds, other than the block markers: a second, independent
    reading of the staged copy, so a comment the scanner missed stops the copy instead of shipping."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.found = 0

    def handle_comment(self, data):
        if not is_marker(f"<!--{data}-->"):
            self.found += 1


def comments_left(text: str) -> int:
    f = _CommentFinder()
    f.feed(text)
    f.close()
    return f.found


def cmd_public(a: argparse.Namespace) -> None:
    deck = deck_arg(a.deck)
    out_dir = Path(a.out).expanduser()
    if out_dir.suffix.lower() in {".html", ".htm"}:
        die("--out is a folder: index.html and assets/ are written inside it", 2)
    if out_dir.is_symlink() or (out_dir.exists() and not out_dir.is_dir()):
        die(f"{out_dir} is a symlink or a file; give a new folder", 2)
    out_dir = out_dir.resolve()
    if out_dir == deck.parent:
        die("--out must be a separate folder from the master deck's", 2)
    if out_dir.exists() and any(out_dir.iterdir()):
        die(
            f"{out_dir} is not empty; give a new or empty folder (nothing is overwritten or deleted)",
            2,
        )
    doc, n_notes, n_src, unsure = sanitize(
        deck.read_text(encoding="utf-8"), a.keep_sources
    )
    kept: list[str] = [f"{unsure} script(s) in the deck"] if unsure else []

    def clean(text: str, rel: str | None = None) -> str:
        """An embedded page is published too: no comments, notes or (unless kept) source annotations.
        rel is given when staging, so each page left with src: comments is reported once."""
        text = strip_notes(strip_comments(text))[0]
        if not a.keep_sources:
            text = strip_source_attrs(text)[0]
            text, k = strip_src_comments(text)
            if k and rel:
                kept.append(f"{k} script(s) in {rel}")
        return text

    files, problems = asset_closure(deck, doc, clean)
    if problems:
        die("cannot stage the assets: " + "; ".join(problems))
    stage = tmp_root() / "public"
    stage.mkdir()
    (stage / "index.html").write_text(doc, encoding="utf-8")
    for rel in files:
        dst = stage / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if Path(rel).suffix.lower() in {".html", ".htm"}:
            dst.write_text(
                clean(
                    (deck.parent / rel).read_text(encoding="utf-8", errors="replace"),
                    rel,
                ),
                encoding="utf-8",
            )
        else:
            shutil.copyfile(deck.parent / rel, dst)
    # Validate exactly what would be published: every file, since PDF and image metadata can hold
    # local paths too
    patterns = leak_patterns(tuple(dict.fromkeys(LEAK_ROOTS + (deck.parts[1],))))
    found, notes, comments = [], 0, 0
    for f in sorted(stage.rglob("*")):
        if not f.is_file():
            continue
        found += [f"{p}   (in {f.relative_to(stage)})" for p in file_leaks(f, patterns)]
        if f.suffix.lower() in {".html", ".htm"}:
            text = f.read_text(encoding="utf-8", errors="replace")
            notes += notes_left(text)
            comments += comments_left(text)
    if notes or comments:
        die(
            f"{notes} speaker-notes blocks and {comments} HTML comments remain in the staged copy "
            "(unusual markup?); nothing was written"
        )
    if found and not a.allow_paths:
        print(
            "Local paths would be published; nothing was written. Remove them from the deck or its assets "
            "(or pass --allow-paths after checking each):"
        )
        for p in found[:30]:
            print(f"  {p}")
        sys.exit(1)
    out_dir.mkdir(parents=True, exist_ok=True)
    shutil.copytree(stage, out_dir, dirs_exist_ok=True)
    print(
        f"{out_dir}: index.html and {len(files)} asset files; removed {n_notes} speaker notes and "
        f"{n_src} data-source attributes; N key off.\nBefore publishing, check the staged copy with its scratch kept "
        f"out of the folder:\n  deck.py check {out_dir / 'index.html'} --work {deck.parent / 'build' / 'public-check'}"
    )
    if kept:
        print(
            "NOTE: '// src:' comments were left in "
            + "; ".join(kept)
            + ", because that JavaScript could not be read with certainty and is never altered. "
            "If they must not be published, remove them in the master and stage again."
        )


# ---------------------------------------------------------------- facts


class _Facts(HTMLParser):
    VOID = {
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "source",
        "track",
        "wbr",
    }

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.slide = 0
        self.title = ""
        self.stack: list[list] = []  # [tag, fact-or-None, text-parts]
        self.facts: list[dict] = []
        self.in_notes = 0

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "section" and "slide" in (d.get("class") or "").split():
            self.slide += 1
            self.title = d.get("data-title", "")
        if tag == "aside" and "notes" in (d.get("class") or "").split():
            self.in_notes += 1
        if tag in self.VOID:
            if "data-source" in d:
                self.facts.append(
                    {
                        "slide": self.slide,
                        "title": self.title,
                        "text": d.get("alt") or d.get("src") or tag,
                        "src": d["data-source"] or "(EMPTY)",
                    }
                )
            return
        fact = None
        if "data-source" in d:
            label = (
                f"<{tag}"
                + (f' id="{d["id"]}"' if d.get("id") else "")
                + "> (drawn by script)"
            )
            fact = {
                "slide": self.slide,
                "title": self.title,
                "text": "",
                "label": label,
                "src": d["data-source"] or "(EMPTY)",
                "notes": bool(self.in_notes),
            }
        self.stack.append([tag, fact, []])

    def handle_endtag(self, tag):
        while self.stack:
            t, fact, parts = self.stack.pop()
            text = " ".join("".join(parts).split())
            if self.stack:
                self.stack[-1][2].append(" " + text + " " if text else "")
            if fact is not None:
                fact["text"] = text or fact.get("label", "")
                fact.pop("label", None)
                self.facts.append(fact)
            if t == "aside" and self.in_notes:
                self.in_notes -= 1
            if t == tag:
                break

    def handle_data(self, data):
        if self.stack:
            self.stack[-1][2].append(data)


def cmd_facts(a: argparse.Namespace) -> None:
    doc = deck_arg(a.deck).read_text(encoding="utf-8")
    body = doc[doc.find("<body") :]
    p = _Facts()
    p.feed(re.sub(r"<script.*?</script>", "", body, flags=re.S))
    facts = sorted(p.facts, key=lambda f: f["slide"])
    data = []
    m = re.search(r'<script id="deck-data">(.*?)</script>', doc, re.S)
    if m:
        for i, line in enumerate(m.group(1).splitlines(), 1):
            if re.search(r"//\s*src:", line) and not line.lstrip().startswith(
                ("/*", "*")
            ):
                code, src = re.split(r"//\s*src:", line, maxsplit=1)
                data.append(
                    {"line": i, "code": code.strip(), "src": src.strip() or "(EMPTY)"}
                )
    if a.json:
        print(json.dumps({"slides": facts, "data": data}, indent=2, ensure_ascii=False))
        return
    print("| Slide | Value on the slide | Source |\n|---|---|---|")
    for f in facts:
        txt = f["text"].replace("|", "\\|")[:120]
        print(f"| {f['slide']} {f['title']} | {txt} | {f['src']} |")
    if data:
        print("\n| deck-data line | Value | Source |\n|---|---|---|")
        for d in data:
            print(f"| {d['line']} | `{d['code'][:90]}` | {d['src']} |")
    print(
        f"\n{len(facts)} sourced values on slides, {len(data)} sourced data lines. "
        "Numbers with no source are listed as 'untraced' by check; figures and screenshots are not listed here."
    )


# ---------------------------------------------------------------- code

CHAR_EM = 0.6  # a monospace character is about 0.6em wide
TERM_PAD = 36  # the pane's left and right padding in px (style.css: .term.code pre)
COMMENT_STARTS = ("#", "//", "/*", "*", "--", "%", ";", '"""')
# C preprocessor lines start with "#" but are code
C_DIRECTIVE = re.compile(  # spaces after "#" only before names that are not English words
    r"#(?:[ \t]*(?:include|define|undef|ifdef|ifndef|endif|pragma)|(?:if|elif|else|error|warning|line))\b"
)


def is_comment(line: str) -> bool:
    t = line.lstrip()
    return t.startswith(COMMENT_STARTS) and not C_DIRECTIVE.match(t)


def parse_ranges(spec: str, last: int, what: str) -> list[tuple[int, int]]:
    """'70-82,99-106' -> [(70, 82), (99, 106)], checked against 1..last, in order, not overlapping."""
    out: list[tuple[int, int]] = []
    for part in spec.split(","):
        m = re.fullmatch(r"\s*(\d+)\s*(?:-\s*(\d+))?\s*", part)
        if not m:
            die(f"{what}: '{part}' is not N or N-M", 2)
        lo, hi = int(m.group(1)), int(m.group(2) or m.group(1))
        if lo > hi:
            die(f"{what}: {lo}-{hi} runs backwards", 2)
        if not 1 <= lo <= hi <= last:
            die(f"{what}: {lo}-{hi} is outside 1-{last}", 2)
        if out and lo <= out[-1][1]:
            die(f"{what}: ranges must be in order and not overlap", 2)
        out.append((lo, hi))
    return out


def numbers_in(spans: list[tuple[int, int]]) -> list[int]:
    return [n for lo, hi in spans for n in range(lo, hi + 1)]


def read_text_raw(path: str) -> str:
    """The file's text exactly, line endings included."""
    f = Path(path).expanduser()
    if not f.is_file():
        die(f"not a file: {f}", 2)
    try:
        with open(f, encoding="utf-8", newline="") as fh:
            return fh.read()
    except UnicodeDecodeError:
        die(f"not UTF-8 text: {f}", 2)


def split_lines(text: str) -> list[str]:
    """Lines without their endings (CRLF, CR or LF); an empty file has none."""
    lines = re.split(r"\r\n|\r|\n", text)
    return lines[:-1] if lines[-1] == "" else lines


def esc(t: str) -> str:
    return html.escape(t, quote=False)


def pane(
    kind: str, label: str, source: str, rows: list[str], widest: int, ln: int = 0
) -> str:
    """The pane's HTML; `ln` (the line-number width in characters) is set on <pre> for --wrap."""
    print(
        f"{len(rows)} lines, widest {widest} characters: about "
        f"{round(widest * CHAR_EM * 15 + TERM_PAD)}px wide at 15px, "
        f"{round(widest * CHAR_EM * 13 + TERM_PAD)}px at 13px (the slide's content is 1136px)",
        file=sys.stderr,
    )
    return (
        f'<div class="term {kind}" data-source="{html.escape(source)}">\n'
        f'  <div class="bar"><i></i><i></i><i></i><span class="path">{esc(label)}</span></div>\n'
        + (f'<pre style="--ln: {ln}ch">' if ln else "<pre>")
        + "\n".join(rows)
        + "</pre>\n</div>"
    )


def code_diff(a: argparse.Namespace) -> None:
    if a.file or a.lines is not None or a.hl is not None or a.dim_comments or a.wrap:
        die(
            "--diff takes two files, and no FILE, --lines, --hl, --dim-comments or --wrap",
            2,
        )
    if a.context < 0:
        die("--context must be 0 or more", 2)
    old_p, new_p = a.diff
    old_t, new_t = read_text_raw(old_p), read_text_raw(new_p)
    old, new = split_lines(old_t), split_lines(new_t)
    if old == new:
        if old_t == new_t:
            die("the two files are identical", 1)
        die(
            "the files differ only in line endings or the final newline, which a pane can't show: "
            "say so in words instead",
            1,
        )
    hunks: list[list[str]] = []
    for line in difflib.unified_diff(old, new, n=a.context, lineterm=""):
        if line.startswith("@@"):
            hunks.append([])
        if hunks:  # skips the ---/+++ file header
            hunks[-1].append(line)
    keep = (
        numbers_in(parse_ranges(a.hunks, len(hunks), "--hunks"))
        if a.hunks is not None
        else list(range(1, len(hunks) + 1))
    )
    rows, widest = [], 0
    # each hunk's @@ header marks the break, so no blank row between hunks
    for n in keep:
        for line in hunks[n - 1]:
            widest = max(widest, len(line.expandtabs(4)))
            cls = {"@": "dim", "-": "del", "+": "add"}.get(line[:1], "")
            rows.append(f'<span class="{cls}">{esc(line)}</span>' if cls else esc(line))
    label = a.label or f"{old_p} → {new_p}"
    shown = ", ".join(map(str, keep))
    print(
        f"hunks shown: {shown} of {len(hunks)}"
        + ("" if len(keep) == len(hunks) else "; say on the slide which were left out")
        + f"; a unified diff with {a.context} line(s) of context: describe it that way, "
        "not as a command that was not run",
        file=sys.stderr,
    )
    print(
        pane(
            "diff",
            label,
            f"{label}, unified diff, hunks {shown} of {len(hunks)}",
            rows,
            widest,
        )
    )


def code_excerpt(a: argparse.Namespace) -> None:
    if a.hunks is not None or a.context != 1:
        die("--hunks and --context are for --diff", 2)
    lines = split_lines(read_text_raw(a.file))
    if not lines:
        die(f"empty file: {a.file}", 2)
    spans = (
        parse_ranges(a.lines, len(lines), "--lines")
        if a.lines is not None
        else [(1, len(lines))]
    )
    hl = (
        set(numbers_in(parse_ranges(a.hl, len(lines), "--hl")))
        if a.hl is not None
        else set()
    )
    missing = sorted(hl - set(numbers_in(spans)))
    if missing:
        die(f"--hl lines {missing} are not in --lines", 2)
    w = len(str(spans[-1][1]))
    rows, widest = [], 0
    for i, (lo, hi) in enumerate(spans):
        if i and lo > spans[i - 1][1] + 1:  # a gap only where lines were left out
            rows.append(f'<span class="ln">{" " * w}</span><span class="gap">⋮</span>')
        for n in range(lo, hi + 1):
            t = lines[n - 1]
            widest = max(widest, len(t.expandtabs(4)) + w + 2)
            if n in hl and t.strip():  # an explicit highlight wins over dimming
                lead = len(t) - len(t.lstrip())
                body = esc(t[:lead]) + f'<span class="hl">{esc(t[lead:])}</span>'
            elif a.dim_comments and is_comment(t):
                body = f'<span class="dim">{esc(t)}</span>'
            else:
                body = esc(t)
            rows.append(f'<span class="ln">{n:>{w}}</span>{body}')
    label = a.label or a.file
    where = ", ".join(f"{lo}–{hi}" if lo != hi else f"{lo}" for lo, hi in spans)
    word = "line" if len(spans) == 1 and spans[0][0] == spans[0][1] else "lines"
    source = f"{label}, {word} {where}"
    if a.wrap:
        # each line a block, so long lines wrap with a hanging indent (style.css)
        rows = [f'<span class="cl">{r}</span>' for r in rows]
        print(pane("code wrap", label, source, rows, widest, w))
    else:
        print(pane("code", label, source, rows, widest))


def cmd_code(a: argparse.Namespace) -> None:
    if a.diff:
        code_diff(a)
    elif a.file:
        code_excerpt(a)
    else:
        die("give a FILE to excerpt, or --diff OLD NEW", 2)


# ---------------------------------------------------------------- gallery

GALLERY_EMBED = """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Embedded page</title>
<style>html,body{margin:0;height:100%;font:22px/1.5 Helvetica,Arial,sans-serif;background:#f7f8ff;color:#33313b}
main{height:100%;display:grid;place-items:center;text-align:center}b{color:#5458c9}</style></head>
<body><main><div><p><b>An embedded page</b>, loaded when its slide is reached.</p><p>Arrow keys pressed here are forwarded to the deck.</p></div></main>
<script>
document.addEventListener("keydown", function (e) {
  var t = e.target && e.target.tagName;
  if (t === "SELECT" || t === "INPUT" || t === "TEXTAREA" || e.metaKey || e.ctrlKey || e.altKey) return;
  var keys = ["ArrowRight", "ArrowLeft", "ArrowUp", "ArrowDown", "PageDown", "PageUp", " ", "Enter", "Backspace", "Home", "End", "f", "F", "n", "N"];
  if (window.parent !== window && keys.indexOf(e.key) >= 0) { e.preventDefault(); window.parent.postMessage({ deckKey: e.key }, "*"); }
});
</script></body></html>
"""


def cmd_gallery(a: argparse.Namespace) -> None:
    out_dir = Path(a.out).expanduser().resolve()
    (out_dir / "assets").mkdir(parents=True, exist_ok=True)
    src = (STYLES / "gallery.html").read_text(encoding="utf-8")
    blocks = {}
    for key in ("data", "charts"):
        m = re.search(rf"<!-- gallery:{key}\n(.*?)\n-->", src, re.S)
        blocks[key] = m.group(1) if m else ""
        src = re.sub(rf"<!-- gallery:{key}\n.*?\n-->\n?", "", src, flags=re.S)
    cfg = {"footer": f"Style gallery · {a.style}", **PRESETS["talk"]}
    f = out_dir / f"gallery-{a.style}.html"
    f.write_text(
        build_doc(
            f"Style gallery: {a.style}",
            "en",
            a.style,
            cfg,
            src,
            blocks["charts"] or DEFAULT_CHARTS,
            blocks["data"],
        ),
        encoding="utf-8",
    )
    (out_dir / "assets" / "gallery-embed.html").write_text(
        GALLERY_EMBED, encoding="utf-8"
    )
    print(f"wrote {f}")


# ---------------------------------------------------------------- main


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("new", help="scaffold a deck")
    p.add_argument("dir", help="the approved deck folder (created if missing)")
    p.add_argument("--title", required=True)
    p.add_argument(
        "--preset",
        choices=sorted(PRESETS),
        default="talk",
        help="sets deck-config defaults (see rules.md)",
    )
    p.add_argument("--style", default="indigo")
    p.add_argument(
        "--footer", default="", help="left footer text (the profile's short form)"
    )
    p.add_argument("--speaker", default="")
    p.add_argument("--affiliation", default="")
    p.add_argument(
        "--lang",
        default="en",
        help="the language tag for the user's spelling, e.g. en-GB, en-US, de (default en)",
    )
    p.add_argument("--name", help="file name without .html (default: from the title)")
    p.set_defaults(fn=cmd_new)

    p = sub.add_parser("styles", help="list styles")
    p.set_defaults(fn=cmd_styles)

    p = sub.add_parser("restyle", help="swap the style block")
    p.add_argument("deck")
    p.add_argument("--style", required=True)
    p.set_defaults(fn=cmd_restyle)

    p = sub.add_parser("update-engine", help="swap in the current engine")
    p.add_argument("deck")
    p.set_defaults(fn=cmd_update_engine)

    p = sub.add_parser("check", help="check assets and layout; take screenshots")
    p.add_argument("deck")
    p.add_argument(
        "--shots",
        choices=["final", "all", "none"],
        default="final",
        help="final: each slide fully revealed (default); all: every reveal step",
    )
    p.add_argument(
        "--work",
        help="scratch root (default: <deck dir>/build); files go in <root>/<deck name>/check",
    )
    p.add_argument(
        "--gap", type=int, help="empty-space-below warning threshold in px (default 70)"
    )
    p.add_argument(
        "--band",
        type=int,
        help="empty-band (hole between content) threshold in px (default 100)",
    )
    p.add_argument(
        "--min-font", type=float, help="smallest acceptable text in px (default 12)"
    )
    p.add_argument("--max-reveals", type=int, help="override the deck's maxReveals")
    p.add_argument("--strict", action="store_true", help="exit 1 on warnings too")
    p.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="print every note (info), not only untraced numbers",
    )
    p.set_defaults(fn=cmd_check)

    p = sub.add_parser("pdf", help="PDF with a page per reveal step")
    p.add_argument("deck")
    p.add_argument(
        "--out",
        help="the .pdf to write, inside the deck folder (default: beside the deck; a previous PDF there is replaced)",
    )
    p.add_argument(
        "--force",
        action="store_true",
        help="export even if check would report layout errors",
    )
    p.add_argument(
        "--scale",
        type=float,
        default=1.5,
        help="device scale factor (1.5 = 1920x1080 pages)",
    )
    p.add_argument(
        "--final-only",
        action="store_true",
        help="one page per slide, all reveals shown",
    )
    p.set_defaults(fn=cmd_pdf)

    p = sub.add_parser(
        "public",
        help="stage a public copy: index.html + assets, no notes or source paths",
    )
    p.add_argument("deck")
    p.add_argument(
        "--out",
        required=True,
        help="a new or empty folder (not the master's); index.html and assets/ go inside",
    )
    p.add_argument(
        "--keep-sources",
        action="store_true",
        help="keep data-source attributes and src comments",
    )
    p.add_argument(
        "--allow-paths",
        action="store_true",
        help="publish even though local paths were found (check each first)",
    )
    p.set_defaults(fn=cmd_public)

    p = sub.add_parser("facts", help="list sourced values")
    p.add_argument("deck")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_facts)

    p = sub.add_parser(
        "code",
        help="print a verbatim code excerpt or a diff as a .term.code / .term.diff pane",
    )
    p.add_argument("file", nargs="?", help="the file to excerpt (a local copy)")
    p.add_argument(
        "--lines", help="line ranges to show, e.g. 70-82,99-106 (default: all)"
    )
    p.add_argument("--hl", help="lines to highlight, e.g. 73,77-78")
    p.add_argument(
        "--dim-comments",
        action="store_true",
        help='dim whole-line comments (lines starting #, //, /*, *, --, %%, ; or """)',
    )
    p.add_argument(
        "--wrap",
        action="store_true",
        help="wrap long lines under the text, for prose sources such as LaTeX or Markdown (not with --diff)",
    )
    p.add_argument(
        "--diff",
        nargs=2,
        metavar=("OLD", "NEW"),
        help="a unified diff of two files instead",
    )
    p.add_argument(
        "--context", type=int, default=1, help="diff context lines (default 1)"
    )
    p.add_argument("--hunks", help="diff hunks to show, e.g. 1,3 (default: all)")
    p.add_argument(
        "--label",
        help="the bar's text and the source: the real path and commit, e.g. 'src/x.c @ 5569efd6'",
    )
    p.set_defaults(fn=cmd_code)

    p = sub.add_parser("gallery", help="build a style's component gallery")
    p.add_argument("--style", default="indigo")
    p.add_argument("--out", required=True)
    p.set_defaults(fn=cmd_gallery)

    a = ap.parse_args()
    for stream in (sys.stdout, sys.stderr):  # panes and messages hold non-ASCII (→ ⋮ −)
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    try:
        a.fn(a)
    except subprocess.TimeoutExpired as e:
        die(f"the browser timed out: {e}")
    except (RuntimeError, OSError) as e:
        die(str(e))


if __name__ == "__main__":
    main()
