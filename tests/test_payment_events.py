from payment_events import PaymentEvent, decide_bounce


def test_hard_bounce_suppresses_and_marks_payment_for_review() -> None:
    event = PaymentEvent("pay-42", "customer@example.com", "hard_bounce", 1299)

    decision = decide_bounce(event)

    assert decision.suppress_email is True
    assert decision.risk_action == "review_payment"
    assert decision.audit_subject == "Payment pay-42: delivery risk recorded"
