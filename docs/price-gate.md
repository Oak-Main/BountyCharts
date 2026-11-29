# Price sanity gate

A report-only check on the prices this repository holds. It reads prices and
writes a report; it never writes a price, a page, a template or a sitemap.

## Flow: where a price enters and where it is shown

1. `scripts/fetch_tcgcsv.py` fetches TCGplayer's catalogue and price rows from
   TCGCSV for the set's group (`tcgcsv_group_id`, ME06 = 24831), one product
   row per printing.
2. It normalises the chosen row to integer cents (`market_cents`,
   `low_cents`) and writes the full snapshot to `data/sets/<slug>.json`, with
   the feed time in `prices_as_of_utc` and the retrieval time in
   `retrieved_at_utc`.
3. `scripts/build_sets.py` reads every `data/sets/*.json`, formats the cents
   for display and renders `templates/set.html` into
   `site/sets/<slug>.html`; it also gates the sitemap on real card rows and
   finished copy.
4. There is no chart renderer in this repository. The only price surfaces are
   the card and sealed tables on the set page, plus the computed "Price
   verdict" paragraph in `build_sets.py`.
5. A merge to `main` is what publishes: `.github/workflows/deploy.yml` sends
   `site/` to Cloudflare Pages. The nightly `.github/workflows/sets-prices.yml`
   refreshes data, renders, tests and opens a draft PR; it never merges.

## What the gate checks

`check_series` in `scripts/price_gate.py` is pure: it takes a list of points
(`at`, `price`, optional `currency`/`unit`), the evaluation time, and the
config, and returns a sorted list of flags.

| Flag | Rule |
|---|---|
| `ZERO_OR_NEGATIVE` | A point is 0 or below. A null price is an absence and is skipped, not flagged. |
| `JUMP` | The last observation of one day differs from the last observation of the previous observed day by more than `jump_share`. Default 60 percent. |
| `STALE` | The newest point is more than `stale_hours` old. Default 48 hours. |
| `DUPLICATE` | Two numeric points fall on the same UTC calendar day. A third point that day is a second duplicate. |
| `CURRENCY` | A point's currency or unit differs from the reference: the config value, else the series' first point. |

## Config

`config/price-gate.json`:

```json
{
  "report_only": true,
  "jump_share": 0.6,
  "stale_hours": 48,
  "currency": "USD",
  "unit": "cents"
}
```

`report_only: true` is the switch. The gate runs, writes its report and exits
0 regardless of flags. With `report_only: false`, the blocking flags
(`ZERO_OR_NEGATIVE`, `CURRENCY`, `JUMP`) make it exit 1; `STALE` and
`DUPLICATE` stay warnings. The switch does not publish anything either way.

## Run

```bash
python3 scripts/price_gate.py                  # current data/sets snapshot
python3 scripts/price_gate.py --history        # working + committed snapshots
python3 scripts/price_gate.py --now 2026-11-28T12:00:00Z
```

`--history` reads the working `data/sets/*.json` first — the snapshot the
fetch step just wrote — then every committed version of it, so the newest
loaded price is compared with what it moved from. Identical points are
collapsed.

Outputs, and only outputs:

- `reports/price-gate/gate-report.json` — counts, every series, the ten worst.
- `reports/price-gate/summary.md` — one paragraph.

The report is committed as a sample. The nightly workflow runs the gate after
the price fetch with `--history`; it checks out full history for that reason.
The sample here evaluates 323 series over 6 distinct feed timestamps across
the 8 commits that touched Delta Reign. A shallow local clone would see fewer
points, which is why the workflow asks for `fetch-depth: 0`.

## Tests

`tests/test_price_gate.py` covers every flag, the threshold and 48-hour
boundaries, UTC day grouping, mixed currency/unit, null prices, input
immutability, the report-only exit behaviour, and the report step's promise
that the published page is byte-identical after a run. The jump, duplicate and
stale cases are also run against
`tests/fixtures/price_gate_delta_reign.json`, whose points are copied from the
committed Delta Reign snapshots.

```bash
python3 -m unittest discover -s tests -p "test_price_gate.py" -v
```