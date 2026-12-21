"""Tests for scripts/deck.py: the public-copy sanitiser, reference and leak checks, and (when
Chrome is installed) the layout checker end to end. Standard library only:

    python3 -m unittest discover -s tests        # from the skill folder; about a minute with Chrome
"""

from __future__ import annotations

import io
import os
import random
import re
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
DECK_PY = SKILL / "scripts" / "deck.py"
sys.path.insert(0, str(DECK_PY.parent))
import deck


def run_deck(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(DECK_PY), *args],
        capture_output=True,
        text=True,
        timeout=600,
    )


def chrome_available() -> bool:
    try:
        with redirect_stderr(io.StringIO()):
            deck.chrome_path()
        return True
    except SystemExit:
        return False


class CommentTests(unittest.TestCase):
    def test_comments_in_scripts_styles_and_attribute_values_are_text(self):
        text = (
            '<p title="<!-- a -->">x</p><script>var s = "<!-- b";\nvar e = "-->";</script>'
            "<style>/* <!-- c --> */</style><textarea><!-- d --></textarea><!-- real -->"
        )
        self.assertEqual(deck.strip_comments(text), text.replace("<!-- real -->", ""))

    def test_comment_endings_follow_the_browser(self):
        self.assertEqual(deck.strip_comments("a<!-- x --!>b"), "ab")
        self.assertEqual(deck.strip_comments("a<!-->b<!--->c"), "abc")
        self.assertEqual(deck.strip_comments("a<!-- never closed"), "a")

    def test_stray_quotes_and_self_closed_titles_do_not_hide_comments(self):
        text = '<div class="card"">a</div><!-- note 1 --><svg><title/></svg><!-- note 2 -->'
        self.assertNotIn("note", deck.strip_comments(text))
        self.assertEqual(deck.comments_left(deck.strip_comments(text)), 0)

    def test_block_markers_are_kept_when_asked(self):
        text = (
            "<!-- slides:engine-css -->x<!-- /slides:engine-css --><!-- note -->"
            "<!-- slides: cut if running late --><!-- slides:style TODO check -->"
        )
        self.assertEqual(
            deck.strip_comments(text, keep=deck.is_marker),
            "<!-- slides:engine-css -->x<!-- /slides:engine-css -->",
        )


class SanitizeTests(unittest.TestCase):
    DOC = (
        '<html><head><script type="application/json" id="deck-config">{"notes": true}</script>'
        "</head><body><!-- slides:engine-js --><!-- working note -->"
        '<section class="slide"><p data-source="/Users/me/a.md:3">42</p>'
        '<aside class="notes">Say <b>this</b>.</aside></section>'
        '<script id="deck-data">const A = [1, 2]; // src: a.csv:2\n'
        'const T = "<!-- kept";</script></body></html>'
    )

    def test_public_copy_loses_notes_comments_and_sources_only(self):
        out, n_notes, n_src, unsure = deck.sanitize(self.DOC, keep_sources=False)
        self.assertEqual((n_notes, n_src, unsure), (1, 1, 0))
        for gone in ("working note", "Say", "data-source", "src: a.csv", "/Users/me"):
            self.assertNotIn(gone, out)
        for kept in (
            "<!-- slides:engine-js -->",
            "const A = [1, 2];",
            'const T = "<!-- kept";',
        ):
            self.assertIn(kept, out)
        self.assertIn('"notes": false', out)

    def test_unreadable_script_is_kept_byte_for_byte_and_counted(self):
        script = "<script>var r = /a/g; // src: a.csv\n</script>"
        out, unsure = deck.strip_src_comments(script)
        self.assertEqual((out, unsure), (script, 1))


class ReferenceTests(unittest.TestCase):
    def test_asset_closure_reports_missing_and_outside_files(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "assets").mkdir()
            (root / "assets" / "ok.png").write_bytes(b"png")
            page = root / "deck.html"
            doc = '<img src="assets/ok.png"><img src="assets/gone.png"><img src="../x.png">'
            page.write_text(doc, encoding="utf-8")
            files, problems = deck.asset_closure(page, doc)
        self.assertEqual(files, ["assets/ok.png"])
        self.assertEqual(len(problems), 2)
        self.assertTrue(any("does not exist" in p for p in problems))
        self.assertTrue(any("outside the deck folder" in p for p in problems))

    def test_leaks_find_local_paths_in_text(self):
        found = deck.leaks(
            'a /Users/me/x.md b ~/notes/y c C:\\Users\\me d file:///tmp/z "'
        )
        self.assertEqual(
            found,
            sorted(["/Users/me/x.md", "~/notes/y", "C:\\Users\\me", "file:///tmp/z"]),
        )

    def test_binary_files_give_no_chance_matches(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "noise.bin"
            f.write_bytes(
                random.Random(1).randbytes(4_000_000) + b"\xff/Users/me/secret.txt\x00"
            )
            self.assertEqual(deck.file_leaks(f), ["/Users/me/secret.txt"])

    def test_output_survives_a_non_utf8_console(self):
        with tempfile.TemporaryDirectory() as d:
            old, new = Path(d) / "a.txt", Path(d) / "b.txt"
            old.write_text("x = 1\n", encoding="utf-8")
            new.write_text("x = −1\n", encoding="utf-8")
            r = subprocess.run(
                [sys.executable, str(DECK_PY), "code", "--diff", str(old), str(new)],
                capture_output=True,
                env={**os.environ, "PYTHONIOENCODING": "cp1252"},
            )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("−1".encode(), r.stdout)

    def test_public_refuses_a_deck_with_local_paths_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            r = run_deck("new", str(root), "--title", "Test deck", "--name", "t")
            self.assertEqual(r.returncode, 0, r.stderr)
            page = root / "t.html"
            doc = page.read_text(encoding="utf-8")
            page.write_text(
                doc.replace("</h1>", " /fred/oz999/me/run.py</h1>", 1), encoding="utf-8"
            )
            out = root / "public"
            r = run_deck("public", str(page), "--out", str(out))
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("/fred/oz999/me/run.py", r.stdout)
            self.assertFalse(out.exists())

    def test_update_engine_and_restyle_leave_a_current_deck_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            r = run_deck("new", d, "--title", "Test deck", "--name", "t")
            self.assertEqual(r.returncode, 0, r.stderr)
            page = Path(d) / "t.html"
            before = page.read_bytes()
            for args in (("update-engine",), ("restyle", "--style", "indigo")):
                r = run_deck(*args, str(page))
                self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(page.read_bytes(), before)

    def test_style_fonts_are_embedded_not_linked(self):
        block = deck.style_block("indigo")
        self.assertIn("data:font/woff2;base64,", block)
        self.assertNotIn('url("fonts/', block)
        self.assertNotIn("googleapis", block)


@unittest.skipUnless(
    chrome_available(), "needs Google Chrome or Chromium (set SLIDES_CHROME)"
)
class EndToEndTests(unittest.TestCase):
    """Real decks through deck.py and headless Chrome."""

    def make_deck(
        self, root: Path, slide: str, data: str = "", charts: str = ""
    ) -> Path:
        r = run_deck(
            "new",
            str(root),
            "--title",
            "Test deck",
            "--name",
            "t",
            "--preset",
            "report",
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        page = root / "t.html"
        doc = page.read_text(encoding="utf-8")
        doc = doc.replace(
            '</div></div>\n\n<script id="deck-data">',
            slide + '</div></div>\n\n<script id="deck-data">',
            1,
        )
        doc = doc.replace(
            '<script id="deck-data">\n', '<script id="deck-data">\n' + data, 1
        )
        doc = doc.replace(
            '<script id="deck-charts">\n', '<script id="deck-charts">\n' + charts, 1
        )
        page.write_text(doc, encoding="utf-8")
        return page

    def test_check_reports_script_errors_and_untraced_numbers(self):
        slide = '<section class="slide" data-title="S"><header><h2>Claim</h2></header><p>Up 37 points</p><svg id="c" width="100%"></svg><svg viewBox="0 0 1000 100" style="width: 200px" role="img" aria-label="t"><text x="0" y="50" font-size="20">tiny</text></svg></section>\n'
        with tempfile.TemporaryDirectory() as d:
            page = self.make_deck(
                Path(d),
                slide,
                charts='Deck.charts.hbar("typo", [["a", 1]]);\nnoSuchFunction();\n',
            )
            r = run_deck("check", str(page), "--shots", "none")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('no <svg> element with id "typo"', r.stdout)
        self.assertIn("noSuchFunction", r.stdout)
        self.assertRegex(r.stdout, r"untraced: Numbers with no data-source: .*37")
        self.assertRegex(r.stdout, r'small-text: SVG text "tiny" .* is 4(\.0)?px')

    def test_pdf_has_a_page_per_reveal_state_or_per_slide_when_final_only(self):
        slide = '<section class="slide" data-title="S"><header><h2>Claim</h2></header><p class="frag" data-frag="1">a</p></section>\n'
        with tempfile.TemporaryDirectory() as d:
            # 3 slides: the template's 2 (one with a reveal) and this one, with a reveal
            page = self.make_deck(Path(d), slide)
            summaries = []
            for args in ((), ("--final-only", "--out", str(Path(d) / "final.pdf"))):
                r = run_deck("pdf", str(page), *args)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                summaries.append(
                    re.search(
                        r"(\d+) slides, (\d+) states, (\d+) PDF pages", r.stdout
                    ).groups()
                )
        self.assertEqual(summaries, [("3", "5", "5"), ("3", "3", "3")])

    def test_public_copy_runs_and_keeps_scripts_intact(self):
        slide = '<section class="slide" data-title="S"><header><h2>Claim</h2></header><svg id="c" width="100%" data-source="a.csv"></svg></section>\n'
        data = (
            'const ROWS = [["a", 3]]; // src: a.csv:2\nconst T = "<!--", E = "-->";\n'
        )
        charts = 'if (T + E !== "<!---->") throw new Error("script altered");\nDeck.charts.hbar("c", ROWS);\n'
        with tempfile.TemporaryDirectory() as d:
            page = self.make_deck(Path(d), slide, data, charts)
            out = Path(d) / "public"
            r = run_deck("public", str(page), "--out", str(out))
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            published = (out / "index.html").read_text(encoding="utf-8")
            self.assertNotIn("src: a.csv", published)
            r = run_deck(
                "check",
                str(out / "index.html"),
                "--shots",
                "none",
                "--work",
                os.path.join(d, "w"),
            )
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertNotIn("ERROR", r.stdout)


if __name__ == "__main__":
    unittest.main()
