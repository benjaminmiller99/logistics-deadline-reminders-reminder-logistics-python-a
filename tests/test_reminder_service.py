from datetime import datetime, timedelta, timezone

from src.reminder_service import ProofOfDelivery, ShipmentEvent, decide_reminder


def test_proof_of_delivery_wins_over_deadline_reminder() -> None:
    now = datetime(2026, 1, 15, 9, 0, tzinfo=timezone.utc)
    event = ShipmentEvent("SHP-1042", "in_transit", now - timedelta(days=2))
    proof = ProofOfDelivery("SHP-1042", "pod-SHP-1042.pdf", now)

    decision = decide_reminder(event, now + timedelta(hours=12), proof, now)

    assert decision.action == "no_reminder"
    assert decision.reason == "proof of delivery is recorded"


def test_exception_goes_to_manual_review_even_when_deadline_is_close() -> None:
    now = datetime(2026, 1, 15, 9, 0, tzinfo=timezone.utc)
    event = ShipmentEvent("SHP-1043", "exception", now)

    decision = decide_reminder(event, now + timedelta(hours=2), None, now)

    assert decision.action == "manual_review"
