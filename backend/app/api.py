from datetime import datetime, timezone
from fastapi import APIRouter, Depends, File, UploadFile, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session
from .db import get_db
from .tenant import tenant_id
from .models import Tenant, SourceSystem, ReconDefinition, ReconRun, ReconException, ReconMatch
from .schemas import (
    TenantCreate, TenantOut, SourceCreate, SourceOut, ReconDefinitionCreate, ReconDefinitionOut,
    ReconRunCreate, ReconRunOut, ExceptionOut, ExceptionResolve, DashboardSummary,
)
from .audit import append_audit
from .ingestion import ingest_csv
from .reconciliation import execute_reconciliation

router = APIRouter(prefix="/api/v1")


@router.get("/health")
def health():
    return {"status": "ok", "service": "globalrecon"}


@router.post("/tenants", response_model=TenantOut)
def create_tenant(payload: TenantCreate, db: Session = Depends(get_db)):
    if db.get(Tenant, payload.id):
        raise HTTPException(409, "Tenant already exists")
    row = Tenant(**payload.model_dump())
    db.add(row)
    db.commit(); db.refresh(row)
    return row


@router.get("/tenants", response_model=list[TenantOut])
def list_tenants(db: Session = Depends(get_db)):
    return db.query(Tenant).order_by(Tenant.id).all()


@router.post("/sources", response_model=SourceOut)
def create_source(payload: SourceCreate, tid: str = Depends(tenant_id), db: Session = Depends(get_db)):
    if not db.get(Tenant, tid):
        raise HTTPException(404, "Tenant not found")
    row = SourceSystem(tenant_id=tid, **payload.model_dump())
    db.add(row); append_audit(db, tid, "source", payload.code, "SOURCE_CREATED", payload.model_dump())
    db.commit(); db.refresh(row)
    return row


@router.get("/sources", response_model=list[SourceOut])
def list_sources(tid: str = Depends(tenant_id), db: Session = Depends(get_db)):
    return db.query(SourceSystem).filter(SourceSystem.tenant_id == tid).order_by(SourceSystem.id).all()


@router.post("/sources/{source_id}/ingest-csv")
async def upload_csv(source_id: int, file: UploadFile = File(...), tid: str = Depends(tenant_id), db: Session = Depends(get_db)):
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(422, "Only CSV is supported by the reference connector")
    return ingest_csv(db, tid, source_id, await file.read())


@router.post("/recon-definitions", response_model=ReconDefinitionOut)
def create_definition(payload: ReconDefinitionCreate, tid: str = Depends(tenant_id), db: Session = Depends(get_db)):
    for sid in (payload.left_source_id, payload.right_source_id):
        if not db.query(SourceSystem).filter(SourceSystem.id == sid, SourceSystem.tenant_id == tid).first():
            raise HTTPException(422, f"Source {sid} is not part of tenant")
    row = ReconDefinition(tenant_id=tid, **payload.model_dump())
    db.add(row); db.flush()
    append_audit(db, tid, "recon_definition", str(row.id), "RECON_DEFINITION_CREATED", payload.model_dump())
    db.commit(); db.refresh(row)
    return row


@router.get("/recon-definitions", response_model=list[ReconDefinitionOut])
def list_definitions(tid: str = Depends(tenant_id), db: Session = Depends(get_db)):
    return db.query(ReconDefinition).filter(ReconDefinition.tenant_id == tid).order_by(ReconDefinition.id.desc()).all()


@router.post("/recon-runs", response_model=ReconRunOut)
def create_run(payload: ReconRunCreate, tid: str = Depends(tenant_id), db: Session = Depends(get_db)):
    definition = db.query(ReconDefinition).filter(ReconDefinition.id == payload.recon_definition_id, ReconDefinition.tenant_id == tid).first()
    if not definition:
        raise HTTPException(404, "Reconciliation definition not found")
    existing = db.query(ReconRun).filter(
        ReconRun.tenant_id == tid,
        ReconRun.recon_definition_id == payload.recon_definition_id,
        ReconRun.business_date == payload.business_date,
        ReconRun.run_key == payload.run_key,
    ).first()
    if existing:
        return existing
    row = ReconRun(tenant_id=tid, **payload.model_dump())
    db.add(row); db.flush()
    append_audit(db, tid, "recon_run", str(row.id), "RECON_RUN_CREATED", payload.model_dump(mode="json"))
    db.commit(); db.refresh(row)
    return row


@router.get("/recon-runs", response_model=list[ReconRunOut])
def list_runs(tid: str = Depends(tenant_id), db: Session = Depends(get_db)):
    return db.query(ReconRun).filter(ReconRun.tenant_id == tid).order_by(ReconRun.id.desc()).limit(200).all()


@router.post("/recon-runs/{run_id}/execute", response_model=ReconRunOut)
def execute_run(run_id: int, tid: str = Depends(tenant_id), db: Session = Depends(get_db)):
    return execute_reconciliation(db, tid, run_id)


@router.get("/exceptions", response_model=list[ExceptionOut])
def list_exceptions(status: str | None = None, tid: str = Depends(tenant_id), db: Session = Depends(get_db)):
    q = db.query(ReconException).filter(ReconException.tenant_id == tid)
    if status:
        q = q.filter(ReconException.status == status)
    return q.order_by(ReconException.id.desc()).limit(500).all()


@router.post("/exceptions/{exception_id}/resolve", response_model=ExceptionOut)
def resolve_exception(exception_id: int, payload: ExceptionResolve, tid: str = Depends(tenant_id), db: Session = Depends(get_db)):
    row = db.query(ReconException).filter(ReconException.id == exception_id, ReconException.tenant_id == tid).first()
    if not row:
        raise HTTPException(404, "Exception not found")
    row.status = payload.status
    row.resolution_note = payload.resolution_note
    row.resolved_at = datetime.now(timezone.utc)
    append_audit(db, tid, "recon_exception", str(row.id), "EXCEPTION_RESOLVED", payload.model_dump())
    db.commit(); db.refresh(row)
    return row


@router.get("/dashboard/summary", response_model=DashboardSummary)
def dashboard(tid: str = Depends(tenant_id), db: Session = Depends(get_db)):
    runs = db.query(func.count(ReconRun.id)).filter(ReconRun.tenant_id == tid).scalar() or 0
    matched = db.query(func.count(ReconMatch.id)).filter(ReconMatch.tenant_id == tid).scalar() or 0
    exceptions = db.query(func.count(ReconException.id)).filter(ReconException.tenant_id == tid).scalar() or 0
    open_exceptions = db.query(func.count(ReconException.id)).filter(ReconException.tenant_id == tid, ReconException.status == "OPEN").scalar() or 0
    denominator = matched + exceptions
    match_rate = round((matched / denominator * 100), 2) if denominator else 0.0
    return DashboardSummary(runs=runs, matched=matched, exceptions=exceptions, open_exceptions=open_exceptions, match_rate=match_rate)
