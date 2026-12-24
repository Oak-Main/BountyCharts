#!/usr/bin/env python3
"""Tests for the stale-snapshot warning (scripts/check_price_freshness.py).

The nightly refresh publishes prices quietly: when it stops running, the
set pages keep printing their last snapshot and nothing says so. The
freshness warning is the thing that says so, so its boundary has to be
exact -- a snapshot warns only when it is MORE than three days old, and
a data file with no readable retrieval date cannot prove it is fresh, so
it warns too.

Run:
    python3 -m unittest discover -s tests -v

Standard library only, matching the rest of the repo.
"""

from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import unittest
from datetime import datetime, timezone

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import check_price_freshness as freshness  # noqa: E402

# The nightly refresh runs at 21:30 UTC.
NIGHT = datetime(2026, 12, 23, 21, 30, tzinfo=timezone.utc)


class TheAgeOfASnapshot(unittest.TestCase):
    """Whole UTC days between now and retrieved_at_utc, None without a date."""

    def test_a_fresh_snapshot_has_a_small_age(self):
        self.assertEqual(
            freshness.snapshot_age_days("2026-12-23T07:57:25Z", now=NIGHT), 0)
        self.assertEqual(
            freshness.snapshot_age_days("2026-12-21T21:30:00Z", now=NIGHT), 2)
        self.assertFalse(freshness.is_stale(0))
        self.assertFalse(freshness.is_stale(2))

    def test_a_snapshot_exactly_three_days_old_is_still_fresh(self):
        age = freshness.snapshot_age_days("2026-12-20T21:30:00Z", now=NIGHT)
        self.assertEqual(age, 3)
        self.assertFalse(freshness.is_stale(age),
                         "the window warns on snapshots MORE than three days old")

    def test_a_snapshot_more_than_three_days_old_is_stale(self):
        age = freshness.snapshot_age_days("2026-12-19T07:57:25Z", now=NIGHT)
        self.assertEqual(age, 4)
        self.assertTrue(freshness.is_stale(age))

    def test_the_age_counts_utc_calendar_days_not_hours(self):
        """Freshness is about which UTC day the snapshot was retrieved on."""
        self.assertEqual(
            freshness.snapshot_age_days("2026-12-20T23:59:59Z", now=NIGHT), 3)
        self.assertEqual(
            freshness.snapshot_age_days("2026-12-19T23:59:59Z", now=NIGHT), 4)

    def test_a_missing_date_has_no_age_and_cannot_prove_it_is_fresh(self):
        self.assertIsNone(freshness.snapshot_age_days(None, now=NIGHT))
        self.assertIsNone(freshness.snapshot_age_days("", now=NIGHT))
        self.assertIsNone(freshness.snapshot_age_days("not a date", now=NIGHT))
        self.assertTrue(freshness.is_stale(None),
                        "a data file with no readable date is reported, "
                        "not assumed fresh")


class TheWarningNamesTheSetAndItsAge(unittest.TestCase):
    def test_it_names_the_set_and_its_age_in_days(self):
        line = freshness.warning_line("Delta Reign", "delta-reign",
                                      "2026-12-19T07:57:25Z", 4)
        self.assertIn("Delta Reign", line)
        self.assertIn("delta-reign", line)
        self.assertIn("4 days old", line)

    def test_a_one_day_gap_reads_as_one_day_old(self):
        line = freshness.warning_line("Delta Reign", "delta-reign",
                                      "2026-12-22T07:57:25Z", 1)
        self.assertIn("1 day old", line)
        self.assertNotIn("1 days old", line)

    def test_a_missing_date_names_the_set_and_says_why(self):
        line = freshness.warning_line("Delta Reign", "delta-reign", None, None)
        self.assertIn("Delta Reign", line)
        self.assertIn("delta-reign", line)
        self.assertIn("no readable retrieval date", line)


class TheCheckReadsTheCommittedDataFiles(unittest.TestCase):
    """One warning line per stale set, none for the fresh ones."""

    def _data_dir(self, tmp, slugs_to_retrieved: dict) -> pathlib.Path:
        data_dir = pathlib.Path(tmp) / "data" / "sets"
        data_dir.mkdir(parents=True)
        for slug, retrieved in slugs_to_retrieved.items():
            (data_dir / f"{slug}.json").write_text(
                json.dumps({"slug": slug,
                            "set": {"short_name": slug.replace("-", " ").title()},
                            "retrieved_at_utc": retrieved}),
                encoding="utf-8")
        return data_dir

    def test_only_the_stale_snapshots_produce_warnings(self):
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = self._data_dir(tmp, {
                "fresh-set": "2026-12-23T07:57:25Z",     # today
                "three-day-set": "2026-12-20T21:30:00Z",  # exactly the window
                "stale-set": "2026-12-19T07:57:25Z",      # four days old
                "undated-set": None,                      # no date to prove freshness
            })
            lines = freshness.stale_warnings(data_dir, now=NIGHT)
        self.assertEqual(len(lines), 2)
        self.assertIn("Stale Set", lines[0])
        self.assertIn("stale-set", lines[0])
        self.assertIn("4 days old", lines[0])
        self.assertIn("Undated Set", lines[1])
        self.assertIn("undated-set", lines[1])
        self.assertIn("no readable retrieval date", lines[1])
        self.assertNotIn("fresh-set", "".join(lines))
        self.assertNotIn("three-day-set", "".join(lines))


if __name__ == "__main__":
    unittest.main()
