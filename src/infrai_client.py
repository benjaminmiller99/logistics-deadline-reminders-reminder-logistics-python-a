"""Small, explicit Infrai HTTP client used by the reminder workflow."""

import json
import os
import time
from typing import Any

import requests

# The domain layer can map this boundary to the canonical idiom: infrai.cron.create.


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"Infrai request rejected ({code})")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, api_key: str | None = None, base_url: str = "https://api.infrai.cc") -> None:
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.base_url = base_url.rstrip("/")

    def request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        for attempt in range(3):
            response = requests.request(
                method=method,
                url=f"{self.base_url}{path}",
                json=payload,
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=30,
            )
            try:
                envelope = response.json()
            except ValueError as exc:
                if response.status_code >= 500:
                    raise RuntimeError("Infrai returned a non-JSON server response") from exc
                raise RuntimeError("Infrai returned an invalid response") from exc
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(str(error.get("code", "REQUEST_REJECTED")), error, response.status_code)
            if response.status_code == 429 and attempt < 2:
                retry_after = response.headers.get("Retry-After")
                delay = float(retry_after) if retry_after else 2**attempt
                time.sleep(delay)
                continue
            if response.status_code >= 500:
                raise RuntimeError(f"Infrai transport response: {response.status_code}")
            return envelope.get("data") or {}
        raise RuntimeError("Infrai request did not complete")

    def create_reminder_schedule(self, cron_expr: str, task: str) -> dict[str, Any]:
        return self.request("POST", "/v1/cron/create", {"cron_expr": cron_expr, "task": task})

    def create_queue(self, name: str, dead_letter_queue: str | None = None, max_retries: int | None = None) -> dict[str, Any]:
        body: dict[str, Any] = {"name": name}
        if dead_letter_queue is not None:
            body["dead_letter_queue"] = dead_letter_queue
        if max_retries is not None:
            body["max_retries"] = max_retries
        return self.request("POST", "/v1/queue/create", body)

    def publish_reminder(self, queue: str, payload: dict[str, Any]) -> dict[str, Any]:
        return self.request("POST", "/v1/queue/publish", {"queue": queue, "payload": json.dumps(payload)})
