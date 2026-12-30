{{ config(severity='warn') }}
select organization_id from {{ ref('organization_status') }} where status_source = 'unresolved'
