{{ config(unique_key='canonical_key', incremental_strategy='delete+insert') }}
select
  tenant_id || ':' || source_system_id || ':' || source_transaction_id as canonical_key,
  *
from {{ ref('stg_canonical_transactions') }}
{% if is_incremental() %}
where ingested_at >= (select coalesce(max(ingested_at), '1900-01-01') from {{ this }})
{% endif %}
