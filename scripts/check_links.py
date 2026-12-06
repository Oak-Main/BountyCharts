#!/usr/bin/env python3
"""Check the internal link graph of the built site.

    python3 scripts/check_links.py [--site site]

Four things go wrong with links on a static site, and only one of them shows
up as a 404 in the log:

  1. A link to a URL that resolves to nothing in the build. The reader gets
     a 404 and the link equity behind it is wasted.

  2. A link to a URL that Pages redirects before it answers: /foo/ and
     /foo.html both 308 to /foo. The reader still arrives, so nothing looks
     broken, but every click pays a redirect hop and the link in the source
     is not the URL the site actually serves.

  3. A page in the build that nothing links to. A search engine can only
     find it through the sitemap, and a reader can only find it through a
     link that does not exist.

  4. An <img> with no width and height. The browser cannot reserve the
     space, so the page shifts as the image arrives.

The check runs against the build output, not the source, because that is
what Pages serves. Exit status is non-zero if anything failed.

Standard library only, matching the rest of the repo.
"""

from __future__ import annotations

import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from siteurls import Site  # noqa: E402

# The error page is reached by asking for a URL that does not exist, never by
# following a link. It is exempt from the orphan rule by name, so that if a
# second error page is ever added it has to be listed here on purpose.
ORPHAN_EXEMPT = {"404.html"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check the internal links of the built site.")
    parser.add_argument("--site", default=None,
                        help="the built site to check (defaults to site/)")
    args = parser.parse_args(argv)

    root = pathlib.Path(args.site) if args.site else pathlib.Path(__file__).resolve().parent.parent / "site"
    if not root.is_dir():
        print(f"FAIL  {root} is not a directory")
        return 1

    site = Site(root)
    pages = site.pages()

    broken: list[str] = []
    redirected: list[str] = []
    inbound: dict[str, set[str]] = {page: set() for page in pages}
    images_missing_size: list[str] = []
    checked = 0
    external = 0

    for page in pages:
        parsed = site.parse(page)
        for href in parsed.links:
            resolution = site.resolve_href(href, page)
            if resolution is None:
                external += 1
                continue
            checked += 1
            if resolution.status == "missing":
                broken.append(f"{page}: {href} resolves to nothing in the build")
            elif resolution.is_redirect:
                redirected.append(
                    f"{page}: {href} redirects to {resolution.final} — link the final URL")
            else:
                inbound[resolution.target].add(page)

        for image in parsed.images:
            if not image.get("width") or not image.get("height"):
                images_missing_size.append(
                    f"{page}: <img src=\"{image.get('src', '')}\"> has no "
                    f"{'width' if not image.get('width') else ''}"
                    f"{' and ' if not image.get('width') and not image.get('height') else ''}"
                    f"{'height' if not image.get('height') else ''}")

    orphans = [
        page for page in pages
        if not inbound[page] and page not in ORPHAN_EXEMPT
    ]

    for message in broken:
        print(f"FAIL  broken internal link — {message}")
    for message in redirected:
        print(f"FAIL  link points at a redirected URL — {message}")
    for message in images_missing_size:
        print(f"FAIL  image without dimensions — {message}")
    for page in orphans:
        print(f"FAIL  orphan page — {page} is in the build and linked from no page")

    print()
    print(f"internal links checked : {checked}")
    print(f"broken internal links  : {len(broken)}")
    print(f"links to a redirect     : {len(redirected)}")
    print(f"orphan pages           : {len(orphans)}")
    print(f"images without size    : {len(images_missing_size)}")
    print(f"external links skipped : {external}")

    failures = len(broken) + len(redirected) + len(orphans) + len(images_missing_size)
    if failures:
        print(f"\n{failures} failure(s).")
        return 1
    print("\nAll checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
