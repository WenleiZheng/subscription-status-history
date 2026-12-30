-- The first query most people write: inner joins, account grain.
select h.organization_id, h.status, a.balance_eur
from {{ ref('status_history') }} as h
join {{ ref('raw_accounts') }} as a using (organization_id)
join {{ ref('raw_organizations') }} as o using (organization_id)
where h.is_current and not o.is_internal
