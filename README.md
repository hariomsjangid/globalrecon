# GlobalRecon — Multi-tenant Reconciliation-as-a-Service

A runnable enterprise reference implementation for a global fintech reconciliation platform. It supports multi-tenant / multi-country / multi-market configuration, source onboarding, canonical transaction ingestion, rule-driven reconciliation, exception workflows, audit events, an AI-assistance seam, and a React UI.

> This repository is a production-oriented reference implementation, not a drop-in replacement for enterprise security, data-residency, and operational controls. The boundaries are deliberately designed so Spark/Flink, enterprise IAM, secrets management, and managed AI can be swapped in without changing the domain model.

## What is included

- **FastAPI control plane + data APIs**
- **PostgreSQL** in Docker; SQLite fallback for local Python execution
- **React + TypeScript + Vite UI**
- **Multi-tenant domain model**: tenant, country, market, legal entity metadata
- **Source registry** and CSV ingestion into a **canonical transaction model**
- **Versioned reconciliation definitions**
- Deterministic matching: exact reference, amount/currency, date tolerance
- Extension point for 1:N / N:1 / distributed matching
- **Exception lifecycle** and resolution APIs
- **Audit trail**
- AI-assistance interface with a safe deterministic default implementation
- **dbt project skeleton** for staging/canonical/control marts
- **PySpark job** for distributed exact matching
- Docker Compose + Kubernetes examples
- Backend tests and sample data

## Architecture

```text
                            GLOBAL CONTROL PLANE
        ┌──────────────────────────────────────────────────┐
        │ React UI → FastAPI → Postgres                    │
        │ Tenants / Sources / Recon Definitions / RBAC*    │
        │ Scheduling* / Rules / Exceptions / Audit         │
        └───────────────────────┬──────────────────────────┘
                                │
                                ▼
                        RECON DATA PLANE
      ERP / Bank / PSP / Files / Kafka / Warehouse / APIs
                                │
                       Connector / Ingestion
                                │
                     Immutable raw data* + DQ
                                │
                          dbt canonicalization
                                │
                    CanonicalTransaction schema
                                │
              ┌─────────────────┴─────────────────┐
              │                                   │
        Local/SQL matcher                 Spark/Flink matcher*
              │                                   │
              └─────────────────┬─────────────────┘
                                ▼
                         Match / Exception
                                │
                     AI-assisted investigation
                                │
                          Human approval
                                │
                           Audit trail
```

`*` Extension/integration points are represented in this repo.

## Quick start with Docker

```bash
cp .env.example .env
docker compose up --build
```

Open:

- UI: http://localhost:5173
- API docs: http://localhost:8000/docs
- Health: http://localhost:8000/api/v1/health

Then seed demo data:

```bash
docker compose exec backend python -m app.seed
```

## Quick start without Docker

Backend:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export DATABASE_URL=sqlite:///./globalrecon.db
uvicorn app.main:app --reload
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Seed:

```bash
cd backend
python -m app.seed
```

## Demo flow

1. Seed creates tenant `walmart-us`, two sources (`SAP_GL`, `BANK_US`) and a reconciliation definition.
2. Demo SAP and bank CSVs are ingested into the canonical schema.
3. A reconciliation run matches exact references/amount/currency and applies a date tolerance.
4. Unmatched transactions become exceptions.
5. UI shows dashboard metrics, runs, and exceptions.

## Key API examples

```bash
curl http://localhost:8000/api/v1/dashboard/summary \
  -H 'X-Tenant-ID: walmart-us'

curl http://localhost:8000/api/v1/recon-definitions \
  -H 'X-Tenant-ID: walmart-us'

curl -X POST http://localhost:8000/api/v1/recon-runs/1/execute \
  -H 'X-Tenant-ID: walmart-us'
```

## Enterprise extension map

| Concern | Reference implementation | Enterprise replacement |
|---|---|---|
| Auth | tenant header | OIDC + service identity + RBAC/ABAC |
| Secrets | env vars | Vault / Secret Manager |
| Ingestion | CSV upload | Kafka, Pub/Sub, CDC, SFTP, APIs |
| Matching | Python/SQL | Spark/Flink distributed engine |
| Scheduling | API/manual | Airflow / managed scheduler |
| DQ | validation in API + dbt skeleton | dbt tests / Soda / Great Expectations |
| AI | deterministic assistant interface | governed managed LLM + tool calling |
| Audit | DB append-only pattern | WORM/immutable store + SIEM |
| Regionality | tenant metadata | per-region data planes |

## Design principles

1. **Control plane and data plane are separated.**
2. **Canonical model is not the source of truth**; raw source lineage is preserved.
3. **Deterministic reconciliation owns financial correctness.** AI explains and investigates.
4. **Everything is tenant-scoped.**
5. **Rules and schemas are versioned.**
6. **Runs are idempotent** by `(tenant, definition, business_date, run_key)`.
7. **Exceptions are first-class workflow objects.**
8. **Audit events are append-only at the application boundary.**

## Repository layout

```text
backend/        FastAPI application and domain services
frontend/       React UI
dbt/            canonical/control dbt project
spark/          distributed matching reference job
sample_data/    demo source files
infra/          Kubernetes examples
docs/           architecture and extension notes
```
