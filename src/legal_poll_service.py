"""Application entry point for a legal-session intake and poll."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

try:
    from .infrai_realtime import ChannelCreate, PublishEvent, RealtimeClient
except ImportError:
    from infrai_realtime import ChannelCreate, PublishEvent, RealtimeClient


@dataclass(frozen=True)
class MatterIntake:
    matter_id: str
    signer: str
    deadline: datetime


@dataclass(frozen=True)
class PollState:
    channel: str
    signed_document_delivered: bool
    vote_received: bool
    follow_up_required: bool


def decide_follow_up(intake: MatterIntake, signed_document_delivered: bool, vote_received: bool, now: datetime) -> bool:
    return signed_document_delivered and not vote_received and now >= intake.deadline


def start_session(intake: MatterIntake, client: RealtimeClient, account_id: str, now: datetime) -> PollState:
    channel = f"legal-session-{intake.matter_id}"
    client.create_channel(ChannelCreate(channel=channel, type="public", vendor="pusher"))
    client.publish(PublishEvent(
        channel=channel,
        event="signed_document_delivered",
        data={"matter_id": intake.matter_id, "signer": intake.signer},
        account_id=account_id,
    ))
    delivered = True
    return PollState(channel, delivered, False, decide_follow_up(intake, delivered, False, now))


def scenario_payload(intake: MatterIntake) -> dict[str, Any]:
    return {
        "channel": f"legal-session-{intake.matter_id}",
        "event": "signed_document_delivered",
        "data": {"matter_id": intake.matter_id, "signer": intake.signer},
    }


def main() -> None:
    now = datetime.now(timezone.utc)
    intake = MatterIntake("matter-104", "Avery Chen", now - timedelta(minutes=5))
    client = RealtimeClient()
    if client.api_key:
        state = start_session(intake, client, "legal-demo", now)
        print(f"{state.channel}: follow_up_required={state.follow_up_required}")
    else:
        print(scenario_payload(intake))
        print("Set INFRAI_API_KEY to run the live publish.")


if __name__ == "__main__":
    main()
