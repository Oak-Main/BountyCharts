#!/usr/bin/env python3
"""Offline fixtures for the card-identity rule (models/price_identity.py).

What is sourced vs synthetic:

- SOURCED: the set "Riftbound Origins" and the card name "Kai'Sa Signature"
  (docs/fact-check-ledger.md 4.3: "Kai'Sa Signature peak $2,356 ... Confirmed
  as the most expensive Origins card."; corroborated by the deep dive), and
  the $2,356 peak used as one fixture price.
- SYNTHETIC: every collector number ("001"/"002"/"003"), the finish taxonomy
  ("nonfoil"/"foil"), the reprint set code ("reprint-2026"), the language codes
  ("en"/"zh"), all other prices, all timestamps, and the provider labels
  "fixture-a"/"fixture-b". The repository records no real values for these;
  they are listed as unresolved ambiguity in the accompanying report. No new
  providers, no live price pulls.

The hole this suite exists to close: a name-only join would merge a $12
reprint, a $3,900 foil and a $40 different-number card into the $2,356
Signature's history, and would let an uncatalogued or field-less observation
borrow the nearest price. Each test pins one separation or one fail-closed
behaviour; several compare against the naive baseline to prove the collision
is real and prevented.
"""
from __future__ import annotations

import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from models.price_identity import (
    CardIdentity,
    CatalogEntry,
    Observation,
    build_histories,
    naive_name_only_histories,
    resolve,
)

# --- Catalog (set/card name sourced; all dimensions synthetic) --------------

NAME = "Kai'Sa Signature"

ORIGINS_NONFOIL_001 = CardIdentity("riftbound", "origins", "001", "nonfoil", "en")
ORIGINS_FOIL_001 = CardIdentity("riftbound", "origins", "001", "foil", "en")
ORIGINS_NONFOIL_002 = CardIdentity("riftbound", "origins", "002", "nonfoil", "en")
REPRINT_NONFOIL_001 = CardIdentity("riftbound", "reprint-2026", "001", "nonfoil", "en")

CATALOG = (
    CatalogEntry(NAME, ORIGINS_NONFOIL_001),  # e1: the ledger's Signature
    CatalogEntry(NAME, ORIGINS_FOIL_001),  # e2: finish variant
    CatalogEntry(NAME, ORIGINS_NONFOIL_002),  # e3: same name, different number
    CatalogEntry(NAME, REPRINT_NONFOIL_001),  # e4: reprint in a later set
)

# --- Observations (prices synthetic except the sourced $2,356 peak) ---------

O1 = Observation(NAME, ORIGINS_NONFOIL_001, "fixture-a", "2026-07-01", 2100.00)
O2 = Observation(NAME, ORIGINS_NONFOIL_001, "fixture-b", "2026-07-01", 2150.00)
O3 = Observation(NAME, ORIGINS_NONFOIL_001, "fixture-a", "2026-07-02", 2356.00)  # ledger 4.3 peak
O4 = Observation(NAME, ORIGINS_NONFOIL_001, "fixture-a", "2026-07-01", 2100.00)  # exact duplicate of O1
O5 = Observation(NAME, ORIGINS_NONFOIL_002, "fixture-a", "2026-07-01", 40.00)
O6 = Observation(NAME, ORIGINS_FOIL_001, "fixture-a", "2026-07-01", 3900.00)
O7 = Observation(NAME, REPRINT_NONFOIL_001, "fixture-a", "2026-07-01", 12.00)
# Uncatalogued collector number: must stay unknown, never borrow O1's price.
O8 = Observation(
    NAME, CardIdentity("riftbound", "origins", "003", "nonfoil", "en"),
    "fixture-a", "2026-07-01", 999.00,
)
# Missing collector number: incomplete identity, stays unknown.
O9 = Observation(
    NAME, CardIdentity("riftbound", "origins", None, "nonfoil", "en"),
    "fixture-a", "2026-07-01", 888.00,
)
# Missing finish: ambiguous between e1 and e2; must not guess either.
O10 = Observation(
    NAME, CardIdentity("riftbound", "origins", "001", None, "en"),
    "fixture-a", "2026-07-01", 777.00,
)
# Language not catalogued: must stay unknown, never borrow the "en" price.
O11 = Observation(
    NAME, CardIdentity("riftbound", "origins", "001", "nonfoil", "zh"),
    "fixture-a", "2026-07-01", 666.00,
)

ALL = (O1, O2, O3, O4, O5, O6, O7, O8, O9, O10, O11)


class CompatibleObservationsShareOneHistory(unittest.TestCase):
    """Same identity, different provider or timestamp: one history, all rows."""

    def test_three_compatible_observations_share_one_history(self):
        histories = build_histories((O1, O2, O3), CATALOG)
        self.assertEqual(len(histories.matched), 1)
        rows = histories.matched[ORIGINS_NONFOIL_001.key()]
        self.assertEqual([o.price for o in rows], [2100.00, 2150.00, 2356.00])
        self.assertEqual(histories.unknown, [])
        self.assertEqual(histories.duplicates_dropped, 0)

    def test_second_provider_same_day_is_compatible_not_duplicate(self):
        histories = build_histories((O1, O2), CATALOG)
        self.assertEqual(len(histories.matched[ORIGINS_NONFOIL_001.key()]), 2)
        self.assertEqual(histories.duplicates_dropped, 0)


class SameNameDifferentCollectorNumberStaysSeparate(unittest.TestCase):
    """Origins #002 shares the Signature's name but is a different card."""

    def test_number_002_gets_its_own_history(self):
        histories = build_histories((O1, O3, O5), CATALOG)
        self.assertEqual(len(histories.matched), 2)
        self.assertEqual(
            [o.price for o in histories.matched[ORIGINS_NONFOIL_001.key()]],
            [2100.00, 2356.00],
        )
        self.assertEqual(
            [o.price for o in histories.matched[ORIGINS_NONFOIL_002.key()]],
            [40.00],
        )

    def test_naive_name_only_join_merges_them(self):
        naive = naive_name_only_histories((O1, O3, O5))
        self.assertEqual(len(naive), 1)  # the collision this rule prevents
        self.assertIn(40.00, [o.price for o in naive[NAME]])


class FinishVariantStaysSeparate(unittest.TestCase):
    """The foil printing is a different price series from the nonfoil."""

    def test_foil_gets_its_own_history(self):
        histories = build_histories((O1, O3, O6), CATALOG)
        self.assertEqual(len(histories.matched), 2)
        self.assertEqual(
            [o.price for o in histories.matched[ORIGINS_FOIL_001.key()]],
            [3900.00],
        )
        self.assertNotIn(
            3900.00,
            [o.price for o in histories.matched[ORIGINS_NONFOIL_001.key()]],
        )

    def test_naive_name_only_join_merges_them(self):
        naive = naive_name_only_histories((O1, O6))
        self.assertEqual(len(naive), 1)
        self.assertIn(3900.00, [o.price for o in naive[NAME]])


class ReprintStaysSeparate(unittest.TestCase):
    """A later-set reprint shares the name but never the Origins history."""

    def test_reprint_gets_its_own_history(self):
        histories = build_histories((O1, O3, O7), CATALOG)
        self.assertEqual(len(histories.matched), 2)
        self.assertEqual(
            [o.price for o in histories.matched[REPRINT_NONFOIL_001.key()]],
            [12.00],
        )
        self.assertNotIn(
            12.00,
            [o.price for o in histories.matched[ORIGINS_NONFOIL_001.key()]],
        )

    def test_naive_name_only_join_merges_them(self):
        naive = naive_name_only_histories((O3, O7))
        self.assertEqual(len(naive), 1)
        self.assertIn(12.00, [o.price for o in naive[NAME]])


class LegitimateDuplicateCollapses(unittest.TestCase):
    """An exact re-delivery of the same observation is one row, not two."""

    def test_exact_duplicate_dropped_once(self):
        histories = build_histories((O1, O2, O3, O4), CATALOG)
        self.assertEqual(histories.duplicates_dropped, 1)
        self.assertEqual(len(histories.matched[ORIGINS_NONFOIL_001.key()]), 3)

    def test_naive_baseline_double_counts_the_duplicate(self):
        naive = naive_name_only_histories((O1, O4))
        self.assertEqual(len(naive[NAME]), 2)


class AbsentOrAmbiguousStaysUnknown(unittest.TestCase):
    """No catalog match, or missing fields: quarantine, never borrow a price."""

    def test_uncatalogued_number_is_unknown(self):
        match = resolve(O8, CATALOG)
        self.assertEqual((match.status, match.reason), ("unknown", "no-catalog-match"))

    def test_missing_collector_number_is_unknown(self):
        match = resolve(O9, CATALOG)
        self.assertEqual((match.status, match.reason), ("unknown", "incomplete-identity"))

    def test_missing_finish_is_unknown_not_a_guess(self):
        # Ambiguous between the nonfoil and foil printings; pick neither.
        match = resolve(O10, CATALOG)
        self.assertEqual((match.status, match.reason), ("unknown", "incomplete-identity"))

    def test_uncatalogued_language_is_unknown(self):
        match = resolve(O11, CATALOG)
        self.assertEqual((match.status, match.reason), ("unknown", "no-catalog-match"))

    def test_no_unknown_price_appears_in_any_matched_history(self):
        histories = build_histories(ALL, CATALOG)
        quarantined_prices = {o.price for o, _ in histories.unknown}
        for rows in histories.matched.values():
            self.assertFalse(quarantined_prices & {o.price for o in rows})
        self.assertEqual(len(histories.unknown), 4)
        self.assertEqual(
            {reason for _, reason in histories.unknown},
            {"no-catalog-match", "incomplete-identity"},
        )

    def test_naive_baseline_absorbs_the_unknowns(self):
        naive = naive_name_only_histories(ALL)
        self.assertEqual(len(naive), 1)
        self.assertEqual(len(naive[NAME]), len(ALL))  # unknowns included


class WholeFixturePartition(unittest.TestCase):
    """The full fixture set partitions exactly: 6 rows, 4 unknowns, 1 duplicate."""

    def test_partition_counts(self):
        histories = build_histories(ALL, CATALOG)
        self.assertEqual(len(histories.matched), 4)
        self.assertEqual(sum(len(rows) for rows in histories.matched.values()), 6)
        self.assertEqual(len(histories.unknown), 4)
        self.assertEqual(histories.duplicates_dropped, 1)


class NameIsNotIdentity(unittest.TestCase):
    """A full identity key with a different name still fails closed."""

    def test_full_key_with_a_different_name_does_not_match(self):
        obs = Observation(
            "Kai'Sa Signature (Alt Art)", ORIGINS_NONFOIL_001,
            "fixture-a", "2026-07-01", 2100.00,
        )
        match = resolve(obs, CATALOG)
        self.assertEqual((match.status, match.reason), ("unknown", "no-catalog-match"))


class CatalogRejectsIncompleteIdentities(unittest.TestCase):
    """The catalog itself never holds a printing it cannot fully identify."""

    def test_incomplete_catalog_identity_raises(self):
        with self.assertRaises(ValueError):
            CatalogEntry(NAME, CardIdentity("riftbound", "origins", "001", "nonfoil", None))

    def test_empty_string_field_is_incomplete(self):
        with self.assertRaises(ValueError):
            CatalogEntry(NAME, CardIdentity("riftbound", "origins", "", "nonfoil", "en"))


if __name__ == "__main__":
    unittest.main(verbosity=2)