"""Executable migration example: record a bounce and notify the audit inbox."""

from __future__ import annotations

import argparse
import json

from infrai_client import InfraiClient
from payment_events import PaymentEvent, decide_bounce


def handle_event(event: PaymentEvent, audit_to: str, client: InfraiClient) -> dict[str, str | bool]:
    decision = decide_bounce(event)
    if decision.suppress_email:
        if not client.check_suppression(event.customer_email):
            client.add_suppression(event.customer_email, f"bounce-{event.payment_id}")
        client.send_audit_notice(
            audit_to,
            decision.audit_subject,
            f"Hard bounce for {event.customer_email}; payment {event.payment_id} is queued for review.",
            f"audit-{event.payment_id}",
        )
    return {"payment_id": event.payment_id, "risk_action": decision.risk_action, "suppressed": decision.suppress_email}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--payment-id", required=True)
    parser.add_argument("--customer-email", required=True)
    parser.add_argument("--amount-cents", type=int, required=True)
    parser.add_argument("--audit-to", required=True)
    args = parser.parse_args()
    event = PaymentEvent(args.payment_id, args.customer_email, "hard_bounce", args.amount_cents)
    print(json.dumps(handle_event(event, args.audit_to, InfraiClient.from_environment())))


if __name__ == "__main__":
    main()
