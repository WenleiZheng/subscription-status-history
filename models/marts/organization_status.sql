-- One row per customer organisation, whether or not the event stream knows it.
with balances as (
    -- summed before the join: an organisation can hold several accounts
    select organization_id, count(*) as accounts, sum(balance_eur) as balance_eur
    from {{ ref('raw_accounts') }}
    group by organization_id
),

current_events as (
    select organization_id, status
    from {{ ref('status_history') }}
    where is_current
)

select
    o.organization_id,
    coalesce(e.status, b.status, 'unknown') as status,
    case
        when e.status is not null then 'events'
        when b.status is not null then 'billing_snapshot'
        else 'unresolved'
    end as status_source,
    coalesce(e.status <> b.status, false) as disagrees_with_billing,
    coalesce(s.sector, 'Unmapped') as sector,
    o.naf_code,
    coalesce(a.accounts, 0) as accounts,
    coalesce(a.balance_eur, 0) as balance_eur
from {{ ref('raw_organizations') }} as o
left join current_events as e using (organization_id)
left join {{ ref('raw_billing_snapshot') }} as b using (organization_id)
left join balances as a using (organization_id)
left join {{ ref('naf_sectors') }} as s using (naf_code)
where not o.is_internal
