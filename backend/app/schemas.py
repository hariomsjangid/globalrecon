from datetime import date, datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class TenantCreate(BaseModel):
    id: str
    name: str
    country_code: str | None = None
    market_code: str | None = None
    region: str | None = None


class TenantOut(ORMModel):
    id: str
    name: str
    country_code: str | None
    market_code: str | None
    region: str | None


class SourceCreate(BaseModel):
    code: str
    name: str
    source_type: str = "FILE"
    country_code: str | None = None
    market_code: str | None = None
    config_json: dict = Field(default_factory=dict)


class SourceOut(ORMModel):
    id: int
    tenant_id: str
    code: str
    name: str
    source_type: str
    country_code: str | None
    market_code: str | None


class ReconDefinitionCreate(BaseModel):
    name: str
    left_source_id: int
    right_source_id: int
    rules_json: dict = Field(default_factory=lambda: {
        "exact_reference": True,
        "amount_tolerance": 0.0,
        "date_tolerance_days": 0,
    })


class ReconDefinitionOut(ORMModel):
    id: int
    tenant_id: str
    name: str
    version: int
    left_source_id: int
    right_source_id: int
    rules_json: dict
    enabled: bool


class CanonicalTransactionOut(ORMModel):
    id: int
    source_system_id: int
    source_transaction_id: str
    business_date: date
    amount: Decimal
    currency: str
    reference_id: str | None
    counterparty: str | None


class ReconRunCreate(BaseModel):
    recon_definition_id: int
    business_date: date
    run_key: str = "default"


class ReconRunOut(ORMModel):
    id: int
    tenant_id: str
    recon_definition_id: int
    business_date: date
    run_key: str
    status: str
    matched_count: int
    exception_count: int
    started_at: datetime | None
    completed_at: datetime | None


class ExceptionOut(ORMModel):
    id: int
    recon_run_id: int
    side: str
    transaction_id: int
    reason_code: str
    severity: str
    status: str
    ai_explanation: str | None
    resolution_note: str | None


class ExceptionResolve(BaseModel):
    status: str = "RESOLVED"
    resolution_note: str


class DashboardSummary(BaseModel):
    runs: int
    matched: int
    exceptions: int
    open_exceptions: int
    match_rate: float
