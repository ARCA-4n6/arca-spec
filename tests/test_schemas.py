# SPDX-License-Identifier: Apache-2.0
"""JSON Schemas and the timestamp encoding registry."""
import copy
import datetime as dt
import json
import re
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from arca_validate.schemas import SchemaSet
from arca_validate.validator import record_id

ROOT = Path(__file__).resolve().parent.parent
SCHEMAS = ROOT / "schemas" / "0.1"
S = SchemaSet(SCHEMAS)
SHA = "a" * 64
RUN = "0193f4b3-0a11-7c42-8d5e-1f2a3b4c5d6e"
PKG = "0193f4b2-6c1e-7a3d-9f20-5b8e2c1d4a77"


@pytest.mark.parametrize("name", sorted(S.docs))
def test_schema_is_valid_draft_2020_12(name):
    Draft202012Validator.check_schema(S.docs[name])


@pytest.mark.parametrize("name", sorted(S.docs))
def test_schema_has_version_and_id(name):
    doc = S.docs[name]
    assert isinstance(doc.get("version"), str)
    assert doc["$id"].endswith("/" + name)


def test_record_types_discovered():
    assert set(S.record_types) == {"message", "call", "contact", "location", "media", "web_visit", "app_usage",
                                   "log_entry", "event", "finding", "other"}


def test_record_type_list_matches_record_type_schemas():
    """common.schema.json#/$defs/record_type must name every record type schema, so a new type is not forgotten."""
    names = S.docs["common.schema.json"]["$defs"]["record_type"]["enum"]
    assert len(names) == len(set(names))
    assert set(names) == set(S.record_types)
    assert all(S.record_types[n] == f"{n}.schema.json" for n in names)


@pytest.mark.parametrize("selection", [
    {"types": ["message"], "apps": None, "artifacts": None, "records_left_out": None},
    {"apps": ["exampleapp"], "app_names": ["exampleapp", "invalid.example.app"], "records_left_out": 3},
    {"artifacts": ["Chats"], "artifact_prefixes": None, "records_left_out": 0},
], ids=["types only", "apps only", "artifacts only"])
def test_selection_with_one_restriction_is_valid(selection):
    assert S.errors("manifest.schema.json", changed(SPEC_MANIFEST, ["runs", 0, "selection"], selection)) == []


@pytest.mark.parametrize("extra, ok", [
    ({"tz_assumed": "unknown", "utc": None}, True),
    ({"tz_assumed": "unknown"}, True),
    ({"tz_assumed": "unknown", "utc": "2026-02-01T10:00:00Z"}, False),
    ({"tz_assumed": "Europe/Berlin", "utc": "2026-02-01T09:00:00Z"}, True),
    ({"tz_assumed": None, "utc": "2026-02-01T09:00:00Z"}, True),
    ({"utc": "2026-02-01T09:00:00Z"}, True),
], ids=["unknown, utc null", "unknown, utc absent", "unknown with utc", "zone with utc", "null with utc", "utc only"])
def test_time_in_unknown_zone_has_no_utc(extra, ok):
    """Spec 4.4: a local time whose zone is unknown must not carry a UTC value."""
    time = {"role": "captured", "raw": "2026-02-01T10:00:00", "encoding": "iso8601", **extra}
    record = {"type": "media", "locator": "file=1", "times": [time], "parties": [], "text": None,
              "files": [{"sha256": SHA, "role": "self"}], "attrs": {"media_kind": "image"}, "raw": {"id": 1}}
    assert (S.errors("media.schema.json", record) == []) is ok


@pytest.mark.parametrize("rtype", ["message", "call", "contact", "location", "media", "event", "app_usage"])
def test_app_id_and_display_name(rtype):
    """Spec 4.2: these types name their app by id and by display name, each independent of the other."""
    attrs = S.docs[f"{rtype}.schema.json"]["properties"]["attrs"]["properties"]
    assert attrs["app_name"]["type"] == ["string", "null"] and "app" in attrs


# ------------------------------------------------------------------ examples from the specification
SPEC_RECORD = {"type": "message", "locator": "table=sms;rowid=4711",
               "times": [{"role": "sent", "raw": "694287600", "encoding": "apple_cocoa_seconds", "tz_assumed": "UTC"}],
               "parties": [{"role": "from", "kind": "phone", "value": "+999 0000001"}],
               "text": "Synthetic test message", "attrs": {"service": "sms", "direction": "incoming"},
               "files": [], "raw": {"rowid": 4711, "date": 694287600, "text": "Synthetic test message"}}

SPEC_RUN = {"run_id": RUN, "kind": "import", "plugin": {"name": "example-importer", "version": "0.1.0"},
            "tool": {"name": "ExampleTool", "version": "1"}, "host": {"name": "host", "version": "1"},
            "started_utc": "2026-12-20T17:01:00Z", "finished_utc": "2026-12-20T17:09:30Z", "operator": "analyst01",
            "inputs": [{"name": "export.db", "size": 104857600, "sha256": SHA, "md5": None, "sha1": None}],
            "containers": [{"name": "containers/r-0193f4b3-000.zip", "size": 3758096384, "sha256": SHA}],
            "counts": {"records": 1250000, "files": 84000, "rejected": 12}, "prev_hash": None, "entry_hash": SHA}

SPEC_MANIFEST = {"format": "arca", "format_version": "0.1", "package_id": PKG, "title": "Synthetic test case 01",
                 "created_utc": "2026-12-20T17:00:00Z", "origin": None, "runs": [SPEC_RUN], "signatures": []}

SPEC_RECEIPT = {"format": "arca-export-receipt", "format_version": "0.1", "receipt_id": RUN, "package_id": PKG,
                "package_entry_hash": SHA, "exported_utc": "2026-12-21T10:00:00Z", "operator": "analyst01",
                "exporter": {"name": "arca-to-lava", "version": "0.1.0"}, "target": {"format": "lava", "format_version": "2"},
                "selection": {"records": 2, "files": 1, "criteria": {"types": ["message"]}, "record_list": None},
                "sources": [{"run_id": RUN, "device_id": "dev-01", "evidence_ref": "EXHIBIT-1", "records": 2, "files": 1,
                             "inputs": [{"name": "export.db", "sha256": SHA}]}],
                "outputs": [{"path": "_lava_artifacts.db", "size": 8192, "sha256": SHA}], "x-lab.case": "1/2026"}


@pytest.mark.parametrize("schema, instance", [
    ("message.schema.json", SPEC_RECORD),
    ("manifest.schema.json", SPEC_MANIFEST),
    ("run.schema.json", {k: v for k, v in SPEC_RUN.items() if k not in ("containers", "entry_hash")}),
    ("export-receipt.schema.json", SPEC_RECEIPT),
], ids=["record", "manifest 3.2", "run.json", "receipt 9.4"])
def test_spec_examples_are_valid(schema, instance):
    assert S.errors(schema, instance) == []


def test_record_example_in_the_specification_is_valid():
    """The complete record of section 2, read from the text itself, with its computed record_id."""
    text = (ROOT / "spec" / "arca-0.1.md").read_text(encoding="utf-8")
    record = next(r for r in map(json.loads, re.findall(r"```json\n(\{\n.*?\n\})\n```", text, re.S)) if "record_id" in r)
    assert S.errors("message.schema.json", record) == [] and S.host_field_errors(record) == []
    prov = record["provenance"]
    assert record["record_id"] == record_id(prov["source_sha256"], record["locator"], record["type"])


def test_acquisition_of_a_device():
    """Spec 3.2: optional, every field in it is optional; the time uses the timestamp object with the role acquired."""
    def errors(acquisition):
        device = {"device_id": "dev-01", "evidence_ref": "EXHIBIT-1", "acquisition": acquisition}
        return S.errors("manifest.schema.json", {**SPEC_MANIFEST, "runs": [{**SPEC_RUN, "devices": [device]}]})

    time = {"role": "acquired", "raw": "2026-12-18T09:30:00Z", "encoding": "iso8601", "utc": "2026-12-18T09:30:00Z"}
    full = {"name": "phone_a.zip", "sha256": SHA, "md5": None, "sha1": None, "type": "full file system", "time": time,
            "tool": {"name": "ExampleAcquire", "version": "3.1"}}
    for ok in (None, full, {"name": "phone_a.zip"}, {"time": None, "tool": None}):
        assert errors(ok) == [], ok
    for bad in ({"sha256": "abc"}, {"time": {**time, "role": "sent"}}, {"time": "2026-12-18"}, {"examiner": "analyst01"}):
        assert errors(bad) != [], bad


def test_media_needs_the_content_of_its_file():
    media = {"type": "media", "locator": "file=1", "times": [], "parties": [], "attrs": {}, "raw": {},
             "files": [{"role": "self", "sha256": SHA}]}
    assert S.errors("media.schema.json", media) == []
    assert S.errors("media.schema.json", changed(media, ["files"], [{"role": "self", "missing": "unknown"}])) != []


def changed(base, path, value=None, delete=False):
    obj = copy.deepcopy(base)
    node = obj
    for key in path[:-1]:
        node = node[key]
    if delete:
        del node[path[-1]]
    else:
        node[path[-1]] = value
    return obj


@pytest.mark.parametrize("schema, instance", [
    ("message.schema.json", changed(SPEC_RECORD, ["attrs", "direction"], "sideways")),
    ("message.schema.json", changed(SPEC_RECORD, ["files"], [{"role": "attachment"}])),
    ("message.schema.json", changed(SPEC_RECORD, ["files"], [{"role": "attachment", "missing": "lost"}])),
    ("message.schema.json", changed(SPEC_RECORD, ["files"], [{"role": "voicemail", "missing": "unknown"}])),
    ("message.schema.json", changed(SPEC_RECORD, ["files"], [{"role": "x-acme.blob", "missing": "unknown"}])),
    ("message.schema.json", changed(SPEC_RECORD, ["raw"], delete=True)),
    ("message.schema.json", changed(SPEC_RECORD, ["attrs", "unknown"], 1)),
    ("manifest.schema.json", changed(SPEC_MANIFEST, ["title"], delete=True)),
    ("manifest.schema.json", changed(SPEC_MANIFEST, ["format_version"], "1.0")),
    ("manifest.schema.json", changed(SPEC_MANIFEST, ["runs", 0, "entry_hash"], delete=True)),
    ("manifest.schema.json", changed(SPEC_MANIFEST, ["runs", 0, "selection"], {"types": ["message"]})),
    ("manifest.schema.json", changed(SPEC_MANIFEST, ["runs", 0, "selection"],
                                     {"types": ["mesage"], "records_left_out": 0})),
    ("manifest.schema.json", changed(SPEC_MANIFEST, ["runs", 0, "selection"],
                                     {"types": None, "apps": None, "artifacts": None, "records_left_out": 0})),
    ("manifest.schema.json", changed(SPEC_MANIFEST, ["runs", 0, "selection"], {"records_left_out": 0})),
    ("manifest.schema.json", changed(SPEC_MANIFEST, ["runs", 0, "selection"],
                                     {"apps": ["exampleapp"], "app_names": [], "records_left_out": 0})),
    ("manifest.schema.json", changed(SPEC_MANIFEST, ["runs", 0, "selection"],
                                     {"apps": ["exampleapp"], "artifact_prefixes": [], "records_left_out": 0})),
    ("export-receipt.schema.json", changed(SPEC_RECEIPT, ["outputs", 0, "sha256"], delete=True)),
    ("export-receipt.schema.json", changed(SPEC_RECEIPT, ["case_number"], "1/2026")),
], ids=["bad direction", "file without content or reason", "missing file with bad reason",
        "missing file with role of another type", "missing file with unknown role", "no raw", "unnamespaced attr", "no title", "major 1",
        "no entry_hash", "selection without count", "selection type typo", "selection all null",
        "selection restricts nothing", "selection empty app_names", "selection empty artifact_prefixes",
        "receipt output without hash", "receipt field without x- prefix"])
def test_invalid_examples_are_rejected(schema, instance):
    assert S.errors(schema, instance) != []


@pytest.mark.parametrize("entry, ok", [
    ({}, True),
    ({"original_path": "data/media/picture.jpg"}, True),
    ({"original_path": None}, True),
    ({"path": "data/media/picture.jpg"}, False),
])
def test_file_entry_can_state_its_own_path(entry, ok):
    record = {"type": "message", "locator": "table=messages;rowid=1", "times": [], "parties": [], "text": "synthetic",
              "files": [{"sha256": SHA, "role": "attachment", **entry}],
              "attrs": {"direction": "unknown"}, "raw": {}}
    assert (S.errors("message.schema.json", record) == []) == ok


@pytest.mark.parametrize("role, ok", [("voicemail", True), ("x-acme.blob", True), ("attachment", False)])
def test_missing_file_role_follows_files_role_of_type(role, ok):
    call = {"type": "call", "locator": "table=calls;rowid=1", "times": [], "parties": [],
            "files": [{"role": role, "missing": "not_in_source"}], "attrs": {}, "raw": {}}
    assert (S.errors("call.schema.json", call) == []) == ok


@pytest.mark.parametrize("entry, ok", [
    ({"path": "data/chat.db", "tables": ["message", "chat"], "offset": 40960}, True),
    ({"path": "data/chat.db", "tables": ["message"], "row": "_id: 7"}, True),
    ({"path": "data/owner.xml", "position": "/map/string[@name='owner']"}, True),
    ({"offset": 0}, True),
    ({}, False),
    ({"path": ""}, False),
    ({"path": "data/chat.db", "tables": []}, False),
    ({"path": "data/chat.db", "offset": -1}, False),
    ({"path": "data/chat.db", "column": "body"}, False),
])
def test_source_in_the_evidence(entry, ok):
    """Spec 5.1: every field is optional, an entry has at least one. The same for every record type."""
    for rtype in ("other", "call"):
        record = {"type": rtype, "locator": "hit=1", "times": [], "parties": [], "files": [], "sources": [entry],
                  "attrs": {}, "raw": {}}
        assert (S.errors(f"{rtype}.schema.json", record) == []) is ok


# ------------------------------------------------------------------ examples of the record types
RECORD_TYPES = S.docs["common.schema.json"]["$defs"]["record_type"]["enum"]
RECORD_EXAMPLES = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "examples" / "records").glob("*.json")}


def test_every_record_type_has_an_example():
    assert sorted(RECORD_EXAMPLES) == sorted(RECORD_TYPES)


@pytest.mark.parametrize("rtype", sorted(RECORD_EXAMPLES))
def test_record_example_is_valid(rtype):
    """Valid against the schema of its type, and every utc is what raw and encoding give."""
    record = RECORD_EXAMPLES[rtype]
    assert record["type"] == rtype
    assert S.errors(f"{rtype}.schema.json", record) == []
    encodings = {e["name"]: e for e in REGISTRY["encodings"]}
    for t in record["times"]:
        if t["utc"]:
            assert_converts(encodings[t["encoding"]], t["raw"], t["utc"])


# ------------------------------------------------------------------ timestamp encodings
REGISTRY = json.loads((SCHEMAS / "timestamp-encodings.json").read_text(encoding="utf-8"))
UNIT_SECONDS = {"s": 1, "ms": 1e-3, "us": 1e-6, "ns": 1e-9, "100ns": 1e-7}


def test_registry_matches_its_schema():
    assert S.errors("timestamp-encodings.schema.json", REGISTRY) == []


def test_registry_names_match_schema_enum():
    enum = S.docs["timestamp-encodings.schema.json"]["$defs"]["registered_name"]["enum"]
    assert [e["name"] for e in REGISTRY["encodings"]] == enum


@pytest.mark.parametrize("enc", REGISTRY["encodings"], ids=[e["name"] for e in REGISTRY["encodings"]])
def test_registry_examples_convert_to_their_utc(enc):
    assert_converts(enc, enc["example"]["raw"], enc["example"]["utc"])


def assert_converts(enc, raw, utc):
    expected = dt.datetime.fromisoformat(utc.replace("Z", "+00:00"))
    if enc["epoch"]:
        epoch = dt.datetime.fromisoformat(enc["epoch"].replace("Z", "+00:00"))
        # integer arithmetic avoids float rounding for nanosecond values
        per_second = round(1 / UNIT_SECONDS[enc["unit"]])
        got = epoch + dt.timedelta(seconds=raw // per_second, microseconds=(raw % per_second) * 1_000_000 // per_second)
    elif enc["name"] == "iso8601":
        got = dt.datetime.fromisoformat(raw).astimezone(dt.timezone.utc)
    else:  # text, strftime pattern, tz_assumed UTC
        got = dt.datetime.strptime(raw, "%Y-%m-%d %H:%M:%S").replace(tzinfo=dt.timezone.utc)
    assert got == expected
