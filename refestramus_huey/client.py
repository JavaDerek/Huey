"""Read client for single vetted values (spec Story 5, Tier B).

Every request crosses the same final gate as the replayer. Localhost endpoints
get the synthetic operations. A real console is reachable only at one
configured private IPv4 LAN address, and only for the owner-signed real
operations in ``allow-list.json`` (today: the identity read).

Replies are matched to requests by address. A read that timed out leaves its
address in a late-reply window: the address is not asked again until the window
has passed, and any reply for it in the meantime is logged as late, never taken
as an answer (FR-012).
"""

from __future__ import annotations

import socket
import time
from collections.abc import Callable
from dataclasses import dataclass

from .osc import MessageError, encode_read, parse_message
from .safety import _REPLY_TAGS, Refused, _Transport, private_lan

LOCALHOST = "127.0.0.1"


class ClientError(RuntimeError):
    """The client cannot proceed (budget used up, or closed)."""


@dataclass(frozen=True)
class Reading:
    address: str
    tags: str
    arguments: tuple
    sent_at: float
    received_at: float

    @property
    def value(self):
        """The typed value: 0/1 for a mute, dB for a fader, text for a name."""
        if self.tags in ("sfi", "sff"):
            return self.arguments[2]
        return self.arguments[0]


@dataclass(frozen=True)
class Unanswered:
    address: str
    reason: str


@dataclass(frozen=True)
class Identity:
    address: str
    name: str
    model: str
    serial: str
    firmware: str


def parse_identity(text: str) -> Identity:
    fields = text.split(",")
    if len(fields) != 6 or fields[0] != "WING" or not all(fields[1:]):
        raise MessageError("Identity reply is not WING,address,name,model,serial,firmware")
    return Identity(*fields[1:])


class ConsoleClient:
    """``with ConsoleClient(("127.0.0.1", port)) as client: client.read("/bus/1/mute")``."""

    def __init__(
        self,
        endpoint: tuple[str, int],
        *,
        timeout: float = 0.5,
        interval: float = 0.1,
        retries: int = 1,
        late_window: float | None = None,
        max_requests: int = 100,
        max_interval: float = 2.0,
        restriction=None,
        clock: Callable[[], float] = time.monotonic,
    ):
        if endpoint[0] != LOCALHOST and not private_lan(endpoint[0]):
            raise Refused("Only 127.0.0.1 or a private IPv4 LAN console address is allowed")
        if not (timeout > 0 and interval >= 0 and retries >= 0 and max_requests >= 1):
            raise ValueError("Invalid timeout, interval, retries or budget")
        self.endpoint = (endpoint[0], int(endpoint[1]))
        self.timeout = timeout
        self.interval = interval
        self.retries = retries
        self.late_window = 4 * timeout if late_window is None else late_window
        self.max_requests = max_requests
        self.max_interval = max_interval
        self._clock = clock
        self._transport = _Transport({}, restriction=restriction)
        self._socket: socket.socket | None = None
        self._last_send = -float("inf")
        self._late_until: dict[str, float] = {}
        self.requests_sent = 0
        self.log: list[dict] = []

    @property
    def audit(self) -> tuple[dict, ...]:
        return tuple(dict(entry) for entry in self._transport.audit)

    def open(self) -> ConsoleClient:
        if self._socket is None:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.bind((LOCALHOST if self.endpoint[0] == LOCALHOST else "0.0.0.0", 0))
            self._socket = sock
        return self

    def close(self) -> None:
        if self._socket is not None:
            self._socket.close()
            self._socket = None

    def __enter__(self) -> ConsoleClient:
        return self.open()

    def __exit__(self, *exc) -> None:
        self.close()

    def _note(self, event: str, **values) -> None:
        self.log.append({"event": event, "time": self._clock(), **values})

    def _receive_until(self, deadline: float, wanted: str | None) -> Reading | None:
        assert self._socket is not None
        while True:
            remaining = deadline - self._clock()
            if remaining <= 0:
                return None
            self._socket.settimeout(remaining)
            try:
                data, source = self._socket.recvfrom(65535)
            except TimeoutError:
                return None
            now = self._clock()
            if source != self.endpoint:
                self._note("unmatched", source=list(source), packet_hex=data.hex())
                continue
            try:
                reply = parse_message(data)
            except MessageError as error:
                self._note("malformed", packet_hex=data.hex(), reason=str(error))
                continue
            late = self._late_until.get(reply.address, -1) > now
            if reply.address != wanted or late:
                self._note("late" if late else "unmatched", address=reply.address)
                continue
            if reply.tags != _REPLY_TAGS.get(reply.address):
                self._note("malformed", address=reply.address, reason="unexpected reply form")
                continue
            return Reading(reply.address, reply.tags, reply.arguments, self._sent_at, now)

    def _wait_out_late_window(self, address: str) -> None:
        until = self._late_until.get(address)
        if until is not None and until > self._clock():
            self._receive_until(until, None)  # replies arriving now are logged as late
        self._late_until.pop(address, None)

    def _send(self, address: str) -> None:
        assert self._socket is not None
        if self.requests_sent >= self.max_requests:
            raise ClientError(f"Request budget of {self.max_requests} used up")
        pause = self._last_send + self.interval - self._clock()
        if pause > 0:
            self._receive_until(self._clock() + pause, None)
        self._sent_at = self._clock()
        self._last_send = self._sent_at
        self.requests_sent += 1
        # Refusals raise here and make the operation fail visibly (FR-008).
        self._transport.send_read(
            self._socket, encode_read(address), self.endpoint, configured=self.endpoint
        )
        self._note("sent", address=address)

    def read(self, address: str) -> Reading | Unanswered:
        if self._socket is None:
            raise ClientError("Client is not open")
        for _attempt in range(self.retries + 1):
            self._wait_out_late_window(address)
            self._send(address)
            reading = self._receive_until(self._sent_at + self.timeout, address)
            if reading is not None:
                self._note("answered", address=address)
                return reading
            self._late_until[address] = self._clock() + self.late_window
            self._note("timeout", address=address)
            # Slow down automatically when replies time out (FR-006).
            self.interval = min(self.max_interval, max(self.interval * 2, 0.05))
        return Unanswered(address, f"no answer within {self.timeout:g} s")

    def identity(self) -> Identity | Unanswered:
        reading = self.read("/?")
        if isinstance(reading, Unanswered):
            return reading
        try:
            return parse_identity(reading.arguments[0])
        except MessageError as error:
            return Unanswered("/?", str(error))
