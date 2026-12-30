-- One row per period an organisation spent in one status.
with latest_per_instant as (
    -- two events with the same business time: the one received last is the correction
    select *
    from {{ ref('stg_status_events') }}
    qualify row_number() over (
        partition by organization_id, occurred_at order by received_at desc, event_id desc
    ) = 1
),

changes as (
    -- an event that repeats the current status does not open a new period
    select *
    from latest_per_instant
    qualify status is distinct from lag(status) over (partition by organization_id order by occurred_at)
)

select
    organization_id,
    status,
    occurred_at as valid_from,
    lead(occurred_at) over (partition by organization_id order by occurred_at) as valid_to,
    lead(occurred_at) over (partition by organization_id order by occurred_at) is null as is_current
from changes
