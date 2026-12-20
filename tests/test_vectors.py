# SPDX-License-Identifier: Apache-2.0
"""The reference validator gives exactly the expected result for every test vector."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from arca_validate import validate

ROOT = Path(__file__).resolve().parent.parent
VECTORS = ROOT / "tests" / "vectors"
EXPECTED = sorted(VECTORS.glob("*.expected.json"))


def test_vectors_exist():
    names = {p.name.removesuffix(".expected.json") for p in EXPECTED}
    assert {"valid-minimal", "valid-full"} <= names
    assert len([n for n in names if n.startswith("broken-")]) >= 5
    for name in names:
        assert (VECTORS / f"{name}.arca").is_dir(), name


@pytest.mark.parametrize("mode", ["quick", "full"])
@pytest.mark.parametrize("expected_file", EXPECTED, ids=[p.name.removesuffix(".expected.json") for p in EXPECTED])
def test_vector(expected_file, mode):
    expected = json.loads(expected_file.read_text(encoding="utf-8"))
    report = validate(VECTORS / f"{expected['vector']}.arca", full=(mode == "full"))
    want = expected[mode]
    details = report.to_text()
    assert report.valid == want["valid"], details
    assert sorted(report.codes()) == want["error_codes"], details
    assert sorted({f.code for f in report.warnings}) == want["warning_codes"], details


def run_cli(*args):
    env = {**os.environ, "PYTHONPATH": str(ROOT / "tools")}
    return subprocess.run([sys.executable, "-m", "arca_validate", *args], capture_output=True, text=True,
                          encoding="utf-8", cwd=ROOT, env=env)


def test_cli_valid_exit_0():
    result = run_cli(str(VECTORS / "valid-full.arca"), "--full")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "Result: VALID" in result.stdout


def test_cli_invalid_exit_1_with_reason():
    result = run_cli(str(VECTORS / "broken-prev-hash.arca"))
    assert result.returncode == 1, result.stdout + result.stderr
    assert "manifest.hash_chain.prev_hash" in result.stdout
    assert "Result: INVALID" in result.stdout


def test_cli_json_report():
    result = run_cli(str(VECTORS / "broken-message-schema.arca"), "--json")
    assert result.returncode == 1
    report = json.loads(result.stdout)
    assert report["valid"] is False
    assert {f["code"] for f in report["findings"]} == {"record.schema"}


def test_missing_package_is_invalid(tmp_path):
    report = validate(tmp_path / "does-not-exist.arca")
    assert not report.valid
    assert report.codes() == {"layout.not_a_directory"}
