# SPDX-License-Identifier: Apache-2.0
"""Generated files in the repository are up to date."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(script, *args):
    return subprocess.run([sys.executable, str(ROOT / script), *args], capture_output=True, text=True,
                          encoding="utf-8", cwd=ROOT)


def test_field_reference_up_to_date():
    result = run("tools/gen_field_docs.py", "--check")
    assert result.returncode == 0, result.stderr


def test_vectors_up_to_date():
    result = run("tests/make_vectors.py", "--check")
    assert result.returncode == 0, result.stderr
