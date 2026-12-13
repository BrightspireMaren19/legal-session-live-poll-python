from datetime import datetime, timedelta, timezone

from src.legal_poll_service import MatterIntake, decide_follow_up


def test_signed_delivery_without_vote_requires_deadline_follow_up() -> None:
    now = datetime(2026, 1, 10, tzinfo=timezone.utc)
    intake = MatterIntake("matter-104", "Avery Chen", now - timedelta(minutes=1))

    assert decide_follow_up(intake, signed_document_delivered=True, vote_received=False, now=now) is True
    assert decide_follow_up(intake, signed_document_delivered=True, vote_received=True, now=now) is False
