"""Domain decision and Infrai wiring for logistics deadline reminders."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from src.infrai_client import InfraiClient


@dataclass(frozen=True)
class ShipmentEvent:
    shipment_id: str
    event: str
    occurred_at: datetime


@dataclass(frozen=True)
class ProofOfDelivery:
    shipment_id: str
    filename: str
    received_at: datetime


@dataclass(frozen=True)
class ReminderDecision:
    action: str
    reason: str


def decide_reminder(
    event: ShipmentEvent,
    deadline: datetime,
    proof: ProofOfDelivery | None,
    now: datetime,
) -> ReminderDecision:
    if event.event == "exception":
        return ReminderDecision("manual_review", "shipment exception needs an operator")
    if proof is not None:
        return ReminderDecision("no_reminder", "proof of delivery is recorded")
    if now >= deadline - timedelta(hours=24):
        return ReminderDecision("send_reminder", "deadline is within 24 hours")
    return ReminderDecision("wait", "deadline is more than 24 hours away")


def publish_due_reminder(client: InfraiClient, event: ShipmentEvent, deadline: datetime, now: datetime) -> dict[str, Any] | None:
    decision = decide_reminder(event, deadline, None, now)
    if decision.action != "send_reminder":
        return None
    return client.publish_reminder(
        queue="logistics-reminders",
        payload={
            "event_id": f"{event.shipment_id}:{event.event}:{deadline.isoformat()}",
            "shipment_id": event.shipment_id,
            "reason": decision.reason,
        },
    )


def setup_reminders(client: InfraiClient, task_url: str) -> dict[str, Any]:
    client.create_queue("logistics-reminders-dlq")
    queue = client.create_queue("logistics-reminders", "logistics-reminders-dlq", 3)
    schedule = client.create_reminder_schedule("*/15 * * * *", task_url)
    return {"queue": queue, "schedule": schedule}


def sample_event() -> tuple[ShipmentEvent, datetime]:
    now = datetime(2026, 1, 15, 9, 0, tzinfo=timezone.utc)
    return ShipmentEvent("SHP-1042", "in_transit", now - timedelta(days=2)), now + timedelta(hours=12)
