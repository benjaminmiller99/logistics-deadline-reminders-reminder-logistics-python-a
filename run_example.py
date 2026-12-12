import os
from datetime import timedelta

from src.infrai_client import InfraiClient
from src.reminder_service import publish_due_reminder, sample_event


def main() -> None:
    client = InfraiClient()
    event, deadline = sample_event()
    result = publish_due_reminder(client, event, deadline, deadline - timedelta(hours=12))
    print({"shipment_id": event.shipment_id, "published": result is not None})
    print("task endpoint:", os.environ.get("REMINDER_TASK_URL", "https://example.com/reminders/run"))


if __name__ == "__main__":
    main()
