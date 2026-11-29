#!/usr/bin/env python3
"""Tests for the report-only price sanity gate (scripts/price_gate.py).

Every flag has a direct test, and the JUMP/DUPLICATE/STALE paths are also
exercised against tests/fixtures/price_gate_delta_reign.json, whose points
were copied from the committed Delta Reign snapshots in git history.

Run:
    python3 -m unittest discover -s tests -v

Standard library only, matching the rest of the repo.
"""

from __future__ import annotations

import copy
import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import price_gate as gate  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "price_gate_delta_reign.json"
DATA_FILE = ROOT / "data" / "sets" / "delta-reign.json"
PAGE = ROOT / "site" / "sets" / "delta-reign.html"
CONFIG = ROOT / "config" / "price-gate.json"

NOW = "2026-11-16T12:00:00Z"


def point(at: str, price, **extra) -> dict:
    return {"at": at, "price": price, **extra}


def codes(flags) -> list[str]:
    return [flag["code"] for flag in flags]


class ZeroOrNegativeTest(unittest.TestCase):
    def test_zero_and_negative_are_flagged_positive_is_not(self):
        flags = gate.check_series(
            [point("2026-11-14T20:00:00Z", 0),
             point("2026-11-15T20:00:00Z", -5),
             point("2026-11-16T01:00:00Z", 100)],
            NOW,
        )
        zero = [f for f in flags if f["code"] == "ZERO_OR_NEGATIVE"]
        self.assertEqual(len(zero), 2)
        self.assertTrue(any("0 is not positive" in f["detail"] for f in zero))
        self.assertTrue(any("-5 is not positive" in f["detail"] for f in zero))


class JumpTest(unittest.TestCase):
    def test_move_above_sixty_percent_is_flagged_up_and_down(self):
        up = gate.check_series(
            [point("2026-11-14T20:00:00Z", 100),
             point("2026-11-15T20:00:00Z", 161)],
            NOW,
        )
        down = gate.check_series(
            [point("2026-11-14T20:00:00Z", 100),
             point("2026-11-15T20:00:00Z", 39)],
            NOW,
        )
        self.assertEqual(codes(up), ["JUMP"])
        self.assertIn("+61.0%", up[0]["detail"])
        self.assertEqual(codes(down), ["JUMP"])
        self.assertIn("-61.0%", down[0]["detail"])

    def test_exactly_sixty_percent_is_not_a_jump(self):
        flags = gate.check_series(
            [point("2026-11-14T20:00:00Z", 100),
             point("2026-11-15T20:00:00Z", 160)],
            NOW,
        )
        self.assertEqual(flags, [])

    def test_threshold_is_configurable(self):
        series = [point("2026-11-14T20:00:00Z", 100),
                  point("2026-11-15T20:00:00Z", 150)]
        self.assertEqual(gate.check_series(series, NOW), [])
        flags = gate.check_series(series, NOW, jump_share=0.40)
        self.assertEqual(codes(flags), ["JUMP"])

    def test_same_day_points_use_the_days_last_price(self):
        # 100 -> 500 is a big move inside one day, but the day-over-day
        # comparison is 500 -> 600, which is 20 percent.
        flags = gate.check_series(
            [point("2026-11-14T07:00:00Z", 100),
             point("2026-11-14T20:00:00Z", 500),
             point("2026-11-15T20:00:00Z", 600)],
            NOW,
        )
        self.assertEqual(codes(flags), ["DUPLICATE"])

    def test_previous_price_at_or_below_zero_does_not_divide(self):
        flags = gate.check_series(
            [point("2026-11-14T20:00:00Z", 0),
             point("2026-11-15T20:00:00Z", 100)],
            NOW,
        )
        self.assertEqual(codes(flags), ["ZERO_OR_NEGATIVE"])


class StaleTest(unittest.TestCase):
    def test_exactly_forty_eight_hours_is_not_stale(self):
        series = [point("2026-11-26T00:00:00Z", 100)]
        self.assertEqual(
            gate.check_series(series, "2026-11-28T00:00:00Z"),
            [],
        )

    def test_one_second_over_forty_eight_hours_is_stale(self):
        series = [point("2026-11-26T00:00:00Z", 100)]
        flags = gate.check_series(series, "2026-11-28T00:00:01Z")
        self.assertEqual(codes(flags), ["STALE"])

    def test_newest_point_decides_not_the_first(self):
        flags = gate.check_series(
            [point("2026-11-01T00:00:00Z", 100),
             point("2026-11-16T00:00:00Z", 100)],
            NOW,
        )
        self.assertEqual(flags, [])


class DuplicateTest(unittest.TestCase):
    def test_two_points_on_one_utc_day_are_flagged_once(self):
        flags = gate.check_series(
            [point("2026-11-14T07:00:00Z", 100),
             point("2026-11-14T20:00:00Z", 101)],
            NOW,
        )
        self.assertEqual(codes(flags), ["DUPLICATE"])
        self.assertIn("2026-11-14", flags[0]["detail"])

    def test_three_points_on_one_day_leave_two_duplicates(self):
        flags = gate.check_series(
            [point("2026-11-14T01:00:00Z", 100),
             point("2026-11-14T12:00:00Z", 101),
             point("2026-11-14T20:00:00Z", 102)],
            NOW,
        )
        self.assertEqual(codes(flags), ["DUPLICATE", "DUPLICATE"])

    def test_adjacent_days_are_not_duplicates(self):
        flags = gate.check_series(
            [point("2026-11-14T23:30:00Z", 100),
             point("2026-11-15T00:30:00Z", 100)],
            NOW,
        )
        self.assertEqual(flags, [])


class CurrencyTest(unittest.TestCase):
    def test_currency_mix_is_flagged(self):
        flags = gate.check_series(
            [point("2026-11-14T20:00:00Z", 100, currency="USD", unit="cents"),
             point("2026-11-15T20:00:00Z", 100, currency="EUR", unit="cents")],
            NOW,
        )
        self.assertEqual(codes(flags), ["CURRENCY"])
        self.assertIn("EUR differs from USD", flags[0]["detail"])

    def test_unit_mix_is_flagged(self):
        flags = gate.check_series(
            [point("2026-11-14T20:00:00Z", 100, currency="USD", unit="cents"),
             point("2026-11-15T20:00:00Z", 100, currency="USD", unit="dollars")],
            NOW,
        )
        self.assertEqual(codes(flags), ["CURRENCY"])
        self.assertIn("dollars differs from cents", flags[0]["detail"])

    def test_currency_and_unit_mismatch_is_one_flag_per_point(self):
        flags = gate.check_series(
            [point("2026-11-14T20:00:00Z", 100, currency="USD", unit="cents"),
             point("2026-11-15T20:00:00Z", 100, currency="EUR", unit="dollars")],
            NOW,
        )
        self.assertEqual(codes(flags), ["CURRENCY"])
        self.assertIn("currency", flags[0]["detail"])
        self.assertIn("unit", flags[0]["detail"])

    def test_expected_currency_from_config_flags_the_first_point_too(self):
        flags = gate.check_series(
            [point("2026-11-14T20:00:00Z", 100, currency="EUR", unit="cents")],
            NOW, currency="USD",
        )
        self.assertEqual(codes(flags), ["CURRENCY"])


class GeneralTest(unittest.TestCase):
    def test_clean_series_has_no_flags(self):
        flags = gate.check_series(
            [point("2026-11-14T20:00:00Z", 100),
             point("2026-11-15T20:00:00Z", 120)],
            NOW,
        )
        self.assertEqual(flags, [])

    def test_missing_price_is_skipped_not_treated_as_zero(self):
        flags = gate.check_series(
            [point("2026-11-14T20:00:00Z", None),
             point("2026-11-15T20:00:00Z", 100)],
            NOW,
        )
        self.assertEqual(flags, [])

    def test_flags_are_sorted_by_type_and_input_is_not_mutated(self):
        series = [point("2026-11-14T01:00:00Z", 0),
                  point("2026-11-14T20:00:00Z", 0)]
        original = copy.deepcopy(series)
        flags = gate.check_series(series, "2026-12-30T00:00:00Z")
        self.assertEqual(series, original)
        self.assertEqual(codes(flags),
                         ["ZERO_OR_NEGATIVE", "ZERO_OR_NEGATIVE",
                          "DUPLICATE", "STALE"])

    def test_summary_counts_every_flag_type(self):
        counts = gate.summarize_flags([
            {"code": "JUMP"}, {"code": "JUMP"}, {"code": "STALE"},
        ])
        self.assertEqual(counts, {
            "ZERO_OR_NEGATIVE": 0, "CURRENCY": 0, "JUMP": 2,
            "DUPLICATE": 0, "STALE": 1,
        })

    def test_parse_time_accepts_z_dates_and_naive_values(self):
        self.assertEqual(gate.iso(gate.parse_time("2026-11-14T20:06:13Z")),
                         "2026-11-14T20:06:13Z")
        self.assertEqual(gate.iso(gate.parse_time("2026-11-14")),
                         "2026-11-14T00:00:00Z")
        self.assertEqual(gate.iso(gate.parse_time("2026-11-14T20:06:13")),
                         "2026-11-14T20:06:13Z")


class CommittedHistoryFixtureTest(unittest.TestCase):
    def setUp(self):
        payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
        self.series = {entry["id"]: entry["points"] for entry in payload["series"]}

    def flags(self, series_id: str, now: str = NOW):
        return gate.check_series(self.series[series_id], now)

    def test_giratina_collapse_is_three_jumps_and_one_duplicate(self):
        flags = self.flags("delta-reign/card/726527/low_cents")
        self.assertEqual(
            gate.summarize_flags(flags),
            {"ZERO_OR_NEGATIVE": 0, "CURRENCY": 0, "JUMP": 3,
             "DUPLICATE": 1, "STALE": 0},
        )
        self.assertIn("129 -> 13 (-89.9%)",
                      " ".join(f["detail"] for f in flags))

    def test_nidoqueen_single_day_spike_is_flagged_both_ways(self):
        flags = self.flags("delta-reign/card/728032/low_cents")
        details = " ".join(f["detail"] for f in flags)
        self.assertIn("35 -> 189 (+440.0%)", details)
        self.assertIn("189 -> 10 (-94.7%)", details)
        self.assertEqual(gate.summarize_flags(flags)["JUMP"], 2)

    def test_mega_rayquaza_cap_market_moves_are_flagged(self):
        flags = self.flags("delta-reign/card/726553/market_cents")
        self.assertEqual(gate.summarize_flags(flags)["JUMP"], 2)
        self.assertEqual(gate.summarize_flags(flags)["DUPLICATE"], 1)

    def test_every_fixture_series_is_stale_at_the_sample_report_time(self):
        for series_id in self.series:
            with self.subTest(series=series_id):
                flags = self.flags(series_id, "2026-11-28T12:00:00Z")
                self.assertEqual(gate.summarize_flags(flags)["STALE"], 1)


class ConfigAndReportTest(unittest.TestCase):
    def test_config_is_report_only_and_uses_a_sixty_percent_default(self):
        config = gate.load_config(CONFIG)
        self.assertIs(config["report_only"], True)
        self.assertEqual(config["jump_share"], 0.6)
        self.assertEqual(config["stale_hours"], 48)

    def test_missing_config_file_keeps_safe_defaults(self):
        config = gate.load_config(ROOT / "config" / "does-not-exist.json")
        self.assertIs(config["report_only"], True)
        self.assertEqual(config["jump_share"], 0.6)

    def test_report_only_true_always_exits_zero(self):
        report = {"report_only": True,
                  "flag_counts": {"ZERO_OR_NEGATIVE": 1, "CURRENCY": 1,
                                  "JUMP": 1, "DUPLICATE": 0, "STALE": 0}}
        self.assertEqual(gate.exit_code(report), 0)

    def test_report_only_false_fails_on_blocking_flags_only(self):
        blocking = {"report_only": False,
                    "flag_counts": {"ZERO_OR_NEGATIVE": 0, "CURRENCY": 0,
                                    "JUMP": 1, "DUPLICATE": 2, "STALE": 9}}
        clean = {"report_only": False,
                 "flag_counts": {"ZERO_OR_NEGATIVE": 0, "CURRENCY": 0,
                                 "JUMP": 0, "DUPLICATE": 2, "STALE": 9}}
        self.assertEqual(gate.exit_code(blocking), 1)
        self.assertEqual(gate.exit_code(clean), 0)

    def test_history_includes_the_working_snapshot(self):
        config = gate.load_config(CONFIG)
        series, snapshots = gate.series_from_git_history(DATA_FILE, config)
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        working_at = data["prices_as_of_utc"]
        self.assertGreaterEqual(snapshots, 1)
        target = next(s for s in series
                      if s["id"].endswith("/card/726553/market_cents"))
        self.assertIn(working_at, [p["at"] for p in target["points"]])

    def test_report_over_committed_data_writes_only_the_report_directory(self):
        config = gate.load_config(CONFIG)
        before = PAGE.read_bytes()
        now = gate.parse_time("2026-11-28T12:00:00Z")
        report = gate.build_report([DATA_FILE], config, now)

        self.assertEqual(report["source"], "current-snapshot")
        self.assertEqual(report["series_evaluated"], len(report["series"]))
        self.assertGreater(report["series_evaluated"], 0)
        self.assertEqual(report["flag_counts"]["STALE"],
                         report["series_evaluated"])
        self.assertEqual(report["flag_counts"]["ZERO_OR_NEGATIVE"], 0)
        self.assertEqual(report["flag_counts"]["CURRENCY"], 0)

        with tempfile.TemporaryDirectory() as tmp:
            gate.write_outputs(report, pathlib.Path(tmp))
            self.assertTrue((pathlib.Path(tmp) / "gate-report.json").is_file())
            summary = (pathlib.Path(tmp) / "summary.md").read_text(encoding="utf-8")
            self.assertTrue(summary.startswith("The report-only price gate"))
            self.assertIn("Nothing published", summary)

        self.assertEqual(PAGE.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()