"""Business decision for a payment-related hard bounce."""

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class PaymentEvent:
    payment_id: str
    customer_email: str
    event_type: Literal["hard_bounce", "delivered"]
    amount_cents: int


@dataclass(frozen=True)
class BounceDecision:
    suppress_email: bool
    risk_action: Literal["review_payment", "no_action"]
    audit_subject: str


def decide_bounce(event: PaymentEvent) -> BounceDecision:
    is_hard_bounce = event.event_type == "hard_bounce"
    return BounceDecision(
        suppress_email=is_hard_bounce,
        risk_action="review_payment" if is_hard_bounce else "no_action",
        audit_subject=f"Payment {event.payment_id}: delivery risk recorded",
    )
