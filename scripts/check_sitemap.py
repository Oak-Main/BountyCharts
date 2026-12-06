#!/usr/bin/env python3
"""Check site/sitemap.xml against the built site.

    python3 scripts/check_sitemap.py [--site site]

The sitemap is the one place where the site states, in machine-readable form,
which pages exist and which are worth indexing. It goes wrong in four ways:

  1. An entry for a URL that resolves to nothing. The sitemap advertises a
     404, and a crawler that trusts it spends its budget on a dead end.

  2. An entry for a URL that Pages redirects before answering (/foo/ and
     /foo.html both 308 to /foo). The final URL is the one that should be
     listed.

  3. A page in the build that is indexable but absent from the sitemap. The
     page can then only be found by luck.

  4. A page in the sitemap that asks not to be indexed. A noindex page in a
     sitemap is a contradiction, and search engines report it as one.

The check runs against the build output, because that is what Pages serves.
Exit status is non-zero if anything failed.

Standard library only, matching the rest of the repo.
"""

from __future__ import annotations

import argparse
import pathlib
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from siteurls import SITE_URL, Site  # noqa: E402

NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check the sitemap against the built site.")
    parser.add_argument("--site", default=None,
                        help="the built site to check (defaults to site/)")
    args = parser.parse_args(argv)

    root = pathlib.Path(args.site) if args.site else pathlib.Path(__file__).resolve().parent.parent / "site"
    if not root.is_dir():
        print(f"FAIL  {root} is not a directory")
        return 1

    sitemap_path = root / "sitemap.xml"
    if not sitemap_path.is_file():
        print("FAIL  site/sitemap.xml is missing")
        return 1

    site = Site(root)
    pages = site.pages()

    try:
        tree = ET.parse(sitemap_path)
    except ET.ParseError as exc:
        print(f"FAIL  sitemap.xml: invalid XML — {exc}")
        return 1

    locs = [(node.text or "").strip() for node in tree.getroot().findall("sm:url/sm:loc", NS)]
    locs = [loc for loc in locs if loc]

    wrong_host: list[str] = []
    no_page: list[str] = []
    not_final: list[str] = []
    duplicates: list[str] = []
    listed: set[str] = set()

    for loc in locs:
        if not loc.startswith(SITE_URL):
            wrong_host.append(loc)
            continue
        path = loc[len(SITE_URL):] or "/"
        resolution = site.resolve(path)
        if resolution.status == "missing":
            no_page.append(loc)
            continue
        if resolution.is_redirect:
            not_final.append(f"{loc} redirects to {resolution.final} — list the final URL")
            continue
        listed.add(resolution.target)

    seen: set[str] = set()
    for loc in locs:
        if loc in seen:
            duplicates.append(loc)
        seen.add(loc)

    # Every page that asks to be indexed must be advertised; every page that
    # asks not to be indexed must not be.
    missing: list[str] = []
    not_indexable: list[str] = []
    held: list[str] = []
    for page in pages:
        parsed = site.parse(page)
        url = site.page_url(page)
        if parsed.noindex:
            if page in listed:
                not_indexable.append(url)
            held.append(url)
            continue
        if url not in locs:
            missing.append(url)

    for loc in wrong_host:
        print(f"FAIL  sitemap entry is not on the canonical host — {loc}")
    for loc in no_page:
        print(f"FAIL  sitemap entry has no page — {loc} resolves to nothing in the build")
    for message in not_final:
        print(f"FAIL  sitemap entry is not a final URL — {message}")
    for loc in duplicates:
        print(f"FAIL  duplicate sitemap entry — {loc}")
    for url in missing:
        print(f"FAIL  page missing from the sitemap — {url}")
    for url in not_indexable:
        print(f"FAIL  noindex page listed in the sitemap — {url}")

    for url in held:
        print(f"note  held out of the sitemap (noindex) — {url}")

    print()
    print(f"pages in the build       : {len(pages)}")
    print(f"indexable pages          : {len(pages) - len(held)}")
    print(f"sitemap entries          : {len(locs)}")
    print(f"entries with no page     : {len(no_page)}")
    print(f"entries that redirect    : {len(not_final)}")
    print(f"pages missing from it    : {len(missing)}")
    print(f"duplicate entries        : {len(duplicates)}")
    print(f"noindex pages listed     : {len(not_indexable)}")

    failures = (len(wrong_host) + len(no_page) + len(not_final)
                + len(duplicates) + len(missing) + len(not_indexable))
    if failures:
        print(f"\n{failures} failure(s).")
        return 1
    print("\nAll checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
