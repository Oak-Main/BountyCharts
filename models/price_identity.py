#!/usr/bin/env python3
"""Offline card-identity rule for price histories.

The repository is greenfield research: prompts/agency-handoff-prompt.md states
"The repository currently contains research only ... There is no application
code." No catalog, price importer or public set guide exists yet, so no
collision can be proven and nothing here patches existing behaviour. This
module is NEW offline regression coverage for the identity rule the future
importer must enforce, aligned with the planned pipeline's vocabulary:

- The prompt's vendor DTOs split `CardRef` from `PrintingRef`, and its series
  contract keys append-only daily snapshots by `(card, printing, condition,
  vendor)`. Here a printing's identity is the tuple (game, set_code,
  collector_number, finish, language). `condition` (physical grade) and
  `vendor` are observation dimensions the future schema layers on top; they
  are out of scope for this rule.
- Digital-only titles (Pokemon TCG Pocket) never receive price snapshots at
  all. Riftbound is physical, which is why the fixtures use it.

The rule, fail-closed:

- A card's NAME is display metadata, never identity.
- Identity is (game, set_code, collector_number, finish, language). Reprints
  separate by set_code/collector_number, finishes by `finish`, languages by
  `language`.
- An observation enters a price history only when its identity is complete
  AND exactly one catalog entry carries the same name and the same identity
  key. Missing fields, zero matches or multiple matches stay UNKNOWN and are
  quarantined for review; they never borrow a nearby price.
- A legitimate duplicate (same identity, name, provider, timestamp, price and
  currency) collapses to one row. Different providers or different timestamps
  are compatible observations and share the history.

Fixture data lives in tests/test_price_identity.py. Everything there is
synthetic except the set and card name (docs/fact-check-ledger.md 4.3:
"Kai'Sa Signature peak $2,356 ... the most expensive Origins card") and that
one peak price. No providers are added and no live prices are pulled.

Usage (library only, exercised by the test suite):
    python3 -m unittest discover -s tests -v
"""
from __future__ import annotations

from dataclasses import dataclass, field

# --- Identity ---------------------------------------------------------------

IDENTITY_FIELDS = ("game", "set_code", "collector_number", "finish", "language")


@dataclass(frozen=True)
class CardIdentity:
    """The five fields that separate same-name cards. None means not supplied."""

    game: str | None = None
    set_code: str | None = None
    collector_number: str | None = None
    finish: str | None = None
    language: str | None = None

    def key(self) -> tuple:
        return (self.game, self.set_code, self.collector_number, self.finish, self.language)

    def is_complete(self) -> bool:
        return all(
            isinstance(getattr(self, name), str) and getattr(self, name).strip() != ""
            for name in IDENTITY_FIELDS
        )


@dataclass(frozen=True)
class CatalogEntry:
    """One catalogued printing. The catalog never holds incomplete identities."""

    name: str
    identity: CardIdentity

    def __post_init__(self) -> None:
        if not self.identity.is_complete():
            raise ValueError(
                f"catalog identity incomplete for {self.name!r}: {self.identity.key()}"
            )


@dataclass(frozen=True)
class Observation:
    """One price observation, as it would arrive in data/raw/prices/*.ndjson."""

    name: str
    identity: CardIdentity
    provider: str
    observed_at: str  # ISO date, e.g. "2026-07-01"
    price: float
    currency: str = "USD"


# --- Matching ---------------------------------------------------------------


@dataclass(frozen=True)
class Match:
    status: str  # "matched" | "unknown"
    identity: CardIdentity | None
    reason: str  # "" | "incomplete-identity" | "no-catalog-match" | "ambiguous-catalog"


def resolve(obs: Observation, catalog: tuple[CatalogEntry, ...]) -> Match:
    """Match one observation against the catalog, or fail closed.

    Name alone never matches; the full identity key must agree with exactly
    one catalog entry. Anything else stays unknown with a reason.
    """
    if not obs.identity.is_complete():
        return Match("unknown", None, "incomplete-identity")
    candidates = [
        entry
        for entry in catalog
        if entry.name == obs.name and entry.identity.key() == obs.identity.key()
    ]
    if len(candidates) == 1:
        return Match("matched", candidates[0].identity, "")
    if not candidates:
        return Match("unknown", None, "no-catalog-match")
    return Match("unknown", None, "ambiguous-catalog")


# --- Histories --------------------------------------------------------------


@dataclass
class Histories:
    matched: dict[tuple, list[Observation]] = field(default_factory=dict)
    unknown: list[tuple[Observation, str]] = field(default_factory=list)
    duplicates_dropped: int = 0


def _dedupe_key(obs: Observation) -> tuple:
    return (
        obs.identity.key(),
        obs.name,
        obs.provider,
        obs.observed_at,
        obs.price,
        obs.currency,
    )


def build_histories(
    observations: tuple[Observation, ...], catalog: tuple[CatalogEntry, ...]
) -> Histories:
    """Partition observations into identity-keyed histories plus a quarantine.

    Only compatible observations (same complete identity, exactly one catalog
    match) share a history. Exact duplicates collapse; unknowns are kept aside
    with their reason and never contribute a price to any history.
    """
    out = Histories()
    seen: set[tuple] = set()
    for obs in observations:
        match = resolve(obs, catalog)
        if match.status != "matched":
            out.unknown.append((obs, match.reason))
            continue
        dedupe = _dedupe_key(obs)
        if dedupe in seen:
            out.duplicates_dropped += 1
            continue
        seen.add(dedupe)
        out.matched.setdefault(obs.identity.key(), []).append(obs)
    return out


def naive_name_only_histories(
    observations: tuple[Observation, ...],
) -> dict[str, list[Observation]]:
    """THE ANTI-PATTERN, kept only so tests can show the before/after difference.

    Groups by name alone: merges reprints, finishes, languages and collector
    numbers into one bucket, absorbs unmatched observations, and double-counts
    duplicates. Never use this for real histories.
    """
    buckets: dict[str, list[Observation]] = {}
    for obs in observations:
        buckets.setdefault(obs.name, []).append(obs)
    return buckets