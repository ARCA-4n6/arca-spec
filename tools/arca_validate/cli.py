# SPDX-License-Identifier: Apache-2.0
"""Command line: arca-validate <package> [--full] [--json] [--schemas DIR]

Exit code 0 = valid, 1 = invalid.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .validator import validate


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="arca-validate", description="Validate an ARCA package (reference validator).")
    ap.add_argument("package", type=Path, help="path to the <name>.arca directory")
    ap.add_argument("--full", action="store_true", help="also check the SHA-256 of every stored file")
    ap.add_argument("--json", action="store_true", help="print the report as JSON")
    ap.add_argument("--schemas", type=Path, default=None,
                    help="folder holding one subfolder per format version (default: schemas/ of this repository)")
    ap.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = ap.parse_args(argv)
    report = validate(args.package, full=args.full, schema_root=args.schemas)
    out = report.to_json() if args.json else report.to_text()
    sys.stdout.write(out + "\n")
    return 0 if report.valid else 1


if __name__ == "__main__":
    sys.exit(main())
