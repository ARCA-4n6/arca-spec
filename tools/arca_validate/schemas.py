# SPDX-License-Identifier: Apache-2.0
"""Loading the JSON Schemas of one ARCA release folder (schemas/<major.minor>/)."""
from __future__ import annotations

import json
from pathlib import Path

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

# Default location: the schemas folder of this repository, next to tools/.
DEFAULT_ROOT = Path(__file__).resolve().parent.parent.parent / "schemas"


class SchemaSet:
    """All schemas of one release folder, addressable by file name; record types by their type value."""

    def __init__(self, folder: Path):
        self.folder = folder
        self.docs: dict[str, dict] = {}
        for p in sorted(folder.glob("*.schema.json")):
            self.docs[p.name] = json.loads(p.read_text(encoding="utf-8"))
        if not self.docs:
            raise FileNotFoundError(f"no schemas in {folder}")
        registry = Registry().with_resources(
            [(d["$id"], Resource.from_contents(d)) for d in self.docs.values()])
        self._validators = {n: Draft202012Validator(d, registry=registry) for n, d in self.docs.items()}
        common = self.docs["common.schema.json"]["$id"]
        self._host_fields = Draft202012Validator({"$ref": common + "#/$defs/host_fields"}, registry=registry)
        # A record type schema is one whose 'type' property is a constant, e.g. {"const": "message"}.
        self.record_types: dict[str, str] = {}
        for name, d in self.docs.items():
            const = d.get("properties", {}).get("type", {}).get("const")
            if isinstance(const, str):
                self.record_types[const] = name

    def errors(self, schema_name: str, instance) -> list[str]:
        return [_describe(e) for e in self._validators[schema_name].iter_errors(instance)]

    def host_field_errors(self, instance) -> list[str]:
        return [_describe(e) for e in self._host_fields.iter_errors(instance)]


def _describe(err) -> str:
    path = "".join(f"[{p}]" if isinstance(p, int) else f".{p}" for p in err.absolute_path).lstrip(".") or "<root>"
    if err.validator in ("anyOf", "oneOf") and err.context:
        # The default message repeats the whole instance; name the alternatives that failed instead.
        reasons = sorted({c.message if len(c.message) < 120 else c.message[:120] + "..." for c in err.context})
        return f"{path}: none of the {err.validator} alternatives holds: " + "; ".join(reasons)
    return f"{path}: {err.message}" if len(err.message) < 300 else f"{path}: {err.message[:300]}..."


def find_folder(root: Path, format_version: str) -> Path | None:
    folder = root / format_version
    return folder if (folder / "common.schema.json").is_file() else None
