select organization_id
from {{ ref('status_history') }}
group by organization_id
having count(*) filter (where is_current) <> 1
