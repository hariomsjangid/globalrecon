select
  id,
  tenant_id,
  source_system_id,
  source_transaction_id,
  business_date,
  posting_date,
  amount,
  upper(currency) as currency,
  upper(nullif(trim(reference_id), '')) as normalized_reference_id,
  account_id,
  counterparty,
  transaction_type,
  schema_version,
  ingested_at
from public.canonical_transactions
