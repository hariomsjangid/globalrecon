from pathlib import Path
from datetime import date
from .db import Base, engine, SessionLocal
from .models import Tenant, SourceSystem, ReconDefinition, ReconRun
from .ingestion import ingest_csv
from .reconciliation import execute_reconciliation


def main():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        tenant = db.get(Tenant, "walmart-us")
        if not tenant:
            tenant = Tenant(id="walmart-us", name="Walmart US", country_code="US", market_code="walmart.com", region="NA")
            db.add(tenant); db.commit()

        sap = db.query(SourceSystem).filter_by(tenant_id=tenant.id, code="SAP_GL").first()
        if not sap:
            sap = SourceSystem(tenant_id=tenant.id, code="SAP_GL", name="SAP General Ledger", source_type="ERP", country_code="US")
            db.add(sap)
        bank = db.query(SourceSystem).filter_by(tenant_id=tenant.id, code="BANK_US").first()
        if not bank:
            bank = SourceSystem(tenant_id=tenant.id, code="BANK_US", name="US Bank Statement", source_type="BANK", country_code="US")
            db.add(bank)
        db.commit(); db.refresh(sap); db.refresh(bank)

        definition = db.query(ReconDefinition).filter_by(tenant_id=tenant.id, name="Bank vs GL Daily").first()
        if not definition:
            definition = ReconDefinition(
                tenant_id=tenant.id,
                name="Bank vs GL Daily",
                left_source_id=sap.id,
                right_source_id=bank.id,
                rules_json={"exact_reference": True, "amount_tolerance": 0.0, "date_tolerance_days": 0},
            )
            db.add(definition); db.commit(); db.refresh(definition)

        repo = Path(__file__).resolve().parents[2]
        ingest_csv(db, tenant.id, sap.id, (repo / "sample_data" / "sap_gl.csv").read_bytes())
        ingest_csv(db, tenant.id, bank.id, (repo / "sample_data" / "bank.csv").read_bytes())

        run = db.query(ReconRun).filter_by(tenant_id=tenant.id, recon_definition_id=definition.id, business_date=date(2026,10,6), run_key="seed").first()
        if not run:
            run = ReconRun(tenant_id=tenant.id, recon_definition_id=definition.id, business_date=date(2026,10,6), run_key="seed")
            db.add(run); db.commit(); db.refresh(run)
        execute_reconciliation(db, tenant.id, run.id)
        print(f"Seed complete. tenant={tenant.id} run_id={run.id}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
