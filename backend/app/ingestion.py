import csv
import io
from datetime import datetime
from decimal import Decimal, InvalidOperation
from sqlalchemy.orm import Session
from fastapi import HTTPException
from .models import CanonicalTransaction, SourceSystem
from .audit import append_audit

REQUIRED_FIELDS = {"source_transaction_id", "business_date", "amount", "currency"}


def _parse_date(value: str):
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except ValueError as exc:
        raise HTTPException(422, f"Invalid date '{value}', expected YYYY-MM-DD") from exc


def ingest_csv(db: Session, tenant_id: str, source_id: int, data: bytes) -> dict:
    source = db.query(SourceSystem).filter(SourceSystem.id == source_id, SourceSystem.tenant_id == tenant_id).first()
    if not source:
        raise HTTPException(404, "Source not found")

    text = data.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames or not REQUIRED_FIELDS.issubset(reader.fieldnames):
        raise HTTPException(422, f"CSV must contain {sorted(REQUIRED_FIELDS)}")

    inserted = 0
    duplicates = 0
    for row in reader:
        source_txn_id = row["source_transaction_id"].strip()
        exists = db.query(CanonicalTransaction.id).filter(
            CanonicalTransaction.tenant_id == tenant_id,
            CanonicalTransaction.source_system_id == source_id,
            CanonicalTransaction.source_transaction_id == source_txn_id,
        ).first()
        if exists:
            duplicates += 1
            continue
        try:
            amount = Decimal(row["amount"].strip())
        except InvalidOperation as exc:
            raise HTTPException(422, f"Invalid amount '{row['amount']}'") from exc

        db.add(CanonicalTransaction(
            tenant_id=tenant_id,
            source_system_id=source_id,
            source_transaction_id=source_txn_id,
            business_date=_parse_date(row["business_date"]),
            posting_date=_parse_date(row["posting_date"]) if row.get("posting_date") else None,
            amount=amount,
            currency=row["currency"].strip().upper(),
            direction=(row.get("direction") or "").strip().upper() or None,
            reference_id=(row.get("reference_id") or "").strip() or None,
            account_id=(row.get("account_id") or "").strip() or None,
            counterparty=(row.get("counterparty") or "").strip() or None,
            transaction_type=(row.get("transaction_type") or "").strip() or None,
            raw_payload=row,
        ))
        inserted += 1

    append_audit(db, tenant_id, "source", str(source_id), "CSV_INGESTED", {"inserted": inserted, "duplicates": duplicates})
    db.commit()
    return {"inserted": inserted, "duplicates": duplicates}
