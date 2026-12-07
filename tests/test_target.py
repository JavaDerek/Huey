"""Target firmware is a setting: REFESTRAMUS_HUEY_FIRMWARE, default the 3.0.5 build string.

Expected values are written by hand. The setting narrows which synthetic
metadata is accepted; it never widens the format, model or provenance checks.
"""

import json
from pathlib import Path

import pytest

from refestramus_huey.cli import main
from refestramus_huey.compare import compare_snapshots
from refestramus_huey.files import FileError, load_capture, load_snapshot, target_firmware

FIXTURES = Path(__file__).parent / "fixtures"
SNAPSHOT = FIXTURES / "synthetic.snap"
CAPTURE = FIXTURES / "synthetic-capture.json"


def _snapshot_with_firmware(tmp_path, firmware, name="target.snap"):
    data = json.loads(SNAPSHOT.read_text())
    data["creator_fw"] = firmware
    path = tmp_path / name
    path.write_text(json.dumps(data))
    return path


BUILD = "3.0.5-0-g0c2b9d4a:release"


def test_default_target_is_the_pinned_build_string_as_the_console_writes_it():
    assert target_firmware() == BUILD
    assert load_snapshot(SNAPSHOT).identity["firmware"] == BUILD


def test_short_version_is_not_the_build_string(tmp_path):
    with pytest.raises(FileError, match="0c2b9d4a"):
        load_snapshot(_snapshot_with_firmware(tmp_path, "3.0.5"))


def test_setting_selects_the_accepted_firmware(tmp_path, monkeypatch):
    monkeypatch.setenv("REFESTRAMUS_HUEY_FIRMWARE", "3.1.2")
    assert target_firmware() == "3.1.2"
    snapshot = load_snapshot(_snapshot_with_firmware(tmp_path, "3.1.2"))
    assert snapshot.identity["firmware"] == "3.1.2"
    with pytest.raises(FileError, match="3.1.2"):
        load_snapshot(SNAPSHOT)


def test_default_still_refuses_other_firmware(tmp_path):
    with pytest.raises(FileError, match="0c2b9d4a"):
        load_snapshot(_snapshot_with_firmware(tmp_path, "3.1.2"))


@pytest.mark.parametrize(
    "value",
    [
        "", "latest", "3", "3.0.5 ", "3.0.5,x", "v3.0.5", "3..5",
        "3.0.5-", "3.0.5:", "3.0.5::release",
    ],
)
def test_malformed_setting_is_refused(monkeypatch, value):
    monkeypatch.setenv("REFESTRAMUS_HUEY_FIRMWARE", value)
    with pytest.raises(FileError, match="REFESTRAMUS_HUEY_FIRMWARE"):
        target_firmware()
    with pytest.raises(FileError, match="REFESTRAMUS_HUEY_FIRMWARE"):
        load_snapshot(SNAPSHOT)


def test_build_suffix_is_an_exact_distinct_version(tmp_path, monkeypatch):
    monkeypatch.setenv("REFESTRAMUS_HUEY_FIRMWARE", BUILD)
    assert target_firmware() == BUILD
    monkeypatch.setenv("REFESTRAMUS_HUEY_FIRMWARE", "3.0.6-27")
    assert load_snapshot(_snapshot_with_firmware(tmp_path, "3.0.6-27"))
    with pytest.raises(FileError):
        load_snapshot(_snapshot_with_firmware(tmp_path, "3.0.6", "plain.snap"))


def test_capture_follows_the_setting(tmp_path, monkeypatch):
    data = json.loads(CAPTURE.read_text())
    data["identity"]["firmware"] = "3.1.2"
    path = tmp_path / "capture.json"
    path.write_text(json.dumps(data))
    with pytest.raises(FileError):
        load_capture(path)
    monkeypatch.setenv("REFESTRAMUS_HUEY_FIRMWARE", "3.1.2")
    assert load_capture(path).identity["firmware"] == "3.1.2"
    with pytest.raises(FileError):
        load_capture(CAPTURE)


def test_warnings_name_the_configured_firmware(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("REFESTRAMUS_HUEY_FIRMWARE", "3.1.2")
    path = _snapshot_with_firmware(tmp_path, "3.1.2")
    result = compare_snapshots(path, path)
    assert result.status == "identical"
    assert any("firmware 3.1.2 is unverified" in w for w in result.warnings)
    assert not any(BUILD in w for w in result.warnings)
    assert main(["inspect", str(path)]) == 0
    warning = json.loads(capsys.readouterr().out)["warning"]
    assert "firmware 3.1.2" in warning


def test_mismatched_firmware_is_still_not_comparable_first(tmp_path, monkeypatch):
    before = _snapshot_with_firmware(tmp_path, BUILD, "a.snap")
    after = _snapshot_with_firmware(tmp_path, "3.1.2", "b.snap")
    result = compare_snapshots(before, after)
    assert result.status == "not_comparable"
    assert "firmware" in result.reason
