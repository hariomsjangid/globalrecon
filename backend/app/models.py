from __future__ import annotations
from datetime import date, datetime, timezone
from decimal import Decimal
from sqlalchemy import String, Integer, Date, DateTime, Numeric, Text, ForeignKey, UniqueConstraint, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .db import Base


def utcnow():
    return datetime.now(timezone.utc)


class Tenant(Base):
    __tablename__ = "tenants"
    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    country_code: Mapped[str | None] = mapped_column(String(8), nullable=True)
    market_code: Mapped[str | None] = mapped_column(String(80), nullable=True)
    region: Mapped[str | None] = mapped_column(String(80), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class SourceSystem(Base):
    __tablename__ = "source_systems"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id"), index=True)
    code: Mapped[str] = mapped_column(String(100))
    name: Mapped[str] = mapped_column(String(200))
    source_type: Mapped[str] = mapped_column(String(60), default="FILE")
    country_code: Mapped[str | None] = mapped_column(String(8), nullable=True)
    market_code: Mapped[str | None] = mapped_column(String(80), nullable=True)
    config_json: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (UniqueConstraint("tenant_id", "code", name="uq_source_tenant_code"),)


class ReconDefinition(Base):
    __tablename__ = "recon_definitions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    version: Mapped[int] = mapped_column(Integer, default=1)
    left_source_id: Mapped[int] = mapped_column(ForeignKey("source_systems.id"))
    right_source_id: Mapped[int] = mapped_column(ForeignKey("source_systems.id"))
    rules_json: Mapped[dict] = mapped_column(JSON, default=dict)
    enabled: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    left_source = relationship("SourceSystem", foreign_keys=[left_source_id])
    right_source = relationship("SourceSystem", foreign_keys=[right_source_id])


class CanonicalTransaction(Base):
    __tablename__ = "canonical_transactions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id"), index=True)
    source_system_id: Mapped[int] = mapped_column(ForeignKey("source_systems.id"), index=True)
    source_transaction_id: Mapped[str] = mapped_column(String(200))
    business_date: Mapped[date] = mapped_column(Date, index=True)
    posting_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(20, 4))
    currency: Mapped[str] = mapped_column(String(8))
    direction: Mapped[str | None] = mapped_column(String(12), nullable=True)
    reference_id: Mapped[str | None] = mapped_column(String(200), nullable=True, index=True)
    account_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    counterparty: Mapped[str | None] = mapped_column(String(300), nullable=True)
    transaction_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    raw_payload: Mapped[dict] = mapped_column(JSON, default=dict)
    schema_version: Mapped[str] = mapped_column(String(32), default="v1")
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (
        UniqueConstraint("tenant_id", "source_system_id", "source_transaction_id", name="uq_canonical_source_txn"),
    )


class ReconRun(Base):
    __tablename__ = "recon_runs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id"), index=True)
    recon_definition_id: Mapped[int] = mapped_column(ForeignKey("recon_definitions.id"), index=True)
    business_date: Mapped[date] = mapped_column(Date, index=True)
    run_key: Mapped[str] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(40), default="CREATED")
    matched_count: Mapped[int] = mapped_column(Integer, default=0)
    exception_count: Mapped[int] = mapped_column(Integer, default=0)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    __table_args__ = (
        UniqueConstraint("tenant_id", "recon_definition_id", "business_date", "run_key", name="uq_recon_run_idempotent"),
    )


class ReconMatch(Base):
    __tablename__ = "recon_matches"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tenant_id: Mapped[str] = mapped_column(index=True)
    recon_run_id: Mapped[int] = mapped_column(ForeignKey("recon_runs.id"), index=True)
    left_transaction_id: Mapped[int] = mapped_column(ForeignKey("canonical_transactions.id"))
    right_transaction_id: Mapped[int] = mapped_column(ForeignKey("canonical_transactions.id"))
    match_type: Mapped[str] = mapped_column(String(80))
    confidence: Mapped[Decimal] = mapped_column(Numeric(5, 4), default=Decimal("1.0"))
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (UniqueConstraint("recon_run_id", "left_transaction_id", "right_transaction_id", name="uq_match_pair"),)


class ReconException(Base):
    __tablename__ = "recon_exceptions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tenant_id: Mapped[str] = mapped_column(index=True)
    recon_run_id: Mapped[int] = mapped_column(ForeignKey("recon_runs.id"), index=True)
    side: Mapped[str] = mapped_column(String(10))
    transaction_id: Mapped[int] = mapped_column(ForeignKey("canonical_transactions.id"))
    reason_code: Mapped[str] = mapped_column(String(100), default="UNMATCHED")
    severity: Mapped[str] = mapped_column(String(20), default="MEDIUM")
    status: Mapped[str] = mapped_column(String(40), default="OPEN")
    ai_explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolution_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    __table_args__ = (UniqueConstraint("recon_run_id", "side", "transaction_id", name="uq_exception_txn_side"),)


class AuditEvent(Base):
    __tablename__ = "audit_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tenant_id: Mapped[str] = mapped_column(index=True)
    entity_type: Mapped[str] = mapped_column(String(80))
    entity_id: Mapped[str] = mapped_column(String(120))
    action: Mapped[str] = mapped_column(String(120))
    actor: Mapped[str] = mapped_column(String(200), default="system")
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
