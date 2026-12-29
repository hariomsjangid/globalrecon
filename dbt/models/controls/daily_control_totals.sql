select
  tenant_id,
  source_system_id,
  business_date,
  currency,
  count(*) as transaction_count,
  sum(amount) as total_amount
from {{ ref('canonical_transaction_v1') }}
group by 1,2,3,4
