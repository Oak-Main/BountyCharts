#!/usr/bin/env python3
"""Warn, without failing, when a committed price snapshot has gone stale.

Run:
    python3 scripts/check_price_freshness.py

The nightly refresh in .github/workflows/sets-prices.yml runs this first,
against the data files as committed on main, before the refresh replaces
them. When the refresh goes quiet -- an org-policy-blocked action stopped
the workflow from starting for three nights in December 2026 -- the set
pages keep printing their last snapshot and nothing says so. This step
makes that silence visible: every snapshot past the freshness window is
named, with its age, in the run summary.

It is a warning, never a failure. The step that reports staleness must
not stop the refresh that would fix it, so it always exits 0.

Standard library only, matching the rest of the repo.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "sets"

# A snapshot warns only when it is MORE than this many days old.
STALE_AFTER_DAYS = 3


def snapshot_age_days(retrieved_at_utc: str | None,
                      now: datetime | None = None) -> int | None:
    """Age in whole UTC days of a data file's retrieved_at_utc.

    The time of day is deliberately ignored: the freshness question is
    "which UTC day was this snapshot retrieved on", so a snapshot exactly
    three days old is still fresh and one on its fourth day is not.
    Returns None when the timestamp is missing or unreadable, so a data
    file that cannot prove its freshness is reported, not assumed fresh.
    """
    if not retrieved_at_utc:
        return None
    try:
        day = datetime.strptime(str(retrieved_at_utc)[:10], "%Y-%m-%d").date()
    except ValueError:
        return None
    now = now or datetime.now(timezone.utc)
    return (now.date() - day).days


def is_stale(age_days: int | None,
             stale_after_days: int = STALE_AFTER_DAYS) -> bool:
    """True when a snapshot's age is past the freshness window.

    A missing age is stale: no readable retrieval date means the data
    file cannot prove it is fresh. Exactly `stale_after_days` is still
    fresh -- the window warns on snapshots MORE than that many days old.
    """
    return age_days is None or age_days > stale_after_days


def _days_phrase(age_days: int) -> str:
    return f"{age_days} day{'s' if age_days != 1 else ''} old"


def warning_line(name: str, slug: str, retrieved_at_utc: str | None,
                 age_days: int | None) -> str:
    """The one-line warning the run summary carries for a stale set.

    It must name the set and its age, so the summary answers "which set
    and how stale" without opening the data file.
    """
    if age_days is None:
        return (f"- :warning: {name} ({slug}): data/sets/{slug}.json records "
                "no readable retrieval date, so its snapshot age is unknown.")
    return (f"- :warning: {name} ({slug}): committed TCGCSV snapshot retrieved "
            f"{str(retrieved_at_utc or '')[:10]}, {_days_phrase(age_days)} -- "
            f"more than the {STALE_AFTER_DAYS}-day freshness window.")


def stale_warnings(data_dir: pathlib.Path,
                   now: datetime | None = None) -> list[str]:
    """Warning lines for every committed snapshot past the freshness window.

    Fresh sets are logged as ok lines so the run log also says which sets
    were checked and found current.
    """
    lines: list[str] = []
    for path in sorted(data_dir.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        slug = data.get("slug") or path.stem
        set_meta = data.get("set") or {}
        name = set_meta.get("short_name") or set_meta.get("name") or slug
        retrieved = data.get("retrieved_at_utc")
        age = snapshot_age_days(retrieved, now)
        if is_stale(age):
            lines.append(warning_line(name, slug, retrieved, age))
        else:
            print(f"ok    {slug}: snapshot {_days_phrase(age)}")
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Warn when a committed set snapshot is more than "
                    f"{STALE_AFTER_DAYS} days old. Never fails.")
    parser.add_argument("--root", default=None,
                        help="repository root to check (defaults to this repo)")
    args = parser.parse_args(argv)
    data_dir = pathlib.Path(args.root) / "data" / "sets" if args.root else DATA

    lines = stale_warnings(data_dir)
    if not lines:
        return 0
    summary = "## Stale price snapshots\n\n" + "\n".join(lines) + "\n"
    print(summary, end="")
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as handle:
            handle.write(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
