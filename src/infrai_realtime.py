"""Small typed transport for the realtime calls used by the session workflow."""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

REALTIME_PUBLISH_CAPABILITY = "realtime.publish"


class InfraiError(RuntimeError):
    """An envelope-level rejection returned by the API."""

    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


@dataclass(frozen=True)
class ChannelCreate:
    channel: str
    type: str
    vendor: str


@dataclass(frozen=True)
class PublishEvent:
    channel: str
    event: str
    data: dict[str, Any]
    account_id: str


class RealtimeClient:
    def __init__(self, api_key: str | None = None, base_url: str = "https://api.infrai.cc") -> None:
        self.api_key = api_key or os.environ.get("INFRAI_API_KEY", "")
        self.base_url = base_url.rstrip("/")

    def _request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        if not self.api_key:
            raise RuntimeError("INFRAI_API_KEY is required for live calls")
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        request = Request(
            f"{self.base_url}{path}",
            data=body,
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            method=method,
        )
        for attempt in range(3):
            try:
                with urlopen(request, timeout=15) as response:
                    status = response.status
                    raw = response.read().decode("utf-8")
                    headers = response.headers
            except HTTPError as error:
                status = error.code
                raw = error.read().decode("utf-8")
                headers = error.headers
                if status >= 500:
                    if attempt == 2:
                        raise RuntimeError(f"Infrai transport status {status}") from error
                    time.sleep(2**attempt)
                    continue
                if status == 429 and attempt < 2:
                    delay = float(headers.get("Retry-After", 2**attempt))
                    time.sleep(delay)
                    continue
            except URLError as error:
                if attempt == 2:
                    raise RuntimeError("Infrai transport failed") from error
                time.sleep(2**attempt)
                continue
            envelope = json.loads(raw)
            if not envelope.get("ok"):
                error = envelope.get("error", {})
                raise InfraiError(str(error.get("code", "REQUEST_REJECTED")), error, status)
            return envelope
        raise RuntimeError("Infrai request did not complete")

    def create_channel(self, request: ChannelCreate) -> dict[str, Any]:
        return self._request("POST", "/v1/realtime/channel/create", {
            "channel": request.channel,
            "type": request.type,
            "vendor": request.vendor,
        })

    def publish(self, request: PublishEvent) -> dict[str, Any]:
        return self._request("POST", "/v1/realtime/publish", {
            "channel": request.channel,
            "event": request.event,
            "data": request.data,
            "account_id": request.account_id,
        })
