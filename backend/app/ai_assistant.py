from dataclasses import dataclass
from decimal import Decimal
from .models import CanonicalTransaction


@dataclass(frozen=True)
class AIExplanation:
    reason_code: str
    explanation: str
    confidence: float


class ReconciliationAIAssistant:
    """Provider boundary for a governed AI service.

    Production implementations can call an approved enterprise LLM using tool-calling and
    retrieved evidence. The default implementation is deterministic so the demo works with
    no external credentials and never makes a financial decision.
    """

    def explain_unmatched(self, txn: CanonicalTransaction) -> AIExplanation:
        amount = Decimal(txn.amount)
        if abs(amount) >= Decimal("100000"):
            return AIExplanation(
                "HIGH_VALUE_UNMATCHED",
                "High-value transaction has no deterministic counterpart. Escalate for evidence-based review.",
                0.95,
            )
        if not txn.reference_id:
            return AIExplanation(
                "MISSING_REFERENCE",
                "Transaction has no reference identifier; candidate matching should use amount/date/counterparty evidence.",
                0.90,
            )
        return AIExplanation(
            "UNMATCHED",
            "No candidate satisfied the configured deterministic rules. Review source timing, reference normalization, fees, or partial-payment patterns.",
            0.80,
        )
