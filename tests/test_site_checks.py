#!/usr/bin/env python3
"""Tests for the SEO checks (scripts/check_links.py, check_sitemap.py,
check_pages.py).

The checks are the gate that keeps a broken link, a dangling sitemap entry or
a page with no description from reaching production, so each one has to be
shown to fail on a page that is actually broken. A check that cannot fail is
indistinguishable from a check that does nothing.

They run the real scripts as subprocesses against a mutated copy of site/,
the same way the rest of the suite exercises scripts/validate_site.py, so what
is tested is the script that runs in CI and not an import of it.

Run:
    python3 -m unittest discover -s tests -v

Standard library only, matching the rest of the repo.
"""

from __future__ import annotations

import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
SCRIPTS = ROOT / "scripts"


def run_check(script: str, mutate=None):
    """Copy site/ + scripts/ into a temp dir, optionally mutate, run the check.

    Returns (exit_code, combined_output).
    """
    with tempfile.TemporaryDirectory() as tmp:
        work = pathlib.Path(tmp)
        shutil.copytree(SITE, work / "site")
        shutil.copytree(SCRIPTS, work / "scripts")
        if mutate:
            mutate(work / "site")
        proc = subprocess.run(
            [sys.executable, f"scripts/{script}"],
            cwd=work, capture_output=True, text=True,
        )
        return proc.returncode, proc.stdout + proc.stderr


def read(site: pathlib.Path, name: str) -> str:
    return (site / name).read_text(encoding="utf-8")


def write(site: pathlib.Path, name: str, text: str) -> None:
    (site / name).write_text(text, encoding="utf-8")


class ChecksAcceptTheRealSite(unittest.TestCase):
    """Regression guard: the checks must stay green on the shipped site."""

    def test_link_check_passes(self):
        code, out = run_check("check_links.py")
        self.assertEqual(code, 0, f"link check rejected the real site:\n{out}")
        self.assertIn("All checks passed", out)

    def test_sitemap_check_passes(self):
        code, out = run_check("check_sitemap.py")
        self.assertEqual(code, 0, f"sitemap check rejected the real site:\n{out}")
        self.assertIn("All checks passed", out)

    def test_page_check_passes(self):
        code, out = run_check("check_pages.py")
        self.assertEqual(code, 0, f"page check rejected the real site:\n{out}")
        self.assertIn("All checks passed", out)


class LinkCheckCatchesBrokenLinks(unittest.TestCase):
    """A link to a URL that resolves to nothing in the build."""

    def test_link_to_a_missing_page_is_rejected(self):
        def mutate(site):
            write(site, "index.html",
                  read(site, "index.html").replace(
                      "</main>", '<p><a href="/no-such-page">gone</a></p></main>'))
        code, out = run_check("check_links.py", mutate)
        self.assertEqual(code, 1, "a link to a missing page slipped past:\n" + out)
        self.assertIn("broken internal link", out)
        self.assertIn("/no-such-page", out)

    def test_link_to_a_missing_asset_is_rejected(self):
        def mutate(site):
            write(site, "index.html",
                  read(site, "index.html").replace(
                      "</main>", '<p><a href="/assets/gone.png">gone</a></p></main>'))
        code, out = run_check("check_links.py", mutate)
        self.assertEqual(code, 1, "a link to a missing asset slipped past:\n" + out)
        self.assertIn("broken internal link", out)


class LinkCheckCatchesRedirectingLinks(unittest.TestCase):
    """A link to /foo/ or /foo.html. The reader arrives, but through a 308.

    This is the failure mode the guide pages shipped with: the link in the
    source was not the URL the site serves, and nothing about it looked
    broken until the hops were counted.
    """

    def test_trailing_slash_link_is_rejected(self):
        def mutate(site):
            write(site, "index.html",
                  read(site, "index.html").replace(
                      "</main>", '<p><a href="/card-grading-guide/">x</a></p></main>'))
        code, out = run_check("check_links.py", mutate)
        self.assertEqual(code, 1, "a trailing-slash link slipped past:\n" + out)
        self.assertIn("redirected URL", out)
        self.assertIn("/card-grading-guide", out)

    def test_html_suffix_link_is_rejected(self):
        def mutate(site):
            write(site, "index.html",
                  read(site, "index.html").replace(
                      "</main>", '<p><a href="/card-grading-guide.html">x</a></p></main>'))
        code, out = run_check("check_links.py", mutate)
        self.assertEqual(code, 1, "an .html link slipped past:\n" + out)
        self.assertIn("redirected URL", out)

    def test_final_url_is_accepted(self):
        def mutate(site):
            write(site, "index.html",
                  read(site, "index.html").replace(
                      "</main>", '<p><a href="/card-grading-guide">x</a></p></main>'))
        code, out = run_check("check_links.py", mutate)
        self.assertEqual(code, 0, "the final URL was reported as a redirect:\n" + out)

    def test_redirect_rule_in_redirects_file_is_reported(self):
        def mutate(site):
            (site / "_redirects").write_text(
                "/old-place /card-grading-guide 301\n", encoding="utf-8")
            write(site, "index.html",
                  read(site, "index.html").replace(
                      "</main>", '<p><a href="/old-place">old</a></p></main>'))
        code, out = run_check("check_links.py", mutate)
        self.assertEqual(code, 1, "a link to a redirected path slipped past:\n" + out)
        self.assertIn("redirected URL", out)


class LinkCheckCatchesOrphans(unittest.TestCase):
    """A page in the build that nothing links to."""

    def test_unlinked_page_is_rejected(self):
        def mutate(site):
            write(site, "lonely.html",
                  '<!doctype html><html lang="en"><head><title>Lonely</title>'
                  '<meta name="viewport" content="width=device-width"></head>'
                  "<body><main><p>nothing links here</p></main></body></html>")
        code, out = run_check("check_links.py", mutate)
        self.assertEqual(code, 1, "an orphan page slipped past:\n" + out)
        self.assertIn("orphan page", out)
        self.assertIn("lonely.html", out)

    def test_error_page_is_not_an_orphan(self):
        """The 404 page is reached by asking for a URL that does not exist.

        It is exempt by name, so a second error page has to be listed on
        purpose rather than by accident.
        """
        code, out = run_check("check_links.py")
        self.assertEqual(code, 0, "the error page was reported as an orphan:\n" + out)


class LinkCheckCatchesImagesWithoutDimensions(unittest.TestCase):
    """An <img> with no width and height makes the page jump as it loads."""

    def test_image_without_size_is_rejected(self):
        def mutate(site):
            write(site, "index.html",
                  read(site, "index.html").replace(
                      "</main>", '<p><img src="/assets/og-card.e33ef5a7.png" alt=""></p></main>'))
        code, out = run_check("check_links.py", mutate)
        self.assertEqual(code, 1, "an image without dimensions slipped past:\n" + out)
        self.assertIn("image without dimensions", out)

    def test_image_with_size_is_accepted(self):
        def mutate(site):
            write(site, "index.html",
                  read(site, "index.html").replace(
                      "</main>",
                      '<p><img src="/assets/og-card.e33ef5a7.png" alt="" '
                      'width="1200" height="630"></p></main>'))
        code, out = run_check("check_links.py", mutate)
        self.assertEqual(code, 0, "a sized image was reported:\n" + out)


class SitemapCheckCatchesADanglingEntry(unittest.TestCase):
    """A sitemap entry for a URL that resolves to nothing."""

    def test_entry_with_no_page_is_rejected(self):
        def mutate(site):
            path = site / "sitemap.xml"
            path.write_text(read(site, "sitemap.xml").replace(
                "</urlset>",
                "  <url>\n    <loc>https://bountycharts.com/gone</loc>\n"
                "    <lastmod>2026-12-01</lastmod>\n  </url>\n</urlset>"), encoding="utf-8")
        code, out = run_check("check_sitemap.py", mutate)
        self.assertEqual(code, 1, "a dangling sitemap entry slipped past:\n" + out)
        self.assertIn("sitemap entry has no page", out)

    def test_redirecting_entry_is_rejected(self):
        def mutate(site):
            path = site / "sitemap.xml"
            path.write_text(read(site, "sitemap.xml").replace(
                "</urlset>",
                "  <url>\n    <loc>https://bountycharts.com/card-grading-guide/</loc>\n"
                "    <lastmod>2026-12-01</lastmod>\n  </url>\n</urlset>"), encoding="utf-8")
        code, out = run_check("check_sitemap.py", mutate)
        self.assertEqual(code, 1, "a redirecting sitemap entry slipped past:\n" + out)
        self.assertIn("not a final URL", out)

    def test_duplicate_entry_is_rejected(self):
        def mutate(site):
            path = site / "sitemap.xml"
            text = read(site, "sitemap.xml")
            block = """  <url>
    <loc>https://bountycharts.com/sealed-vs-singles</loc>
    <lastmod>2026-10-01</lastmod>
    <changefreq>monthly</changefreq>
    <priority>0.7</priority>
  </url>
"""
            path.write_text(text.replace("</urlset>", block + "</urlset>"), encoding="utf-8")
        code, out = run_check("check_sitemap.py", mutate)
        self.assertEqual(code, 1, "a duplicate sitemap entry slipped past:\n" + out)
        self.assertIn("duplicate sitemap entry", out)


class SitemapCheckCatchesAMissingPage(unittest.TestCase):
    """An indexable page in the build that the sitemap does not list."""

    def test_indexable_page_missing_from_the_sitemap_is_rejected(self):
        def mutate(site):
            write(site, "lonely.html",
                  '<!doctype html><html lang="en"><head><title>Lonely</title>'
                  '<meta name="viewport" content="width=device-width">'
                  '<meta name="description" content="A page nobody lists.">'
                  '<link rel="canonical" href="https://bountycharts.com/lonely">'
                  '</head><body><main><p>nothing lists this</p></main></body></html>')
        code, out = run_check("check_sitemap.py", mutate)
        self.assertEqual(code, 1, "an unlisted indexable page slipped past:\n" + out)
        self.assertIn("page missing from the sitemap", out)
        self.assertIn("lonely", out)

    def test_noindex_page_missing_from_the_sitemap_is_accepted(self):
        """A page held out of the index on purpose belongs out of the sitemap."""
        def mutate(site):
            write(site, "held.html",
                  '<!doctype html><html lang="en"><head><title>Held</title>'
                  '<meta name="viewport" content="width=device-width">'
                  '<meta name="robots" content="noindex,follow">'
                  '</head><body><main><p>held back on purpose</p></main></body></html>')
        code, out = run_check("check_sitemap.py", mutate)
        self.assertEqual(code, 0, "a noindex page was reported as missing:\n" + out)

    def test_noindex_page_listed_in_the_sitemap_is_rejected(self):
        def mutate(site):
            path = site / "sitemap.xml"
            path.write_text(read(site, "sitemap.xml").replace(
                "</urlset>",
                "  <url>\n    <loc>https://bountycharts.com/404</loc>\n"
                "    <lastmod>2026-12-01</lastmod>\n  </url>\n</urlset>"), encoding="utf-8")
        code, out = run_check("check_sitemap.py", mutate)
        self.assertEqual(code, 1, "a noindex page listed in the sitemap slipped past:\n" + out)
        self.assertIn("noindex page listed in the sitemap", out)


class PageCheckCatchesMissingMetadata(unittest.TestCase):
    """A page that does not say what it is, or says it wrongly."""

    def test_page_without_a_title_is_rejected(self):
        def mutate(site):
            write(site, "untitled.html",
                  '<!doctype html><html lang="en"><head>'
                  '<meta name="viewport" content="width=device-width">'
                  '</head><body><main><p>no title</p></main></body></html>')
        code, out = run_check("check_pages.py", mutate)
        self.assertEqual(code, 1, "a page without a title slipped past:\n" + out)
        self.assertIn("page has no title", out)

    def test_indexable_page_without_a_description_is_rejected(self):
        def mutate(site):
            write(site, "undescribed.html",
                  '<!doctype html><html lang="en"><head><title>Undescribed</title>'
                  '<meta name="viewport" content="width=device-width">'
                  '<link rel="canonical" href="https://bountycharts.com/undescribed">'
                  '</head><body><main><p>no description</p></main></body></html>')
        code, out = run_check("check_pages.py", mutate)
        self.assertEqual(code, 1, "a page without a description slipped past:\n" + out)
        self.assertIn("no meta description", out)

    def test_duplicate_title_is_rejected(self):
        def mutate(site):
            write(site, "copycat.html",
                  '<!doctype html><html lang="en"><head>'
                  '<title>Card Condition Guide: NM, LP, MP, HP &amp; Damaged Explained</title>'
                  '<meta name="viewport" content="width=device-width">'
                  '<meta name="description" content="Its own description.">'
                  '</head><body><main><p>same title as another page</p></main></body></html>')
        code, out = run_check("check_pages.py", mutate)
        self.assertEqual(code, 1, "a duplicate title slipped past:\n" + out)
        self.assertIn("duplicate title", out)

    def test_duplicate_description_is_rejected(self):
        def mutate(site):
            src = read(site, "card-grading-guide.html")
            description = ('<meta name="description" content="PSA, BGS, and CGC grading compared '
                           '— how the services differ, what grading actually costs, and the honest '
                           'math for when grading a card raises its value by more than it costs.">')
            write(site, "copycat.html",
                  '<!doctype html><html lang="en"><head><title>Copycat</title>'
                  '<meta name="viewport" content="width=device-width">'
                  + description +
                  '</head><body><main><p>same description</p></main></body></html>')
            self.assertIn(description, src)
        code, out = run_check("check_pages.py", mutate)
        self.assertEqual(code, 1, "a duplicate description slipped past:\n" + out)
        self.assertIn("duplicate meta description", out)

    def test_canonical_pointing_off_page_is_rejected(self):
        def mutate(site):
            write(site, "wrong-canonical.html",
                  '<!doctype html><html lang="en"><head><title>Wrong canonical</title>'
                  '<meta name="viewport" content="width=device-width">'
                  '<meta name="description" content="Its own description.">'
                  '<link rel="canonical" href="https://bountycharts.com/somewhere-else">'
                  '</head><body><main><p>points elsewhere</p></main></body></html>')
        code, out = run_check("check_pages.py", mutate)
        self.assertEqual(code, 1, "an off-page canonical slipped past:\n" + out)
        self.assertIn("canonical points off-page", out)


class PageCheckHoldsUnwrittenCopyOutOfTheIndex(unittest.TestCase):
    """The rule scripts/build_sets.py applies to the set pages, site-wide.

    A page that still carries an unwritten [[COPY: ...]] marker must ask not
    to be indexed, so placeholder text can never reach a search result.
    """

    MARKER = "[[COPY: meta description for somewhere]]"

    def test_indexed_page_with_a_copy_marker_is_rejected(self):
        def mutate(site):
            write(site, "pending.html",
                  '<!doctype html><html lang="en"><head><title>Pending</title>'
                  '<meta name="viewport" content="width=device-width">'
                  f'<meta name="description" content="{self.MARKER}">'
                  '</head><body><main><p>copy not written yet</p></main></body></html>')
        code, out = run_check("check_pages.py", mutate)
        self.assertEqual(code, 1, "a page with unwritten copy slipped past:\n" + out)
        self.assertIn("unwritten copy", out)

    def test_held_page_with_a_copy_marker_is_accepted(self):
        def mutate(site):
            write(site, "pending.html",
                  '<!doctype html><html lang="en"><head><title>Pending</title>'
                  '<meta name="viewport" content="width=device-width">'
                  f'<meta name="description" content="{self.MARKER}">'
                  '<meta name="robots" content="noindex,follow">'
                  '</head><body><main><p>copy not written yet</p></main></body></html>')
        code, out = run_check("check_pages.py", mutate)
        self.assertEqual(code, 0, "a held page with unwritten copy was rejected:\n" + out)

    def test_the_shipped_legal_pages_are_held(self):
        """The legal pages carry the markers, so they must ask not to be indexed."""
        for name in ("privacy.html", "terms.html", "affiliate-disclosure.html"):
            with self.subTest(page=name):
                src = read(SITE, name)
                self.assertIn("[[COPY: meta description for", src)
                self.assertIn('name="robots" content="noindex,follow"', src)


class PagesModelTheUrlsPagesServes(unittest.TestCase):
    """The checks share one model of what a URL resolves to.

    It has to match Cloudflare Pages, which serves site/foo.html at /foo and
    redirects /foo.html and /foo/ to it.
    """

    def setUp(self):
        sys.path.insert(0, str(SCRIPTS))
        try:
            from siteurls import Site
        finally:
            sys.path.pop(0)
        self.site = Site(SITE)

    def test_clean_url_resolves(self):
        resolution = self.site.resolve("/card-grading-guide")
        self.assertTrue(resolution.ok)
        self.assertEqual(resolution.target, "card-grading-guide.html")

    def test_html_url_redirects(self):
        resolution = self.site.resolve("/card-grading-guide.html")
        self.assertTrue(resolution.is_redirect)
        self.assertEqual(resolution.final, "/card-grading-guide")

    def test_trailing_slash_redirects(self):
        resolution = self.site.resolve("/card-grading-guide/")
        self.assertTrue(resolution.is_redirect)
        self.assertEqual(resolution.final, "/card-grading-guide")

    def test_root_resolves_to_the_home_page(self):
        resolution = self.site.resolve("/")
        self.assertTrue(resolution.ok)
        self.assertEqual(resolution.target, "index.html")

    def test_missing_url_resolves_to_nothing(self):
        resolution = self.site.resolve("/nothing-here")
        self.assertEqual(resolution.status, "missing")

    def test_nested_page_resolves(self):
        resolution = self.site.resolve("/sets/delta-reign")
        self.assertTrue(resolution.ok)
        self.assertEqual(resolution.target, "sets/delta-reign.html")


if __name__ == "__main__":
    unittest.main()
