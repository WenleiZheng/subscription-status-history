{{ config(severity='warn') }}
select organization_id, naf_code from {{ ref('organization_status') }} where sector = 'Unmapped'
