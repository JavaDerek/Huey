"""The localhost read client against the synthetic replayer."""

from pathlib import Path

import pytest

from refestramus_huey.client import (
    ClientError,
    ConsoleClient,
    Identity,
    Reading,
    Unanswered,
    parse_identity,
)
from refestramus_huey.osc import MessageError
from refestramus_huey.replayer import Replayer
from refestramus_huey.safety import Refused

SNAPSHOT = Path(__file__).parent / "fixtures" / "synthetic.snap"


def test_identity_and_typed_values_from_the_stand_in():
    with Replayer(SNAPSHOT) as server, ConsoleClient(server.address, timeout=0.3) as client:
        identity = client.identity()
        mute = client.read("/ch/1/mute")
        bus = client.read("/bus/1/mute")
        name = client.read("/bus/1/name")
        level = client.read("/ch/1/fdr")
    assert identity == Identity(
        "127.0.0.1", "Synthetic", "wing-rack", "SYNTHETIC", "3.0.5-0-g0c2b9d4a:release"
    )
    assert isinstance(mute, Reading) and mute.value == 1  # H6: true -> 1
    assert bus.value == 0
    assert name.value == "Synthetic bus"
    assert level.value == -144.0 and level.arguments[0] == "-oo"
    assert mute.received_at >= mute.sent_at
    assert client.requests_sent == 5
    assert [entry["status"] for entry in client.audit] == ["sent"] * 5


def test_unanswered_read_retries_then_reports_and_slows_down():
    with (
        Replayer(SNAPSHOT) as server,
        ConsoleClient(
            server.address, timeout=0.05, interval=0.01, retries=1, late_window=0.05
        ) as client,
    ):
        result = client.read("/bus/2/mute")  # not in the synthetic snapshot
    assert isinstance(result, Unanswered) and "no answer" in result.reason
    assert client.requests_sent == 2
    assert client.interval > 0.01
    assert [e["event"] for e in client.log].count("timeout") == 2


def test_a_late_reply_is_never_taken_as_the_answer_to_a_later_request():
    """Huey FR-012 and the private tool's late-reply rule."""
    with (
        Replayer(SNAPSHOT, late_every=2, late_delay=0.25) as server,
        ConsoleClient(
            server.address, timeout=0.1, interval=0.0, retries=1, late_window=0.4
        ) as client,
    ):
        reading = client.read("/ch/1/mute")
    events = [e["event"] for e in client.log]
    assert events == ["sent", "timeout", "late", "sent", "answered"]
    assert isinstance(reading, Reading)
    assert reading.sent_at > client.log[2]["time"]  # asked again only after the late reply


@pytest.mark.parametrize("address", ["/*S", "/*s", "/main/1/mute", "/ch/01/mute", "/bus/17/mute"])
def test_gate_refuses_reads_that_are_not_exact_allow_listed_addresses(address):
    with Replayer(SNAPSHOT) as server, ConsoleClient(server.address) as client:
        with pytest.raises(Refused):
            client.read(address)
        assert client.audit[-1]["status"] == "refused"


def test_only_localhost_endpoints_and_restrictions_only_narrow():
    with pytest.raises(Refused):
        ConsoleClient(("192.0.2.10", 2223))
    with (
        Replayer(SNAPSHOT) as server,
        ConsoleClient(
            server.address, restriction=lambda packet, destination: b"mute" in packet
        ) as client,
    ):
        assert isinstance(client.read("/ch/1/mute"), Reading)
        with pytest.raises(Refused):
            client.read("/ch/1/name")


def test_budget_is_enforced_and_closed_client_refuses():
    with Replayer(SNAPSHOT) as server:
        with ConsoleClient(server.address, max_requests=1) as client:
            client.read("/ch/1/mute")
            with pytest.raises(ClientError, match="budget"):
                client.read("/ch/1/mute")
        with pytest.raises(ClientError, match="not open"):
            client.read("/ch/1/mute")


@pytest.mark.parametrize(
    "kwargs", [{"timeout": 0}, {"interval": -1}, {"retries": -1}, {"max_requests": 0}]
)
def test_invalid_settings(kwargs):
    with pytest.raises(ValueError):
        ConsoleClient(("127.0.0.1", 2223), **kwargs)


@pytest.mark.parametrize(
    "text", ["WING,1,2,3,4", "X,1,2,3,4,5", "WING,1,,3,4,5", "WING,1,2,3,4,5,6"]
)
def test_identity_text_must_have_six_fields(text):
    with pytest.raises(MessageError):
        parse_identity(text)


def test_cli_identity_and_read(capsys):
    import json

    from refestramus_huey.cli import main

    with Replayer(SNAPSHOT) as server:
        port = str(server.address[1])
        assert main(["identity", "--port", port]) == 0
        assert json.loads(capsys.readouterr().out)["serial"] == "SYNTHETIC"
        assert main(["read", "--port", port, "/bus/1/mute", "/ch/1/name"]) == 0
        lines = [json.loads(x) for x in capsys.readouterr().out.splitlines()]
        assert [x["value"] for x in lines] == [0, "Synthetic channel"]
        assert main(["read", "--port", port, "--timeout", "0.05", "/bus/2/mute"]) == 4
        assert main(["read", "--port", port, "/*S"]) == 5
        assert main(["read", "--host", "192.0.2.1", "--port", port, "/bus/1/mute"]) == 5
    assert main(["identity", "--port", port, "--timeout", "0.05"]) == 4


class FakeLanSocket:
    """Stands in for a socket to a real console: records, never sends."""

    def __init__(self):
        self.sent = []

    def sendto(self, data, destination):
        self.sent.append((data, destination))
        return len(data)

    def settimeout(self, value):
        pass

    def recvfrom(self, size):

        raise TimeoutError

    def close(self):
        pass


def test_a_lan_console_gets_only_the_signed_identity_read():
    client = ConsoleClient(("192.168.1.20", 2223), timeout=0.01, retries=1, late_window=0.0)
    client._socket = FakeLanSocket()
    assert isinstance(client.identity(), Unanswered)
    assert client._socket.sent == [(b"/?\0\0", ("192.168.1.20", 2223))] * 2
    with pytest.raises(Refused):
        client.read("/bus/5/mute")
    assert len(client._socket.sent) == 2


@pytest.mark.parametrize("host", ["8.8.8.8", "wing.local", "169.254.3.3", "0.0.0.0"])
def test_public_or_named_console_addresses_are_refused(host):
    with pytest.raises(Refused):
        ConsoleClient((host, 2223))
