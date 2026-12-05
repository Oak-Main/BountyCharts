#!/usr/bin/env python3
"""Check how each page in the build declares itself to a search engine.

    python3 scripts/check_pages.py [--site site]

Every page carries four statements about itself, and each one can be wrong in
a way that costs the page its traffic:

  1. A title. It is the clickable line in a search result, so two pages with
     the same title compete with each other, and a page with no title is
     listed under nothing at all.

  2. A meta description. It is the summary under that line. A page without one
     is summarised by whatever the search engine decides to scrape, which is
     never better than the site saying it itself.

  3. A canonical. It is the statement "this is the one true URL for me". A
     canonical that points at a different page tells the search engine to
     index that page instead and to drop this one -- the most expensive
     mistake on the list, and one that is invisible in a preview.

  4. A robots directive. A page that still carries unwritten copy must ask
     not to be indexed, so placeholder text can never reach a search result.
     This is the rule scripts/build_sets.py already applies to the set pages;
     this check applies it to every page.

The check runs against the build output, because that is what Pages serves.
Exit status is non-zero if anything failed.

Standard library only, matching the rest of the repo.
"""

from __future__ import annotations

import argparse
import collections
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from siteurls import SITE_URL, Site  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check the metadata of every built page.")
    parser.add_argument("--site", default=None,
                        help="the built site to check (defaults to site/)")
    args = parser.parse_args(argv)

    root = pathlib.Path(args.site) if args.site else pathlib.Path(__file__).resolve().parent.parent / "site"
    if not root.is_dir():
        print(f"FAIL  {root} is not a directory")
        return 1

    site = Site(root)
    pages = site.pages()

    no_title: list[str] = []
    no_description: list[str] = []
    duplicate_titles: list[str] = []
    duplicate_descriptions: list[str] = []
    off_page_canonical: list[str] = []
    indexed_with_pending_copy: list[str] = []

    titles: dict[str, list[str]] = collections.defaultdict(list)
    descriptions: dict[str, list[str]] = collections.defaultdict(list)

    for page in pages:
        parsed = site.parse(page)
        title = (parsed.title or "").strip()
        description = (parsed.description or "").strip()

        if not title:
            no_title.append(page)
        else:
            titles[title].append(page)

        if description:
            descriptions[description].append(page)
        elif not parsed.noindex and not parsed.pending_copy:
            # A page that asks to be indexed, and whose copy is written, has
            # to say what it is.
            no_description.append(page)

        if parsed.canonical:
            canonical = parsed.canonical.strip().rstrip("/") or "/"
            own = site.page_url(page).rstrip("/") or "/"
            if canonical != own:
                off_page_canonical.append(
                    f"{page}: canonical is {parsed.canonical} but the page is {own}")

        if parsed.pending_copy and not parsed.noindex:
            indexed_with_pending_copy.append(
                f"{page}: carries an unwritten [[COPY: ...]] marker but does not ask not to be indexed")

    duplicate_titles = [f"{title!r} is used by {', '.join(where)}"
                        for title, where in titles.items() if len(where) > 1]
    duplicate_descriptions = [f"{text!r} is used by {', '.join(where)}"
                              for text, where in descriptions.items() if len(where) > 1]

    for page in no_title:
        print(f"FAIL  page has no title — {page}")
    for page in no_description:
        print(f"FAIL  indexable page has no meta description — {page}")
    for message in duplicate_titles:
        print(f"FAIL  duplicate title — {message}")
    for message in duplicate_descriptions:
        print(f"FAIL  duplicate meta description — {message}")
    for message in off_page_canonical:
        print(f"FAIL  canonical points off-page — {message}")
    for message in indexed_with_pending_copy:
        print(f"FAIL  unwritten copy on an indexed page — {message}")

    print()
    print(f"pages checked                  : {len(pages)}")
    print(f"pages without a title          : {len(no_title)}")
    print(f"indexable pages with no description : {len(no_description)}")
    print(f"duplicate titles               : {len(duplicate_titles)}")
    print(f"duplicate meta descriptions    : {len(duplicate_descriptions)}")
    print(f"canonicals pointing off-page   : {len(off_page_canonical)}")
    print(f"indexed pages with [[COPY]]    : {len(indexed_with_pending_copy)}")

    failures = (len(no_title) + len(no_description) + len(duplicate_titles)
                + len(duplicate_descriptions) + len(off_page_canonical)
                + len(indexed_with_pending_copy))
    if failures:
        print(f"\n{failures} failure(s).")
        return 1
    print("\nAll checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
