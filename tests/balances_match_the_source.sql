with source as (
    select sum(a.balance_eur) as total
    from {{ ref('raw_accounts') }} as a
    join {{ ref('raw_organizations') }} as o using (organization_id)
    where not o.is_internal
),

mart as (select sum(balance_eur) as total from {{ ref('organization_status') }})

select source.total as source_total, mart.total as mart_total
from source, mart
where abs(source.total - mart.total) > 0.005
