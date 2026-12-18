"""Small typed HTTP client for the Infrai email capabilities used here."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any


SUPPRESSION_ADD_CAPABILITY = "infrai.email.suppression.add"


class InfraiError(RuntimeError):
    def __init__(self, error: Any, status: int) -> None:
        super().__init__(str(error))
        self.error = error
        self.status = status


@dataclass(frozen=True)
class InfraiClient:
    api_key: str
    base_url: str = "https://api.infrai.cc"

    @classmethod
    def from_environment(cls) -> "InfraiClient":
        key = os.environ.get("INFRAI_API_KEY")
        if not key:
            raise RuntimeError("INFRAI_API_KEY is required")
        return cls(key)

    def request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
        query: dict[str, str] | None = None,
        request_id: str | None = None,
    ) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        if query:
            url = f"{url}?{urllib.parse.urlencode(query)}"
        headers = {"Authorization": f"Bearer {self.api_key}", "Accept": "application/json"}
        if payload is not None:
            headers["Content-Type"] = "application/json"
        if request_id:
            headers["Idempotency-Key"] = request_id
        body = json.dumps(payload).encode() if payload is not None else None
        for attempt in range(4):
            request = urllib.request.Request(url, data=body, headers=headers, method=method)
            try:
                with urllib.request.urlopen(request, timeout=20) as response:
                    status = response.status
                    raw = response.read().decode()
            except urllib.error.HTTPError as exc:
                status = exc.code
                raw = exc.read().decode()
                retry_after = exc.headers.get("Retry-After")
                if status == 429 and attempt < 3:
                    time.sleep(float(retry_after) if retry_after else 2**attempt)
                    continue
            except urllib.error.URLError as exc:
                raise RuntimeError(f"transport request failed: {exc.reason}") from exc
            envelope = json.loads(raw)
            if not envelope.get("ok"):
                raise InfraiError(envelope.get("error"), status)
            if status >= 500:
                raise RuntimeError(f"service request failed with HTTP {status}")
            return envelope
        raise RuntimeError("request retry budget exhausted")

    def check_suppression(self, email: str) -> bool:
        envelope = self.request("GET", f"/v1/email/suppression/check/{urllib.parse.quote(email, safe='')}")
        data = envelope.get("data") or {}
        return bool(data.get("suppressed", data.get("exists", False)))

    def add_suppression(self, email: str, request_id: str) -> dict[str, Any]:
        _ = SUPPRESSION_ADD_CAPABILITY
        return self.request("POST", "/v1/email/suppression/add", {"email": email}, request_id=request_id)

    def send_audit_notice(self, to: str, subject: str, body: str, request_id: str) -> dict[str, Any]:
        return self.request(
            "POST",
            "/v1/email/send",
            {"to": to, "subject": subject, "body": body},
            request_id=request_id,
        )
