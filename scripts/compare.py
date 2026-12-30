"""Print what the naive query gets wrong. Run after `dbt build` and `dbt compile`."""

from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
naive = (ROOT / "target/compiled/subscriptions/analyses/naive_population.sql").read_text()

with duckdb.connect(str(ROOT / "subscriptions.duckdb"), read_only=True) as db:
    rows, organizations, balance = db.sql(f"select count(*), count(distinct organization_id), sum(balance_eur) from ({naive})").fetchall()[0]
    expected, expected_balance = db.sql("select count(*), sum(balance_eur) from organization_status").fetchall()[0]
    sources = db.sql("select status_source, count(*) from organization_status group by 1 order by 2 desc").fetchall()
    disagreeing = db.sql("select count(*) from organization_status where disagrees_with_billing").fetchall()[0][0]

print(f"naive query:  {rows} rows for {organizations} organisations, balance {balance:,.2f}")
print(f"mart:         {expected} rows for {expected} organisations, balance {expected_balance:,.2f}")
print(f"missing from the naive query: {expected - organizations} organisations")
print("status source: " + ", ".join(f"{name} {n}" for name, n in sources))
print(f"events and billing disagree: {disagreeing}")
