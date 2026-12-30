# subscription-status-history

Turn a messy stream of account status events into a history, and report every customer exactly once, including
the ones the stream has never heard of. A dbt project on DuckDB. All data here is synthetic.

## What goes wrong with the obvious query

Join the current status to the accounts with inner joins and you get (`python scripts/compare.py`):

| | rows | organisations | balance (EUR) |
|---|---|---|---|
| naive query | 895 | 665 | 8,733,303.90 |
| `organization_status` | 784 | 784 | 9,759,304.15 |

It drops 119 organisations (no event, or no account) and returns one row per account, not per organisation.

## Models

```
raw_status_events -> stg_status_events -> status_history ──┐
raw_organizations ─────────────────────────────────────────┤
raw_billing_snapshot ──────────────────────────────────────┼─> organization_status -> status_by_sector
raw_accounts (summed per organisation) ────────────────────┤
naf_sectors ───────────────────────────────────────────────┘
```

## Choices

- **Events delivered twice** are kept once.
- **Two events with the same business time:** the one received last wins.
- **A repeated status** does not open a new period.
- **Grain is fixed before the join:** balances are summed per organisation first.
- **No organisation is dropped.** Without events, the status comes from the billing snapshot; without either, it
  is `unknown`. `status_source` says which: 698 from events, 84 from billing, 2 unresolved.
- **The two sources are compared**, not just merged: `disagrees_with_billing` flags 17 organisations.
- **Sectors** come from public NAF codes (INSEE). The grouping into sectors is my own.

## Tests

One row per organisation, no overlapping periods, one current period each, every customer reported, and balances
equal to the source. Unmapped activity codes and unresolved statuses warn instead of failing. A unit test covers
out-of-order, corrected and repeated events.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
dbt build --profiles-dir .
dbt compile --profiles-dir . && python scripts/compare.py
```

`python scripts/generate_seeds.py` regenerates the data, and CI checks that it matches.

## Limits

- Seeds stand in for ingestion; everything is rebuilt each run, with no incremental loading.
- History is by business time only: it does not show what was known on a given past day.
- The faults in the data were planted by the author of the models.
