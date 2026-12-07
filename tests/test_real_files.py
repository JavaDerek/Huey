"""Owner approval, 2026-12-06: Huey may read real snapshots.

Reading means inspect and compare. Planting and the localhost replayer stay
synthetic-only: plant stamps its output SYNTHETIC, which would disguise real
data, and the replayer serves the file's identity on the network. The fixture
unmarked.snap is hand-written; it only lacks the SYNTHETIC marker, standing in
for a real export. Real exports are private and never fixtures.
"""

import json
import os
from itertools import combinations
from pathlib import Path

import pytest

from refestramus_huey.cli import main
from refestramus_huey.compare import compare_snapshots
from refestramus_huey.files import FileError, load_snapshot, plant
from refestramus_huey.replayer import Replayer

FIXTURES = Path(__file__).parent / "fixtures"
SYNTHETIC = FIXTURES / "synthetic.snap"
UNMARKED = FIXTURES / "unmarked.snap"


def test_unmarked_file_loads_and_says_it_is_not_synthetic():
    snapshot = load_snapshot(UNMARKED)
    assert snapshot.synthetic is False
    assert snapshot.identity["serial"] == "TEST-SERIAL-0001"
    assert snapshot.identity["address"] == ""
    assert load_snapshot(SYNTHETIC).synthetic is True
    assert load_snapshot(SYNTHETIC).identity["address"] == "127.0.0.1"


def test_unmarked_files_still_need_the_target_format_model_and_firmware(tmp_path):
    for key, value in (("type", "snapshot.9"), ("creator_model", "wing"),
                       ("creator_fw", "3.1.2")):
        data = json.loads(UNMARKED.read_text())
        data[key] = value
        path = tmp_path / f"{key}.snap"
        path.write_text(json.dumps(data))
        with pytest.raises(FileError):
            load_snapshot(path)


def test_compare_reads_real_files_and_warns_when_serials_differ():
    result = compare_snapshots(SYNTHETIC, UNMARKED)
    assert result.status == "identical"
    assert [d.identifier for d in result.outside_settings] == ["/creator_name", "/creator_sn"]
    warnings = " ".join(result.warnings).lower()
    assert "serial numbers differ" in warnings
    assert "private" in warnings


def test_same_real_console_twice_has_no_serial_warning():
    result = compare_snapshots(UNMARKED, UNMARKED)
    assert result.status == "identical"
    assert not any("serial" in w.lower() for w in result.warnings)


def test_cli_inspect_and_compare_accept_real_files(capsys):
    assert main(["inspect", str(UNMARKED)]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["synthetic"] is False
    assert "private" in output["warning"].lower()
    assert main(["compare", str(UNMARKED), str(UNMARKED)]) == 0


def test_plant_refuses_real_files(tmp_path):
    output = tmp_path / "out.snap"
    with pytest.raises(FileError, match="synthetic"):
        plant(UNMARKED, "/ae_data/ch/1/mute", False, output)
    assert not output.exists()
    assert main(["plant", str(UNMARKED), "/ae_data/ch/1/mute", "false", str(output)]) == 6


def test_replayer_refuses_real_files():
    with pytest.raises(FileError, match="synthetic"):
        Replayer(UNMARKED)
    assert main(["replay", str(UNMARKED), "--duration", "0.01"]) == 6


PRIVATE = os.environ.get("REFESTRAMUS_HUEY_PRIVATE_SNAPSHOTS")


@pytest.mark.skipif(not PRIVATE, reason="needs REFESTRAMUS_HUEY_PRIVATE_SNAPSHOTS")
def test_private_exports_load_and_compare_locally():
    """Runs only on a machine that holds private exports; asserts no values."""
    files = sorted(Path(PRIVATE).glob("*.snap"))
    assert files
    for path in files:
        assert load_snapshot(path).synthetic is False
    for before, after in combinations(files, 2):
        assert compare_snapshots(before, after).status in ("identical", "different")
