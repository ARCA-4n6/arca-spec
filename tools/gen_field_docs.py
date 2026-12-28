# SPDX-License-Identifier: Apache-2.0
"""Generate spec/fields.md, a human-readable field reference, from the JSON Schemas in schemas/0.1/.

The example of each record type is taken from examples/records/<type>.json.

The reference has no version of its own; every section shows the version of its schema (keyword "version").

Usage:
    python tools/gen_field_docs.py            write the file
    python tools/gen_field_docs.py --check    exit 1 if the file is missing or out of date

Standard library only. The schemas stay the single source; the generated file must not be edited by hand.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_DIR = ROOT / "schemas" / "0.1"
EXAMPLE_DIR = ROOT / "examples" / "records"
OUT = ROOT / "spec" / "fields.md"

RECORD_TYPES = ["message", "call", "contact", "location", "media", "web_visit", "app_usage", "log_entry", "event", "finding", "other"]
# What the example of each record type shows.
EXAMPLES = {
    "message": "An incoming chat message with a picture.",
    "call": "A missed call; the caller left a voicemail, and the tool delivered its transcription.",
    "contact": "An address book entry with a phone number, an e-mail address and a picture.",
    "location": "A GPS position stored by a map app.",
    "media": "A photo with its camera data. The time zone of the EXIF time is not known, so `utc` stays empty.",
    "web_visit": "A single visit to a page, opened through a link.",
    "app_usage": "One minute in which an app was used.",
    "log_entry": "An entry of the systemd journal.",
    "event": "The charger was plugged in at 80 percent battery.",
    "finding": "A keyword hit in a message; `records` names the message.",
    "other": "A row of a settings table, for which there is no better type.",
}
OTHER_SCHEMAS = ["manifest", "run", "files-line", "log-line", "rejected-line"]

# Shared objects get their own section; references to them are rendered as links, not expanded.
SHARED = {
    "common.schema.json#/$defs/timestamp": ("Timestamp", "timestamp"),
    "common.schema.json#/$defs/party": ("Party", "party"),
    "common.schema.json#/$defs/file_ref": ("File reference", "file-reference"),
    "common.schema.json#/$defs/provenance": ("Provenance", "provenance"),
    "common.schema.json#/$defs/name_version": ("Name and version", "name-and-version"),
    "common.schema.json#/$defs/host_fields": ("Host fields", "host-fields"),
}
# Simple value definitions are rendered as a short label.
LABELS = {
    "common.schema.json#/$defs/sha256": "SHA-256 (64 hex)",
    "common.schema.json#/$defs/md5": "MD5 (32 hex)",
    "common.schema.json#/$defs/sha1": "SHA-1 (40 hex)",
    "common.schema.json#/$defs/uuid": "UUID",
    "common.schema.json#/$defs/utc_datetime": "UTC date-time (…Z)",
    "common.schema.json#/$defs/record_id": "record_id (32 hex)",
    "common.schema.json#/$defs/x_role": "`x-…`",
    "common.schema.json#/$defs/x_name": "`x-<producer>.<field>`",
}
X_PATTERN = "^x-[a-z0-9_-]+\\.[a-z0-9_.-]+$"


class Schemas:
    def __init__(self, directory: Path):
        self.docs = {p.name: json.loads(p.read_text(encoding="utf-8")) for p in sorted(directory.glob("*.schema.json"))}
        missing = [n for n, d in self.docs.items() if not isinstance(d.get("version"), str)]
        if missing:
            raise SystemExit("schemas without a \"version\" string: " + ", ".join(missing))

    def key(self, ref: str, base: str) -> str:
        """Normalize a $ref to 'file#/pointer'."""
        file, _, frag = ref.partition("#")
        return f"{file or base}#{frag}"

    def resolve(self, key: str):
        file, _, frag = key.partition("#")
        node = self.docs[file]
        for part in [p for p in frag.split("/") if p]:
            node = node[part]
        return node


def flatten(S: Schemas, schema: dict, base: str, out: list, refs: list):
    """Collect constraint dicts for one value, following $ref and allOf, stopping at shared and labelled defs."""
    if "$ref" in schema:
        k = S.key(schema["$ref"], base)
        if k in SHARED or k in LABELS:
            refs.append(k)
            if k in SHARED:  # keep the shared object's required list for overlay rows such as times[].role
                out.append(({"required": S.resolve(k).get("required", [])}, base))
        else:
            flatten(S, S.resolve(k), k.partition("#")[0], out, refs)
    for sub in schema.get("allOf", []):  # base schemas first, so their fields come first
        flatten(S, sub, base, out, refs)
    out.append((schema, base))


def value_info(S: Schemas, parts: list, refs: list):
    """Return (values text, nullable, min_items, is_array, items parts, object parts)."""
    types, enums, consts, labels, extras = set(), [], [], [], []
    nullable, min_items, desc = False, None, None
    items: list = []
    for k in refs:
        labels.append(link(k) if k in SHARED else LABELS[k])
    for s, base in parts:
        desc = s.get("description", desc)
        t = s.get("type")
        if t is not None:
            for x in ([t] if isinstance(t, str) else t):
                (types.add(x) if x != "null" else None)
                nullable |= x == "null"
        if "enum" in s:
            nullable |= None in s["enum"]
            enums.extend(v for v in s["enum"] if v is not None and v not in enums)
        if "const" in s:
            consts.append(s["const"])
        for alt in s.get("anyOf", []) + s.get("oneOf", []):
            if alt == {"type": "null"}:
                nullable = True
                continue
            sub_parts, sub_refs = [], []
            flatten(S, alt, base, sub_parts, sub_refs)
            v, n, *_ = value_info(S, sub_parts, sub_refs)
            nullable |= n
            if v:
                labels.append(v)
        if "minItems" in s:
            min_items = s["minItems"]
        if "items" in s:
            flatten(S, s["items"], base, items, refs_items := [])
            items.append(({"__refs__": refs_items}, base))
        if s.get("minLength") == 1:
            extras.append("non-empty")
        lo, hi = s.get("minimum"), s.get("maximum")
        if lo is not None and hi is not None:
            extras.append(f"{lo} to {hi}")
        elif lo is not None:
            extras.append(f"≥ {lo}")
        if s.get("pattern") == "^x-[a-z0-9_.-]+$":
            labels.append(LABELS["common.schema.json#/$defs/x_role"])
        elif "pattern" in s and not refs and s["pattern"] != X_PATTERN and "format" not in s:
            extras.append(f"pattern `{s['pattern']}`")
    if consts:
        text = ", ".join(f"`{json.dumps(c)}`" for c in consts)
    elif enums or labels:
        text = ", ".join(dict.fromkeys([f"`{e}`" for e in enums] + labels))
    else:
        text = " or ".join(sorted(types - {"array"} if "array" in types and items else types))
    if "array" in types or items:
        item_refs = [r for s, _ in items if "__refs__" in s for r in s["__refs__"]]
        item_text = ", ".join(link(k) if k in SHARED else LABELS[k] for k in item_refs)
        if not item_text:
            iv = value_info(S, [p for p in items if "__refs__" not in p[0]], [])[0]
            item_text = iv
        text = f"array of {item_text}" if item_text else "array"
        if min_items:
            text += f", at least {min_items}"
    if extras:
        text = (text + ", " if text else "") + ", ".join(dict.fromkeys(extras))
    return text, nullable, min_items, desc


def link(key: str) -> str:
    title, anchor = SHARED[key]
    return f"[{title}](#{anchor})"


def object_view(S: Schemas, parts: list):
    """Merge properties/required/conditions of an object from its constraint parts."""
    props: dict[str, list] = {}
    required: set[str] = set()
    conditions: list[tuple[str, dict, str]] = []
    extension = False
    for s, base in parts:
        for name, sub in s.get("properties", {}).items():
            props.setdefault(name, []).append((sub, base))
        required.update(s.get("required", []))
        if X_PATTERN in s.get("patternProperties", {}):
            extension = True
        if "anyOf" in s and not any(a == {"type": "null"} for a in s["anyOf"]):
            conditions.append(("any", s["anyOf"], base))
        if "oneOf" in s:
            conditions.append(("one", s["oneOf"], base))
            for alt in s["oneOf"]:
                for name, sub in alt.get("properties", {}).items():
                    props.setdefault(name, []).append((sub, base))
        if "if" in s:
            conditions.append(("if", s, base))
    return props, required, conditions, extension


def rows_for(S: Schemas, parts: list, prefix: str = "") -> tuple[list, list]:
    props, required, conditions, extension = object_view(S, parts)
    rows, conds = [], [(prefix, c) for c in conditions]
    for name, subs in props.items():
        if name == "$schema":
            continue
        fparts, refs = [], []
        for sub, base in subs:
            flatten(S, sub, base, fparts, refs)
        text, nullable, min_items, desc = value_info(S, fparts, refs)
        path = f"{prefix}{name}"
        req = "yes" if name in required else "no"
        rows.append((f"`{path}`", req, "yes" if nullable else "", text, desc or ""))
        # nested object properties
        sub_rows, sub_conds = rows_for(S, [p for p in fparts if "items" not in p[0]], path + ".")
        rows += sub_rows
        conds += sub_conds
        # array item overlays (e.g. times[].role) or inline item objects
        items = []
        for s, base in fparts:
            if "items" in s:
                ir = []
                flatten(S, s["items"], base, items, ir)
        if items:
            sub_rows, sub_conds = rows_for(S, items, path + "[].")
            rows += sub_rows
            conds += sub_conds
    if extension:
        rows.append((f"`{prefix}x-<producer>.<field>`", "no", "", "any", "Producer extension field"))
    return rows, conds


def phrase(S: Schemas, schema: dict, base: str, prefix: str = "") -> str:
    """Short English description of what a condition branch requires."""
    bits = []
    if "$ref" in schema:
        k = S.key(schema["$ref"], base)
        return phrase(S, S.resolve(k), k.partition("#")[0], prefix)
    constrained = {n for n, sub in schema.get("properties", {}).items()
                   if {"const", "enum", "not", "minLength", "minItems", "contains"} & sub.keys()}
    for name in schema.get("required", []):
        if name not in constrained:  # "x is not empty" already implies "x present"
            bits.append(f"`{prefix}{name}` present")
    for name, sub in schema.get("properties", {}).items():
        p = f"{prefix}{name}"
        if "const" in sub:
            bits.append(f"`{p}` = `{json.dumps(sub['const'])}`")
        if sub.get("type") == "null":
            bits.append(f"`{p}` is null or absent")
        if "enum" in sub:
            bits.append(f"`{p}` is one of " + ", ".join(f"`{e}`" for e in sub["enum"] if e is not None))
        if "not" in sub and "enum" in sub["not"]:
            bits.append(f"`{p}` is not one of " + ", ".join(f"`{e}`" for e in sub["not"]["enum"]))
        if "minItems" in sub:
            bits.append(f"`{p}` has at least {sub['minItems']} item(s)")
        if sub.get("minLength") == 1:
            bits.append(f"`{p}` is not empty")
        if "contains" in sub:
            bits.append(f"`{p}` contains an item where " + phrase(S, sub["contains"], base))
            if "maxContains" in sub:
                bits[-1] += f" (at most {sub['maxContains']})"
        if "$ref" in sub or "anyOf" in sub:
            inner = phrase(S, sub, base, p + ".")
            if inner:
                bits.append(inner)
        nested = {k: v for k, v in sub.items() if k in ("properties", "required")}
        if nested:
            inner = phrase(S, nested, base, p + ".")
            if inner:
                bits.append(inner)
    if "anyOf" in schema:
        alts = [f"`{prefix.rstrip('.')}` is null" if a == {"type": "null"} and prefix else phrase(S, a, base, prefix)
                for a in schema["anyOf"]]
        bits.append("(" + " or ".join(alts) + ")")
    return " and ".join(b for b in dict.fromkeys(bits) if b)


def render_conditions(S: Schemas, conds: list) -> list[str]:
    out = []
    for prefix, (kind, body, base) in conds:
        if kind in ("any", "one") and not all(phrase(S, a, base, prefix) for a in body):
            continue  # a value alternative (e.g. enum or x- pattern), already shown in the Values column
        if kind == "any":
            out.append("- At least one of: " + "; **or** ".join(phrase(S, a, base, prefix) for a in body) + ".")
        elif kind == "one":
            out.append("- Exactly one of: " + "; ".join(phrase(S, a, base, prefix) for a in body) + ".")
        else:
            out.append(f"- If {phrase(S, body['if'], base, prefix)}: {phrase(S, body['then'], base, prefix)}.")
    return out


def table(rows: list) -> list[str]:
    out = ["| Field | Required | Null | Values | Meaning |", "| --- | --- | --- | --- | --- |"]
    for r in rows:
        out.append("| " + " | ".join(str(c).replace("|", "\\|").replace("\n", " ") for c in r) + " |")
    return out


def section(S: Schemas, title: str, anchor_src: str, schema: dict, base: str, example: str | None = None) -> list[str]:
    parts, refs = [], []
    flatten(S, schema, base, parts, refs)
    rows, conds = rows_for(S, parts)
    out = [f"### {title}", ""]
    desc = schema.get("description")
    if desc:
        out += [desc, ""]
    if example:
        text = (EXAMPLE_DIR / f"{example}.json").read_text(encoding="utf-8").strip()
        out += [f"**Example.** {EXAMPLES[example]}", "", "```json", text, "```", ""]
    out += [f"Version **{S.docs[anchor_src]['version']}** · Schema: `schemas/0.1/{anchor_src}`", ""]
    out += table(rows)
    c = render_conditions(S, conds)
    if c:
        out += ["", "Additional rules:", ""] + c
    return out + [""]


def generate() -> str:
    S = Schemas(SCHEMA_DIR)
    out = [
        "# ARCA field reference",
        "",
        "Generated from the JSON Schemas in `schemas/0.1/` and the examples in `examples/records/` by `tools/gen_field_docs.py`. Do not edit by hand; change the schema and regenerate. "
        "This file has no version of its own: every section states the version of the schema it was generated from.",
        "",
        "**How to read the tables.** *Required* = yes: the field MUST be present whenever its parent object is present. "
        "*Required* = yes with \"at least N\" in *Values*: the array MUST be present and hold at least N items. "
        "*Null* = yes: the value MAY be `null`; this does not make the field optional. "
        "`x-…` values and `x-<producer>.<field>` fields are producer extensions. "
        "*Additional rules* list requirements that depend on several fields.",
        "",
        "## Record types",
        "",
        "Each type starts with a filled-in example (synthetic data, from `examples/records/`). Fields the source does not state are left out.",
        "",
        "Every record also carries the fields the host adds when it commits a run, see [Host fields](#host-fields). The examples do not show them.",
        "",
    ]
    for t in RECORD_TYPES:
        name = f"{t}.schema.json"
        out += section(S, f"`{t}`", name, S.docs[name], name, example=t)
    out += ["## Shared objects", ""]
    for key, (title, _anchor) in SHARED.items():
        file = key.partition("#")[0]
        out += section(S, title, file, S.resolve(key), file)
    out += ["## Package files", ""]
    for n in OTHER_SCHEMAS:
        name = f"{n}.schema.json"
        out += section(S, S.docs[name]["title"].replace("ARCA 0.1 ", ""), name, S.docs[name], name)
    reg = json.loads((SCHEMA_DIR / "timestamp-encodings.json").read_text(encoding="utf-8"))
    reg_version = S.docs["timestamp-encodings.schema.json"]["version"]
    out += ["## Timestamp encodings", "", reg["description"], "",
            f"Version **{reg_version}** · Registry: `schemas/0.1/timestamp-encodings.json`", "",
            "| Name | Raw | Epoch | Unit | Description |", "| --- | --- | --- | --- | --- |"]
    for e in reg["encodings"]:
        out.append(f"| `{e['name']}` | {e['raw_type']} | {e['epoch'] or ''} | {e['unit'] or ''} | {e['description']} |")
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="exit 1 if the generated file is missing or out of date")
    args = ap.parse_args(argv)
    text = generate()
    if args.check:
        current = OUT.read_text(encoding="utf-8") if OUT.exists() else None
        if current != text:
            print(f"{OUT.relative_to(ROOT)} is out of date; run: python tools/gen_field_docs.py", file=sys.stderr)
            return 1
        print(f"{OUT.relative_to(ROOT)} is up to date")
        return 0
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
