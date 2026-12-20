# SPDX-License-Identifier: Apache-2.0
"""LAVA example end to end: synthetic LAVA folder -> ARCA package -> reference validator."""
import subprocess
import sys
from pathlib import Path

import pytest

from arca_validate import validate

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


@pytest.mark.xfail(strict=True, reason="lava_to_arca.py is brought up to the current spec in the next step (task 7)")
@pytest.mark.parametrize("full", [False, True], ids=["quick", "full"])
def test_lava_example_package_is_valid(package, full):
    report = validate(package, full=full)
    assert report.valid, report.to_text()
