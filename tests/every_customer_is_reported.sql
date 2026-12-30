select organization_id
from {{ ref('raw_organizations') }}
where not is_internal
    and organization_id not in (select organization_id from {{ ref('organization_status') }})
