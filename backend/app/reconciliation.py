from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy.orm import Session
from fastapi import HTTPException
from .models import ReconDefinition, ReconRun, CanonicalTransaction, ReconMatch, ReconException
from .ai_assistant import ReconciliationAIAssistant
from .audit import append_audit


def utcnow():
    return datetime.now(timezone.utc)


def _is_candidate(left: CanonicalTransaction, right: CanonicalTransaction, rules: dict) -> tuple[bool, str]:
    if left.currency != right.currency:
        return False, ""

    amount_tolerance = Decimal(str(rules.get("amount_tolerance", 0)))
    if abs(Decimal(left.amount) - Decimal(right.amount)) > amount_tolerance:
        return False, ""

    date_tolerance = int(rules.get("date_tolerance_days", 0))
    if abs((left.business_date - right.business_date).days) > date_tolerance:
        return False, ""

    exact_reference = bool(rules.get("exact_reference", True))
    if exact_reference:
        if not left.reference_id or not right.reference_id:
            return False, ""
        if left.reference_id.strip().upper() != right.reference_id.strip().upper():
            return False, ""
        return True, "EXACT_REFERENCE_AMOUNT_CURRENCY"

    return True, "AMOUNT_CURRENCY_DATE_TOLERANCE"


def execute_reconciliation(db: Session, tenant_id: str, run_id: int) -> ReconRun:
    run = db.query(ReconRun).filter(ReconRun.id == run_id, ReconRun.tenant_id == tenant_id).first()
    if not run:
        raise HTTPException(404, "Run not found")
    definition = db.query(ReconDefinition).filter(ReconDefinition.id == run.recon_definition_id, ReconDefinition.tenant_id == tenant_id).first()
    if not definition:
        raise HTTPException(404, "Reconciliation definition not found")

    # Re-execution is safe: reset derived results for this run.
    db.query(ReconMatch).filter(ReconMatch.recon_run_id == run.id).delete(synchronize_session=False)
    db.query(ReconException).filter(ReconException.recon_run_id == run.id).delete(synchronize_session=False)

    run.status = "RUNNING"
    run.started_at = utcnow()
    db.flush()

    left_rows = db.query(CanonicalTransaction).filter(
        CanonicalTransaction.tenant_id == tenant_id,
        CanonicalTransaction.source_system_id == definition.left_source_id,
        CanonicalTransaction.business_date == run.business_date,
    ).all()
    right_rows = db.query(CanonicalTransaction).filter(
        CanonicalTransaction.tenant_id == tenant_id,
        CanonicalTransaction.source_system_id == definition.right_source_id,
        CanonicalTransaction.business_date == run.business_date,
    ).all()

    right_unused = {r.id: r for r in right_rows}
    matched_left: set[int] = set()
    matched_right: set[int] = set()

    # Reference implementation. For very large volumes replace candidate generation with SQL/Spark/Flink partitions.
    for left in left_rows:
        candidate = None
        match_type = ""
        for right in right_unused.values():
            ok, mt = _is_candidate(left, right, definition.rules_json or {})
            if ok:
                candidate = right
                match_type = mt
                break
        if candidate:
            db.add(ReconMatch(
                tenant_id=tenant_id,
                recon_run_id=run.id,
                left_transaction_id=left.id,
                right_transaction_id=candidate.id,
                match_type=match_type,
                confidence=Decimal("1.0"),
                rationale="Deterministic configured rule match",
            ))
            matched_left.add(left.id)
            matched_right.add(candidate.id)
            right_unused.pop(candidate.id, None)

    ai = ReconciliationAIAssistant()
    for side, rows, matched in (("LEFT", left_rows, matched_left), ("RIGHT", right_rows, matched_right)):
        for txn in rows:
            if txn.id in matched:
                continue
            explanation = ai.explain_unmatched(txn)
            severity = "HIGH" if explanation.reason_code == "HIGH_VALUE_UNMATCHED" else "MEDIUM"
            db.add(ReconException(
                tenant_id=tenant_id,
                recon_run_id=run.id,
                side=side,
                transaction_id=txn.id,
                reason_code=explanation.reason_code,
                severity=severity,
                ai_explanation=explanation.explanation,
            ))

    run.matched_count = len(matched_left)
    run.exception_count = (len(left_rows) - len(matched_left)) + (len(right_rows) - len(matched_right))
    run.status = "COMPLETED"
    run.completed_at = utcnow()
    append_audit(db, tenant_id, "recon_run", str(run.id), "RECON_COMPLETED", {
        "matched": run.matched_count,
        "exceptions": run.exception_count,
    })
    db.commit()
    db.refresh(run)
    return run
