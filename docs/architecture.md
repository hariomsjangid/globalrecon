# Architecture notes

## Multi-tenancy
Every domain entity is tenant-scoped. In a global deployment, the control plane may remain global while transaction data is deployed in regional data planes. Tenant metadata includes country/market/region so policy can route workloads to the correct plane.

## Canonical transaction model
The canonical model standardizes fields needed by reconciliation. It is deliberately not treated as the authoritative source. `raw_payload`, source identifiers, and schema version preserve lineage to the original record.

## Matching strategy
The included engine performs one-to-one deterministic matching. Scale-out design:

1. Partition by tenant, business date, currency, and optionally account.
2. Execute exact/high-selectivity matches first.
3. Remove matched records from subsequent stages.
4. Generate bounded candidate windows for tolerance/fuzzy matching.
5. Use Spark/Flink for 1:N and N:1 search with business-specific caps.
6. Send only unresolved cases to AI-assisted investigation.

## AI boundary
AI returns evidence, classification, explanation, and candidate ranking. It does not mutate financial state without a policy-controlled deterministic action or approval workflow.

## Regional deployment
Recommended enterprise topology:

```text
Global control plane
  ├── US data plane
  ├── EU data plane
  └── India data plane
```

Configuration, software, rules, and metadata can be promoted globally; transaction data stays in-region where required.
