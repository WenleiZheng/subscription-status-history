select
    sector,
    status,
    count(*) as organizations,
    sum(balance_eur) as balance_eur,
    count(*) filter (where disagrees_with_billing) as disagreeing_with_billing
from {{ ref('organization_status') }}
group by sector, status
