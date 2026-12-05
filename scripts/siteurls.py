#!/usr/bin/env python3
"""One model of the built site, shared by the link, sitemap and page checks.

Cloudflare Pages serves the folder in site/ with its own HTML handling, so a
URL in the markup and a file in the build are not the same thing:

    /foo          ->  site/foo.html     200
    /foo.html     ->  308 -> /foo
    /foo/         ->  308 -> /foo
    /             ->  site/index.html   200

That distinction is the whole point of this module. A link written as /foo/ is
not broken -- the reader arrives -- but it costs a redirect hop on every click,
and the hop is invisible in the source. A link that resolves to nothing in the
build is broken. The link check and the sitemap check both ask the same
question, so they ask it here.

Standard library only, matching the rest of the repo.
"""

from __future__ import annotations

import html.parser
import pathlib
import posixpath
import re
from urllib.parse import urlsplit

SITE_URL = "https://bountycharts.com"

# A [[COPY: ...]] marker is copy the site's author has not written yet. The
# builder in scripts/build_sets.py holds any page that still carries one at
# noindex,follow so placeholder text can never reach a search result.
COPY_MARKER_RE = re.compile(r"\[\[COPY:[^\]]*\]\]")

# Schemes and shapes that are not internal links. urlsplit reports a scheme
# without its colon, so these are written that way.
EXTERNAL_SCHEMES = ("http", "https", "mailto", "tel", "javascript", "data", "ftp")


def is_external(href: str) -> bool:
    """True for anything that leaves this origin.

    A protocol-relative URL (//cdn.example.com/x) counts: it resolves to
    https://cdn.example.com/x in production.
    """
    h = href.strip()
    if h.startswith("//"):
        return True
    return urlsplit(h).scheme.lower() in EXTERNAL_SCHEMES


def same_host(href: str) -> bool:
    """True for an absolute URL that points back at this site's own host."""
    parts = urlsplit(href.strip())
    if parts.scheme.lower() not in ("http", "https"):
        return False
    return parts.netloc.lower() == urlsplit(SITE_URL).netloc.lower()


class PageParser(html.parser.HTMLParser):
    """Collects the handful of things the checks need from a page.

    A parser, not a regex: the markup in this repo uses both quote styles and
    both attribute orders, and a check built on one spelling of a tag would
    silently pass on a page that uses the other.
    """

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[str] = []
        self.images: list[dict] = []
        self.title_parts: list[str] = []
        self.title: str | None = None
        self.description: str | None = None
        self.robots: str | None = None
        self.canonical: str | None = None
        self.source = ""
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        a = {key.lower(): (value or "") for key, value in attrs}
        if tag == "a" and "href" in a:
            self.links.append(a["href"])
        elif tag == "img":
            self.images.append(a)
        elif tag == "title":
            self._in_title = True
        elif tag == "meta":
            name = (a.get("name") or "").lower()
            if name == "description":
                self.description = a.get("content")
            elif name == "robots":
                self.robots = a.get("content")
        elif tag == "link":
            rel = (a.get("rel") or "").lower().split()
            if "canonical" in rel:
                self.canonical = a.get("href")

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
            self.title = "".join(self.title_parts).strip()

    def handle_data(self, data):
        if self._in_title:
            self.title_parts.append(data)

    @property
    def noindex(self) -> bool:
        """True when the page asks not to be indexed."""
        return bool(self.robots) and "noindex" in self.robots.lower()

    @property
    def pending_copy(self) -> bool:
        """True when the page still carries unwritten copy."""
        return bool(COPY_MARKER_RE.search(self.source))


class Resolution:
    """What a request path resolves to inside the build."""

    def __init__(self, status: str, path: str, final: str = "", target: str = "") -> None:
        self.status = status          # "ok" | "redirect" | "missing"
        self.path = path              # the path as it was written
        self.final = final            # where it ends up, for a redirect
        self.target = target          # the build file it serves, for "ok"

    @property
    def ok(self) -> bool:
        return self.status == "ok"

    @property
    def is_redirect(self) -> bool:
        return self.status == "redirect"


class Site:
    """The built site: its pages, the URL each answers on, and its redirects."""

    def __init__(self, root: pathlib.Path) -> None:
        self.root = pathlib.Path(root)
        self.files: dict[str, pathlib.Path] = {}   # build path -> file
        self.urls: dict[str, str] = {}              # url path -> build path
        self.redirects: list[tuple[str, str, str]] = []
        self._scan()

    # -- scanning ---------------------------------------------------------

    def _scan(self) -> None:
        for path in sorted(self.root.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(self.root).as_posix()
            self.files[rel] = path
            url = url_for(rel)
            if url is not None:
                self.urls[url] = rel
        self.redirects = read_redirects(self.root / "_redirects")

    # -- urls -------------------------------------------------------------

    def url_for(self, build_path: str) -> str:
        """The URL a build file answers on, as a path."""
        return url_for(build_path)

    def page_url(self, build_path: str) -> str:
        """The canonical absolute URL of a build file."""
        url = url_for(build_path)
        return SITE_URL + url if url is not None else SITE_URL + "/" + build_path

    def pages(self) -> list[str]:
        """Every HTML page in the build, as build paths."""
        return sorted(rel for rel in self.files if rel.endswith(".html"))

    def parse(self, build_path: str) -> PageParser:
        parser = PageParser()
        src = self.files[build_path].read_text(encoding="utf-8")
        parser.source = src
        parser.feed(src)
        parser.close()
        if parser.title is None:
            parser.title = ""
        return parser

    # -- resolution -------------------------------------------------------

    def resolve(self, path: str) -> Resolution:
        """Resolve a request path the way Cloudflare Pages would.

        "ok"       the path is served as it stands
        "redirect" the path is served after a redirect to another path
        "missing"  nothing in the build answers the path
        """
        if not path.startswith("/"):
            path = "/" + path

        # An explicit rule in site/_redirects wins over Pages' own handling.
        for source, target, _status in self.redirects:
            if source == path:
                return Resolution("redirect", path, final=target)

        if path in self.urls:
            return Resolution("ok", path, target=self.urls[path])

        # /foo.html -> /foo
        if path.endswith(".html"):
            stem = path[: -len(".html")]
            if stem in self.urls:
                return Resolution("redirect", path, final=stem)

        # /foo/ -> /foo
        if path != "/" and path.endswith("/") and path[:-1] in self.urls:
            return Resolution("redirect", path, final=path[:-1])

        # /index.html -> /
        if path == "/index.html":
            return Resolution("redirect", path, final="/")

        return Resolution("missing", path)

    def resolve_href(self, href: str, page_build_path: str) -> Resolution | None:
        """Resolve an href found in a page. None means "not an internal link"."""
        raw = href.strip()
        if not raw or raw.startswith("#"):
            return None
        if is_external(raw):
            # An absolute URL to this site's own host is an internal link
            # written the long way round; it must resolve like any other.
            if not same_host(raw):
                return None
            parts = urlsplit(raw)
            path = parts.path or "/"
        else:
            path = raw.split("#", 1)[0].split("?", 1)[0]
            if not path:
                return None
            if not path.startswith("/"):
                base = posixpath.dirname(url_for(page_build_path) or "/") or "/"
                path = posixpath.join(base, path)
                # normpath folds "." and "..", but it also drops a trailing
                # slash -- and that slash is the difference between a page
                # that loads and a page that costs a redirect, so put it back.
                trailing = path.endswith("/")
                path = posixpath.normpath(path)
                if trailing and not path.endswith("/"):
                    path += "/"
        return self.resolve(path)


def url_for(build_path: str) -> str | None:
    """The URL path a file in the build answers on.

    None for anything that is not a page or an asset.
    """
    if build_path == "index.html":
        return "/"
    if build_path.endswith("/index.html"):
        return "/" + build_path[: -len("index.html")]
    if build_path.endswith(".html"):
        return "/" + build_path[: -len(".html")]
    if "/" in build_path or "." in build_path:
        return "/" + build_path
    return None


def read_redirects(path: pathlib.Path) -> list[tuple[str, str, str]]:
    """Parse site/_redirects into (source, target, status) triples."""
    if not path.is_file():
        return []
    rules: list[tuple[str, str, str]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) >= 2:
            rules.append((parts[0], parts[1], parts[2] if len(parts) > 2 else "302"))
    return rules
