#!/usr/bin/env python3
"""Behavioural tests for the deploy gate (scripts/validate_site.py).

The gate is the only thing standing between a broken page and production, and
until now nothing tested the gate itself. These tests run it as a subprocess
against a mutated copy of site/, so they exercise the real script end to end
without importing it.

Run:
    python3 -m unittest discover -s tests -v

Standard library only, matching the rest of the repo.
"""

from __future__ import annotations

import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
GATE = ROOT / "scripts" / "validate_site.py"
SITE = ROOT / "site"


def run_gate(mutate=None):
    """Copy site/ + the gate into a temp dir, optionally mutate, run the gate.

    Returns (exit_code, combined_output).
    """
    with tempfile.TemporaryDirectory() as tmp:
        work = pathlib.Path(tmp)
        shutil.copytree(SITE, work / "site")
        (work / "scripts").mkdir()
        shutil.copy(GATE, work / "scripts" / "validate_site.py")
        if mutate:
            mutate(work / "site")
        proc = subprocess.run(
            [sys.executable, "scripts/validate_site.py"],
            cwd=work, capture_output=True, text=True,
        )
        return proc.returncode, proc.stdout + proc.stderr


def read(site: pathlib.Path, name: str) -> str:
    return (site / name).read_text(encoding="utf-8")


def write(site: pathlib.Path, name: str, text: str) -> None:
    (site / name).write_text(text, encoding="utf-8")


class GateAcceptsTheRealSite(unittest.TestCase):
    """Regression guard: the gate must stay green on the shipped site."""

    def test_unmodified_site_passes(self):
        code, out = run_gate()
        self.assertEqual(code, 0, f"gate must accept the real site:\n{out}")
        self.assertIn("All checks passed", out)


class GateCatchesMissingBoilerplate(unittest.TestCase):
    """Existing behaviour worth pinning down so a refactor cannot lose it."""

    def test_new_page_without_lang_and_viewport_is_rejected(self):
        def mutate(site):
            write(site, "pricing.html",
                  "<!doctype html><html><head><title>Pricing</title></head>"
                  "<body><h1>Pricing</h1></body></html>")
        code, out = run_gate(mutate)
        self.assertEqual(code, 1)
        self.assertIn("pricing.html: missing lang attribute", out)
        self.assertIn("pricing.html: missing viewport", out)

    def test_unbalanced_tags_are_rejected(self):
        # Dropping </footer> makes the next </div> close the wrong element; the
        # gate reports the mismatch rather than an "unclosed" stack.
        def mutate(site):
            write(site, "index.html", read(site, "index.html").replace("</footer>", ""))
        code, out = run_gate(mutate)
        self.assertEqual(code, 1)
        self.assertIn("closes <footer>", out)

    def test_truly_unclosed_tag_is_rejected(self):
        def mutate(site):
            write(site, "index.html", read(site, "index.html").replace("</body>\n</html>", ""))
        code, out = run_gate(mutate)
        self.assertEqual(code, 1)
        self.assertIn("unclosed", out)

    def test_broken_json_ld_is_rejected(self):
        def mutate(site):
            src = read(site, "index.html").replace('"@type": "WebSite",', '"@type": "WebSite",,')
            write(site, "index.html", src)
        code, out = run_gate(mutate)
        self.assertEqual(code, 1)
        self.assertIn("JSON-LD invalid", out)


class GateDetectsDarkThemeRemoval(unittest.TestCase):
    """The hole this suite exists to close.

    The gate's 'dark theme' assertion used to be a substring search over the
    whole document. index.html carries <meta name="theme-color" media="(prefers-
    color-scheme: dark)">, which satisfies that substring on its own -- so the
    entire dark-theme stylesheet could be deleted and the gate still printed
    "All checks passed", reporting success for exactly the regression it exists
    to prevent. The assertion now reads the page's CSS instead.
    """

    @staticmethod
    def _strip_dark_css(site):
        src = read(site, "index.html")
        block = re.search(r"  @media \(prefers-color-scheme: dark\) \{.*?\n  \}\n", src, re.S)
        assert block, "dark-theme CSS block not found -- test needs updating"
        write(site, "index.html", src.replace(block.group(0), ""))

    def test_deleting_the_dark_theme_css_is_rejected(self):
        code, out = run_gate(self._strip_dark_css)
        self.assertEqual(
            code, 1,
            "gate passed a site with its dark-theme CSS deleted:\n" + out)

    def test_theme_color_meta_alone_does_not_satisfy_the_dark_theme_check(self):
        """The meta tag is browser chrome colour, not a stylesheet."""
        def mutate(site):
            GateDetectsDarkThemeRemoval._strip_dark_css(site)
            # The theme-color meta tag survives and still contains the substring.
            self_src = read(site, "index.html")
            assert 'media="(prefers-color-scheme: dark)"' in self_src
        code, out = run_gate(mutate)
        self.assertEqual(code, 1)
        self.assertIn("dark theme", out)

    def test_extracting_css_to_a_stylesheet_is_allowed(self):
        """The likeliest first move of any redesign. The theming rules still
        exist -- they just live in a file now -- so the gate must not report
        them as deleted."""
        def mutate(site):
            for name in ("index.html", "404.html"):
                src = read(site, name)
                block = re.search(r"<style>(.*?)</style>", src, re.S)
                (site / "styles.css").write_text(block.group(1), encoding="utf-8")
                write(site, name,
                      src.replace(block.group(0), '<link rel="stylesheet" href="/styles.css">'))
        code, out = run_gate(mutate)
        self.assertEqual(
            code, 0,
            "moving CSS into a stylesheet must not read as deleted dark mode:\n" + out)


class GateCatchesCspBlockedSubresources(unittest.TestCase):
    """The CSP is default-src 'self'. Anything the gate misses here ships and
    is then blocked at runtime in production, where it is far more expensive
    to notice."""

    def _inject(self, snippet):
        def mutate(site):
            write(site, "index.html",
                  read(site, "index.html").replace("</head>", snippet + "</head>"))
        return mutate

    def test_double_quoted_external_script_is_caught(self):
        # Control: this one already works.
        code, out = run_gate(self._inject('<script src="https://cdn.example.com/a.js"></script>'))
        self.assertEqual(code, 1)
        self.assertIn("external subresource", out)

    def test_single_quoted_external_script_is_caught(self):
        code, out = run_gate(self._inject("<script src='https://cdn.example.com/a.js'></script>"))
        self.assertEqual(code, 1, "single-quoted src slipped past the gate:\n" + out)

    def test_protocol_relative_external_script_is_caught(self):
        code, out = run_gate(self._inject('<script src="//cdn.example.com/a.js"></script>'))
        self.assertEqual(code, 1, "protocol-relative src slipped past the gate:\n" + out)

    def test_multi_value_rel_stylesheet_is_caught(self):
        code, out = run_gate(
            self._inject('<link rel="stylesheet preload" href="https://cdn.example.com/a.css">'))
        self.assertEqual(code, 1, "multi-value rel slipped past the gate:\n" + out)

    def test_css_import_of_external_stylesheet_is_caught(self):
        def mutate(site):
            write(site, "index.html",
                  read(site, "index.html").replace(
                      "<style>", '<style>@import url("https://fonts.example.com/f.css");', 1))
        code, out = run_gate(mutate)
        self.assertEqual(code, 1, "@import slipped past the gate:\n" + out)

    def test_script_from_a_csp_allowed_host_is_not_flagged(self):
        """site/_headers admits https://www.googletagmanager.com in script-src,
        so the GA4 loader is allowed at runtime and must not fail the gate."""
        code, out = run_gate(self._inject(
            '<script async src="https://www.googletagmanager.com/gtag/js?id=G-TEST1234"></script>'))
        self.assertEqual(code, 0, "a CSP-allowed script host was flagged:\n" + out)

    def test_non_script_from_a_csp_allowed_script_host_is_caught(self):
        """The exemption is script-src only: an image from the same host is
        still governed by img-src and must still fail."""
        code, out = run_gate(self._inject('<img src="https://www.googletagmanager.com/x.gif" alt="">'))
        self.assertEqual(code, 1, "a non-script from a script-src host slipped past:\n" + out)

    def test_relative_subresource_is_not_flagged(self):
        """Same-origin assets are exactly what the CSP allows -- flagging them
        would train the reader to ignore this check."""
        def mutate(site):
            (site / "app.js").write_text("// local\n", encoding="utf-8")
            write(site, "index.html",
                  read(site, "index.html").replace("</head>", '<script src="/app.js"></script></head>'))
        code, out = run_gate(mutate)
        self.assertEqual(code, 0, "a same-origin subresource must not be flagged:\n" + out)


class GateCatchesCssAndSvgFetches(unittest.TestCase):
    """Four constructs that fetch, that the CSP refuses at runtime, and that
    the gate could not see. The url() case is the likeliest way a contributor
    ships a Google Font and only finds out in production."""

    def _style(self, snippet):
        def mutate(site):
            write(site, "index.html",
                  read(site, "index.html").replace("<style>", "<style>" + snippet, 1))
        return mutate

    def test_external_background_image_url_is_caught(self):
        code, out = run_gate(
            self._style('.x{background-image:url("https://cdn.example.com/bg.png")}'))
        self.assertEqual(code, 1, "CSS url() slipped past the gate:\n" + out)

    def test_external_font_face_src_is_caught(self):
        code, out = run_gate(
            self._style('@font-face{font-family:X;src:url("https://fonts.gstatic.com/x.woff2")}'))
        self.assertEqual(code, 1, "@font-face url() slipped past the gate:\n" + out)

    def test_external_mask_icon_is_caught(self):
        def mutate(site):
            write(site, "index.html", read(site, "index.html").replace(
                "</head>", '<link rel="mask-icon" href="https://cdn.example.com/m.svg"></head>'))
        code, out = run_gate(mutate)
        self.assertEqual(code, 1, "mask-icon slipped past the gate:\n" + out)

    def test_external_svg_use_sprite_is_caught(self):
        def mutate(site):
            write(site, "index.html", read(site, "index.html").replace(
                "<main>", '<main><svg><use href="https://cdn.example.com/s.svg#m"/></svg>'))
        code, out = run_gate(mutate)
        self.assertEqual(code, 1, "<use href> slipped past the gate:\n" + out)

    def test_local_url_in_css_is_not_flagged(self):
        """Same-origin is exactly what the CSP allows."""
        def mutate(site):
            (site / "bg.png").write_bytes(b"\x89PNG\r\n")
            write(site, "index.html", read(site, "index.html").replace(
                "<style>", '<style>.x{background-image:url("/bg.png")}', 1))
        code, out = run_gate(mutate)
        self.assertEqual(code, 0, "a same-origin url() must not be flagged:\n" + out)


class GateSeesSubdirectories(unittest.TestCase):
    """The gate globbed site/*.html non-recursively, so an entire nested page
    escaped every check at once -- no lang, no viewport, no <main>, unbalanced
    markup and an external script all returned "All checks passed"."""

    def test_nested_page_is_checked(self):
        def mutate(site):
            (site / "nested").mkdir()
            (site / "nested" / "index.html").write_text(
                '<html><head><title>x</title></head><body><div>'
                '<script src="https://evil.example.com/a.js"></script></body></html>',
                encoding="utf-8")
        code, out = run_gate(mutate)
        self.assertEqual(code, 1, "a nested page escaped every check:\n" + out)
        self.assertIn("missing lang attribute", out)
        self.assertIn("external subresource", out)


class SitemapIsDated(unittest.TestCase):
    """changefreq without lastmod tells a crawler how often to come back but
    never whether anything actually changed."""

    def test_sitemap_declares_lastmod(self):
        src = (SITE / "sitemap.xml").read_text(encoding="utf-8")
        self.assertIn("<lastmod>", src)

    def test_lastmod_is_a_valid_iso_date(self):
        src = (SITE / "sitemap.xml").read_text(encoding="utf-8")
        found = re.findall(r"<lastmod>([^<]+)</lastmod>", src)
        self.assertTrue(found, "no <lastmod> element found")
        for value in found:
            self.assertRegex(value.strip(), r"^\d{4}-\d{2}-\d{2}$")

    def test_every_url_entry_has_a_lastmod(self):
        src = (SITE / "sitemap.xml").read_text(encoding="utf-8")
        self.assertEqual(
            len(re.findall(r"<url>", src)),
            len(re.findall(r"<lastmod>", src)),
            "every <url> entry needs its own <lastmod>")


class RepoDoesNotTrackBuildArtifacts(unittest.TestCase):
    """Compiled bytecode encodes the interpreter version and the source mtime,
    so it goes stale silently and differs per contributor."""

    def test_no_compiled_bytecode_is_tracked(self):
        tracked = subprocess.run(
            ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split()
        offenders = [f for f in tracked if f.endswith((".pyc", ".pyo")) or "__pycache__" in f]
        self.assertEqual(offenders, [], f"build artifacts are tracked: {offenders}")


class CspDoesNotAllowInlineScript(unittest.TestCase):
    """The page ships zero executable JavaScript. The deployment doc deferred
    removing 'unsafe-inline' on the belief that some browsers evaluate JSON-LD
    against script-src; serving the real page under script-src 'none' in
    Chromium produced zero violations and left the JSON-LD parseable, so the
    allowance bought nothing."""

    @staticmethod
    def _csp():
        headers = (ROOT / "site" / "_headers").read_text(encoding="utf-8")
        match = re.search(r"Content-Security-Policy:\s*(.+)", headers)
        assert match, "no Content-Security-Policy in site/_headers"
        return match.group(1).strip()

    @staticmethod
    def _directive(csp, name):
        for part in csp.split(";"):
            tokens = part.strip().split()
            if tokens and tokens[0] == name:
                return tokens[1:]
        return []

    def test_script_src_does_not_allow_unsafe_inline(self):
        self.assertNotIn("'unsafe-inline'", self._directive(self._csp(), "script-src"))

    def test_style_src_still_allows_inline(self):
        """The page really does use inline <style>; removing this would break it."""
        self.assertIn("'unsafe-inline'", self._directive(self._csp(), "style-src"))

    # The only executable scripts allowed: the GA4 loader (admitted by
    # script-src https://www.googletagmanager.com), its same-origin config
    # file, and fingerprinted same-origin client-side calculator scripts
    # (admitted by 'self'). None are inline, so 'unsafe-inline' stays out.
    ALLOWED_SCRIPTS = (
        re.compile(r'\bsrc="https://www\.googletagmanager\.com/gtag/js\?id=G-[A-Z0-9]+"'),
        re.compile(r'\bsrc="/assets/ga4\.[0-9a-f]{8}\.js"'),
        re.compile(r'\bsrc="/assets/fee-calculator\.[0-9a-f]{8}\.js"'),
    )

    def test_no_executable_script_is_served(self):
        """Guards the assumption the tightened policy rests on: no inline
        executable script, and no external script except the GA4 loader and
        approved fingerprinted same-origin assets."""
        for page in sorted(SITE.rglob("*.html")):
            with self.subTest(page=page.name):
                src = page.read_text(encoding="utf-8")
                for tag in re.findall(r"<script\b[^>]*>", src, re.I):
                    if "application/ld+json" in tag.lower():
                        continue
                    self.assertTrue(
                        any(p.search(tag) for p in self.ALLOWED_SCRIPTS),
                        f"{page.name} serves an executable script: {tag}")


class PrintStylesheetExists(unittest.TestCase):
    """prefers-color-scheme still applies when printing, so a reader whose OS
    is in dark mode printed the dark palette as a near-black page fill."""

    def test_index_has_a_print_block_that_restores_a_light_background(self):
        css = (SITE / "index.html").read_text(encoding="utf-8")
        match = re.search(r"@media print \{(.*?)\n  \}\n", css, re.S)
        self.assertIsNotNone(match, "no @media print block")
        self.assertIn("--bg: #FFFFFF", match.group(1))

    def test_print_block_reveals_link_urls(self):
        css = (SITE / "index.html").read_text(encoding="utf-8")
        self.assertRegex(css, r'a\[href\^="http"\]::after')
        self.assertIn("attr(href)", css)


class LandmarksArePresent(unittest.TestCase):
    """A page whose content sits in no landmark gives a screen-reader user no
    way to skip to it. 404.html already got this right; index.html did not."""

    def test_every_page_has_a_main_landmark(self):
        for page in sorted(SITE.rglob("*.html")):
            with self.subTest(page=page.name):
                src = page.read_text(encoding="utf-8")
                self.assertRegex(
                    src, r"<main[\s>]",
                    f"{page.name} has no <main> landmark")


class FactCheckLedgerScorecardIsConsistent(unittest.TestCase):
    """The ledger is the site's credibility asset — README points at it and the
    landing page advertises it as "finished and public". Its scorecard is a
    summary of its own table, so it can be checked by counting. It was wrong:
    the scorecard claimed 15/6/10/7 while the 38 rows are 17/5/10/6. The totals
    agreed at 38, which is exactly why nobody noticed."""

    MARKERS = {
        "\u2705": "Confirmed",
        "\U0001f7e1": "Partly true / overstated",
        "\u26a0\ufe0f": "Materially wrong",
        "\u2753": "Unsubstantiated",
    }
    LEDGER = ROOT / "docs" / "fact-check-ledger.md"

    def _counts(self):
        """(row counts, scorecard counts) — scorecard rows excluded from rows."""
        import collections
        rows = collections.Counter()
        score = {}
        in_scorecard = False
        for line in self.LEDGER.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("## Scorecard"):
                in_scorecard = True
                continue
            if in_scorecard and line.startswith("##"):
                in_scorecard = False
            if not line.startswith("|"):
                continue
            if re.match(r"^\|\s*-+", line) or line.lower().startswith("| # | claim"):
                continue
            hit = [n for m, n in self.MARKERS.items() if m in line]
            if not hit:
                continue
            if in_scorecard:
                num = re.search(r"\|\s*(\d+)\s*\|\s*$", line)
                if num:
                    score[hit[0]] = int(num.group(1))
            else:
                rows[hit[0]] += 1
        return rows, score

    def test_scorecard_matches_the_rows_it_summarises(self):
        rows, score = self._counts()
        self.assertTrue(score, "no scorecard counts parsed")
        for label in self.MARKERS.values():
            with self.subTest(status=label):
                self.assertEqual(
                    score.get(label), rows.get(label, 0),
                    f"scorecard says {score.get(label)} for {label!r} "
                    f"but {rows.get(label, 0)} rows are marked that way")

    def test_row_total_matches_readme_claim(self):
        rows, _ = self._counts()
        self.assertEqual(sum(rows.values()), 38,
                         "README.md advertises 38 claims")


if __name__ == "__main__":
    unittest.main(verbosity=2)
