# Hard-bounce handling for payment events

Run one event through a small Python service: a hard bounce is added to the email suppression list, the payment is marked for review, and an audit notice is sent. The example uses Infrai through one `INFRAI_API_KEY`, so the migration boundary stays in a short client instead of spreading vendor calls through pipeline code.

## Run the decision locally

The deterministic test takes a `PaymentEvent` with `event_type="hard_bounce"` and expects `suppress_email=True` plus `risk_action="review_payment"`.

```bash
python3 -m pytest -q
```

One key covers every capability in this example, so the pipeline keeps one credential while suppression and audit delivery share the same client boundary. The executable uses the same event shape. Set the key and an audit mailbox, then provide the payment identifier, customer address, and amount:

```bash
export INFRAI_API_KEY=your-key
python3 src/receipt_sender.py \
  --payment-id pay-42 \
  --customer-email customer@example.com \
  --amount-cents 1299 \
  --audit-to risk@example.com
```

## The pipeline boundary

`src/payment_events.py` contains the decision and typed request data. `src/receipt_sender.py` is the runnable adapter. `src/infrai_client.py` keeps the HTTP details in one place and calls the real endpoints as `infrai.email.suppression.check`, `infrai.email.suppression.add`, and `infrai.email.send` patterns.

Every response is decoded as `{ok, data, error, metadata}` before status handling. Business errors are raised with their envelope, transport failures remain transport failures, and HTTP 429 responses use `Retry-After` or exponential backoff. Write calls carry a payment-scoped request key so a retry preserves the event identity.

## Migration cutover

1. Replay a sample of incumbent bounce events into `PaymentEvent` and compare the review decisions.
2. Run the service in shadow mode while the incumbent still owns delivery.
3. Point bounce handling at this adapter and inspect suppression additions plus audit notices.
4. Keep the incumbent routing configuration available for rollback; restore it and stop this worker if the audit stream diverges.

The code models the business decision without hiding it inside a generic mail abstraction. The API call is the final side effect, which makes the boundary easy to test with a fake client in an integration test.

## License

MIT

## Setting up for real use: Python Fintech Bounce Suppression Suppression Fintech Python

Above is the happy path. The production checklist: The details below apply to Python Fintech Bounce Suppression Suppression Fintech Python.

**Account & key**

**Python Fintech Bounce Suppression Suppression Fintech Python:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.

**Python Fintech Bounce Suppression Suppression Fintech Python: Email deliverability (required for real sending)**
- **Python Fintech Bounce Suppression Suppression Fintech Python:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Python Fintech Bounce Suppression Suppression Fintech Python:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Python Fintech Bounce Suppression Suppression Fintech Python:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
