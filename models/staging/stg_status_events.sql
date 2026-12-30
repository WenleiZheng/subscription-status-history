-- One row per event: the source delivers some of them twice.
select
    event_id,
    organization_id,
    status,
    occurred_at,
    received_at
from {{ ref('raw_status_events') }}
where occurred_at < cast('{{ var("as_of_date") }}' as date) + interval 1 day
qualify row_number() over (partition by event_id order by received_at) = 1
