select a.organization_id, a.valid_from
from {{ ref('status_history') }} as a
join {{ ref('status_history') }} as b
    on a.organization_id = b.organization_id
    and a.valid_from < b.valid_from
    and (a.valid_to is null or a.valid_to > b.valid_from)
