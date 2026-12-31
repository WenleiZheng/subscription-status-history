# subscription-status-history

Turn a messy stream of account status events into a history, and report every customer exactly once, including
the ones the stream has never heard of. A dbt project on DuckDB. All data here is synthetic.

![Customers reported by naive inner joins and by organization_status, with the missing ones split by cause](docs/population.png)

## In 30 seconds

| | |
|---|---|
| **Problem** | A status report built from an event stream can lose or repeat customers without any error. |
| **Approach** | dbt models that build a status history and drive the report from the customer list, not the events. |
| **Finding** | Naive inner joins lose 119 of 784 customers, while the model reports each one exactly once. |
| **Limit** | The data and its faults are synthetic, and everything is rebuilt on each run. |

## Result

Join the current status to the accounts with inner joins and you get (`python scripts/compare.py`):

| | rows | organisations | balance (EUR) |
|---|---|---|---|
| naive query | 895 | 665 | 8,733,303.90 |
| `organization_status` | 784 | 784 | 9,759,304.15 |

The naive query returns one row per account instead of one per organisation, and silently drops 119 of 784
customers: 81 that have an account but never appear in the event stream, holding EUR 1,026,000.25 (the whole balance gap), and 38
with no account. Nothing errors.

## How it works

```mermaid
flowchart LR
    E[raw_status_events] --> S[stg_status_events] --> H[status_history] --> M[organization_status]
    O[raw_organizations] --> M
    B[raw_billing_snapshot] --> M
    A[raw_accounts<br>summed per organisation] --> M
    N[naf_sectors] --> M
    M --> R[status_by_sector]
```

## Design decisions

- **Events delivered twice** are kept once.
- **Two events with the same business time:** the one received last wins, as a correction.
- **A repeated status** does not open a new period.
- **Grain is fixed before the join:** balances are summed per organisation first, so the join cannot fan out.
- **The customer list drives the query, not the event stream.** Without events, the status comes from the billing
  snapshot; without either, it is `unknown`. `status_source` says which: 698 from events, 84 from billing, 2
  unresolved.
- **The two sources are compared**, not just merged: `disagrees_with_billing` flags 17 organisations.
- **Money is `decimal`**, so the reconciliation test compares totals exactly, with no tolerance.
- **Sectors** come from public NAF codes (INSEE). The grouping into sectors is my own.

## Tests

- One row per organisation, no overlapping periods, one current period each, every customer reported, and mart
  balances equal to the source.
- Source keys are unique, and no account, event or billing row points to an unknown organisation (each would be
  dropped without a trace).
- The internal-organisation flag and the event status are never null: a null flag would drop a customer from the
  report unnoticed, and accepted-values tests skip nulls.
- Unit tests cover out-of-order, corrected and repeated events, and the fallback from events to billing to
  `unknown`.
- Unmapped activity codes (15 organisations) and unresolved statuses (2) warn instead of failing, so `dbt build`
  ends with two warnings.

## Run it

```bash
python3.13 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
dbt build --profiles-dir .
dbt compile --profiles-dir . && python scripts/compare.py
```

`python scripts/generate_seeds.py` regenerates the data, and CI checks that it matches.

## Limits

- Seeds stand in for ingestion; everything is rebuilt each run. Incremental loading would need a lookback window
  for late events, which is not built.
- History is by business time only: a correction rewrites it, so it does not show what was known on a given past
  day.
- The billing snapshot has no date, so a disagreement can also mean the two sources were read at different times.
- The faults in the data were planted by the author of the models, at rates chosen by the author.
