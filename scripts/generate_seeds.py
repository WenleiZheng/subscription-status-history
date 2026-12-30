"""Write the synthetic source data. Same seed, same files."""

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

SEEDS = Path(__file__).resolve().parent.parent / "seeds"
STATUSES = ("trial", "active", "past_due", "paused", "cancelled")
# A few codes of the public French activity classification (NAF rev. 2, INSEE), with a sector of our own.
NAF = [
    ("62.01Z", "Computer programming", "Tech"),
    ("70.22Z", "Business and management consulting", "Services"),
    ("56.10A", "Traditional restaurants", "Food and hospitality"),
    ("47.11D", "Supermarkets", "Retail"),
    ("41.20A", "Construction of individual houses", "Construction"),
    ("68.20B", "Letting of land and other property", "Real estate"),
    ("49.32Z", "Taxi transport", "Transport"),
    ("96.02A", "Hairdressing", "Services"),
]
UNMAPPED_NAF = "99.99X"  # deliberately absent from the mapping


def write(name, header, rows):
    with open(SEEDS / name, "w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def main(count=800, seed=5):
    rng = random.Random(seed)
    organizations, accounts, events, billing = [], [], [], []
    start = datetime(2025, 1, 1)
    for org in range(1, count + 1):
        naf = UNMAPPED_NAF if rng.random() < 0.02 else rng.choice(NAF)[0]
        organizations.append((org, naf, str(rng.random() < 0.03).lower()))

        for _ in range(rng.choices([0, 1, 2, 3], weights=[5, 70, 18, 7])[0]):
            accounts.append((len(accounts) + 1, org, f"{rng.uniform(0, 20000):.2f}"))

        status = None
        if rng.random() > 0.12:  # the others never reached the event stream
            at = start + timedelta(days=rng.randrange(500), seconds=rng.randrange(86400))
            for _ in range(rng.randint(1, 5)):
                if at >= datetime(2026, 6, 30):  # nothing after the reporting date
                    break
                status = rng.choice(STATUSES)
                received = at + timedelta(seconds=rng.randrange(1, 600))
                events.append([len(events) + 1, org, status, at, received])
                if rng.random() < 0.05:  # a correction with the same business time, received later
                    status = rng.choice(STATUSES)
                    events.append([len(events) + 1, org, status, at, received + timedelta(hours=1)])
                at += timedelta(days=rng.randrange(1, 90))

        # The billing system knows most organisations, and does not always agree with the events.
        if rng.random() > 0.08:
            current = status or rng.choice(STATUSES)
            if rng.random() < 0.03:
                current = rng.choice([s for s in STATUSES if s != current])
            billing.append((org, current))

    deliveries = events + [e for e in events if rng.random() < 0.04]  # delivered twice
    rng.shuffle(deliveries)

    write("naf_sectors.csv", ["naf_code", "naf_label", "sector"], NAF)
    write("raw_organizations.csv", ["organization_id", "naf_code", "is_internal"], organizations)
    write("raw_accounts.csv", ["account_id", "organization_id", "balance_eur"], accounts)
    write("raw_status_events.csv", ["event_id", "organization_id", "status", "occurred_at", "received_at"], deliveries)
    write("raw_billing_snapshot.csv", ["organization_id", "status"], billing)


if __name__ == "__main__":
    main()
