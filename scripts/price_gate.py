#!/usr/bin/env python3
"""
Report-only sanity gate for the prices this repository holds.

Run:
    python3 scripts/price_gate.py                 # current data/sets snapshot
    python3 scripts/price_gate.py --history       # working + committed snapshots
    python3 scripts/price_gate.py --now 2026-11-28T12:00:00Z

The gate reads prices; it never writes one. Its only outputs are
reports/price-gate/gate-report.json and reports/price-gate/summary.md, both
outside site/, so nothing a reader sees can change because this ran.

Five flags, one pure function (check_series):

  ZERO_OR_NEGATIVE  a point is 0 or below. A negative price is a parse or
                    feed error, and 0 reads as a real quote rather than an
                    absence. Missing prices are None in the data files and
                    are skipped, not flagged.
  JUMP              the last price of one observed day differs from the last
                    price of the previous observed day by more than
                    jump_share (0.60 in config, i.e. 60 percent).
  STALE             the newest point is more than stale_hours (48) old.
  DUPLICATE         two numeric points fall on the same UTC calendar day.
  CURRENCY          a point's currency or unit differs from the reference
                    (config currency/unit, else the series' first point).

The gate is report-only while config/price-gate.json has report_only=true.
It still exits 0 when flags exist; set report_only=false to make the
blocking flags (ZERO_OR_NEGATIVE, CURRENCY, JUMP) fail the run instead.

Standard library only, matching the rest of the repo.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import subprocess
import sys
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "sets"
DEFAULT_CONFIG = ROOT / "config" / "price-gate.json"
DEFAULT_OUT = ROOT / "reports" / "price-gate"

DEFAULT_CONFIG_VALUES = {
    "report_only": True,
    "jump_share": 0.60,
    "stale_hours": 48,
    "currency": "USD",
    "unit": "cents",
}

FLAG_ORDER = ("ZERO_OR_NEGATIVE", "CURRENCY", "JUMP", "DUPLICATE", "STALE")
# How the "ten worst" list orders series. A zero or a currency mix outranks a
# large move; a large move outranks a same-day refetch; staleness is shared by
# everything in a quiet repo and so should not decide the order on its own.
SEVERITY = {
    "ZERO_OR_NEGATIVE": 100,
    "CURRENCY": 40,
    "JUMP": 20,
    "DUPLICATE": 8,
    "STALE": 4,
}
BLOCKING = frozenset({"ZERO_OR_NEGATIVE", "CURRENCY", "JUMP"})


# ---------------------------------------------------------------------------
# Time and value helpers
# ---------------------------------------------------------------------------


def parse_time(value) -> datetime:
    """Return an aware UTC datetime from ISO text, a date, or a datetime."""
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str):
        text = value.strip()
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        try:
            parsed = datetime.fromisoformat(text)
        except ValueError:
            parsed = datetime.fromisoformat(value.strip()[:10])
    else:
        raise ValueError(f"unparseable timestamp: {value!r}")
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def is_price(value) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def fmt_price(value) -> str:
    return f"{value:g}"


def _flag(code: str, at: datetime, detail: str) -> dict:
    return {"code": code, "at": iso(at), "detail": detail}


# ---------------------------------------------------------------------------
# The pure function
# ---------------------------------------------------------------------------


def check_series(
    points,
    now,
    *,
    jump_share: float = 0.60,
    stale_hours: float = 48,
    currency: str | None = None,
    unit: str | None = None,
) -> list[dict]:
    """Return flags for one price series. Pure: no I/O, no input mutation.

    A point is a mapping with "at" (ISO timestamp or date) and "price" (a
    number in the series' unit), plus optional "currency" and "unit". A point
    whose price is None, a bool, or non-finite has no observation and is
    skipped by every price rule; it can still carry a currency/unit mismatch.

    `now` is required so STALE is deterministic. Callers pass the report time.
    """
    if jump_share < 0:
        raise ValueError("jump_share must be non-negative")
    if stale_hours < 0:
        raise ValueError("stale_hours must be non-negative")

    now_dt = parse_time(now)
    flags: list[dict] = []

    observations: list[tuple[datetime, float]] = []
    currency_ref = currency
    unit_ref = unit
    currency_flags: list[dict] = []

    for point in points:
        at = parse_time(point["at"])
        point_currency = point.get("currency") or None
        point_unit = point.get("unit") or None

        if currency_ref is None and point_currency is not None:
            currency_ref = point_currency
        if unit_ref is None and point_unit is not None:
            unit_ref = point_unit

        mismatches = []
        if point_currency is not None and currency_ref is not None \
                and point_currency != currency_ref:
            mismatches.append(f"currency {point_currency} differs from {currency_ref}")
        if point_unit is not None and unit_ref is not None \
                and point_unit != unit_ref:
            mismatches.append(f"unit {point_unit} differs from {unit_ref}")
        if mismatches:
            currency_flags.append(_flag("CURRENCY", at, "; ".join(mismatches)))

        price = point.get("price")
        if not is_price(price):
            continue
        observations.append((at, float(price)))

    observations.sort(key=lambda item: item[0])

    for at, price in observations:
        if price <= 0:
            flags.append(_flag(
                "ZERO_OR_NEGATIVE", at,
                f"price {fmt_price(price)} is not positive",
            ))

    # DUPLICATE: numeric points sharing a UTC calendar day. The first point of
    # the day is the reference; each further one is flagged.
    by_day: dict[str, list[tuple[datetime, float]]] = {}
    for at, price in observations:
        by_day.setdefault(at.date().isoformat(), []).append((at, price))
    for day, day_points in by_day.items():
        if len(day_points) < 2:
            continue
        first_at = iso(day_points[0][0])
        for at, _price in day_points[1:]:
            flags.append(_flag(
                "DUPLICATE", at,
                f"second point on {day} (first at {first_at})",
            ))

    # JUMP: last observation of a day versus the last observation of the
    # previous observed day. Duplicate points of the same day therefore do not
    # create a second comparison.
    daily_last: list[tuple[datetime, float]] = []
    for day in sorted(by_day):
        daily_last.append(by_day[day][-1])
    for (prev_at, prev_price), (at, price) in zip(daily_last, daily_last[1:]):
        if prev_price <= 0:
            continue
        share = (price - prev_price) / prev_price
        if abs(share) > jump_share:
            direction = "+" if share > 0 else ""
            flags.append(_flag(
                "JUMP", at,
                f"price {fmt_price(prev_price)} -> {fmt_price(price)} "
                f"({direction}{share * 100:.1f}%) exceeds "
                f"{jump_share * 100:.0f}%",
            ))

    if observations:
        newest_at = observations[-1][0]
        age_hours = (now_dt - newest_at).total_seconds() / 3600
        if age_hours > stale_hours:
            flags.append(_flag(
                "STALE", newest_at,
                f"newest point is {age_hours:.1f} h old, over {stale_hours:g} h",
            ))

    flags.extend(currency_flags)
    flags.sort(key=lambda flag: (
        FLAG_ORDER.index(flag["code"]), flag["at"], flag["detail"],
    ))
    return flags


def summarize_flags(flags) -> dict[str, int]:
    counts = {code: 0 for code in FLAG_ORDER}
    for flag in flags:
        counts[flag["code"]] += 1
    return counts


# ---------------------------------------------------------------------------
# Reading the repository's prices
# ---------------------------------------------------------------------------


def _series_id(slug: str, kind: str, product_id, field: str) -> str:
    return f"{slug}/{kind}/{product_id}/{field}"


def _row_meta(slug: str, kind: str, row: dict) -> dict:
    return {
        "set": slug,
        "kind": kind,
        "product_id": row.get("tcgcsv_product_id"),
        "name": row.get("name") or "",
        "number": row.get("print_number") or "",
    }


def _iter_series_points(data: dict, config: dict, slug: str):
    """Yield (series_id, meta, field, point) for every priced row."""
    at = data.get("prices_as_of_utc") or data.get("retrieved_at_utc")
    if not at:
        return
    for kind, key in (("card", "cards"), ("sealed", "sealed")):
        for row in data.get(key) or []:
            meta = _row_meta(slug, kind, row)
            for field in ("market_cents", "low_cents"):
                price = row.get(field)
                if not is_price(price):
                    continue
                yield (
                    _series_id(slug, kind, meta["product_id"], field),
                    meta,
                    field,
                    {
                        "at": at,
                        "price": price,
                        "currency": config["currency"],
                        "unit": config["unit"],
                    },
                )


def series_from_data_file(path: pathlib.Path, config: dict) -> list[dict]:
    """One snapshot becomes a one-point series per priced row and field."""
    path = path.resolve()
    data = json.loads(path.read_text(encoding="utf-8"))
    slug = data.get("slug") or path.stem
    series: dict[str, dict] = {}
    for sid, meta, field, point in _iter_series_points(data, config, slug):
        entry = series.setdefault(sid, {
            "id": sid, **meta, "field": field, "points": [],
        })
        entry["points"].append(point)
    return list(series.values())


def _git(*args: str) -> str:
    completed = subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True,
    )
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr.strip() or f"git {' '.join(args)} failed")
    return completed.stdout


def series_from_git_history(path: pathlib.Path, config: dict,
                            include_working: bool = True) -> tuple[list[dict], int]:
    """The working snapshot plus every committed snapshot of a data file.

    The nightly job runs this after `fetch_tcgcsv.py`, so the working file is
    the price just loaded and the commits are what it moved from. Identical
    points (same timestamp, price, currency and unit) are collapsed: a commit
    that only touched formatting or an unrelated field is the same
    observation, not a second price on the same day.
    """
    path = path.resolve()
    relative = path.relative_to(ROOT).as_posix()
    shas = _git("log", "--format=%H", "--follow", "--", relative).split()
    series: dict[str, dict] = {}
    seen_timestamps: set[str] = set()

    def absorb(data: dict, slug: str) -> None:
        for sid, meta, field, point in _iter_series_points(data, config, slug):
            entry = series.setdefault(sid, {
                "id": sid, **meta, "field": field, "points": [],
            })
            if point not in entry["points"]:
                entry["points"].append(point)
        at = data.get("prices_as_of_utc") or data.get("retrieved_at_utc")
        if at:
            seen_timestamps.add(at)

    for sha in shas:
        try:
            raw = _git("show", f"{sha}:{relative}")
            data = json.loads(raw)
        except (RuntimeError, json.JSONDecodeError):
            continue
        absorb(data, data.get("slug") or path.stem)

    if include_working and path.is_file():
        data = json.loads(path.read_text(encoding="utf-8"))
        absorb(data, data.get("slug") or path.stem)

    return list(series.values()), len(seen_timestamps)


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------


def _max_move_share(points) -> float:
    numeric = []
    for point in points:
        if is_price(point.get("price")):
            numeric.append((parse_time(point["at"]), float(point["price"])))
    numeric.sort(key=lambda item: item[0])
    by_day: dict[str, tuple[datetime, float]] = {}
    for at, price in numeric:
        by_day[at.date().isoformat()] = (at, price)
    daily = [by_day[day] for day in sorted(by_day)]
    worst = 0.0
    for (_, prev), (_, price) in zip(daily, daily[1:]):
        if prev > 0:
            worst = max(worst, abs((price - prev) / prev))
    return worst


def _score(result: dict) -> float:
    """Severity for ordering only. Flag counts decide most of it, but a
    single 440% move should outrank three 60% moves, so the largest
    day-over-day move contributes too."""
    return (
        sum(SEVERITY[code] * count
            for code, count in result["flag_counts"].items())
        + 20 * result["max_move_share"]
    )


def build_report(paths, config: dict, now, *, history: bool = False) -> dict:
    series: list[dict] = []
    snapshots = 0
    for path in paths:
        if history:
            found, used = series_from_git_history(path, config)
            snapshots += used
        else:
            found = series_from_data_file(path, config)
            snapshots += 1 if found else 0
        series.extend(found)

    now_dt = parse_time(now)
    results = []
    newest_values = []
    for entry in series:
        flags = check_series(
            entry["points"], now_dt,
            jump_share=float(config["jump_share"]),
            stale_hours=float(config["stale_hours"]),
            currency=config.get("currency"),
            unit=config.get("unit"),
        )
        numeric = sorted(
            (parse_time(p["at"]), p.get("price"))
            for p in entry["points"] if is_price(p.get("price"))
        )
        newest_values.extend(at for at, _price in numeric)
        results.append({
            "id": entry["id"],
            "set": entry["set"],
            "kind": entry["kind"],
            "product_id": entry["product_id"],
            "name": entry["name"],
            "number": entry["number"],
            "field": entry["field"],
            "points": len(entry["points"]),
            "first_at": iso(numeric[0][0]) if numeric else None,
            "last_at": iso(numeric[-1][0]) if numeric else None,
            "first_price": numeric[0][1] if numeric else None,
            "last_price": numeric[-1][1] if numeric else None,
            "max_move_share": round(_max_move_share(entry["points"]), 4),
            "flag_counts": summarize_flags(flags),
            "flags": flags,
        })

    totals = {code: 0 for code in FLAG_ORDER}
    for result in results:
        for code, count in result["flag_counts"].items():
            totals[code] += count
    flagged = [r for r in results if r["flags"]]
    ranked = sorted(
        flagged,
        key=lambda r: (-_score(r), -r["max_move_share"], r["id"]),
    )

    return {
        "generated_at_utc": iso(datetime.now(timezone.utc)),
        "evaluated_at_utc": iso(now_dt),
        "source": "git-history" if history else "current-snapshot",
        "report_only": bool(config["report_only"]),
        "config": {
            "jump_share": config["jump_share"],
            "stale_hours": config["stale_hours"],
            "currency": config.get("currency"),
            "unit": config.get("unit"),
        },
        "data_files": [p.relative_to(ROOT).as_posix() for p in paths],
        "snapshots_read": snapshots,
        "series_evaluated": len(results),
        "series_flagged": len(flagged),
        "flag_counts": totals,
        "flags_total": sum(totals.values()),
        "newest_observation_utc": iso(max(newest_values)) if newest_values else None,
        "oldest_observation_utc": iso(min(newest_values)) if newest_values else None,
        "worst_series": ranked[:10],
        "series": results,
    }


def summary_paragraph(report: dict) -> str:
    counts = report["flag_counts"]
    total = report["flags_total"]
    evaluated = report["series_evaluated"]
    flagged = report["series_flagged"]
    newest = report["newest_observation_utc"] or "no observation"
    if report["source"] == "git-history":
        source = (f"the working snapshot plus every committed snapshot "
                  f"({report['snapshots_read']} distinct timestamps)")
    else:
        source = (f"the current data/sets snapshot "
                  f"({len(report['data_files'])} file(s))")
    parts = [
        f"The report-only price gate evaluated {evaluated} series from {source} "
        f"and raised {total} flags across {flagged} series: "
        f"{counts['ZERO_OR_NEGATIVE']} ZERO_OR_NEGATIVE, {counts['JUMP']} JUMP, "
        f"{counts['STALE']} STALE, {counts['DUPLICATE']} DUPLICATE and "
        f"{counts['CURRENCY']} CURRENCY."
    ]
    if report["worst_series"]:
        worst = report["worst_series"][0]
        parts.append(
            f" The worst series is {worst['name'] or worst['id']} "
            f"({worst['id']}, {worst['field']}) with "
            f"{worst['max_move_share'] * 100:.1f}% maximum day-over-day move and "
            f"{sum(worst['flag_counts'].values())} flags."
        )
    parts.append(
        f" The newest observation is {newest}; anything older than "
        f"{report['config']['stale_hours']:g} hours is reported STALE. "
        "Nothing published by the site was read or written differently: the "
        "gate only writes files under reports/price-gate/."
    )
    return "".join(parts)


def blocking_flag_count(report: dict) -> int:
    return sum(report["flag_counts"][code] for code in BLOCKING)


def exit_code(report: dict) -> int:
    """REPORT_ONLY is true: always 0. When false, the blocking flags fail."""
    if report["report_only"]:
        return 0
    return 1 if blocking_flag_count(report) else 0


def write_outputs(report: dict, out_dir: pathlib.Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "gate-report.json", "w", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    with open(out_dir / "summary.md", "w", encoding="utf-8", newline="\n") as handle:
        handle.write(summary_paragraph(report) + "\n")


def load_config(path: pathlib.Path) -> dict:
    config = dict(DEFAULT_CONFIG_VALUES)
    if path.is_file():
        loaded = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(loaded, dict):
            raise ValueError(f"{path} must hold a JSON object")
        config.update(loaded)
    if "jump_share" not in config or "report_only" not in config:
        raise ValueError("config must define jump_share and report_only")
    return config


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Report-only price sanity gate.")
    parser.add_argument("--config", default=str(DEFAULT_CONFIG), help="JSON config path")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="report directory")
    parser.add_argument("--history", action="store_true",
                        help="read every committed snapshot of each data file")
    parser.add_argument("--now", default=None,
                        help="evaluation time, ISO UTC (default: now)")
    args = parser.parse_args(argv)

    config = load_config(pathlib.Path(args.config))
    if not DATA.is_dir():
        print(f"FAIL  {DATA} not found")
        return 1
    paths = sorted(DATA.glob("*.json"))
    if not paths:
        print(f"FAIL  no data files in {DATA}")
        return 1

    now = parse_time(args.now) if args.now else datetime.now(timezone.utc)
    try:
        report = build_report(paths, config, now, history=args.history)
    except RuntimeError as exc:
        print(f"FAIL  {exc}")
        return 1

    write_outputs(report, pathlib.Path(args.out))
    print(summary_paragraph(report))

    code = exit_code(report)
    if code:
        print(f"FAIL  {blocking_flag_count(report)} blocking price flag(s); "
              "report_only is false")
    return code


if __name__ == "__main__":
    sys.exit(main())