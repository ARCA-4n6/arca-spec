# SPDX-License-Identifier: Apache-2.0
"""LAVA example end to end: synthetic LAVA folder -> ARCA package -> reference validator."""
import glob
import json
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from arca_validate import validate
from arca_validate.jcs import sha256_hex

ROOT = Path(__file__).resolve().parent.parent
EXAMPLE = ROOT / "examples" / "lava"


@pytest.fixture(scope="module")
def package(tmp_path_factory):
    work = tmp_path_factory.mktemp("lava")
    lava, out = work / "lava_synthetic", work / "example.arca"
    for script, args in (("make_synthetic_lava.py", [lava]), ("lava_to_arca.py", [lava, out])):
        result = subprocess.run([sys.executable, str(EXAMPLE / script), *map(str, args)], capture_output=True,
                                text=True, encoding="utf-8", cwd=work)
        assert result.returncode == 0, result.stdout + result.stderr
    return out


def records(package):
    with zipfile.ZipFile(glob.glob(str(package / "containers" / "*.zip"))[0]) as z:
        return [json.loads(line) for line in z.read("records.jsonl").decode("utf-8").splitlines()]


@pytest.mark.parametrize("full", [False, True], ids=["quick", "full"])
def test_lava_example_package_is_valid(package, full):
    report = validate(package, full=full)
    assert report.valid, report.to_text()
    assert not report.warnings, report.to_text()


def test_rows_of_one_message_are_merged(package):
    messages = {r["attrs"]["source_message_id"]: r for r in records(package) if r["type"] == "message"}
    assert sorted(messages) == ["GUID-0001", "GUID-0002", "GUID-0003"]  # 4 SMS rows, 3 messages
    merged = messages["GUID-0003"]
    assert len(merged["files"]) == 2
    assert len(merged["raw"]["lava_rows"]) == 2
    assert merged["locator"] == "table=sms;message_guid=GUID-0003"


def test_time_role_and_direction(package):
    for r in records(package):
        if r["type"] == "message":
            assert [t["role"] for t in r["times"]] == ["message"]
            assert r["attrs"]["direction"] in ("incoming", "outgoing")


def test_entry_hash_is_rfc8785(package):
    manifest = json.loads((package / "manifest.json").read_text(encoding="utf-8"))
    entry = manifest["runs"][0]
    assert entry["entry_hash"] == sha256_hex({k: v for k, v in entry.items() if k != "entry_hash"})
