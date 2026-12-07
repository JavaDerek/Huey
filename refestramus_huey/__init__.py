"""Huey: WING snapshot files, a read-only localhost stand-in and a localhost read client.

The read client reaches numeric 127.0.0.1 only; the real-device allow-list is
empty. No state-changing console operation exists.
"""

from .client import ConsoleClient, Identity, Reading, Unanswered
from .compare import ComparisonResult, Difference, compare_snapshots
from .files import Capture, FileError, Snapshot, load_capture, load_snapshot, plant
from .osc import Message, MessageError, encode_read, encode_reply, parse_message
from .replayer import Replayer
from .safety import Refused

__all__ = [
    "ConsoleClient",
    "Identity",
    "Reading",
    "Unanswered",
    "ComparisonResult",
    "Difference",
    "compare_snapshots",
    "Capture",
    "FileError",
    "Snapshot",
    "load_capture",
    "load_snapshot",
    "plant",
    "Message",
    "MessageError",
    "encode_read",
    "encode_reply",
    "parse_message",
    "Replayer",
    "Refused",
]
