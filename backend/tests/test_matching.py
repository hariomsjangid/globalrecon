from datetime import date
from decimal import Decimal
from app.models import CanonicalTransaction
from app.reconciliation import _is_candidate


def txn(ref: str, amount: str = "100.00", currency: str = "USD"):
    return CanonicalTransaction(
        tenant_id="t", source_system_id=1, source_transaction_id=ref,
        business_date=date(2026, 10, 6), amount=Decimal(amount), currency=currency,
        reference_id=ref,
    )


def test_exact_candidate():
    ok, match_type = _is_candidate(txn("INV-1"), txn("INV-1"), {
        "exact_reference": True, "amount_tolerance": 0, "date_tolerance_days": 0
    })
    assert ok is True
    assert match_type == "EXACT_REFERENCE_AMOUNT_CURRENCY"


def test_currency_mismatch_rejected():
    ok, _ = _is_candidate(txn("INV-1", currency="USD"), txn("INV-1", currency="EUR"), {})
    assert ok is False
